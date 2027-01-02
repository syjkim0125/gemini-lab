/* Wardrobe: put hats and other characters' clothes on a rig (studio/rig/engine.js).
 *
 * dress(rig, look) always starts from the rig's own drawings, so taking something off is dressing without it.
 *   look = { hat: item, hatFit: { size, x, y, tilt }, top: rig, bottom: rig }
 * Hats: hair under the hat is pressed into it and eases back out below the rim, row by row.
 * Clothes: each drawing moves from the donor's bones to the same bones of the wearer, scaled to the wearer's lengths and widths.
 */
(() => {
  const { Rig } = window.RigEngine;
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x)), mix = (a, b, t) => a + (b - a) * t;
  const smooth = (t) => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };
  const TOP = /^(hips|chest|uarm|farm|hand)/, BOTTOM = /^(thigh|shin|foot|ball)/;
  const FIT = { size: 1, x: 0, y: 0, tilt: 0 };

  // Sample hats, drawn here as SVG and facing right. open = [center x, y, width] of the opening the head goes into; press: does hair go inside?
  const svg = (w, h, body) => `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" stroke-linejoin="round" stroke-linecap="round">${body}</svg>`;
  const HATS = [
    { id: 'cap', title: '🧢 야구 모자', open: [215, 218, 330], art: svg(600, 290,
      `<path d="M352 196 Q470 186 574 236 Q584 252 560 256 Q450 240 330 252Z" fill="#8f2f3f" stroke="#3a1420" stroke-width="9"/>
       <path d="M36 246 Q22 52 212 34 Q396 40 398 246 Q300 218 214 220 Q120 222 36 246Z" fill="#d84a55" stroke="#3a1420" stroke-width="9"/>
       <path d="M212 36 Q276 110 280 222 M212 36 Q132 110 124 226" fill="none" stroke="#a5323f" stroke-width="7"/>
       <path d="M70 200 Q70 92 164 62" fill="none" stroke="#f08a86" stroke-width="13"/><ellipse cx="212" cy="32" rx="21" ry="12" fill="#f3c14b" stroke="#3a1420" stroke-width="7"/>`) },
    { id: 'witch', title: '🧙 마녀 모자', open: [300, 408, 330], art: svg(600, 450,
      `<path d="M128 366 Q196 250 214 150 Q196 74 104 60 Q230 -4 322 84 Q380 210 470 366 Q300 424 128 366Z" fill="#54407f" stroke="#1f1638" stroke-width="9"/>
       <path d="M156 318 Q300 366 446 318 L472 372 Q300 428 126 372Z" fill="#e0a13a" stroke="#1f1638" stroke-width="8"/>
       <path d="M12 372 Q110 330 146 352 Q300 410 456 352 Q500 334 588 374 Q560 436 300 440 Q44 436 12 372Z" fill="#6a529c" stroke="#1f1638" stroke-width="9"/>
       <path d="M232 160 Q236 236 198 304" fill="none" stroke="#8a72bd" stroke-width="13"/>`) },
    { id: 'santa', title: '🎅 산타 모자', open: [292, 340, 350], art: svg(560, 380,
      `<path d="M112 286 Q150 70 306 40 Q160 0 78 118 Q40 190 60 236 L104 226 Q112 190 132 172 Q112 220 112 286Z" fill="#b52b36" stroke="#4a1018" stroke-width="9"/>
       <path d="M110 290 Q140 60 300 40 Q456 70 474 290Z" fill="#d93a43" stroke="#4a1018" stroke-width="9"/>
       <path d="M160 250 Q190 120 280 84" fill="none" stroke="#f07f7c" stroke-width="14"/>
       <circle cx="78" cy="262" r="44" fill="#fbf7ef" stroke="#8d8494" stroke-width="8"/>
       <rect x="82" y="264" width="420" height="88" rx="44" fill="#fbf7ef" stroke="#8d8494" stroke-width="8"/><path d="M128 322 Q290 344 452 322" fill="none" stroke="#d9d2de" stroke-width="10"/>`) },
    { id: 'crown', title: '👑 왕관', press: false, open: [200, 236, 330], art: svg(400, 240,
      `<path d="M34 196 L18 62 L104 122 L200 22 L296 122 L382 62 L366 196 Q200 238 34 196Z" fill="#f2bd3f" stroke="#6b4310" stroke-width="9"/>
       <path d="M36 164 Q200 206 364 164" fill="none" stroke="#c98a22" stroke-width="9"/><circle cx="200" cy="140" r="21" fill="#d6455a" stroke="#6b4310" stroke-width="7"/>
       <circle cx="104" cy="156" r="12" fill="#5bb7c9"/><circle cx="296" cy="156" r="12" fill="#5bb7c9"/><path d="M60 128 L52 92" stroke="#ffe39a" stroke-width="11"/>`) }
  ];

  /** Turn a hat picture into an item: its outline by row and by column, in its own pixels. */
  function makeHat(def, picture) {
    const c = document.createElement('canvas'), k = Math.min(1, 900 / Math.max(picture.width, picture.height));
    c.width = Math.max(1, Math.round(picture.width * k)); c.height = Math.max(1, Math.round(picture.height * k));
    c.getContext('2d').drawImage(picture, 0, 0, c.width, c.height);
    const D = Rig.pixels(c).data, W = c.width, H = c.height, rows = [], under = new Array(W).fill(-1);
    let x0 = W, x1 = -1, clear = 0;
    for (let y = 0; y < H; y++) {
      let l = W, r = -1;
      for (let x = 0; x < W; x++) if (D[(y * W + x) * 4 + 3] > 128) { l = Math.min(l, x); r = x; under[x] = y; } else clear++;
      rows.push(r < 0 ? null : [l, r]);
      x0 = Math.min(x0, l); x1 = Math.max(x1, r);
    }
    if (x1 < 0) throw new Error('그림이 비어 있습니다.');
    if (clear < W * H * 0.04) throw new Error('배경이 투명한 모자 PNG를 넣어 주세요.');
    const last = rows.findLastIndex(Boolean), first = rows.findIndex(Boolean);
    for (let x = x0 - 1; x >= 0; x--) under[x] = under[x + 1]; // beside the hat, its rim goes on level
    for (let x = 1; x < W; x++) if (under[x] < 0) under[x] = under[x - 1];
    const open = def.open ? def.open.map(v => v * k) : [(x0 + x1) / 2, mix(first, last, 0.82), (x1 - x0) * 0.86];
    return { press: true, ...def, image: c, rows, under, first, open };
  }

  /** Parts that sit on the head: the head itself, its hair, ears, ribbons, or a body drawn in one piece with its head. */
  function onHead(rig, mesh) {
    return mesh.bones.some(bone => { for (let b = bone; b; b = rig.bone[b.parent]) if (b.id === 'head') return true; return false; });
  }

  /** The left and right edge of everything on the head, for each pixel row. */
  function headOutline(rig, meshes) {
    const out = new Map();
    for (const m of meshes) {
      const D = Rig.pixels(m.image), [x, y, w, h] = m.part.rect, [u, v] = m.part.uv;
      for (let j = 0; j < h; j++) {
        let l = -1, r = -1;
        for (let i = 0; i < w; i++) if (D.data[((v + j) * D.width + u + i) * 4 + 3] > 128) { if (l < 0) l = i; r = i; }
        if (l < 0) continue;
        const o = out.get(y + j);
        out.set(y + j, o ? [Math.min(o[0], x + l), Math.max(o[1], x + r)] : [x + l, x + r]);
      }
    }
    return out;
  }

  /** Where the hat sits: opening at the forehead, as wide as the hair there, but no wider than the skull allows. */
  function placeHat(rig, hat, fit, outline) {
    const b = rig.bone.head, at = [mix(b.a[0], b.b[0], 0.7), mix(b.a[1], b.b[1], 0.7)], row = outline.get(Math.round(at[1]));
    const width = Math.min(row ? (row[1] - row[0]) * 1.03 : Infinity, b.len * 1.3) * fit.size, k = width / hat.open[2];
    if (row) at[0] = mix(at[0], (row[0] + row[1]) / 2, 0.5);
    at[0] += fit.x * b.len; at[1] += fit.y * b.len;
    const a = fit.tilt * Math.PI / 180, c = Math.cos(a), s = Math.sin(a);
    return {
      k, toHat: (x, y) => { const dx = x - at[0], dy = y - at[1]; return [(c * dx + s * dy) / k + hat.open[0], (c * dy - s * dx) / k + hat.open[1]]; },
      toRig: (u, v) => { const dx = (u - hat.open[0]) * k, dy = (v - hat.open[1]) * k; return [at[0] + c * dx - s * dy, at[1] + s * dx + c * dy]; }
    };
  }

  function wearHat(rig, hat, fit) {
    const head = rig.meshes.filter(m => onHead(rig, m) && !m.borrowed), outline = headOutline(rig, head), put = placeHat(rig, hat, fit, outline);
    const { image, rows, under, open } = hat, W = image.width, H = image.height;
    const mesh = rig.buildMesh({ id: 'hat', bones: ['head'], rect: [0, 0, W, H], uv: [0, 0] }, image);
    for (let i = 0; i < mesh.verts.length; i += 2) [mesh.verts[i], mesh.verts[i + 1]] = put.toRig(mesh.verts[i], mesh.verts[i + 1]);
    mesh.part.rect = bounds(mesh.verts);
    if (hat.press) {
      const span = new Map(); // the head's outline in hat pixels, row by row. Sampled all across the head: a tilted hat crosses many of its rows
      for (const [y, [l, r]] of outline) for (let x = l; ; x = Math.min(r, x + 2)) {
        const [u, v] = put.toHat(x, y), j = Math.round(v), o = span.get(j);
        if (!o) span.set(j, [u, u]); else { o[0] = Math.min(o[0], u); o[1] = Math.max(o[1], u); }
        if (x >= r) break;
      }
      const hair = new Map(), hairTop = Math.min(...span.keys()), hairEnd = Math.max(...span.keys()), reach = Math.ceil(3 / put.k) + 3;
      for (let j = hairTop; j <= hairEnd; j++) { // the widest of the rows around it, so neighbours never jump
        let l = Infinity, r = -Infinity;
        for (let i = j - reach; i <= j + reach; i++) { const o = span.get(i); if (o) { l = Math.min(l, o[0]); r = Math.max(r, o[1]); } }
        if (r > l) hair.set(j, [l, r]);
      }
      const hairRow = (v) => hair.get(clamp(Math.round(v), hairTop, hairEnd));
      const hatRow = (v) => rows[clamp(Math.round(v), hat.first, H - 1)] || rows[hat.first];
      const m = 0.03 * open[2], floor = mix(open[1], hat.first, 0.5); // hidden hair goes no higher than half the crown
      const ease = 0.3 * open[2];
      const press = (u, v) => {
        const rim = under[clamp(Math.round(u), 0, W - 1)], row = hairRow(v);
        if (!row) return [u, v];
        const above = v < rim;
        let y = v;
        if (above && hairTop < floor) y = rim - (rim - v) * clamp((rim - floor) / (rim - hairTop), 0, 1);
        const side = Math.sign(u - open[0]) || 1, d = Math.abs(u - open[0]), full = side < 0 ? open[0] - row[0] : row[1] - open[0];
        const edge = hatRow(above ? Math.min(y, open[1]) : open[1]), room = Math.max(0.2 * open[2], Math.min(side < 0 ? open[0] - edge[0] : edge[1] - open[0], open[2] / 2) - m);
        const limit = above ? room : mix(room, Math.max(room, full), smooth((v - rim) / ease)), inner = room * 0.72; // the face, in the middle, is left alone
        if (full <= limit || d <= inner) return [u, y];
        return [open[0] + side * (inner + (d - inner) * (limit - inner) / (full - inner)), y];
      };
      rig.meshes = rig.meshes.map(old => {
        if (!head.includes(old) || old.bones.some(b => b.id === 'hips' || b.id === 'chest')) return old; // in one piece with the body: that is a face, not hair
        const fine = rig.buildMesh(old.part, old.image, 8);
        for (let i = 0; i < fine.verts.length; i += 2) [fine.verts[i], fine.verts[i + 1]] = put.toRig(...press(...put.toHat(fine.verts[i], fine.verts[i + 1])));
        return fine;
      });
    }
    const top = rig.meshes.findLastIndex(m => onHead(rig, m));
    rig.meshes.splice(top + 1, 0, mesh);
  }

  function bounds(verts) {
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (let i = 0; i < verts.length; i += 2) { x0 = Math.min(x0, verts[i]); x1 = Math.max(x1, verts[i]); y0 = Math.min(y0, verts[i + 1]); y1 = Math.max(y1, verts[i + 1]); }
    return [x0, y0, x1 - x0, y1 - y0];
  }

  /** Which limb a drawing belongs to: torso, arm_near, leg_far ... */
  function limb(mesh) {
    const id = mesh.bones[0].id, m = id.match(/^(uarm|farm|thigh|shin|foot)_(.+)$/);
    return m ? `${/arm/.test(m[1]) ? 'arm' : 'leg'}_${m[2]}` : 'torso';
  }

  /** Width of a limb across the middle of its first long bone, from the drawing. */
  function girth(meshes) {
    let best = 0;
    for (const m of meshes) {
      const b = m.bones.find(b => /^(chest|uarm|thigh)/.test(b.id)) || m.bones[0], D = Rig.pixels(m.image), [x, y, w, h] = m.part.rect, [u, v] = m.part.uv;
      const cx = (b.a[0] + b.b[0]) / 2, cy = (b.a[1] + b.b[1]) / 2, nx = -Math.sin(b.ang), ny = Math.cos(b.ang);
      let n = 0;
      for (let t = -500; t <= 500; t++) {
        const i = Math.round(cx + nx * t - x), j = Math.round(cy + ny * t - y);
        if (i >= 0 && j >= 0 && i < w && j < h && D.data[((v + j) * D.width + u + i) * 4 + 3] > 128) n++;
      }
      best = Math.max(best, n);
    }
    return best;
  }

  /** Can this rig wear the other one's clothes? Same body plan, same bones. */
  // Clothes fit when both characters have the same limbs in that slot: a top whose arms are drawn as one piece with a
  // doll would otherwise leave the wearer with four arms.
  function fits(rig, donor, slot) {
    if (rig.data.plan !== donor.data.plan) return false;
    return [TOP, BOTTOM].filter(k => !slot || k === (slot === 'top' ? TOP : BOTTOM)).every(k => {
      const ids = r => r.bones.filter(b => k.test(b.id)).map(b => b.id).sort().join();
      return ids(rig) === ids(donor) && donor.meshes.some(m => k.test(m.bones[0].id));
    });
  }

  function wearClothes(rig, donor, which) {
    const own = rig.meshes.filter(m => which.test(m.bones[0].id)), theirs = (donor.plain || donor).meshes.filter(m => which.test(m.bones[0].id));
    const groups = new Map();
    for (const m of theirs) { const k = limb(m); groups.set(k, [...(groups.get(k) || []), m]); }
    const legOf = (r, id) => r.legs.find(l => l.bones.includes(id));
    for (const [name, list] of groups) {
      const mine = own.filter(m => limb(m) === name);
      if (!mine.length) continue;
      const wide = clamp((girth(mine) || 1) / (girth(list) || 1), 0.5, 2);
      const move = (id) => { // from the donor's bone to the same bone here
        const s = donor.bone[id], t = rig.bone[id];
        if (/^(foot|ball)/.test(id)) { // shoes keep their direction and stand on the same ground
          const foot = id.replace('ball', 'foot'), L = legOf(rig, foot), D = legOf(donor, foot), M = donor.plain ? donor.plain.legs[donor.legs.indexOf(D)] : D, s = donor.bone[foot], t = rig.bone[foot];
          const kx = Math.abs(L.toe[0] - L.heel[0]) / (Math.abs(M.toe[0] - M.heel[0]) || 1), ky = (L.heel[1] - t.a[1]) / ((M.heel[1] - s.a[1]) || 1);
          return (x, y) => [t.a[0] + (x - s.a[0]) * kx, t.a[1] + (y - s.a[1]) * ky];
        }
        if (/^(hips|chest)$/.test(id)) { // a torso stays upright: only its middle line follows the spine, or a hem would tilt with it
          const tall = (t.b[1] - t.a[1]) / ((s.b[1] - s.a[1]) || 1), line = (b, y) => mix(b.a[0], b.b[0], clamp((y - b.a[1]) / ((b.b[1] - b.a[1]) || 1), 0, 1.2));
          return (x, y) => { const Y = t.a[1] + (y - s.a[1]) * tall; return [line(t, Y) + (x - line(s, y)) * wide, Y]; };
        }
        const long = t.len / (s.len || 1), cs = Math.cos(s.ang), ss = Math.sin(s.ang), ct = Math.cos(t.ang), st = Math.sin(t.ang);
        return (x, y) => { const dx = x - s.a[0], dy = y - s.a[1], u = (dx * cs + dy * ss) * long, v = (dy * cs - dx * ss) * wide; return [t.a[0] + u * ct - v * st, t.a[1] + u * st + v * ct]; };
      };
      const made = list.map(m => {
        const to = m.bones.map(b => move(b.id)), verts = new Float32Array(m.verts.length);
        m.skin.forEach(([j, w], i) => {
          const x = m.verts[i * 2], y = m.verts[i * 2 + 1], q = to[j](x, y), p = j ? to[j - 1](x, y) : q;
          verts[i * 2] = mix(p[0], q[0], j ? w : 1); verts[i * 2 + 1] = mix(p[1], q[1], j ? w : 1);
        });
        return { ...m, verts, pos: new Float32Array(verts.length), bones: m.bones.map(b => rig.bone[b.id]), part: { ...m.part, rect: bounds(verts) }, borrowed: true };
      });
      const at = rig.meshes.indexOf(mine[0]);
      rig.meshes = rig.meshes.filter(m => !mine.includes(m));
      rig.meshes.splice(Math.min(at, rig.meshes.length), 0, ...made);
      if (name.startsWith('leg')) for (const leg of rig.legs.filter(l => l.bones.some(b => list.some(m => m.bones.some(o => o.id === b))))) {
        const M = donor.legs.find(l => l.id === leg.id);
        if (M && leg.bones[2]) { const to = move(leg.bones[2]); leg.heel = to(...M.heel); leg.toe = to(...M.toe); }
      }
    }
  }

  function dress(rig, look = {}) {
    rig.plain = rig.plain || { meshes: rig.meshes, legs: rig.legs.map(l => ({ heel: l.heel, toe: l.toe })) };
    rig.meshes = rig.plain.meshes.slice();
    rig.legs.forEach((l, i) => Object.assign(l, rig.plain.legs[i]));
    if (look.top) wearClothes(rig, look.top, TOP);
    if (look.bottom) wearClothes(rig, look.bottom, BOTTOM);
    if (look.hat && rig.bone.head) wearHat(rig, look.hat, { ...FIT, ...look.hatFit });
    rig.setMood(rig.mood); // new shoes: fit the hips again
    return rig;
  }

  window.Wardrobe = { HATS, FIT, makeHat, fits, dress };
})();
