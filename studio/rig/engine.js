/* Rig engine: plays a layered cutout rig (studio/tools/rig_character.py output) in the browser.
 *
 * Every motion is a pure function of time, so the loops close exactly and an exported frame equals the live one.
 * Coordinates are base-image pixels, y down. Characters are drawn facing right; "near" is the side closer to the viewer.
 * Angles are radians, positive = clockwise on screen: a positive foot pitch lifts the heel, a negative arm angle swings forward.
 */
(() => {
  const TAU = Math.PI * 2, DEG = Math.PI / 180;
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const mix = (a, b, t) => a + (b - a) * t;
  const smooth = (t) => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };
  const frac = (x) => x - Math.floor(x);
  const wrap = (a) => { a = (a + Math.PI) % TAU; return (a < 0 ? a + TAU : a) - Math.PI; };
  const rot = (x, y, a) => { const c = Math.cos(a), s = Math.sin(a); return [c * x - s * y, s * x + c * y]; };

  /** Closed curve through [phase, value] keys, eased between keys. */
  function keyed(keys, p) {
    p = frac(p);
    for (let i = 0; i < keys.length; i++) {
      const [p0, v0] = keys[i], next = keys[(i + 1) % keys.length];
      const p1 = i + 1 < keys.length ? next[0] : next[0] + 1;
      if (p >= p0 && p < p1) return mix(v0, next[1], smooth((p - p0) / (p1 - p0)));
    }
    return mix(keys[keys.length - 1][1], keys[0][1], smooth((p + 1 - keys[keys.length - 1][0]) / (keys[0][0] + 1 - keys[keys.length - 1][0])));
  }

  // Gait numbers. duty = share of the cycle a foot is on the ground: above .5 is a walk, below .5 has a flight phase (run).
  // stride and lift are in leg lengths; bob (hip rise and fall, in body heights) and its phase are ranges the rig picks from; pitch is the foot angle in degrees over the cycle (contact at 0, toe-off at duty).
  const GAITS = {
    walk: {
      cycle: 1.0, duty: 0.60, stride: 0.76, lift: 0.12, bob: [0.011, 0.04], bobPhase: [0.01, 0.07], lean: 2.5, armSwing: 24, elbow: 14, elbowSwing: 10, twist: 0.022,
      pitch: [[0, -15], [0.09, 0], [0.4, 0], [0.6, 34], [0.74, 20], [0.9, -12]]
    },
    run: {
      cycle: 0.62, duty: 0.36, stride: 0.9, lift: 0.42, bob: [0.035, 0.035], bobPhase: [0.18, 0.18], lean: 11, armSwing: 44, elbow: 82, elbowSwing: 18, twist: 0.035,
      pitch: [[0, -6], [0.08, 0], [0.2, 0], [0.36, 40], [0.55, 62], [0.82, 4]]
    }
  };

  // How a mood changes the gait. Happy: long strides, a bounce, more arm. Angry: the same but faster. Sad: slow, short, slouched,
  // arms still (Halovic & Kroos 2018). The sizes are ours. Factors, except lean, head and elbow (degrees) and bob (body heights).
  const MOODS = {
    calm: { label: '보통' },
    happy: { label: '신남', cycle: 0.94, stride: 1.1, lift: 1.35, arm: 1.45, bob: 0.012, lean: -2, head: -4, elbow: 8 },
    sad: { label: '축 처짐', cycle: 1.35, stride: 0.7, lift: 0.6, arm: 0.35, bob: -0.004, lean: 4, head: 11, elbow: -6 },
    angry: { label: '화남', cycle: 0.76, stride: 1.1, lift: 1.3, arm: 1.4, bob: 0.004, lean: 4, head: 4, elbow: 22 }
  };

  const SQUASH = 1.6; // how much the body gives, per body height of hip bounce: a run about 5%, a calm walk under 2%

  const MOTIONS = {
    stand: { label: '🧍 기본 자세', hint: '뼈대 기준 자세', loop: 1 },
    idle: { label: '😌 대기', hint: '호흡 · 꼬리 · 머리카락', loop: 3.2 },
    walk: { label: '🚶 걷기', hint: '발이 미끄러지지 않는 보행', loop: GAITS.walk.cycle },
    run: { label: '🏃 뛰기', hint: '두 발이 뜨는 구간 포함', loop: GAITS.run.cycle },
    tell: { label: '😳 거짓말 텔', hint: '움찔 · 시선 회피', loop: 3.2 },
    nod: { label: '😴 꾸벅 졸기', hint: '고개 떨굼 · 눈 감김', loop: 4 }
  };

  const PIXELS = new WeakMap(); // image -> its pixels, read once

  class Rig {
    constructor(data, atlas) {
      this.data = data;
      this.atlas = atlas;
      [this.width, this.height] = data.size;
      this.bones = data.bones.map(b => ({ ...b, len: Math.hypot(b.b[0] - b.a[0], b.b[1] - b.a[1]), ang: Math.atan2(b.b[1] - b.a[1], b.b[0] - b.a[0]) }));
      this.bone = Object.fromEntries(this.bones.map(b => [b.id, b]));
      this.legs = data.legs || [];
      this.arms = data.arms || [];
      this.chains = data.chains || [];
      this.wings = data.wings || [];
      this.legLen = this.legs.length ? Math.min(...this.legs.map(l => this.bone[l.bones[0]].len + this.bone[l.bones[1]].len)) : this.height * 0.3;
      this.pairs = this.legs.map(l => { // legs that share a parent are pulled together while walking (a 3/4 view draws them apart)
        const mates = this.legs.filter(o => this.bone[o.bones[0]].parent === this.bone[l.bones[0]].parent);
        return mates.reduce((s, o) => s + this.bone[o.bones[0]].a[0], 0) / mates.length;
      });
      this.setMood(data.mood);
      this.meshes = data.parts.map(p => this.buildMesh(p));
    }

    setMood(name) {
      this.mood = MOODS[name] ? name : 'calm';
      const m = { cycle: 1, stride: 1, lift: 1, arm: 1, bob: 0, lean: 0, head: 0, elbow: 0, ...MOODS[this.mood] }, four = this.data.plan === 'quadruped';
      this.posture = { lean: four ? 0 : m.lean, head: m.head };
      this.gait = {};
      this.gaits = {};
      for (const [id, g] of Object.entries(GAITS)) {
        const k = four ? { lean: 0.12, stride: 0.85, bob: 0.6 } : { lean: 1, stride: 1, bob: 1 }; // four legs: a level back, shorter steps
        this.gaits[id] = { ...g, cycle: g.cycle * m.cycle, stride: g.stride * k.stride * m.stride, lift: g.lift * m.lift, lean: g.lean * k.lean,
          bob: g.bob.map(b => Math.max(0, b + m.bob) * k.bob), armSwing: g.armSwing * m.arm, elbowSwing: g.elbowSwing * m.arm, elbow: Math.max(2, g.elbow + m.elbow) };
        this.gait[id] = this.fitHips(this.gaits[id], id);
      }
    }

    /** Length of a motion in seconds. */
    loop(motion) { return this.gaits[motion] ? this.gaits[motion].cycle : MOTIONS[motion].loop; }

    // ---------------------------------------------------------------- feet

    /** Foot placement at one phase of the gait: where the ankle goes and how the foot is pitched. */
    foot(leg, g, phase) {
      const p = frac(phase), S = g.stride * this.legLen;
      const ankle = this.bone[leg.bones[1]].b, hip = [this.bone[leg.bones[0]].a[0] + this.tuck(leg), 0];
      let x, lift = 0;
      if (p < g.duty) x = mix(S / 2, -S / 2, p / g.duty); // on the ground: moves back at exactly the walking speed
      else {
        const s = (p - g.duty) / (1 - g.duty), m = -S * (1 - g.duty) / g.duty; // same speed at lift-off and landing
        const s2 = s * s, s3 = s2 * s;
        x = (2 * s3 - 3 * s2 + 1) * (-S / 2) + (s3 - 2 * s2 + s) * m + (-2 * s3 + 3 * s2) * (S / 2) + (s3 - s2) * m;
        lift = g.lift * this.legLen * Math.sin(Math.PI * Math.pow(s, 0.8)) ** 2;
      }
      const pitch = keyed(g.pitch, p) * DEG;
      const roll = mix(0.75, 0.97, smooth(pitch / (26 * DEG))); // land on the heel, roll over the ball and off the toe
      const pivot = pitch > 0 ? [mix(leg.heel[0], leg.toe[0], roll), mix(leg.heel[1], leg.toe[1], roll)] : leg.heel;
      const under = (hip[0] - ankle[0]) * 0.85; // bring a spread stance under the hips
      const [ax, ay] = rot(ankle[0] - pivot[0], ankle[1] - pivot[1], pitch);
      return { x: pivot[0] + under + x + ax, y: pivot[1] - lift + ay, pitch, down: p < g.duty };
    }

    /** A leg's place in the cycle. Four-legged rigs give one per gait: {walk, run}. */
    phase(leg, name) { return typeof leg.phase === 'object' ? leg.phase[name] : leg.phase; }

    /** How far a hip joint moves sideways toward its partner in a gait. */
    tuck(leg) { return (this.pairs[this.legs.indexOf(leg)] - this.bone[leg.bones[0]].a[0]) * 0.85; }

    bob(h, phase) { return h.amp * Math.cos(2 * TAU * (phase - h.phase)); }

    /** Choose the hip height curve: as tall as possible while a planted foot stays within reach (or it would skate). */
    fitHips(g, name) {
      const need = []; // [phase of the cycle, lowest hip position that still reaches]
      for (const leg of this.legs) {
        const hip = this.bone[leg.bones[0]].a, reach = (this.bone[leg.bones[0]].len + this.bone[leg.bones[1]].len) * 0.99;
        for (let i = 0; i < 60; i++) {
          const f = this.foot(leg, g, i / 60);
          if (f.down) need.push([i / 60 - this.phase(leg, name), f.y - Math.sqrt(Math.max(0, reach * reach - (f.x - hip[0] - this.tuck(leg)) ** 2)) - hip[1]]);
        }
      }
      let best = { drop: Infinity, amp: 0, phase: 0 };
      for (let i = 0; i <= 8; i++) for (let j = 0; j <= 6; j++) {
        const h = { amp: mix(g.bob[0], g.bob[1], i / 8) * this.height, phase: mix(g.bobPhase[0], g.bobPhase[1], j / 6) };
        h.drop = Math.max(0, ...need.map(([p, y]) => y - this.bob(h, p)));
        if (h.drop + h.amp * 0.15 < best.drop + best.amp * 0.15) best = h;
      }
      return need.length ? best : { drop: 0, amp: 0, phase: 0 };
    }

    /** Ground speed in pixels per second: the floor must slide this fast under the character. */
    speed(motion) {
      const g = this.gaits[motion];
      return g && this.legs.length ? g.stride * this.legLen / (g.duty * g.cycle) : 0;
    }

    // ---------------------------------------------------------------- motion

    /** Pose parameters for one motion. Everything is a plain number so two poses can be cross-faded. */
    params(motion, t, o = {}) {
      const H = this.height, P = { root: [0, 0], hips: 0, chest: 0, head: 0, chestY: 0, headY: 0, squash: 0, eyes: 0, arms: {}, legs: {}, chains: {}, wings: {}, wind: 0 };
      const spring = o.spring ?? 1, g = this.gaits[motion];
      const loop = this.loop(motion), w = TAU * t / loop, ph = t / loop;
      const armTo = (arm, fromVertical, elbow) => {
        const ub = this.bone[arm.bones[0]], fb = this.bone[arm.bones[1]];
        const upper = 90 * DEG + fromVertical;
        return [wrap(upper - ub.ang), wrap(upper - elbow - fb.ang)];
      };
      const side = (arm) => arm.id === 'near' ? 1 : -1;

      if (motion === 'stand') {
        for (const a of this.arms) P.arms[a.id] = [0, 0, 0];
      } else if (g) {
        const hips = this.gait[motion];
        P.root = [0, hips.drop + this.bob(hips, ph)];
        P.chest = g.lean * DEG + 1.2 * DEG * Math.cos(2 * w - 1);
        P.hips = P.chest * 0.35;
        P.head = -P.chest * 0.75 + 1.5 * DEG * Math.cos(2 * w - 1.9);
        P.headY = -0.35 * this.bob(hips, ph - 0.05);
        for (const leg of this.legs) P.legs[leg.id] = this.foot(leg, g, ph + this.phase(leg, motion));
        for (const a of this.arms) {
          if (a.hold) { P.arms[a.id] = [0, 0]; continue; }
          const late = ph + a.phase - 0.06, s = Math.cos(TAU * late); // forward just after the opposite foot lands: arms trail the legs, forearms trail the arms
          const [u, f] = armTo(a, -g.armSwing * DEG * s + side(a) * 5 * DEG, (g.elbow + g.elbowSwing * Math.cos(TAU * late - 0.5)) * DEG);
          P.arms[a.id] = [u, f, g.twist * H * s];
        }
        P.squash = SQUASH * (o.bounce ?? 1) * this.bob(hips, ph - 0.02) / H; // pressed down as the hips sink, just after them; stretched in the air
        P.wind = motion === 'run' ? 1 : 0.35;
        this.legless(P, motion, w, o.bounce ?? 1);
      } else {
        const breath = 0.5 - 0.5 * Math.cos(w);
        P.chestY = -0.007 * H * breath;
        P.headY = -0.003 * H * (0.5 - 0.5 * Math.cos(w - 0.5));
        P.head = 0.8 * DEG * Math.sin(w - 0.6);
        for (const a of this.arms) {
          if (a.hold) { P.arms[a.id] = [0, 0]; continue; }
          const [u, f] = armTo(a, side(a) * (9 + 1.2 * breath) * DEG, 7 * DEG);
          P.arms[a.id] = [u, f, 0];
        }
        if (motion === 'tell') { // a flinch, then a look away that slowly gives in
          const flinch = keyed([[0, 0], [0.12, 0], [0.17, 1], [0.6, 0.55], [0.85, 0]], ph);
          P.chestY -= 0.012 * H * flinch;
          P.headY += 0.012 * H * flinch;
          P.head += -7 * DEG * flinch;
          P.chest = -1.6 * DEG * flinch;
          for (const a of this.arms) if (!a.hold) { P.arms[a.id][0] += side(a) * -5 * DEG * flinch; P.arms[a.id][1] -= 16 * DEG * flinch; }
        }
        if (motion === 'nod') {
          const sink = keyed([[0, 0], [0.15, 0.15], [0.62, 1], [0.7, 1], [0.78, -0.12], [0.86, 0]], ph);
          P.head += 17 * DEG * sink;
          P.headY += 0.01 * H * sink;
          P.chest = 2.5 * DEG * sink;
          P.eyes = keyed([[0, 0.3], [0.25, 1], [0.72, 1], [0.78, 0], [0.9, 0]], ph);
        } else P.eyes = Math.max(0, 1 - Math.abs(ph % 1 - 0.71) / 0.022); // one blink per loop
      }

      if (motion !== 'stand') { P.chest += this.posture.lean * DEG; P.head += (this.posture.head - this.posture.lean) * DEG; }

      // Overlapping action: each link follows the one before it a little later. Whole harmonics keep the loop closed.
      const amp = { stand: 0, idle: 1, tell: 0.8, nod: 0.7, walk: 1.5, run: 2.1 }[motion];
      const beat = g ? 2 : 1;
      for (const c of this.chains) {
        const base = { tail: 4.5, hair: 1.7, ear: 2.2, ribbon: 3.4, cloth: 2.2 }[c.kind] ?? 2;
        const k = c.kind === 'tail' && g ? 1 : beat; // a tail swings once per stride, hair bounces on every step
        const lag = (c.lag ?? 0.75), gust = { tail: 2, hair: 5, ear: 6, ribbon: 7, cloth: 4 }[c.kind] ?? 3;
        P.chains[c.id] = c.bones.map((_, i) => amp * spring * base * DEG * (0.55 + 0.45 * i) * Math.sin(k * w - 0.9 - lag * i + (c.offset ?? 0))
          + (motion === 'stand' ? 0 : P.wind * gust * DEG * (c.blow ?? 1) / Math.sqrt(c.bones.length)));
      }
      for (const wing of this.wings) {
        const a = { stand: 0, idle: 4, tell: 3, nod: 2, walk: 7, run: 13 }[motion] * DEG;
        P.wings[wing.id] = a * Math.sin(beat * w - 0.7) + (P.wind > 0.9 ? 6 * DEG : 0);
      }
      return P;
    }

    /** Ghosts, slimes, fish: no legs, so the body itself travels. */
    legless(P, motion, w, bounce) {
      if (this.legs.length) return;
      const k = motion === 'run' ? 1.8 : 1;
      P.root = [0, -0.02 * this.height * k * (1 + Math.sin(w))];
      P.hips = 3 * DEG * k * Math.sin(w + 1);
      P.squash = -0.04 * k * bounce * Math.sin(w - 0.25); // flat at the bottom of the hop
    }

    static blend(A, B, t) {
      if (t >= 1) return B;
      const walk = (a, b, key) => {
        if (typeof b === 'number') return typeof a === 'number' ? mix(a, b, t) : b;
        if (typeof b === 'boolean') return b;
        if (Array.isArray(b)) return b.map((v, i) => walk(a ? a[i] : undefined, v));
        const out = {};
        for (const k of new Set([...Object.keys(a || {}), ...Object.keys(b)])) out[k] = b[k] === undefined ? a[k] : walk(a ? a[k] : undefined, b[k], k);
        return out;
      };
      const out = walk(A, B);
      for (const k of new Set([...Object.keys(A.legs), ...Object.keys(B.legs)])) { // k: how much of the gait applies, against the drawn stance
        const a = A.legs[k], b = B.legs[k], ka = a ? a.k ?? 1 : 0, kb = b ? b.k ?? 1 : 0, f = b || a, g = a || b;
        out.legs[k] = { x: mix(g.x, f.x, t), y: mix(g.y, f.y, t), pitch: mix(g.pitch, f.pitch, t), k: mix(ka, kb, t) };
      }
      return out;
    }

    // ---------------------------------------------------------------- skeleton

    /** World transform of every bone: turn (added rotation) and at (where the bone's own start has moved to). */
    solve(P) {
      const W = {}, at = (b, x, y) => { const w = W[b], h = this.bone[b].a, r = rot(x - h[0], y - h[1], w.turn); return [w.at[0] + r[0], w.at[1] + r[1]]; };
      this.pointAt = at;
      const local = {}, offset = {};
      const set = (id, a) => { if (this.bone[id]) local[id] = (local[id] || 0) + a; };
      set('hips', P.hips); set('chest', P.chest - P.hips); set('head', P.head);
      offset.hips = P.root; offset.chest = [0, P.chestY]; offset.head = [0, P.headY];
      for (const wing of this.wings) set(wing.bones[0], (P.wings[wing.id] || 0) * (wing.side ?? 1));
      const absolute = {}; // bones whose added rotation is given in world terms, not relative to the parent
      for (const a of this.arms) {
        const v = P.arms[a.id]; if (!v) continue;
        if (a.hold) continue;
        absolute[a.bones[0]] = v[0]; absolute[a.bones[1]] = v[1];
        offset[a.bones[0]] = [v[2] || 0, 0];
      }
      for (const c of this.chains) c.bones.forEach((id, i) => set(id, (P.chains[c.id] || [])[i] || 0));
      const legBones = new Set(this.legs.flatMap(l => l.bones));
      for (const b of this.bones) {
        if (legBones.has(b.id)) continue;
        const p = b.parent && W[b.parent], o = offset[b.id] || [0, 0];
        const pos = p ? at(b.parent, b.a[0], b.a[1]) : b.a;
        const turn = absolute[b.id] !== undefined ? absolute[b.id] : (p ? p.turn : 0) + (local[b.id] || 0);
        W[b.id] = { turn: b.hang ? mix(turn, local[b.id] || 0, b.hang) : turn, at: [pos[0] + o[0], pos[1] + o[1]] };
      }
      for (const leg of this.legs) this.solveLeg(leg, P.legs[leg.id], W, at);
      return W;
    }

    solveLeg(leg, target, W, at) {
      const [tb, sb, fb] = leg.bones.map(id => this.bone[id]);
      const hip = at(tb.parent, tb.a[0], tb.a[1]);
      const f = target, k = f ? f.k ?? 1 : 0;
      if (!f) { // no gait: the leg keeps the pose it was drawn in
        for (const b of [tb, sb, fb]) if (b) W[b.id] = { turn: W[tb.parent].turn, at: at(tb.parent, b.a[0], b.a[1]) };
        leg.miss = 0;
        return;
      }
      hip[0] += this.tuck(leg) * k;
      const l1 = tb.len, l2 = sb.len, bend = leg.bend ?? 1;
      const dx = f.x - hip[0], dy = f.y - hip[1], d = clamp(Math.hypot(dx, dy), Math.abs(l1 - l2) + 1e-3, (l1 + l2) * 0.9995);
      const dir = Math.atan2(dy, dx), a = Math.acos(clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1));
      const thigh = dir - a * bend, kx = hip[0] + l1 * Math.cos(thigh), ky = hip[1] + l1 * Math.sin(thigh);
      const ex = hip[0] + d * Math.cos(dir), ey = hip[1] + d * Math.sin(dir);
      const base = W[tb.parent].turn, t1 = mix(base, wrap(thigh - tb.ang), k), t2 = mix(base, wrap(Math.atan2(ey - ky, ex - kx) - sb.ang), k);
      const walk = (b, from, turn) => { const r = rot(b.b[0] - b.a[0], b.b[1] - b.a[1], turn); return [from[0] + r[0], from[1] + r[1]]; };
      const knee = walk(tb, hip, t1), end = walk(sb, knee, t2);
      W[tb.id] = { turn: t1, at: hip };
      W[sb.id] = { turn: t2, at: knee };
      if (fb) W[fb.id] = { turn: f.pitch * k, at: end };
      leg.miss = Math.hypot(end[0] - f.x, end[1] - f.y);
    }

    // ---------------------------------------------------------------- mesh

    /** A grid mesh over one drawing. `image` is the picture it is cut from (the rig's own atlas unless it is borrowed clothing or a hat). */
    buildMesh(part, image = this.atlas, step = 0) {
      const [x, y, w, h] = part.rect, [u, v] = part.uv;
      const bones = part.bones.map(id => { if (!this.bone[id]) throw new Error(`part ${part.id}: no bone "${id}"`); return this.bone[id]; });
      step = step || Math.max(10, Math.min(28, Math.max(w, h) / 14));
      const nx = Math.max(1, Math.round(w / step)), ny = Math.max(1, Math.round(h / step));
      const verts = [], uvs = [], tris = [], skin = [];
      for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) {
        const px = x + w * i / nx, py = y + h * j / ny;
        verts.push(px, py);
        uvs.push((u + w * i / nx) / image.width, (v + h * j / ny) / image.height);
        skin.push(this.weigh(bones, px, py));
      }
      const alpha = this.alphaOf(part, image);
      for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
        if (alpha && !alpha(i / nx, j / ny, (i + 1) / nx, (j + 1) / ny)) continue;
        const a = j * (nx + 1) + i, b = a + 1, c = a + nx + 1, d = c + 1;
        tris.push(a, b, c, b, d, c);
      }
      const n = part.id;
      return { id: n, part, image, bones, verts: new Float32Array(verts), uvs: new Float32Array(uvs), tris: new Uint16Array(tris), skin, pos: new Float32Array(verts.length), nx, ny };
    }

    static pixels(image) {
      if (!PIXELS.has(image)) {
        const c = document.createElement('canvas'); c.width = image.width; c.height = image.height;
        const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(image, 0, 0);
        PIXELS.set(image, g.getImageData(0, 0, c.width, c.height));
      }
      return PIXELS.get(image);
    }

    alphaOf(part, image) {
      const D = Rig.pixels(image), [u, v] = part.uv, [, , w, h] = part.rect;
      return (x0, y0, x1, y1) => {
        for (let y = Math.floor(v + y0 * h); y < Math.min(D.height, Math.ceil(v + y1 * h)); y += 2)
          for (let x = Math.floor(u + x0 * w); x < Math.min(D.width, Math.ceil(u + x1 * w)); x += 2)
            if (D.data[(y * D.width + x) * 4 + 3] > 4) return true;
        return false;
      };
    }

    /** Which joint bends this point, and how far through the bend it is. Distance runs along the bones, so curled tails work. */
    weigh(bones, px, py) {
      if (bones.length === 1) return [0, 0];
      let best = Infinity, k = 0, s = 0;
      bones.forEach((b, i) => {
        const vx = b.b[0] - b.a[0], vy = b.b[1] - b.a[1], L2 = vx * vx + vy * vy || 1;
        let t = ((px - b.a[0]) * vx + (py - b.a[1]) * vy) / L2;
        const tc = clamp(t, 0, 1), d = Math.hypot(px - b.a[0] - tc * vx, py - b.a[1] - tc * vy);
        if (d < best - 1e-6) { best = d; k = i; s = tc; }
      });
      const near = s < 0.5 ? k : k + 1; // the joint this point is closest to (joint j sits between bone j-1 and bone j)
      if (near === 0) return [0, 0];
      if (near === bones.length) return [bones.length - 1, 1];
      const J = bones[near].a, a = bones[near - 1], b = bones[near];
      const r = 0.42 * Math.min(a.len, b.len) || 1, signed = (s < 0.5 ? s * b.len : (s - 1) * a.len);
      let along = signed;
      if (along === 0) { // points beside the joint: use the bisector so the bend is not a hard fold
        const ux = Math.cos(a.ang) + Math.cos(b.ang), uy = Math.sin(a.ang) + Math.sin(b.ang), n = Math.hypot(ux, uy) || 1;
        along = ((px - J[0]) * ux + (py - J[1]) * uy) / n;
      }
      return [near, smooth(0.5 + along / (2 * r))];
    }

    /** Bend by interpolating the angle around the joint: keeps the limb's thickness where matrix blending would pinch it. */
    deform(mesh, W, P) {
      const { verts, pos, skin, bones, part } = mesh, n = skin.length;
      const pull = part.mode === 'skirt' ? this.skirtPull(mesh, W) : null;
      for (let i = 0; i < n; i++) {
        const x = verts[i * 2], y = verts[i * 2 + 1], [j, w] = skin[i];
        let X, Y;
        if (j === 0) {
          const b = bones[0], q = W[b.id], r = rot(x - b.a[0], y - b.a[1], q.turn);
          X = q.at[0] + r[0]; Y = q.at[1] + r[1];
        } else {
          const a = bones[j - 1], b = bones[j], A = W[a.id], B = W[b.id];
          const e = rot(b.a[0] - a.a[0], b.a[1] - a.a[1], A.turn), jx = mix(A.at[0] + e[0], B.at[0], w), jy = mix(A.at[1] + e[1], B.at[1], w);
          const r = rot(x - b.a[0], y - b.a[1], A.turn + wrap(B.turn - A.turn) * w);
          X = jx + r[0]; Y = jy + r[1];
        }
        if (pull) {
          const [rx, ry, rw, rh] = part.rect, u = clamp((y - ry - rh * (part.from ?? 0)) / (rh * (1 - (part.from ?? 0))), 0, 1), s = smooth((x - rx) / rw);
          const [back, front] = pull, t = mix(Math.pow(u, back.curve), Math.pow(u, front.curve), s);
          const dx = mix(back.by * Math.pow(u, back.curve), front.by * Math.pow(u, front.curve), s) * (part.follow ?? 1);
          X += dx; Y -= Math.abs(dx) * 0.18 * t;
        }
        pos[i * 2] = X; pos[i * 2 + 1] = Y;
      }
    }

    /** A skirt or coat hem is pushed out by whichever thigh reaches furthest forward and furthest back. A knee lifted
     * higher than the hem would come out at the side, so there the cloth swells earlier, just enough to lie over it. */
    skirtPull(mesh, W) {
      const { part, bones } = mesh, [, top, , tall] = part.rect, hem = top + tall, from = top + tall * (part.from ?? 0), root = bones[0], q0 = W[root.id];
      if (!mesh.edge) { // left and right edge of the painted cloth at rest, in 12 rows
        const D = Rig.pixels(mesh.image), [x, , w] = part.rect, [u, v] = part.uv;
        mesh.edge = Array.from({ length: 13 }, (_, k) => {
          const e = [Infinity, -Infinity], j = Math.min(tall - 1, Math.round(k / 12 * tall));
          for (let i = 0; i < w; i++) if (D.data[((v + j) * D.width + u + i) * 4 + 3] > 128) { e[0] = Math.min(e[0], x + i); e[1] = Math.max(e[1], x + i); }
          return e;
        });
      }
      const out = [{ by: 0, curve: 1.25 }, { by: 0, curve: 1.25 }], thick = 0.03 * this.height;
      for (const leg of this.legs) {
        const th = this.bone[leg.bones[0]], sh = this.bone[leg.bones[1]], b = th.b[1] >= hem ? th : sh;
        const k = clamp((hem - b.a[1]) / ((b.b[1] - b.a[1]) || 1), 0, 1), px = mix(b.a[0], b.b[0], k), py = mix(b.a[1], b.b[1], k);
        const d = (this.pointAt(b.id, px, py)[0] - px) * 0.85;
        out[0].by = Math.min(out[0].by, d); out[1].by = Math.max(out[1].by, d);
      }
      for (const leg of this.legs) {
        const knee = W[leg.bones[1]].at, r = rot(knee[0] - q0.at[0], knee[1] - q0.at[1], -q0.turn), x = root.a[0] + r[0], y = root.a[1] + r[1];
        const u = clamp((y - from) / (hem - from), 0, 1), e = mesh.edge[clamp(Math.round((y - top) / tall * 12), 0, 12)];
        if (u < 0.08 || u >= 1 || !Number.isFinite(e[0])) continue;
        [[0, x - thick - e[0]], [1, x + thick - e[1]]].forEach(([i, need]) => {
          const o = out[i], sign = i ? 1 : -1;
          if (need * sign <= 0) return;
          const most = need / Math.sqrt(u); // the steepest swell that still looks like cloth
          if (Math.abs(o.by) < Math.abs(most)) o.by = most;
          o.curve = Math.min(o.curve, clamp(Math.log(need / o.by) / Math.log(u), 0.5, 1.25));
        });
      }
      return out;
    }

    /** Squash and stretch as a map of the picture. Nothing at or below the hips moves, so planted feet stay planted; the head gives half as much, to keep the face. */
    squash(q, W) {
      if (!q) return null;
      const legs = this.legs.map(l => { const b = this.bone[l.bones[0]]; return this.pointAt(b.parent, b.a[0], b.a[1]); }), mean = (i) => legs.reduce((s, p) => s + p[i], 0) / legs.length;
      const neck = W.head ? W.head.at : [this.width / 2, 0], free = !legs.length; // no legs: the whole body gives, from its lowest point
      const px = free ? neck[0] : mean(0), py = free ? this.data.ground + W.hips.at[1] - this.bone.hips.a[1] : mean(1);
      const T = Math.max(1, py - neck[1]), soft = free ? 1 : 0.5, wide = q / (1 - q), R = 0.25 * this.height;
      return (x, y) => {
        const u = py - y;
        if (u <= 0) return [x, y];
        const cx = mix(px, neck[0], clamp(u / T, 0, 1)), k = smooth(u / (0.35 * T)) * mix(1, soft, smooth((u - 0.6 * T) / (0.5 * T)));
        return [x + clamp(x - cx, -R, R) * wide * k, y + q * (Math.min(u, T) + soft * Math.max(0, u - T))];
      };
    }

    /** Deform every part for a pose and return the draw list, back to front. */
    pose(P, explode = 0) {
      const W = this.solve(P);
      this.world = W;
      const give = this.give = this.squash(P.squash, W);
      this.meshes.forEach((m) => {
        this.deform(m, W, P);
        if (give) for (let k = 0; k < m.pos.length; k += 2) [m.pos[k], m.pos[k + 1]] = give(m.pos[k], m.pos[k + 1]);
        m.hidden = m.part.show === 'eyes' ? P.eyes < 0.5 : false;
        if (explode) {
          const [x, y, w, h] = m.part.rect, dx = (x + w / 2 - this.width / 2) * explode, dy = (y + h / 2 - this.height / 2) * explode * 0.7;
          for (let k = 0; k < m.pos.length; k += 2) { m.pos[k] += dx; m.pos[k + 1] += dy; }
        }
      });
      return this.meshes;
    }

    /** Bone lines for the overlay, in world pixels. */
    lines() {
      const at = (p) => this.give ? this.give(p[0], p[1]) : p;
      return this.bones.map(b => ({ id: b.id, a: at(this.world[b.id].at), b: at(this.pointAt(b.id, b.b[0], b.b[1])) }));
    }
  }

  // ------------------------------------------------------------------ drawing

  /** Draws a posed rig with WebGL into its own transparent canvas. */
  class Painter {
    constructor() {
      this.canvas = document.createElement('canvas');
      const gl = this.gl = this.canvas.getContext('webgl', { alpha: true, premultipliedAlpha: true, preserveDrawingBuffer: true, antialias: true });
      if (!gl) throw new Error('이 브라우저에서 WebGL을 사용할 수 없습니다.');
      const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); return s; };
      const pr = this.prog = gl.createProgram();
      gl.attachShader(pr, sh(gl.VERTEX_SHADER, 'attribute vec2 p,t;uniform vec4 v;varying vec2 q;void main(){q=t;gl_Position=vec4(p*v.xy+v.zw,0.,1.);}'));
      gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, 'precision mediump float;varying vec2 q;uniform sampler2D s;uniform float d;void main(){vec4 c=texture2D(s,q);gl_FragColor=vec4(c.rgb*d,c.a);}'));
      gl.linkProgram(pr);
      if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) throw new Error('셰이더 오류: ' + gl.getProgramInfoLog(pr));
      this.loc = { p: gl.getAttribLocation(pr, 'p'), t: gl.getAttribLocation(pr, 't'), v: gl.getUniformLocation(pr, 'v'), d: gl.getUniformLocation(pr, 'd') };
      this.textures = new Map();
      this.buf = { p: gl.createBuffer(), t: gl.createBuffer(), i: gl.createBuffer() };
    }

    use(rig) {
      if (this.rig === rig) return;
      const gl = this.gl;
      this.rig = rig;
      for (const [image, tex] of this.textures) if (image !== rig.atlas) { gl.deleteTexture(tex); this.textures.delete(image); }
    }

    /** Bind the picture a part is cut from, uploading it the first time. */
    bind(image) {
      const gl = this.gl, had = this.textures.get(image);
      if (had) return gl.bindTexture(gl.TEXTURE_2D, had);
      const tex = gl.createTexture();
      this.textures.set(image, tex);
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image);
      for (const [k, v] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    }

    /** view = [x, y, w, h] in rig pixels, drawn into a width x height canvas. */
    draw(meshes, view, width, height) {
      const gl = this.gl, c = this.canvas;
      if (c.width !== width || c.height !== height) { c.width = width; c.height = height; }
      gl.viewport(0, 0, width, height);
      gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
      gl.useProgram(this.prog);
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      gl.uniform4f(this.loc.v, 2 / view[2], -2 / view[3], -1 - 2 * view[0] / view[2], 1 + 2 * view[1] / view[3]);
      for (const m of meshes) {
        if (m.hidden || !m.tris.length) continue;
        this.bind(m.image);
        gl.uniform1f(this.loc.d, m.part.shade ?? 1);
        gl.bindBuffer(gl.ARRAY_BUFFER, this.buf.p); gl.bufferData(gl.ARRAY_BUFFER, m.pos, gl.DYNAMIC_DRAW);
        gl.enableVertexAttribArray(this.loc.p); gl.vertexAttribPointer(this.loc.p, 2, gl.FLOAT, false, 0, 0);
        gl.bindBuffer(gl.ARRAY_BUFFER, this.buf.t); gl.bufferData(gl.ARRAY_BUFFER, m.uvs, gl.DYNAMIC_DRAW);
        gl.enableVertexAttribArray(this.loc.t); gl.vertexAttribPointer(this.loc.t, 2, gl.FLOAT, false, 0, 0);
        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, this.buf.i); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, m.tris, gl.DYNAMIC_DRAW);
        gl.drawElements(gl.TRIANGLES, m.tris.length, gl.UNSIGNED_SHORT, 0);
      }
      return c;
    }
  }

  window.RigEngine = { Rig, Painter, GAITS, MOODS, MOTIONS };
})();
