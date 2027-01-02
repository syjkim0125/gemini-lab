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
  const mean = (keys) => keys.reduce((s, k) => s + k[1], 0) / keys.length;
  /** Shorten a vector along one direction: a limb that points toward the viewer looks shorter, not thinner. */
  /** Turn the chest without tipping the shoulders. A body seen from the front quarter that leans the way it goes keeps its shoulders level; turning the
   * drawing would drop the far one. level 1 pushes each height sideways instead, 0 turns. */
  const tip = (x, y, a, level) => { const r = rot(x, y, a); return level ? [mix(r[0], x - y * Math.sin(a), level), mix(r[1], y * Math.cos(a), level)] : r; };
  const shorten = (x, y, along, k) => { if (k === 1) return [x, y]; const c = Math.cos(along), s = Math.sin(along), d = (x * c + y * s) * (k - 1); return [x + d * c, y + d * s]; };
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

  /** Smooth closed curve through [phase, value] keys that never stops at a key and never overshoots (monotone cubic). */
  const CURVES = new WeakMap();
  function curve(keys, p) {
    const n = keys.length;
    let m = CURVES.get(keys);
    if (!m) {
      const gap = keys.map((k, i) => (i + 1 < n ? keys[i + 1][0] : keys[0][0] + 1) - k[0]), slope = keys.map((k, i) => (keys[(i + 1) % n][1] - k[1]) / gap[i]);
      m = keys.map((_, i) => { const a = slope[(i + n - 1) % n], b = slope[i], h = gap[(i + n - 1) % n], k = gap[i]; return a * b <= 0 ? 0 : 3 * (h + k) / ((2 * k + h) / a + (k + 2 * h) / b); });
      CURVES.set(keys, m);
    }
    p = frac(p - keys[0][0]) + keys[0][0];
    let i = n - 1; while (keys[i][0] > p) i--;
    const j = (i + 1) % n, h = (j ? keys[j][0] : keys[0][0] + 1) - keys[i][0], s = (p - keys[i][0]) / h, s2 = s * s, s3 = s2 * s;
    return (2 * s3 - 3 * s2 + 1) * keys[i][1] + (s3 - 2 * s2 + s) * h * m[i] + (3 * s2 - 2 * s3) * keys[j][1] + (s3 - s2) * h * m[j];
  }

  // Gait numbers for two legs. duty = share of the cycle a foot is on the ground: above .5 is a walk, below .5 has a flight phase (run).
  // thigh (from vertical, forward positive), knee (bend) and pitch (heel up positive) are degrees over one cycle of a leg, contact at 0,
  // toe-off at duty. They follow human gait: walking, the leg lands almost straight, passes behind the hip and bends 60 only in the swing;
  // running, it folds under the body and trails behind instead of lifting the knee high. The shapes are measured means (walking:
  // Schwartz 2008; running: Fukuchi's 638 trials), made about a fifth larger: a drawing needs more than life. See docs/04.
  // meet: how far a foot in the air already moves with the ground as it leaves and lands (a runner's foot strikes, a walker's settles).
  // stride is a factor on the step those angles give; bob (hip rise and fall, a range the rig picks from) is in body heights:
  // short legs with a human bounce per leg length would look stiff. twist (half shoulder widths; body heights on four legs) and sway (degrees) turn the trunk.
  // pelvis: how far a hip joint travels with its own leg (leg lengths). flex: how far a shoe bends over the ball of the foot (degrees).
  // bob: body heights. A runner rises and falls by about 5% of the height on legs of half the height; these legs are a quarter of it.
  const GAITS = {
    walk: {
      cycle: 1.0, duty: 0.60, stride: 1, lift: 1, meet: [0.8, 0.45], bob: [0.01, 0.016], bobPhase: [0.04, 0.09], lean: 4, twist: 0.16, sway: 1.5, pelvis: 0.01, flex: 30,
      thigh: [[0, 28], [0.1, 25], [0.2, 12], [0.3, -2], [0.4, -15], [0.5, -22], [0.6, -16], [0.7, 8], [0.8, 25], [0.9, 30]],
      knee: [[0, 4], [0.05, 9], [0.12, 16], [0.2, 14], [0.3, 6], [0.4, 4], [0.5, 11], [0.6, 37], [0.66, 55], [0.72, 65], [0.8, 52], [0.9, 16], [0.97, 3]],
      pitch: [[0, -20], [0.08, 0], [0.34, 0], [0.46, 12], [0.6, 48], [0.67, 56], [0.77, 32], [0.87, -2], [0.95, -22]]
    },
    run: {
      cycle: 0.66, duty: 0.35, stride: 0.88, lift: 1, meet: [0.6, 0.35], bob: [0.013, 0.021], bobPhase: [0.15, 0.18], lean: 14, twist: 0.24, sway: 1, pelvis: 0.01, flex: 34,
      thigh: [[0, 33], [0.08, 29], [0.16, 15], [0.26, -8], [0.35, -24], [0.41, -26], [0.5, -14], [0.6, 14], [0.7, 41], [0.79, 54], [0.9, 44]],
      knee: [[0, 18], [0.07, 33], [0.15, 45], [0.22, 39], [0.3, 27], [0.36, 24], [0.43, 40], [0.5, 64], [0.6, 98], [0.68, 110], [0.76, 97], [0.86, 52], [0.94, 21]],
      pitch: [[0, -9], [0.06, 0], [0.17, 0], [0.26, 20], [0.35, 48], [0.45, 75], [0.55, 86], [0.65, 62], [0.75, 24], [0.85, -9], [0.94, -18]]
    }
  };
  // The arms as they look on screen from our three-quarter view: [phase, upper arm, its length, forearm, its length]. Degrees from hanging
  // straight down, forward is positive; a length below 1 is an arm that points toward or away from the viewer. Phase 0 = the near foot is
  // furthest forward, which is `ahead` of a cycle before the gait starts. Averages of two motion-captured figures (Mixamo's walk and run on
  // the Soldier and Xbot of three.js), turned 38 degrees. Where a forearm points at the viewer it is kept at half its length: a flat
  // drawing cannot show more. Without this the far arm sticks out in front of the body like a wing.
  const columns = (rows) => [1, 2, 3, 4].map(i => rows.map(r => [r[0], r[i]]));
  const ARMS = {
    walk: {
      ahead: 0.035,
      near: columns([[0, -22, 0.97, -9, 0.98], [0.1, -22, 0.95, -11, 1], [0.2, -21, 0.96, -6, 0.99], [0.3, -18, 0.98, 6, 0.94], [0.4, -13, 0.94, 20, 0.88], [0.5, -9, 0.89, 30, 0.85], [0.6, -9, 0.89, 30, 0.84], [0.7, -11, 0.94, 23, 0.84], [0.8, -15, 0.98, 10, 0.88], [0.9, -18, 0.99, -2, 0.94]]),
      far: columns([[0, 30, 0.97, 21, 0.64], [0.1, 29, 0.97, 25, 0.66], [0.2, 19, 0.97, 24, 0.82], [0.3, 9, 0.97, 15, 0.95], [0.4, -3, 0.93, 7, 0.98], [0.5, -11, 0.9, 0, 0.97], [0.6, -11, 0.9, 1, 0.98], [0.7, -1, 0.92, 9, 0.99], [0.8, 10, 0.96, 15, 0.95], [0.9, 21, 0.97, 18, 0.79]])
    },
    run: {
      ahead: 0.07,
      near: columns([[0, -62, 0.97, 46, 0.84], [0.1, -47, 1, 56, 0.88], [0.2, -14, 0.92, 75, 0.95], [0.3, 19, 0.83, 89, 1], [0.4, 29, 0.78, 97, 0.98], [0.5, 20, 0.77, 92, 0.98], [0.6, -1, 0.84, 72, 0.99], [0.7, -26, 0.92, 55, 0.95], [0.8, -48, 0.98, 50, 0.92], [0.9, -61, 0.99, 47, 0.88]]),
      far: columns([[0, 23, 0.98, 104, 0.5], [0.1, 5, 0.87, 70, 0.55], [0.2, -20, 0.7, 36, 0.83], [0.3, -38, 0.61, 25, 0.98], [0.4, -54, 0.59, 27, 0.98], [0.5, -50, 0.62, 33, 0.96], [0.6, -23, 0.72, 46, 0.9], [0.7, 2, 0.92, 64, 0.73], [0.8, 12, 0.98, 84, 0.58], [0.9, 21, 0.99, 100, 0.5]])
    }
  };
  // A turning chest shows in what slides across it (collar, badge), hardly in its width: a drawing that gets wider and narrower looks like
  // rubber. SPREAD = how far the shoulders travel for that slide, SLIDE = how far the middle does.
  const HIPS = 0.16; // distance between the hip joints on screen, in leg lengths: the two motion-captured figures seen from our angle have 0.13-0.18
  const SPREAD = 0.24, SLIDE = 0.42;
  // Four legs: a plain foot path (stride and lift in leg lengths, bob in body heights). Human joint angles do not apply.
  const GAITS4 = {
    walk: { ...GAITS.walk, stride: 0.76, lift: 0.12, bob: [0.011, 0.04], bobPhase: [0.01, 0.07], lean: 2.5, twist: 0.02, thigh: null, pitch: [[0, -15], [0.09, 0], [0.4, 0], [0.6, 34], [0.74, 20], [0.9, -12]] },
    run: { ...GAITS.run, cycle: 0.62, duty: 0.36, stride: 0.9, lift: 0.42, bob: [0.035, 0.035], bobPhase: [0.18, 0.18], lean: 11, twist: 0.028, thigh: null, pitch: [[0, -6], [0.08, 0], [0.2, 0], [0.36, 40], [0.55, 62], [0.82, 4]] }
  };

  // How a mood changes the gait and the way a character stands. Happy: long strides, a bounce, more arm. Angry: the same but faster. Sad:
  // slow, short, slouched, arms still (Halovic & Kroos 2018). The sizes are ours. Factors, except lean, head and elbow (degrees) and bob
  // (body heights). breath: length of a breath; shift: how far the weight moves from foot to foot while standing.
  const MOODS = {
    calm: { label: '보통' },
    happy: { label: '신남', cycle: 0.94, stride: 1.1, lift: 1.35, arm: 1.45, bob: 0.008, lean: -2, head: -4, elbow: 8, breath: 0.78, shift: 1.5 },
    sad: { label: '축 처짐', cycle: 1.35, stride: 0.7, lift: 0.6, arm: 0.35, bob: -0.003, lean: 4, head: 11, elbow: -6, breath: 1.3, shift: 0.6 },
    angry: { label: '화남', cycle: 0.76, stride: 1.1, lift: 1.3, arm: 1.4, bob: 0.003, lean: 4, head: 4, elbow: 10, breath: 0.7, shift: 0.5 }
  };

  // Standing still. One breath is the loop that gets exported; the live studio plays IDLE.breaths of them, with a shift of weight, two looks
  // aside and uneven blinks laid over it that all start and end at rest (AnimSchool: vary a loop every 3 to 6 rounds).
  const IDLE = {
    breaths: 6,
    air: [[0, 0], [0.4, 1], [0.47, 1], [0.88, 0]], // in faster than out, then a rest
    shift: [[0, 0], [0.17, 0], [0.24, 1], [0.47, 0.9], [0.55, -0.85], [0.84, -0.95], [0.93, 0]],
    look: [[0, 0], [0.3, 0], [0.33, 0.9], [0.43, 0.85], [0.465, 0], [0.63, 0], [0.665, -0.8], [0.74, -0.75], [0.78, 0]],
    swish: [[0, 0], [0.2, 0], [0.25, 1], [0.31, -0.7], [0.36, 0.25], [0.41, 0], [0.66, 0], [0.71, -1], [0.78, 0.6], [0.84, 0]], // the tail has a mind of its own
    blinks: [0.118, 0.302, 0.455, 0.52, 0.534, 0.632, 0.768, 0.905]
  };

  // What trails behind: how fast each kind swings by itself (Hz at the root, slower toward the tip), how soon it settles, how much it gives.
  const TRAIL = {
    hair: { hz: 1.5, damp: 0.38, give: 0.8 }, tail: { hz: 1.5, damp: 0.45, give: 0.75 }, ear: { hz: 3.4, damp: 0.35, give: 0.7 },
    ribbon: { hz: 1.9, damp: 0.3, give: 1 }, cloth: { hz: 2, damp: 0.4, give: 0.8 }, wing: { hz: 2.4, damp: 0.5, give: 0.6 }
  };

  // Faces (after the expression table of mbuild-live2d, MIT, (c) 2026 Mbuild_Live2d contributors, see THIRD_PARTY.md): smile and frown choose the mouth, squint shuts the eyes
  // in a laugh, inner and outer raise the ends of the brows (1/57 of the distance between the eyes), lid lowers the lids, iris sizes the iris,
  // gape opens the mouth, down lowers the gaze. Without a look of its own a character wears the face of the mood it is put in.
  const CALM = { smile: 0, squint: 0, frown: 0, inner: 0, outer: 0, lid: 0, iris: 1, gape: 0, down: 0 };
  const LOOKS = {
    auto: { label: '기분 따라' },
    normal: { label: '기본', ...CALM },
    joy: { label: '기쁨', ...CALM, smile: 1, squint: 1, inner: 1.5, outer: 2.5 },
    smile: { label: '미소', ...CALM, smile: 1, inner: 2, outer: 2.5 },
    angry: { label: '언짢음', ...CALM, frown: 1, inner: -8, outer: 3, lid: 0.18, iris: 0.94 },
    sad: { label: '슬픔', ...CALM, frown: 1, inner: 7, outer: -5, lid: 0.24, down: 0.5 },
    surprise: { label: '놀람', ...CALM, inner: 4.5, outer: 4.5, iris: 0.84, gape: 0.6 }
  };
  const MOOD_LOOK = { happy: 'smile', sad: 'sad', angry: 'angry' };

  const SQUASH = 1; // how much the body gives, per body height of hip bounce: a run about 2.5%, a calm walk about 1%. More looks like rubber

  const MOTIONS = {
    stand: { label: '🧍 기본 자세', hint: '뼈대 기준 자세', loop: 1 },
    idle: { label: '😌 대기', hint: '호흡 · 무게 이동 · 시선', loop: 3.4 },
    walk: { label: '🚶 걷기', hint: '발이 미끄러지지 않는 보행', loop: GAITS.walk.cycle },
    run: { label: '🏃 뛰기', hint: '두 발이 뜨는 구간 포함', loop: GAITS.run.cycle },
    tell: { label: '😳 거짓말 텔', hint: '움찔 · 시선 회피', loop: 3.2 },
    nod: { label: '😴 꾸벅 졸기', hint: '고개 떨굼 · 눈 감김', loop: 4 }
  };

  const AT_REST = /^(white|iris|brow|mouth)/; // the face parts that show when a rig is not told what face to make

  const TURN = 0.016; // how far the face slides across the head at a full look aside, in body heights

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
      this.seatHips();
      this.addJoints();
      this.legLen = this.legs.length ? Math.min(...this.legs.map(l => this.bone[l.bones[0]].len + this.bone[l.bones[1]].len)) : this.height * 0.3;
      this.pairs = this.legs.map(l => { // legs that share a parent are pulled together while walking (a 3/4 view draws them apart)
        const mates = this.legs.filter(o => this.bone[o.bones[0]].parent === this.bone[l.bones[0]].parent);
        return mates.reduce((s, o) => s + this.bone[o.bones[0]].a[0], 0) / mates.length;
      });
      const slack = this.legs.map(l => { const [a, b] = l.bones.map(id => this.bone[id]); return a.len + b.len - (b.b[1] - a.a[1]); }), least = Math.min(...slack);
      this.legs.forEach((l, i) => { l.raise = data.plan === 'quadruped' ? 0 : Math.min(0.06 * this.legLen, slack[i] - least); }); // the leg drawn longer would stay bent: its hip sits higher, under the clothes
      this.look = 'auto';
      this.setMood(data.mood);
      this.meshes = data.parts.map(p => this.buildMesh(p, atlas, p.bones[0] === 'head' ? Math.min(12, this.height / 85) : 0)); // a face needs a fine mesh to turn and blink
    }

    /** The hip joint sits well above the crotch, so a thigh is a little longer than a shin. On a drawing with shorts or a skirt it tends to get
     * placed at the hem, where the leg comes into sight: then the thigh turns below the clothes and the seat never moves. */
    seatHips() {
      if (this.data.plan !== 'biped') return;
      for (const l of this.legs) {
        const t = this.bone[l.bones[0]], s = this.bone[l.bones[1]], dx = t.b[0] - t.a[0], want = Math.sqrt(Math.max(0, (1.15 * s.len) ** 2 - dx * dx));
        const y = Math.min(t.a[1], Math.max(t.b[1] - want, this.bone.hips.a[1] + 0.02 * this.height));
        t.a = [t.a[0], y]; t.len = Math.hypot(dx, t.b[1] - y); t.ang = Math.atan2(t.b[1] - y, dx);
      }
    }

    /** Joints nobody has to place: the wrist (from the end of the sleeve to the fingertips) and the ball of the foot. */
    addJoints() {
      const add = (b) => { b.virtual = true; b.len = Math.hypot(b.b[0] - b.a[0], b.b[1] - b.a[1]); b.ang = Math.atan2(b.b[1] - b.a[1], b.b[0] - b.a[0]); this.bones.push(b); this.bone[b.id] = b; };
      const D = Rig.pixels(this.atlas);
      for (const arm of this.arms) {
        const f = this.bone[arm.bones[1]], part = this.data.parts.find(p => p.bones[p.bones.length - 1] === f.id);
        if (arm.hold || !part) continue;
        const [x, y, w, h] = part.rect, [u, v] = part.uv, c = Math.cos(f.ang), s = Math.sin(f.ang);
        let far = 0, mx = 0, my = 0, n = 0;
        const seen = [];
        for (let j = 0; j < h; j += 2) for (let i = 0; i < w; i += 2) if (D.data[((v + j) * D.width + u + i) * 4 + 3] > 128) { const d = (x + i - f.b[0]) * c + (y + j - f.b[1]) * s; if (d > 0) seen.push([d, x + i, y + j]); far = Math.max(far, d); }
        if (far < 0.02 * this.height) continue;
        arm.hand = `hand_${arm.id}`;
        for (const [d, px, py] of seen) if (d > 0.4 * far) { mx += px; my += py; n++; }
        const way = Math.atan2(my / n - f.b[1], mx / n - f.b[0]);
        add({ id: arm.hand, parent: f.id, a: f.b, b: [f.b[0] + Math.cos(way) * far, f.b[1] + Math.sin(way) * far] });
        arm.loose = (arm.id === 'near' ? -0.6 : -0.9) * clamp(wrap(way - f.ang), -40 * DEG, 40 * DEG); // a hand drawn bent at the wrist hangs straighter once the arm moves
      }
      if (this.data.plan !== 'quadruped') for (const leg of this.legs) if (leg.bones[2]) { leg.ball = `ball_${leg.id}`; add({ id: leg.ball, parent: leg.bones[2], a: leg.toe, b: leg.toe, sole: true }); }
      this.placeBalls();
    }

    /** The shoe bends about two thirds of the way from the heel to the toe (other shoes, other place). */
    placeBalls() {
      for (const l of this.legs) if (l.ball) {
        const b = this.bone[l.ball];
        b.a = [mix(l.heel[0], l.toe[0], 0.66), mix(l.heel[1], l.toe[1], 0.66)]; b.b = l.toe;
        b.len = Math.hypot(b.b[0] - b.a[0], b.b[1] - b.a[1]); b.ang = Math.atan2(b.b[1] - b.a[1], b.b[0] - b.a[0]);
      }
    }

    setMood(name) {
      this.mood = MOODS[name] ? name : 'calm';
      this.placeBalls();
      this.trails = {};
      const m = { cycle: 1, stride: 1, lift: 1, arm: 1, bob: 0, lean: 0, head: 0, elbow: 0, breath: 1, shift: 1, ...MOODS[this.mood] }, four = this.data.plan === 'quadruped';
      this.posture = { lean: four ? 0 : m.lean, head: m.head, breath: m.breath, shift: m.shift };
      this.gait = {};
      this.gaits = {};
      for (const [id, g] of Object.entries(four ? GAITS4 : GAITS)) {
        const k = four ? { lean: 0.12, stride: 0.85, bob: 0.6 } : { lean: 1, stride: 1, bob: 1 }; // four legs: a level back, shorter steps
        const G = this.gaits[id] = { ...g, cycle: g.cycle * m.cycle, stride: g.stride * k.stride * m.stride, lift: g.lift * m.lift, lean: g.lean * k.lean,
          bob: g.bob.map((b, i) => (Math.max(0, b + m.bob) * k.bob) * this.height * (four || i ? 1 : Math.min(1, m.stride) ** 1.5)), arm: m.arm, bend: m.elbow };
        this.fitStride(G);
        G.hip = this.gait[id] = this.fitHips(G, id);
      }
    }

    /** Length of a motion in seconds. */
    loop(motion) { return this.gaits[motion] ? this.gaits[motion].cycle : MOTIONS[motion].loop * (motion === 'idle' ? this.posture.breath : 1); }

    // ---------------------------------------------------------------- feet

    /** Foot placement at one phase of the gait: where the ankle goes and how the foot is pitched. */
    foot(leg, g, phase) {
      const p = frac(phase);
      if (p < g.duty) return this.planted(leg, g, p);
      return g.thigh ? this.swung(leg, g, p) : this.lifted(leg, g, p);
    }

    /** On the ground: moves back at exactly the walking speed while the foot rolls from the heel over the ball. */
    planted(leg, g, p, x = (g.center ? g.center[leg.id] : 0) + g.stride * this.legLen * (0.5 - p / g.duty), lift = 0) {
      const ankle = this.bone[leg.bones[1]].b, hip = this.hipAt(leg, g)[0];
      const pitch = curve(g.pitch, p) * DEG;
      const under = (hip - ankle[0]) * (g.thigh ? 1 : 0.85); // bring a spread stance under the hips
      if (g.peel) lift += g.peel[leg.id] * this.peelAt(p / g.duty); // the toe leaves the ground a moment before the swing
      let at, toe = pitch;
      if (pitch > 0 && leg.ball) { // the heel comes up while the toes stay flat, then the shoe tips over its toe
        toe = pitch - this.flexed(g, pitch);
        const b = this.bone[leg.ball].a, tip = [mix(leg.heel[0], leg.toe[0], 0.97), mix(leg.heel[1], leg.toe[1], 0.97)], r = rot(b[0] - tip[0], b[1] - tip[1], toe), q = rot(ankle[0] - b[0], ankle[1] - b[1], pitch);
        at = [tip[0] + r[0] + q[0], tip[1] + r[1] + q[1]];
      } else {
        const roll = mix(0.75, 0.97, smooth(pitch / (26 * DEG))); // land on the heel, roll over the ball and off the toe
        const pivot = pitch > 0 ? [mix(leg.heel[0], leg.toe[0], roll), mix(leg.heel[1], leg.toe[1], roll)] : leg.heel, q = rot(ankle[0] - pivot[0], ankle[1] - pivot[1], pitch);
        at = [pivot[0] + q[0], pivot[1] + q[1]];
      }
      return { x: at[0] + under + x, y: at[1] - lift, pitch, toe, hip: this.pelvis(g, p), down: p < g.duty };
    }

    /** How far a shoe bends at a heel lift: the toes stay down at first and give way as the lift goes on. */
    flexed(g, pitch) { const most = (g.flex || 0) * DEG; return pitch > 0 && most ? most * (1 - Math.exp(-pitch / most)) : 0; }

    /** The hip joint travels a little with its leg, as the pelvis turns: forward as the foot lands, back as it leaves. */
    pelvis(g, p) { return (g.pelvis || 0) * this.legLen * Math.cos(TAU * p); }

    /** In the air, two legs: the ankle goes where human thigh and knee angles put it, eased so that it leaves and meets the ground without a jerk. */
    swung(leg, g, p) {
      const [th, sh, ft] = leg.bones.map(id => this.bone[id]), [h00, h0] = this.hipAt(leg, g), hx = h00 + this.pelvis(g, p), T = 1 - g.duty, d = 1e-3, s = (p - g.duty) / T;
      const free = (q) => {
        const a = curve(g.thigh, q) * DEG, b = a - curve(g.knee, q) * DEG;
        return [h00 + this.pelvis(g, q) + th.len * Math.sin(a) + sh.len * Math.sin(b), h0 + g.hip.drop + this.bob(g.hip, q) + th.len * Math.cos(a) + sh.len * Math.cos(b)];
      };
      const at = (q) => { const f = this.planted(leg, g, q); return [f.x, f.y]; };
      const A = at(g.duty - 1e-9), A0 = at(g.duty - d), B = at(0), B1 = at(d), F0 = free(g.duty), F1 = free(g.duty + d), E0 = free(1 - d), E1 = free(1), F = free(p);
      const s2 = s * s, s3 = s2 * s, W = 0.16, ease = (u) => u < W ? T * u * (1 - u / W) ** 2 : 0, out = [0, 1].map(i => F[i] + (2 * s3 - 3 * s2 + 1) * (A[i] - F0[i]) + (3 * s2 - 2 * s3) * (B[i] - E1[i])
        + (g.meet[0] * ease(s) * ((A[i] - A0[i]) - (F1[i] - F0[i])) - g.meet[1] * ease(1 - s) * ((B1[i] - B[i]) - (E1[i] - E0[i]))) / d);
      const pitch = curve(g.pitch, p) * DEG, ankle = sh.b, L = this.legLen, air = Math.sin(Math.PI * s) ** 2;
      out[1] -= (g.lift - 1) * 0.15 * L * air;
      const hy = h0 + g.hip.drop + this.bob(g.hip, p), l = [th.len, sh.len], bent = (deg) => Math.sqrt(l[0] ** 2 + l[1] ** 2 + 2 * l[0] * l[1] * Math.cos(deg * DEG));
      const far = Math.hypot(out[0] - hx, out[1] - hy), most = Math.max(bent(curve(g.knee, p) * 0.75), mix(Math.hypot(A[0] - hx, A[1] - hy), Math.hypot(B[0] - hx, B[1] - hy), s) * (1 - 0.6 * air)), knot = 0.008 * L, edge = 4 * knot * (1 - smooth(s / 0.12) * smooth((1 - s) / 0.12));
      const c = (far - knot * Math.log1p(Math.exp(clamp((far - most - edge) / knot, -30, 30)))) / far; // eased limit
      out[0] = hx + (out[0] - hx) * c; out[1] = hy + (out[1] - hy) * c; // never a stiff leg in the air
      const k = 0.012 * L, [ch, ct] = [leg.heel, leg.toe].map(q => q[1] - out[1] - rot(q[0] - ankle[0], q[1] - ankle[1], pitch)[1]);
      const clear = (ch + ct - Math.sqrt((ch - ct) ** 2 + (4 * k) ** 2)) / 2; // the lower of heel and toe, changing over smoothly: keep the sole off the floor
      out[1] -= k * Math.log1p(Math.exp(clamp((0.035 * L * air - clear) / k, -30, 30))) * smooth(s / 0.15) * smooth((1 - s) / 0.15);
      return { x: out[0], y: out[1], pitch, toe: pitch - this.flexed(g, pitch) * (1 - smooth(s / 0.4)), hip: hx - h00, down: false };
    }

    /** In the air, four legs. */
    lifted(leg, g, p) {
      const S = g.stride * this.legLen, s = (p - g.duty) / (1 - g.duty), m = -S * (1 - g.duty) / g.duty, s2 = s * s, s3 = s2 * s; // same speed at lift-off and landing
      const x = (2 * s3 - 3 * s2 + 1) * (-S / 2) + (s3 - 2 * s2 + s) * m + (-2 * s3 + 3 * s2) * (S / 2) + (s3 - s2) * m;
      return this.planted(leg, g, p, x, g.lift * this.legLen * Math.sin(Math.PI * Math.pow(s, 0.8)) ** 2);
    }

    peelAt(u) { return smooth((u - 0.66) / 0.34); }

    /** A leg's place in the cycle. Four-legged rigs give one per gait: {walk, run}. */
    phase(leg, name) { return typeof leg.phase === 'object' ? leg.phase[name] : leg.phase; }

    /** How far a hip joint moves sideways toward its partner in a gait. */
    tuck(leg) { const gap = this.pairs[this.legs.indexOf(leg)] - this.bone[leg.bones[0]].a[0]; return this.data.plan === 'quadruped' ? gap * 0.85 : gap * Math.max(0, 1 - HIPS * this.legLen / Math.max(1e-6, 2 * Math.abs(gap))); }

    /** Where a hip joint is in a gait before the hips rise and fall: pulled to its partner, evened out, and turned with the leaning body. */
    hipAt(leg, g) {
      const a = this.bone[leg.bones[0]].a, o = this.bone.hips ? this.bone.hips.a : a, r = g.thigh ? rot(a[0] - o[0], a[1] - o[1], g.lean * 0.35 * DEG) : [a[0] - o[0], a[1] - o[1]];
      return [o[0] + r[0] + this.tuck(leg), o[1] + r[1] - leg.raise];
    }

    bob(h, phase) { return h.amp * Math.cos(2 * TAU * (phase - h.phase)); }

    /** Two legs: how far a planted foot travels. The joint angles say where the ankle is at contact and at toe-off; a tall or long shoe carries
     * the ankle forward as the heel rises, so it needs more ground for the same leg swing. Both feet must cover the same ground. */
    fitStride(g) {
      if (!g.thigh || !this.legs.length) return;
      const ends = this.legs.map(leg => {
        const [a, b] = leg.bones.map(id => this.bone[id]), hip = this.hipAt(leg, g)[0];
        return [0, g.duty - 1e-9].map(p => {
          const u = curve(g.thigh, p) * DEG, v = u - curve(g.knee, p) * DEG;
          return a.len * Math.sin(u) + b.len * Math.sin(v) - (this.planted(leg, g, p, 0).x - hip - this.pelvis(g, p));
        });
      });
      const own = ends.reduce((s, [a, b]) => s + a - b, 0) / ends.length / this.legLen;
      g.stride *= own;
      g.center = Object.fromEntries(this.legs.map((l, i) => [l.id, (ends[i][0] + ends[i][1]) / 2]));
      // More ground means the hip passes over the foot sooner, so the heel has to come up sooner as well.
      const [flat, rise] = [2, 3].map(i => g.pitch[i][0]), off = clamp(flat / own, g.duty * 0.35, flat);
      g.pitch = g.pitch.map((k, i) => i === 2 ? [off, k[1]] : i === 3 ? [mix(off, g.duty, (rise - flat) / (g.duty - flat)), k[1]] : k);
    }

    /** Choose the hip height curve. A planted foot must stay within reach (or it would skate); within that, two legs keep the knee
     * bend of the gait as closely as the character's proportions allow, and four legs stand as tall as possible. */
    fitHips(g, name) {
      const none = { drop: 0, amp: 0, phase: 0 }, N = 60, bent = (a, b, deg) => Math.sqrt(a.len ** 2 + b.len ** 2 + 2 * a.len * b.len * Math.cos(deg * DEG));
      if (!this.legs.length) return none;
      const scan = (until) => {
        const need = [], want = []; // [phase of the cycle, lowest hip position that still reaches], [phase, hip position that gives the right knee]
        for (const leg of this.legs) {
          const [a, b] = leg.bones.map(id => this.bone[id]), hip = this.hipAt(leg, g);
          for (let i = 0; i <= N; i++) {
            const p = i / N * (g.duty * until - 1e-9);
            const f = this.foot(leg, g, p), dx = f.x - hip[0] - f.hip, up = (r) => f.y - Math.sqrt(Math.max(0, r * r - dx * dx)) - hip[1], q = p - this.phase(leg, name);
            need.push([q, up((a.len + b.len) * (g.thigh ? 0.995 : 0.99))]);
            if (g.thigh) want.push([q, up(bent(a, b, curve(g.knee, p))), p < 0.12 * g.duty ? 4 : 1]); // the landing leg is what the eye checks
          }
        }
        return [need, want];
      };
      // Two legs also choose how far ahead the feet land: a hip that rides well above a foot placed too far back leaves the landing leg bent.
      const ahead = g.thigh ? [0, 0.03, 0.06, 0.09, 0.12] : [0], center = g.center;
      let best = none, least = Infinity;
      for (const far of ahead) {
        if (center) g.center = Object.fromEntries(Object.entries(center).map(([k, v]) => [k, v + far * this.legLen]));
        const [need, want] = scan(g.thigh ? 0.8 : 1);
        for (let i = 0; i <= 8; i++) for (let j = 0; j <= 6; j++) {
          const h = { amp: mix(g.bob[0], g.bob[1], i / 8), phase: mix(g.bobPhase[0], g.bobPhase[1], j / 6) };
          const floor = Math.max(...need.map(([p, y]) => y - this.bob(h, p)));
          let cost;
          if (want.length) {
            h.drop = Math.max(floor, want.reduce((s, [p, y]) => s + y - this.bob(h, p), 0) / want.length);
            cost = want.reduce((s, [p, y, k]) => s + k * (h.drop + this.bob(h, p) - y) ** 2, 0) / want.length + (0.15 * far * this.legLen) ** 2;
          } else { h.drop = Math.max(0, floor); cost = h.drop + h.amp * 0.15; }
          if (cost < least) { least = cost; best = h; h.center = g.center; }
        }
      }
      if (center) g.center = best.center;
      if (g.thigh) { // at toe-off the foot rises just enough to leave the knee bent
        const peel = {};
        for (const leg of this.legs) {
          const [a, b] = leg.bones.map(id => this.bone[id]), hip = this.hipAt(leg, g);
          peel[leg.id] = clamp(Math.max(...[0.82, 0.86, 0.9, 0.95, 1].map(u => {
            const p = g.duty * u - 1e-9, f = this.planted(leg, g, p), dx = f.x - hip[0] - f.hip, r = bent(a, b, curve(g.knee, p) * (u < 1 ? 0.7 : 1));
            return (f.y - Math.sqrt(Math.max(0, r * r - dx * dx)) - (hip[1] + best.drop + this.bob(best, p))) / this.peelAt(u);
          })), 0, 0.28 * this.legLen);
        }
        g.peel = peel;
        best.drop = Math.max(best.drop, ...scan(1)[0].map(([p, y]) => y - this.bob(best, p)));
      }
      return best;
    }

    /** Ground speed in pixels per second: the floor must slide this fast under the character. */
    speed(motion) {
      const g = this.gaits[motion];
      return g && this.legs.length ? g.stride * this.legLen / (g.duty * g.cycle) : 0;
    }

    // ---------------------------------------------------------------- motion

    /** Pose parameters for one motion. Everything is a plain number so two poses can be cross-faded. */
    params(motion, t, o = {}) {
      const H = this.height, P = { root: [0, 0], hips: 0, chest: 0, head: 0, chestY: 0, headY: 0, squash: 0, yaw: 0, level: 0, turn: 0, tilt: 0, gaze: 0, gazeY: 0, mouth: 0, wide: 1, talking: 0, eyes: 0, breath: 0, fist: 0, step: 0, hair: [0, 0], hem: [0, 0], arms: {}, legs: {}, chains: {}, wings: {}, wind: 0 };
      const spring = o.spring ?? 1, g = this.gaits[motion];
      const loop = this.loop(motion), w = TAU * t / loop, ph = t / loop;
      const armTo = (arm, fromVertical, elbow) => {
        const ub = this.bone[arm.bones[0]], fb = this.bone[arm.bones[1]];
        const upper = 90 * DEG + fromVertical;
        return [wrap(upper - ub.ang), wrap(upper - elbow - fb.ang)];
      };
      const side = (arm) => arm.id === 'near' ? 1 : -1;

      if (motion === 'stand') {
        for (const a of this.arms) P.arms[a.id] = [0, 0, 0, 0, 1, 1];
      } else if (g) {
        const hips = this.gait[motion];
        P.root = [0, hips.drop + this.bob(hips, ph)];
        P.chest = g.lean * DEG + 1.2 * DEG * Math.cos(2 * w - 1);
        P.hips = P.chest * 0.35;
        P.head = -P.chest * 0.75 + 1.5 * DEG * Math.cos(2 * w - 1.9);
        P.headY = -0.2 * this.bob(hips, ph - 0.05); // the neck takes up this much: more and it looks like a telescope
        for (const leg of this.legs) P.legs[leg.id] = this.foot(leg, g, ph + this.phase(leg, motion));
        if (g.thigh) { // the trunk turns with the arms: 1 = near shoulder forward, half a cycle after the near foot lands
          P.yaw = -Math.cos(w - 0.3) * g.twist * this.torso().half * Math.min(g.arm, 1.2);
          P.level = 1;
          P.chest += (g.sway || 0) * DEG * Math.cos(w - 0.9);
          P.head -= (g.sway || 0) * 0.7 * DEG * Math.cos(w - 1.1);
        }
        for (const a of this.arms) {
          if (a.hold) { P.arms[a.id] = [0, 0, 0, 0, 1, 1]; continue; }
          const A = ARMS[motion], [up, upLen, fore, foreLen] = a.id === 'near' ? A.near : A.far, more = a.id === 'near' ? g.arm : Math.min(g.arm, 1.2);
          const swing = (p) => [[up, 0], [fore, g.bend]].map(([k, extra]) => { const mid = mean(k); return 90 * DEG - (mid + (curve(k, p) - mid) * more + extra) * DEG; });
          const at = ph + A.ahead, [us, fs] = swing(at), drag = wrap(swing(at - 0.07)[1] - fs); // the hand is where the forearm was a moment ago
          const u = wrap(us - this.bone[a.bones[0]].ang), f = wrap(fs - this.bone[a.bones[1]].ang);
          P.arms[a.id] = [u, f, g.thigh ? P.yaw * this.turned(...this.bone[a.bones[0]].a) : g.twist * H * Math.cos(TAU * at), (motion === 'run' ? 0 : a.loose || 0) + 20 * DEG * Math.tanh(drag / (20 * DEG)), curve(upLen, at), curve(foreLen, at)];
        }
        const give = this.bob(hips, ph - 0.02) / H;
        P.squash = (o.bounce ?? 1) * (this.data.plan === 'quadruped' ? 1.6 * give : 0.018 * Math.tanh(SQUASH * give / 0.018)); // pressed down as the hips sink, just after them; stretched in the air
        P.wind = motion === 'run' ? 1 : 0.35;
        P.fist = motion === 'run' ? 1 : 0;
        P.step = 1; // shoes drawn the way the character walks
        P.tilt = -0.4 * this.bob(hips, ph - 0.03) / (hips.amp || 1); // the gaze holds a point ahead: the nose dips as the head rises (Hirasaki 1999)
        const rounds = Math.max(3, Math.round(5.2 / loop)); // blinks come every few strides, never in the first one: that is the loop that gets exported
        P.eyes = this.blink(t, rounds * loop, [0.46, 0.9]);
        this.legless(P, motion, w, o.bounce ?? 1);
      } else {
        const air = curve(IDLE.air, ph), long = motion === 'idle' ? ph / IDLE.breaths : 0;
        const lean = this.data.plan === 'biped' && this.legs.length ? this.posture.shift * (0.3 * Math.sin(w) + (long ? curve(IDLE.shift, long) : 0)) : 0;
        P.breath = air;
        P.chestY = -0.005 * H * air;
        P.headY = 0.002 * H * curve(IDLE.air, ph - 0.06);
        P.hips = -1.3 * DEG * lean; // the hip over the standing leg rides high, the shoulders lean back over it, the head stays level
        P.chest = 1.1 * DEG * lean;
        P.head = -0.8 * P.chest + 0.8 * DEG * Math.sin(w - 0.6);
        if (long) {
          const lead = 0.13 / (IDLE.breaths * loop); // the eyes go first, the head follows
          P.turn = curve(IDLE.look, long - lead); P.gaze = curve(IDLE.look, long) - 0.4 * P.turn;
          P.head += 1.6 * DEG * P.turn; P.tilt = 0.25 * Math.abs(P.turn);
        }
        this.stand(P, 0.011 * H * lean);
        for (const a of this.arms) {
          if (a.hold) { P.arms[a.id] = [0, 0, 0, 0, 1, 1]; continue; }
          const [u, f] = armTo(a, side(a) * (9 + 1.4 * air) * DEG - 0.6 * P.chest, (7 + 2 * air) * DEG);
          P.arms[a.id] = [u, f, 0, (a.loose || 0) - 3 * DEG * air, 1, 1];
        }
        if (motion === 'tell') { // a flinch, then a look away that slowly gives in
          const flinch = keyed([[0, 0], [0.12, 0], [0.17, 1], [0.6, 0.55], [0.85, 0]], ph);
          P.chestY -= 0.012 * H * flinch;
          P.headY += 0.012 * H * flinch;
          P.head += -7 * DEG * flinch;
          P.chest += -1.6 * DEG * flinch;
          P.gaze = -0.9 * keyed([[0, 0], [0.13, 0], [0.16, 1], [0.62, 0.7], [0.8, 0]], ph); P.turn = -0.8 * flinch;
          for (const a of this.arms) if (!a.hold) { P.arms[a.id][0] += side(a) * -5 * DEG * flinch; P.arms[a.id][1] -= 16 * DEG * flinch; }
        }
        if (motion === 'nod') {
          const sink = keyed([[0, 0], [0.15, 0.15], [0.62, 1], [0.7, 1], [0.78, -0.12], [0.86, 0]], ph);
          P.head += 17 * DEG * sink;
          P.headY += 0.01 * H * sink;
          P.chest += 2.5 * DEG * sink; P.tilt = 0.9 * sink;
          P.eyes = keyed([[0, 0.3], [0.25, 1], [0.72, 1], [0.78, 0], [0.9, 0]], ph);
        } else P.eyes = motion === 'idle' ? this.blink(t, IDLE.breaths * loop, IDLE.blinks) : this.blink(t, loop, [0.14, 0.7]);
      }

      if (this.data.expr) {
        const L = P.look = {}, from = o.look || this.lookNow();
        for (const k in CALM) L[k] = from[k];
        P.gazeY += L.down;
        [P.mouth, P.wide] = o.talk ? this.talk(t, loop) : [L.gape, 1 - 0.6 * L.gape];
        if (o.talk) P.talking = 1;
      }
      if (o.aim) { // look at a point: the eyes first, the head after them and less far. aim = { on, eyes: [x, y], head: [x, y] }, each -1..1
        const { on, eyes, head } = o.aim;
        P.gaze = mix(P.gaze, eyes[0], on); P.gazeY = mix(P.gazeY, eyes[1], on); P.turn = mix(P.turn, head[0], on); P.tilt = mix(P.tilt, head[1], on);
        P.head += 2.2 * DEG * head[0] * on;
      }

      if (motion !== 'stand') { P.chest += this.posture.lean * DEG; P.head += (this.posture.head - this.posture.lean) * DEG; }

      // Overlapping action: each link follows the one before it a little later. Whole harmonics keep the loop closed.
      const amp = { stand: 0, idle: 1, tell: 0.8, nod: 0.7, walk: 1.5, run: 2.1 }[motion];
      const beat = g ? 2 : 1, trail = motion === 'stand' || o.bare ? null : this.trail(motion);
      if (trail) { P.hair = [0, 1].map(i => spring * trail.at('hair*', i, t)); P.hem = [0, 1].map(i => spring * trail.at('hem*', i, t)); }
      for (const c of this.chains) {
        const base = { tail: 4.5, hair: 1.7, ear: 2.2, ribbon: 3.4, cloth: 2.2 }[c.kind] ?? 2;
        const k = c.kind === 'tail' && g ? 1 : beat; // a tail swings once per stride, hair bounces on every step
        const lag = (c.lag ?? 0.75), gust = { tail: 2, hair: 5, ear: 6, ribbon: 7, cloth: 4 }[c.kind] ?? 3;
        P.chains[c.id] = c.bones.map((_, i) => amp * spring * base * DEG * (0.55 + 0.45 * i) * Math.sin(k * w - 0.9 - lag * i + (c.offset ?? 0))
          * (trail && g ? 0.7 : 1) + (trail ? spring * trail.at(c.id, i, t) : 0)
          + (motion === 'idle' && c.kind === 'tail' ? spring * (4 + 2.5 * i) * DEG * curve(IDLE.swish, frac((t - 0.13 * i) / (IDLE.breaths * loop))) : 0)
          + (motion === 'stand' ? 0 : P.wind * gust * DEG * (c.blow ?? 1) / Math.sqrt(c.bones.length)));
      }
      for (const wing of this.wings) {
        const a = { stand: 0, idle: 4, tell: 3, nod: 2, walk: 7, run: 13 }[motion] * DEG;
        P.wings[wing.id] = a * (trail ? 0.6 : 1) * Math.sin(beat * w - 0.7) + (P.wind > 0.9 ? 6 * DEG : 0) + (trail ? spring * trail.at(wing.id, 0, t) * (wing.side ?? 1) : 0);
      }
      return P;
    }

    /** The numbers of the face worn now. */
    lookNow() { return LOOKS[this.look] && this.look !== 'auto' ? LOOKS[this.look] : this.mood !== this.data.mood && LOOKS[MOOD_LOOK[this.mood]] || CALM; } // in its own mood it keeps the face it was drawn with

    /** A mouth that talks: [how far open, how wide] at time t. Syllables of about 0.14 s with uneven sizes and short closures; they repeat
     * with the loop, so a talking loop closes too. It imitates speech, it does not follow a sound. */
    talk(t, loop) {
      const n = Math.max(4, Math.round(loop / 0.14)), u = frac(t / loop) * n, i = Math.floor(u), any = (k, s) => frac(Math.sin((k % n + 1) * 12.9898 + s * 78.233) * 43758.5453);
      const open = (k) => any(k, 1) < 0.28 ? 0.06 : 0.35 + 0.65 * any(k, 2), wide = (k) => 0.76 + 0.28 * any(k, 3), e = smooth((u - i) * 1.5);
      return [mix(open(i), open(i + 1), e), mix(wide(i), wide(i + 1), e)];
    }

    /** How far the lids are down (0..1) at time t, for blinks that start at the given shares of `every` seconds. Lids fall faster than
     * they rise (Sforza 2008: closing is 40-47% faster) and stay down for a moment. */
    blink(t, every, starts) {
      const now = frac(t / every) * every;
      return Math.max(...starts.map(s => { const d = now - s * every; return d < 0 || d > 0.27 ? 0 : d < 0.08 ? smooth(d / 0.08) : d < 0.13 ? 1 : 1 - smooth((d - 0.13) / 0.14); }));
    }

    /** Standing with the weight on one leg: the feet stay where they were drawn, the hips move sideways by `dx` and sink just enough for both
     * legs to reach. The leg that carries less bends a little. */
    stand(P, dx) {
      if (this.data.plan !== 'biped' || !this.legs.length) return;
      const o = this.bone.hips.a, k = 0.0004 * this.height;
      const need = this.legs.map(leg => {
        const a = this.bone[leg.bones[0]].a, f = this.bone[leg.bones[1]].b, r = rot(a[0] - o[0], a[1] - o[1], P.hips), x = o[0] + r[0] + dx, y = o[1] + r[1];
        P.legs[leg.id] = { x: f[0], y: f[1], pitch: 0, toe: 0, hip: 0, k: 0, pin: 1 };
        return f[1] - Math.sqrt(Math.max(1, Math.hypot(f[0] - a[0], f[1] - a[1]) ** 2 - (f[0] - x) ** 2)) - y;
      });
      P.root = [dx, 0.0004 * this.height + k * Math.log(need.reduce((s, n) => s + Math.exp(n / k), 0))];
    }

    /** Follow-through: every hanging part is a damped spring dragged along by the body. The body's motion repeats, so the springs are run
     * until they repeat too and one round is kept. A pose therefore still depends on the time alone, and the loop closes. */
    trail(motion) {
      if (this.trails[motion]) return this.trails[motion];
      const round = this.loop(motion) * (motion === 'idle' ? IDLE.breaths : 1), N = this.gaits[motion] ? 96 : Math.ceil(round * 40), dt = round / N, H = this.height;
      const things = [...this.chains.map(c => ({ id: c.id, kind: TRAIL[c.kind] ? c.kind : 'cloth', bones: c.bones })), ...this.wings.map(w => ({ id: w.id, kind: 'wing', bones: w.bones.slice(0, 1) }))].map(c => {
        const b = c.bones.map(id => this.bone[id]), a = b[0].a, e = b[b.length - 1].b, len = b.reduce((s, x) => s + x.len, 0);
        return { ...c, root: b[0], dir: b.map(x => [Math.cos(x.ang), Math.sin(x.ang)]), len: Math.max(0.04 * H, 0.6 * len), n: b.length, at: [], turn: [] };
      });
      const top = this.bone.head || this.bone.chest || this.bone.hips, body = this.bone.chest || this.bone.hips, crown = [], waist = [];
      for (let i = 0; i < N; i++) {
        const W = this.solve(this.params(motion, i * dt, { bare: true }));
        for (const c of things) { c.at.push(this.pointAt(c.root.parent, ...c.root.a)); c.turn.push(W[c.root.parent].turn); }
        crown.push(this.pointAt(top.id, ...top.b)); waist.push(this.pointAt(body.id, ...body.a));
      }
      const push = (v) => v.map((_, i) => (v[(i + 1) % N] - 2 * v[i] + v[(i + N - 1) % N]) / dt ** 2), col = (v, k) => v.map(p => p[k]);
      const out = {}, SUB = 4, h = dt / SUB, rounds = Math.max(2, Math.ceil(5 / round));
      const run = (force, hz, damp, lead) => { // one spring; lead: what it hangs on (the link above it)
        const om = TAU * hz, keep = new Float64Array(N);
        for (let r = 0, x = 0, v = 0; r < rounds; r++) for (let i = 0; i < N; i++) {
          keep[i] = x;
          for (let s = 0; s < SUB; s++) { const F = mix(force[i], force[(i + 1) % N], s / SUB) + (lead ? 0.45 * om * om * lead[i] : 0); v += h * (F - om * om * x - 2 * damp * om * v); x += h * v; }
        }
        return keep;
      };
      const soft = (v, most) => v.map(x => most * Math.tanh(x / most));
      for (const c of things) {
        const { hz, damp, give } = TRAIL[c.kind], ax = push(col(c.at, 0)), ay = push(col(c.at, 1)), spin = push(c.turn), size = give / Math.sqrt(c.n);
        out[c.id] = [];
        c.dir.forEach(([dx, dy], i) => out[c.id].push(run(ax.map((_, j) => ((ax[j] * dy - ay[j] * dx) / c.len - 0.5 * spin[j]) * size), hz * (1 - 0.16 * i), damp, out[c.id][i - 1])));
        out[c.id] = out[c.id].map(v => soft(v, 16 * DEG));
      }
      const loose = (v, hz, damp, most) => [0, 1].map(k => soft(run(push(col(v, k)).map(a => -a), hz, damp), most * H));
      out['hair*'] = loose(crown, 2.1, 0.4, 0.012); out['hem*'] = loose(waist, 2.3, 0.45, 0.01);
      return this.trails[motion] = { at: (id, i, t) => { const p = frac(t / round) * N, j = Math.floor(p) % N, v = out[id][i]; return mix(v[j], v[(j + 1) % N], p - Math.floor(p)); } };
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
        out.legs[k] = { x: mix(g.x, f.x, t), y: mix(g.y, f.y, t), pitch: mix(g.pitch, f.pitch, t), toe: mix(g.toe ?? g.pitch, f.toe ?? f.pitch, t), hip: mix(g.hip || 0, f.hip || 0, t), k: mix(ka, kb, t), pin: mix(a ? a.pin ?? ka : 0, b ? b.pin ?? kb : 0, t) };
      }
      return out;
    }

    // ---------------------------------------------------------------- skeleton

    /** World transform of every bone: turn (added rotation) and at (where the bone's own start has moved to). */
    solve(P) {
      const W = {}, at = (b, x, y) => { const w = W[b], h = this.bone[b].a, r = tip(...shorten(x - h[0], y - h[1], this.bone[b].ang, w.len ?? 1), w.turn, w.level); return [w.at[0] + r[0], w.at[1] + r[1]]; };
      this.pointAt = at;
      const local = {}, offset = {}, length = {};
      const set = (id, a) => { if (this.bone[id]) local[id] = (local[id] || 0) + a; };
      set('hips', P.hips); set('chest', P.chest - P.hips); set('head', P.head);
      offset.hips = P.root; offset.chest = [0, P.chestY]; offset.head = [0, P.headY];
      for (const wing of this.wings) { set(wing.bones[0], (P.wings[wing.id] || 0) * (wing.side ?? 1)); offset[wing.bones[0]] = [-0.6 * (P.yaw || 0), 0]; } // behind the turning back
      const absolute = {}; // bones whose added rotation is given in world terms, not relative to the parent
      for (const a of this.arms) {
        const v = P.arms[a.id]; if (!v) continue;
        if (a.hold) continue;
        absolute[a.bones[0]] = v[0]; absolute[a.bones[1]] = v[1]; length[a.bones[0]] = v[4] ?? 1; length[a.bones[1]] = v[5] ?? 1;
        offset[a.bones[0]] = [v[2] || 0, -0.002 * this.height * (P.breath || 0)]; // shoulders rise with the breath
        if (a.hand) set(a.hand, v[3] || 0);
      }
      const aside = -0.25 * TURN * this.height * (P.turn || 0);
      for (const c of this.chains) if (this.bone[c.bones[0]].parent === 'head') offset[c.bones[0]] = [aside, 0]; // hair behind a turning face goes the other way
      for (const c of this.chains) c.bones.forEach((id, i) => set(id, (P.chains[c.id] || [])[i] || 0));
      const legBones = new Set(this.legs.flatMap(l => l.ball ? [...l.bones, l.ball] : l.bones));
      for (const b of this.bones) {
        if (legBones.has(b.id)) continue;
        const p = b.parent && W[b.parent], o = offset[b.id] || [0, 0];
        const pos = p ? at(b.parent, b.a[0], b.a[1]) : b.a;
        const turn = absolute[b.id] !== undefined ? absolute[b.id] : (p ? p.turn : 0) + (local[b.id] || 0);
        W[b.id] = { turn: b.hang ? mix(turn, local[b.id] || 0, b.hang) : turn, at: [pos[0] + o[0], pos[1] + o[1]], len: length[b.id] ?? 1, level: b.id === 'chest' ? P.level || 0 : 0 };
      }
      for (const leg of this.legs) this.solveLeg(leg, P.legs[leg.id], W, at);
      return W;
    }

    solveLeg(leg, target, W, at) {
      const [tb, sb, fb] = leg.bones.map(id => this.bone[id]);
      const hip = at(tb.parent, tb.a[0], tb.a[1]);
      const f = target, k = f ? f.k ?? 1 : 0, w = f ? Math.max(k, f.pin ?? 0) : 0; // k: how much of the gait applies; pin: the drawn stance with its feet held in place
      if (!f) { // no gait: the leg keeps the pose it was drawn in
        for (const b of [tb, sb, fb, this.bone[leg.ball]]) if (b) W[b.id] = { turn: W[tb.parent].turn, at: at(tb.parent, b.a[0], b.a[1]) };
        leg.miss = 0;
        return;
      }
      hip[0] += (this.tuck(leg) + (f.hip || 0)) * k; hip[1] -= leg.raise * k;
      const l1 = tb.len, l2 = sb.len, bend = leg.bend ?? 1;
      const reach = (from, x, y, bend, most) => { // turn of both bones that puts the ankle at x, y
        const dx = x - from[0], dy = y - from[1], d = clamp(Math.hypot(dx, dy), Math.abs(l1 - l2) + 1e-3, (l1 + l2) * most);
        const dir = Math.atan2(dy, dx), thigh = dir - Math.acos(clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1)) * bend;
        return [wrap(thigh - tb.ang), wrap(Math.atan2(d * Math.sin(dir) - l1 * Math.sin(thigh), d * Math.cos(dir) - l1 * Math.cos(thigh)) - sb.ang)];
      };
      const walk = (b, from, turn) => { const r = rot(b.b[0] - b.a[0], b.b[1] - b.a[1], turn); return [from[0] + r[0], from[1] + r[1]]; };
      const drawn = wrap(tb.ang - sb.ang) * bend > 2 * DEG ? -bend : bend, base = W[tb.parent].turn; // standing, a knee bends the way it was drawn, also when that is a little backward
      const go = k > 0 ? reach(hip, f.x, f.y, bend, 0.9995) : [0, 0], stay = k < 1 ? reach(hip, f.x, f.y, drawn, 0.9999) : go;
      const t1 = mix(base, mix(stay[0], go[0], k > 0 ? k : 0), w), t2 = mix(base, mix(stay[1], go[1], k > 0 ? k : 0), w);
      const knee = walk(tb, hip, t1), end = walk(sb, knee, t2);
      W[tb.id] = { turn: t1, at: hip };
      W[sb.id] = { turn: t2, at: knee };
      if (fb) W[fb.id] = { turn: f.pitch * w, at: end };
      if (leg.ball) W[leg.ball] = { turn: (f.toe ?? f.pitch) * w, at: at(fb.id, ...this.bone[leg.ball].a) };
      leg.miss = Math.hypot(end[0] - f.x, end[1] - f.y);
    }

    // ---------------------------------------------------------------- mesh

    /** A grid mesh over one drawing. `image` is the picture it is cut from (the rig's own atlas unless it is borrowed clothing or a hat). */
    buildMesh(part, image = this.atlas, step = 0) {
      const [x, y, w, h] = part.rect, [u, v] = part.uv;
      const bones = part.bones.map(id => { if (!this.bone[id]) throw new Error(`part ${part.id}: no bone "${id}"`); return this.bone[id]; });
      const last = bones[bones.length - 1].id, more = this.arms.find(a => a.hand && a.bones[1] === last)?.hand || this.legs.find(l => l.ball && l.bones[2] === last)?.ball;
      if (more) bones.push(this.bone[more]);
      step = step || Math.max(10, Math.min([...this.arms, ...this.legs].some(l => l.bones[1] === bones[1]?.id) ? 10 : this.data.plan === 'biped' && bones.some(b => b.id === 'chest') ? 12 : 28, Math.max(w, h) / 14)); // a coarse mesh gives an elbow corners
      const nx = Math.max(1, Math.round(w / step)), ny = Math.max(1, Math.round(h / step));
      const verts = [], uvs = [], tris = [], skin = [], cling = [];
      const limb = [...this.arms, ...this.legs].find(l => l.bones[0] === bones[0].id && !l.hold), leg = limb && this.legs.includes(limb);
      for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) {
        const px = x + w * i / nx, py = y + h * j / ny;
        verts.push(px, py);
        uvs.push((u + w * i / nx) / image.width, (v + h * j / ny) / image.height);
        skin.push(this.weigh(bones, px, py));
        cling.push(limb && this.data.plan !== 'quadruped' ? this.cling(bones[0], leg, px, py) : 0);
      }
      const alpha = this.alphaOf(part, image);
      for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
        if (alpha && !alpha(i / nx, j / ny, (i + 1) / nx, (j + 1) / ny)) continue;
        const a = j * (nx + 1) + i, b = a + 1, c = a + nx + 1, d = c + 1;
        tris.push(a, b, c, b, d, c);
      }
      const n = part.id;
      return { id: n, part, image, bones, verts: new Float32Array(verts), uvs: new Float32Array(uvs), tris: new Uint16Array(tris), skin, cling, pos: new Float32Array(verts.length), nx, ny };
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

    /** The neck is drawn twice: under the chin of the head and as a stump on the trunk. Where it lies: chin and base (y), left and right edge. */
    neck() {
      if (this.nape !== undefined) return this.nape;
      const { bone: { head, chest }, data: { plan, parts, expr } } = this, trunk = parts.find(p => p.bones.includes('chest') && p.bones.includes('hips'));
      if (plan !== 'biped' || !head || head.parent !== 'chest' || !chest || !trunk) return this.nape = null;
      const H = this.height, chin = expr ? expr.mouth[1] + 0.75 * (expr.mouth[1] - (expr.eyes[0].c[1] + expr.eyes[1].c[1]) / 2) : head.a[1] - 0.01 * H;
      const D = Rig.pixels(this.atlas), [x, y, w] = trunk.rect, [u, v] = trunk.uv, j = Math.round(clamp(Math.min(chin, head.a[1]) - y, 0.008 * H, 0.03 * H));
      let left = Infinity, right = -Infinity;
      for (let i = 0; i < w; i++) if (D.data[((v + j) * D.width + u + i) * 4 + 3] > 128 && Math.abs(x + i - head.a[0]) < 0.06 * H) { left = Math.min(left, x + i); right = Math.max(right, x + i); }
      if (left > right) [left, right] = [head.a[0] - 0.03 * H, head.a[0] + 0.03 * H];
      return this.nape = { chin, base: Math.max(head.a[1], chin) + 0.015 * H, left, right };
    }

    /** Both drawings of the neck bend the same way, from the chest at its base to the head under the chin, so they never come apart.
     * Returns where a point of the head or the trunk goes, or null outside the neck. */
    bendNeck(P, onHead) {
      const n = this.neck();
      if (!n) return null;
      const edge = 0.012 * this.height;
      return (x, y, X, Y) => {
        const inside = smooth(1 - Math.max(n.left - x, x - n.right, 0) / edge), up = smooth((n.base - y) / (n.base - n.chin)), s = onHead ? 1 - inside * (1 - up) : inside * up; // share of the head
        if (onHead ? s === 1 : s === 0) return [X, Y];
        const [a, b] = onHead ? this.pointAt('chest', x + (P.yaw ? this.turned(x, y) * P.yaw : 0), y) : [X, Y], [c, d] = onHead ? [X, Y] : this.pointAt('head', x, y);
        return [mix(a, c, s), mix(b, d, s)];
      };
    }

    /** How much the top of a sleeve or a trouser leg stays with the body (1) instead of turning with the limb (0). Clothes are sewn to the trunk:
     * the seam keeps its place and the cloth below it bends. Without this the whole shoulder turns like a disc. */
    cling(b, leg, px, py) {
      const s = ((px - b.a[0]) * Math.cos(b.ang) + (py - b.a[1]) * Math.sin(b.ang)) / b.len, [from, to] = leg ? [-0.4, 0.2] : [-0.35, 0.5];
      return 1 - smooth((s - from) / (to - from));
    }

    /** Which joint bends this point, and how far through the bend it is. Distance runs along the bones, so curled tails work. */
    weigh(bones, px, py) {
      if (bones.length === 1) return [0, 0];
      const tip = bones[bones.length - 1];
      if (tip.sole) { // the shoe folds along a line across it, not around a point: only the way along the sole counts
        const rest = this.weigh(bones.slice(0, -1), px, py);
        if (rest[0] < bones.length - 2 || rest[1] < 1) return rest;
        const c = Math.cos(tip.ang), s = Math.sin(tip.ang), dx = px - tip.a[0], dy = py - tip.a[1], above = Math.max(0, dx * s - dy * c);
        // A tall instep needs more room, or its two halves fold over each other; and where the ankle still bends, the ball does not.
        const w = smooth(0.5 + (dx * c + dy * s) / (0.9 * tip.len + above)) * smooth((this.ankle(bones[bones.length - 3], bones[bones.length - 2], px, py) - 1) / 0.33);
        return w > 0 ? [bones.length - 1, w] : rest;
      }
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
      if (this.legs.some(l => l.bones[2] === b.id)) return [near, smooth(this.ankle(a, b, px, py))];
      const r = (this.arms.some(l => l.bones[1] === b.id) ? 0.6 : 0.42) * Math.min(a.len, b.len) || 1, signed = (s < 0.5 ? s * b.len : (s - 1) * a.len);
      let along = signed;
      if (along === 0) { // points beside the joint: use the bisector so the bend is not a hard fold
        const ux = Math.cos(a.ang) + Math.cos(b.ang), uy = Math.sin(a.ang) + Math.sin(b.ang), n = Math.hypot(ux, uy) || 1;
        along = ((px - J[0]) * ux + (py - J[1]) * uy) / n;
      }
      return [near, smooth(0.5 + along / (2 * r))];
    }

    /** Where a point lies in the bend of the ankle: 0 still leg, 1 foot. Shin and foot meet at an angle, so "the nearest bone" jumps from one to
     * the other in front of the joint and the tongue of a shoe would fold; the line halfway between the two bones does not jump. */
    ankle(a, b, px, py) {
      const ux = Math.cos(a.ang) + Math.cos(b.ang), uy = Math.sin(a.ang) + Math.sin(b.ang), half = (ux * ux + uy * uy) / 2 || 1; // |u| * cos(half the angle)
      return 0.5 + ((px - b.a[0]) * ux + (py - b.a[1]) * uy) / half / (0.84 * Math.min(a.len, b.len));
    }

    /** Bend by interpolating the angle around the joint: keeps the limb's thickness where matrix blending would pinch it. */
    deform(mesh, W, P) {
      const { verts, pos, skin, bones, part } = mesh, n = skin.length;
      const trunk = bones.every(b => b.id === 'hips' || b.id === 'chest'), pull = part.mode === 'skirt' ? this.skirtPull(mesh, W) : null, body = bones[0].parent && W[bones[0].parent], onHead = part.id === 'head', neck = onHead || trunk && bones.length > 1 ? this.bendNeck(P, onHead) : null, yaw = trunk ? P.yaw || 0 : 0;
      const face = bones.length === 1 && bones[0].id === 'head' ? this.face(P, part) : null, feature = part.face && P.look ? this.feature(P, part.face) : null, [hx, hy] = trunk && P.hem ? P.hem : [0, 0], loose = part.mode === 'skirt' ? 1 : 0.4, foot = part.rect[1] + part.rect[3], breath = trunk ? P.breath || 0 : 0;
      for (let i = 0; i < n; i++) {
        const [j, w] = skin[i];
        let x = verts[i * 2], y = verts[i * 2 + 1];
        if (feature) [x, y] = feature(x, y);
        if (face) [x, y] = face(x, y);
        else if (trunk) {
          const { mid, half, top, low } = this.torso(), x0 = x, y0 = y, v = (low - y0) / (low - top);
          if (yaw) x += this.turned(x0, y0) * yaw;
          if (breath) x += (x0 - mid) * 0.022 * breath * Math.exp(-(((v - 0.7) / 0.32) ** 2)); // the ribs widen
          const u = clamp((y0 - low + 0.3 * (low - top)) / Math.max(1, foot - low + 0.3 * (low - top)), 0, 1) ** 2 * loose; // the hem comes after the body and opens as it falls
          x += (hx + clamp((x0 - mid) / half, -1.3, 1.3) * Math.max(0, -hy) * 0.5) * u; y += hy * u * (loose < 1 ? 0.5 : 1); // a jacket that goes up and down looks like a body that stretches
        }
        let X, Y;
        if (j === 0) {
          const b = bones[0], q = W[b.id], c = mesh.cling[i], r = c ? tip(...shorten(x - b.a[0], y - b.a[1], b.ang, mix(q.len ?? 1, 1, c)), q.turn + wrap(body.turn - q.turn) * c, mix(q.level || 0, body.level || 0, c)) : tip(...shorten(x - b.a[0], y - b.a[1], b.ang, q.len ?? 1), q.turn, q.level);
          X = q.at[0] + r[0]; Y = q.at[1] + r[1];
        } else {
          const a = bones[j - 1], b = bones[j], A = W[a.id], B = W[b.id];
          const e = tip(...shorten(b.a[0] - a.a[0], b.a[1] - a.a[1], a.ang, A.len ?? 1), A.turn, A.level), jx = mix(A.at[0] + e[0], B.at[0], w), jy = mix(A.at[1] + e[1], B.at[1], w);
          const r = tip(...shorten(x - b.a[0], y - b.a[1], a.ang + wrap(b.ang - a.ang) * w, mix(A.len ?? 1, B.len ?? 1, w)), A.turn + wrap(B.turn - A.turn) * w, mix(A.level || 0, B.level || 0, w));
          X = jx + r[0]; Y = jy + r[1];
        }
        if (neck) [X, Y] = neck(verts[i * 2], verts[i * 2 + 1], X, Y);
        if (pull) {
          const [rx, ry, rw, rh] = part.rect, u = clamp((y - ry - rh * (part.from ?? 0)) / (rh * (1 - (part.from ?? 0))), 0, 1), s = smooth((x - rx) / rw);
          const [back, front] = pull, t = mix(Math.pow(u, back.curve), Math.pow(u, front.curve), s);
          const dx = mix(back.by * Math.pow(u, back.curve), front.by * Math.pow(u, front.curve), s) * (part.follow ?? 1);
          X += dx; Y -= Math.abs(dx) * 0.18 * t;
        }
        pos[i * 2] = X; pos[i * 2 + 1] = Y;
      }
    }

    /** How a point of the trunk moves sideways as the chest turns (per unit of shoulder travel): the shoulders close in or open out, what is
     * in the middle slides across, like a cylinder turning. The hips turn the other way, less. */
    turned(x, y) {
      const { mid, half, top, low } = this.torso(), u = clamp((x - mid) / half, -1.25, 1.25), v = smooth((low - y) / (low - top));
      return mix(-0.4, 1, v) * (-SPREAD * u + SLIDE * (1 - u * u / 2.4)) * (y < top ? clamp(1 - (top - y) / (0.12 * this.height), 0, 1) : 1); // the neck stays under the head
    }

    /** Where the trunk is on the drawing: its middle line, half its width at the shoulders, shoulder height and hip height. */
    torso() {
      if (!this.trunk) {
        const arms = this.arms.filter(a => !a.hold).map(a => this.bone[a.bones[0]].a), c = this.bone.chest || this.bone.hips, mid = arms.length > 1 ? (arms[0][0] + arms[1][0]) / 2 : c.b[0];
        const half = arms.length > 1 ? Math.abs(arms[0][0] - arms[1][0]) / 2 : 0.1 * this.height, top = arms.length ? arms[0][1] : c.b[1];
        this.trunk = { mid, half: Math.max(half, 0.05 * this.height), top, low: this.bone.hips.a[1] };
      }
      return this.trunk;
    }

    /** The head as a round thing drawn on a flat sheet: looking aside slides the face across it while what lies further back goes the other
     * way; the lids come down over the eyes; the hair beside the face trails behind. Returns null when nothing of that happens. */
    face(P, part) {
      const { turn = 0, tilt = 0, gaze = 0, hair = [0, 0] } = P, lid = part.show === 'eyes' || part.face === 'laugh' ? 0 : smooth(this.shut(P) / 0.62) * (P.look ? 1 - smooth((P.look.squint - 0.5) / 0.25) : 1); // the drawn laughing eyes lie on a face at rest
      if (!turn && !tilt && !gaze && !lid && !hair[0] && !hair[1]) return null;
      const b = this.bone.head, eyes = this.data.parts.find(p => p.show === 'eyes' && p.rect[2] < 0.9 * b.len && p.rect[3] < 0.6 * b.len), R = 0.6 * b.len;
      const [ex, ey, ew, eh] = eyes ? eyes.rect : [mix(b.a[0], b.b[0], 0.4) - 0.3 * b.len, mix(b.a[1], b.b[1], 0.4) - 0.12 * b.len, 0.6 * b.len, 0.24 * b.len];
      const cx = ex + ew / 2, cy = ey + eh / 2, A = TURN * this.height, low = ey + 0.7 * eh;
      return (x, y) => {
        const dx = x - cx, dy = y - cy, near = smooth(1.15 - Math.hypot(dx / (1.35 * R), (dy - 0.1 * R) / (1.35 * R))) * 1.2 - 0.2, eye = Math.exp(-((dx / (0.62 * ew)) ** 4) - (dy / (0.75 * eh)) ** 4);
        let X = x + A * (turn * near + (this.data.expr ? 0 : 0.3 * gaze * eye)), Y = y + 0.7 * A * tilt * near;
        if (eyes && lid) { // only inside the eye box: the fringe and the brow stay where they are
          const box = smooth((ew / 2 - Math.abs(dx)) / (0.12 * ew)) * smooth((y - ey) / (0.3 * eh)) * smooth((ey + eh - y) / (0.2 * eh));
          Y += (low - y) * (y < low ? 0.6 : 0.25) * lid * box;
        }
        const side = smooth((Math.abs(dx) / R - 0.75) / 0.5) * smooth((dy / R + 0.1) / 0.8);
        X += hair[0] * side; Y += hair[1] * side;
        return [X, Y];
      };
    }

    /** How far the lids are down: blink, heavy lids of a sad or angry face, or the start of a laugh, whichever is most. */
    shut(P) { return Math.max(P.eyes || 0, P.look ? Math.max(P.look.lid, 0.6 * smooth(P.look.squint / 0.5)) : 0); }

    /** How an eye, a brow or a mouth moves on the face, before the face itself turns. u runs along the line between the eyes, v down. */
    feature(P, name) {
      const X = this.data.expr, L = P.look, unit = X.gap / 57, cs = Math.cos(X.lean), sn = Math.sin(X.lean);
      const at = (c, f) => c && ((x, y) => { const dx = x - c[0], dy = y - c[1], [u, v] = f(dx * cs + dy * sn, dy * cs - dx * sn); return [c[0] + u * cs - v * sn, c[1] + u * sn + v * cs]; });
      const i = +name.slice(-1);
      if (name.startsWith('iris')) {
        const far = Math.max(1, Math.hypot(P.gaze, P.gazeY)), r = X.eyes[i].r, gx = P.gaze / far * 0.34 * r, gy = P.gazeY / far * 0.22 * r;
        return gx || gy || L.iris !== 1 ? at(X.eyes[i].c, (u, v) => [u * L.iris + gx, v * L.iris + gy]) : null;
      }
      if (name.startsWith('brow')) {
        const s = i ? 1 : -1, all = (P.talking ? 0.8 * P.mouth : 0) - 0.8 * (P.eyes || 0) * (1 - L.squint);
        // turned, not sheared: a shear leaves saw teeth on a thick slanted brow
        const a = s * Math.atan((L.inner - L.outer) * unit / (0.8 * X.gap)), ca = Math.cos(a), sa = Math.sin(a), up = ((L.inner + L.outer) / 2 + all) * unit;
        return a || up ? at(X.brows[i], (u, v) => [u * ca - v * sa, u * sa + v * ca - up]) : null;
      }
      if (name === 'talk') return at(X.mouth, (u, v) => [u * P.wide, v * (0.22 + 0.86 * P.mouth)]);
      if (name === 'joy') return at(X.mouth, (u, v) => [u * (0.85 + 0.15 * L.smile), v * (P.talking ? 0.4 + 0.65 * P.mouth : 1) * (0.3 + 0.7 * L.smile) * (0.7 + 0.3 * L.squint)]);
      return null;
    }

    /** How solid an eye, brow or mouth is (0..1): one mouth gives way to the next. */
    shown(P, name) {
      const L = P.look;
      if (!L) return AT_REST.test(name) ? 1 : 0;
      const ramp = (a, b, v) => smooth((v - a) / (b - a)), joy = ramp(0.35, 0.6, L.smile), frown = ramp(0.4, 0.65, L.frown), open = ramp(0.05, 0.16, P.mouth);
      return { laugh: ramp(0.5, 0.75, L.squint), joy, talk: open * (1 - joy), cold: frown * (1 - open) * (1 - joy), mouth: (1 - frown) * (1 - open) * (1 - joy) }[name] ?? 1;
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
        const show = m.part.show;
        m.alpha = show === 'face' ? this.shown(P, m.part.face) : 1;
        m.hidden = m.alpha < 0.01 || (show === 'eyes' ? P.eyes < 0.62 || (P.look ? P.look.squint : 0) > 0.5 : show === 'fist' ? !(P.fist > 0.5) : show === 'open' ? P.fist > 0.5 : show === 'step' ? !(P.step > 0.5) : show === 'stand' ? P.step > 0.5 : false);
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
      return this.bones.map(b => ({ id: b.id, virtual: b.virtual, a: at(this.world[b.id].at), b: at(this.pointAt(b.id, b.b[0], b.b[1])) }));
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
      gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, 'precision mediump float;varying vec2 q;uniform sampler2D s;uniform float d,o;void main(){vec4 c=texture2D(s,q)*o;gl_FragColor=vec4(c.rgb*d,c.a);}'));
      gl.linkProgram(pr);
      if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) throw new Error('셰이더 오류: ' + gl.getProgramInfoLog(pr));
      this.loc = { p: gl.getAttribLocation(pr, 'p'), t: gl.getAttribLocation(pr, 't'), v: gl.getUniformLocation(pr, 'v'), d: gl.getUniformLocation(pr, 'd'), o: gl.getUniformLocation(pr, 'o') };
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
        gl.uniform1f(this.loc.d, m.part.shade ?? 1); gl.uniform1f(this.loc.o, m.alpha ?? 1);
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

  window.RigEngine = { Rig, Painter, GAITS, MOODS, LOOKS, MOTIONS };
})();
