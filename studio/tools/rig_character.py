#!/usr/bin/env python3
"""Build a layered cutout rig for Pixel Rig Studio from a character folder.

  rig_character.py key   <image> <out.png> [--bg "#FF00FF"]    cut the background off
  rig_character.py grid  <image> <out.png>                     the image with a coordinate grid, for reading joints off
  rig_character.py prompts <folder>                            write the two image requests from character.json
  rig_character.py parts <folder>                              number the drawings on the parts sheet(s)
  rig_character.py hands <out.png> <folder> [<folder> ...]     lay the built hands out on one sheet, to be redrawn as fists
  rig_character.py fists <out.json> <drawn.png>                cut the redrawn sheet into fist_near.png / fist_far.png; then build again
  rig_character.py build <folder>                              fit the parts, check them, write rig.json + the studio bundle

Needs numpy, scipy and pillow. The folder holds character.json (see .claude/skills/rig-character/SKILL.md) and its images.
build writes review.png and report.json next to it, and studio/assets/rigs/<name>.js for the studio.
"""
import argparse
import base64
import io
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi
from scipy.signal import fftconvolve

ASSETS = Path(__file__).resolve().parent.parent / "assets" / "rigs"
PAD = 6


def die(msg):
    sys.exit(f"ERROR: {msg}")


def rgba(path):
    return np.array(Image.open(path).convert("RGBA"))


def hexrgb(s):
    s = s.lstrip("#")
    return np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], float)


# ---------------------------------------------------------------- background

def cut_background(im, bg=None, islands=True, tol=52):
    """Alpha from a flat background. Only background joined to the border, or enclosed patches of nearly the exact
    background color, are removed, so clothes of a similar color survive. Edge pixels are unmixed from the background."""
    rgb = im[..., :3].astype(float)
    if (im[..., 3] < 250).mean() > 0.05:
        return im
    edge = np.concatenate([rgb[:6].reshape(-1, 3), rgb[-6:].reshape(-1, 3), rgb[:, :6].reshape(-1, 3), rgb[:, -6:].reshape(-1, 3)])
    drawn = np.median(edge, 0)
    if bg is not None:  # the image model's green is rarely exactly the green asked for: check the hue, then use the drawn one
        a, b = bg - bg.mean(), drawn - drawn.mean()
        if (a @ b) / max(np.linalg.norm(a) * np.linalg.norm(b), 1e-6) < 0.85 or np.linalg.norm(b) < 60:
            die(f"the background is #{''.join(f'{int(v):02X}' for v in drawn)}, not the flat key color asked for: redraw the image")
    bg = drawn
    dist = np.sqrt(((rgb - bg) ** 2).sum(-1))
    lab, n = ndi.label(dist < tol)
    border = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    out = np.isin(lab, border[border > 0])
    if islands and n:
        idx = np.arange(1, n + 1)
        size, mean = ndi.sum(np.ones_like(dist), lab, idx), ndi.mean(dist, lab, idx)
        out |= np.isin(lab, idx[(size > 40) & (mean < tol * 0.35)])
    hi, lo = bg > 160, bg < 100
    keyed = hi.any() and lo.any() and (hi | lo).all()
    excess = lambda c: c[..., hi].min(-1) - c[..., lo].max(-1)  # how much of the key color is in a pixel
    if islands and keyed:  # inside a curl the key color is a little off: go by its hue, which nothing the character wears has
        out |= excess(rgb) > 110
    fg = ndi.binary_opening(~out, iterations=1)
    lab, n = ndi.label(fg)
    if n:
        size = ndi.sum(fg, lab, np.arange(1, n + 1))
        fg = np.isin(lab, np.nonzero(size > max(60, size.max() * 0.0006))[0] + 1)
    core = ndi.binary_erosion(fg, iterations=3)
    if not core.any():
        die("nothing left after cutting the background")
    near = ndi.distance_transform_edt(~core, return_distances=False, return_indices=True)
    solid = rgb[near[0], near[1]]
    band = ndi.binary_dilation(fg, iterations=1) & ~core
    axis = solid - bg
    a = np.clip(((rgb - bg) * axis).sum(-1) / np.maximum((axis ** 2).sum(-1), 1), 0, 1)
    alpha = np.where(core, 1.0, np.where(band, a, 0))
    # line art is darker than the fill behind it: keep it, only remove the background's share of the color
    un = np.where(alpha[..., None] > 0.05, (rgb - bg * (1 - alpha[..., None])) / np.maximum(alpha[..., None], 0.05), solid)
    keep = fg & (dist > 150)
    alpha = np.where(keep, 1.0, alpha)
    col = np.where(keep[..., None] | core[..., None], rgb, np.clip(un, 0, 255))
    # a saturated key color reflects into pale edges: clamp it there
    rim = ndi.binary_dilation(~fg, iterations=6) & fg
    if keyed:
        share = np.where(band, np.clip(excess(rgb) / excess(bg), 0, 0.95), 0)  # how much of an edge pixel is background
        alpha = np.minimum(alpha, 1 - share)
        mixed = band & (share > 0.04)
        for c in np.nonzero(lo)[0]:
            col[..., c] = np.where(mixed, ((rgb[..., c] - bg[c] * share) / (1 - share)).clip(0, 255), col[..., c])
        rim |= fg & (excess(col) > 50)
        cap = col[..., lo].max(-1) if hi.sum() == 1 else col[..., lo].mean(-1) + 40
        for c in np.nonzero(hi)[0]:
            col[..., c] = np.where(rim & (col[..., hi].min(-1) > cap), np.minimum(col[..., c], cap), col[..., c])
        # the outermost pixels: an outline mixed with green turns olive, and taking out too much of it turns white hair pink.
        # The other channels hardly hold any key color, so they tell how light the pixel is; the paint inside tells its hue.
        skin = ndi.binary_dilation(~fg, iterations=2) & band | mixed
        light = np.clip(col[..., lo].max(-1) / np.maximum(solid[..., lo].max(-1), 1), 0, 1.1)
        for c in range(3):
            want = solid[..., c] * light
            col[..., c] = np.where(skin if hi[c] else mixed, np.clip(col[..., c], want - 14, want + 14).clip(0, 255), col[..., c])
    return np.dstack([col, alpha * 255]).round().astype(np.uint8)


def bleed(im):
    """Give transparent pixels the color of the nearest opaque one, so filtering does not pull in a dark or colored rim."""
    a = im[..., 3]
    if not (a > 200).any():
        return im
    i = ndi.distance_transform_edt(a <= 200, return_distances=False, return_indices=True)
    out = im.copy()
    k = a < 8
    out[k, :3] = im[i[0], i[1]][k, :3]
    return out


def bbox(mask, pad=0):
    ys, xs = np.nonzero(mask)
    if not len(ys):
        return None
    h, w = mask.shape
    return max(0, xs.min() - pad), max(0, ys.min() - pad), min(w, xs.max() + 1 + pad), min(h, ys.max() + 1 + pad)


def polygon(polys, w, h):
    m = Image.new("L", (w * 2, h * 2))
    d = ImageDraw.Draw(m)
    for p in polys:
        d.polygon([(x * 2, y * 2) for x, y in p], fill=255)
    return np.array(m.resize((w, h), Image.BOX)).astype(float) / 255


def over(dst, src):
    """Composite float RGBA (0..1, straight alpha) src over dst."""
    sa, da = src[..., 3:], dst[..., 3:]
    a = sa + da * (1 - sa)
    c = np.where(a > 0, (src[..., :3] * sa + dst[..., :3] * da * (1 - sa)) / np.maximum(a, 1e-6), 0)
    return np.concatenate([c, a], -1)


# ---------------------------------------------------------------- parts sheet

def components(sheet, min_area=0.0006):
    """The separate drawings on a parts sheet, in reading order."""
    solid = ndi.binary_dilation(sheet[..., 3] > 60, iterations=2)
    lab, n = ndi.label(solid)
    area = ndi.sum(sheet[..., 3] > 60, lab, np.arange(1, n + 1))
    boxes = []
    for i in np.nonzero(area > min_area * lab.size)[0]:
        boxes.append((i + 1, bbox(lab == i + 1)))
    rows, boxes = [], sorted(boxes, key=lambda b: b[1][1])
    for b in boxes:
        for r in rows:  # same row: at least half of the smaller height is shared with the row so far
            top, bottom = min(o[1][1] for o in r), max(o[1][3] for o in r)
            if min(bottom, b[1][3]) - max(top, b[1][1]) > 0.5 * min(bottom - top, b[1][3] - b[1][1]):
                r.append(b)
                break
        else:
            rows.append([b])
    return lab, [b for r in rows for b in sorted(r, key=lambda b: b[1][0])]


def load_sheets(folder, spec):
    out = {}
    for name, s in spec.get("sheets", {}).items():
        im = cut_background(rgba(folder / s["image"]), hexrgb(s["bg"]) if s.get("bg") else None)
        out[name] = (im, *components(im))
    return out


def piece(sheets, src):
    """One drawing (or several joined) of a parts sheet as a cropped RGBA image."""
    im, lab, comps = sheets[src.get("sheet", next(iter(sheets)))]
    if "n" not in src:
        die("a part has no drawing number: run `parts`, look at parts_numbered.png and fill in from.n")
    nums = src["n"] if isinstance(src["n"], list) else [src["n"]]
    if not 1 <= min(nums) <= max(nums) <= len(comps):
        die(f"parts sheet has {len(comps)} drawings, asked for {nums}")
    m = np.isin(lab, [comps[n - 1][0] for n in nums])
    x0, y0, x1, y1 = bbox(m)
    p = im[y0:y1, x0:x1].copy()
    p[..., 3] = np.where(m[y0:y1, x0:x1], p[..., 3], 0)
    if src.get("flip"):
        p = p[:, ::-1]
    return p


def fit(part, base, scales, angles, at, reach, q=None):
    """Find where a drawing sits on the base figure: masked color matching, coarse to fine, tolerant of covered areas."""
    H, W = base.shape[:2]
    q = q or (5 if max(H, W) > 700 else 3)

    def small(im, k):
        im = Image.fromarray(im).convert("RGBa")
        return np.array(im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.BOX).convert("RGBA")).astype(float) / 255

    def chans(s):  # color where opaque plus a heavy alpha channel, so a part never likes empty background
        return np.dstack([s[..., :3] * s[..., 3:], s[..., 3:] * 1.4])

    B = small(base, 1 / q)
    I = chans(B)
    best = []
    for s in scales:
        for ang in angles:
            t = Image.fromarray(part)
            if ang:
                t = t.rotate(-ang, expand=True, resample=Image.BICUBIC)
            t = small(np.array(t), s / q)
            th, tw = t.shape[:2]
            if th >= B.shape[0] * 1.25 or tw >= B.shape[1] * 1.25 or min(th, tw) < 3:
                continue
            M, T = (t[..., 3] > 0.6).astype(float), chans(t)
            area = M.sum()
            if area < 6:
                continue
            py, px = th, tw
            Ip = np.pad(I, ((py, py), (px, px), (0, 0)))
            ssd = fftconvolve((Ip ** 2).sum(-1), M[::-1, ::-1], "valid") + (M[..., None] * T ** 2).sum()
            for c in range(4):
                ssd = ssd - 2 * fftconvolve(Ip[..., c], (M * T[..., c])[::-1, ::-1], "valid")
            cost = ssd / area
            yy, xx = np.mgrid[:cost.shape[0], :cost.shape[1]]
            cx, cy = (xx - px + tw / 2) * q, (yy - py + th / 2) * q
            if at is not None:
                cost = np.where(np.hypot(cx - at[0], cy - at[1]) < reach, cost, np.inf)
            for _ in range(4):
                k = np.unravel_index(np.argmin(cost), cost.shape)
                if not np.isfinite(cost[k]):
                    break
                y, x = k[0] - py, k[1] - px
                # robust score: share of the part that agrees with the picture there; covered areas simply do not count for it
                ys, xs = np.nonzero(M)
                Y, X = ys + y, xs + x
                ok = (Y >= 0) & (X >= 0) & (Y < B.shape[0]) & (X < B.shape[1])
                d = np.full(len(ys), 2.0)
                d[ok] = np.abs(I[Y[ok], X[ok]] - T[ys[ok], xs[ok]]).sum(-1)
                empty = np.zeros(len(ys), bool)
                empty[ok] = B[Y[ok], X[ok], 3] < 0.3
                empty[~ok] = True
                score = np.exp(-(d / 0.32) ** 2).mean() - 0.9 * empty.mean()
                best.append((score, s, ang, cx[k], cy[k]))
                cost[max(0, k[0] - 3):k[0] + 4, max(0, k[1] - 3):k[1] + 4] = np.inf
    if not best:
        return None
    return max(best)


def refine(part, base, s, ang, cx, cy, turns=(0,), span=0.03):
    """Fit again near a known place at a finer grid, on the piece of the base around it."""
    H, W = base.shape[:2]
    r = 0.5 * s * (np.hypot(*part.shape[:2]) if ang or len(turns) > 1 else max(part.shape[:2])) + 24
    x0, y0, x1, y1 = max(0, int(cx - r)), max(0, int(cy - r)), min(W, int(cx + r)), min(H, int(cy + r))
    q = 2 if r < 420 else 3
    f = fit(part, base[y0:y1, x0:x1], np.linspace(s * (1 - span), s * (1 + span), 7), [ang + d for d in turns], (cx - x0, cy - y0), 12, q)
    return f and (f[0], f[1], f[2], f[3] + x0, f[4] + y0)


def place(part, s, ang, cx, cy, W, H):
    """Draw a sheet part onto a full canvas."""
    t = Image.fromarray(bleed(part)).convert("RGBa")
    t = t.resize((max(1, round(t.width * s)), max(1, round(t.height * s))), Image.LANCZOS)
    if ang:
        t = t.rotate(-ang, expand=True, resample=Image.BICUBIC)
    c = Image.new("RGBa", (W, H))
    c.paste(t, (round(cx - t.width / 2), round(cy - t.height / 2)))
    return np.array(c.convert("RGBA"))


def align(parts, layers, base):
    """Bend every placed part a little so that its outline and lines fall on the base's (demons registration, coarse to
    fine). The sheet draws a face or a sleeve at a slightly other angle, which no scale and position can match. The bend
    is smooth, comes from where the part is visible, and carries on into its hidden areas."""
    H, W = base.shape[:2]
    draw = [i for i, p in enumerate(parts) if "from" in p and p.get("show") != "eyes" and p.get("own") != "sheet"]
    if not draw:
        return layers

    def small(im, q):
        im = Image.fromarray(im).convert("RGBa").resize((max(8, W // q), max(8, H // q)), Image.BOX)
        return np.array(im).astype(np.float32) / 255

    def bend(im, d, order=1):
        gy, gx = np.mgrid[:im.shape[0], :im.shape[1]].astype(np.float32)
        return np.dstack([ndi.map_coordinates(im[..., c], (gy + d[0], gx + d[1]), order=order, mode="constant") for c in range(im.shape[2])])

    move, was = {i: None for i in draw}, None
    for q, rounds in ((max(4, H // 128), 60), (max(2, H // 256), 50), (max(1, H // 512), 14)):
        B = small(base, q)
        L = [None if p.get("show") == "eyes" else small(im, q) for p, im in zip(parts, layers)]
        h, w = B.shape[:2]
        less = {i: 1 - np.array(Image.fromarray((polygon(p["minus"], W, H) * 255).astype(np.uint8)).resize((w, h), Image.BOX))[..., None] / np.float32(255)
                for i, p in enumerate(parts) if i in draw and p.get("minus")}
        for i in draw:
            move[i] = np.zeros((2, h, w), np.float32) if was is None else np.stack([
                np.array(Image.fromarray(m).resize((w, h), Image.BILINEAR)) * (h / was) for m in move[i]])
        was, limit = h, 0.035 * h
        box = {}
        for i, im in enumerate(L):
            if im is not None:
                x0, y0, x1, y1 = bbox(im[..., 3] > 0.02, int(limit) + 12) or (0, 0, w, h)
                box[i] = np.s_[y0:y1, x0:x1]
        for _ in range(rounds):
            stack, owner = np.zeros((h, w, 4), np.float32), np.full((h, w), -1)
            for i, im in enumerate(L):
                if im is None:
                    continue
                b = box[i]
                im = bend(im[b], move[i][(slice(None), *b)]) if i in move else im[b]
                if i in less:
                    im = im * less[i][b]
                stack[b] = im + stack[b] * (1 - im[..., 3:])
                owner[b][im[..., 3] > 0.5] = i
            diff = (B - stack) * (1, 1, 1, 1.4)
            gy, gx = np.gradient(ndi.gaussian_filter(stack, (0.7, 0.7, 0)), axis=(0, 1))
            low = (gy ** 2 + gx ** 2).sum(-1) + (diff ** 2).sum(-1) * 0.6 + 0.004
            force = np.stack([(diff * gy).sum(-1), (diff * gx).sum(-1)]) / low
            for i in draw:
                b = box[i]
                c = (slice(None), *b)
                mask = ndi.binary_dilation(owner[b] == i, iterations=2).astype(np.float32)
                if not mask.any():
                    continue
                share = ndi.gaussian_filter(mask, 4) + 0.03
                step = np.stack([ndi.gaussian_filter(f * mask, 4) / share for f in force[c]])
                move[i][c] = np.clip(np.stack([ndi.gaussian_filter(m, 1.3) for m in move[i][c] + step * 1.5]), -limit, limit)
    out = list(layers)
    for i, p in enumerate(parts):
        k = i if i in move else next((j for j in draw if parts[j]["id"] == "head"), None) if p.get("show") == "eyes" and "from" in p and not p.get("place") else None
        if k is None:
            continue
        d = np.stack([np.array(Image.fromarray(m).resize((W, H), Image.BICUBIC)) * (H / was) for m in move[k]])
        im = layers[i].astype(np.float32)
        a = im[..., 3:] / 255
        im = bend(np.dstack([im[..., :3] * a, im[..., 3:]]), d)
        a = im[..., 3:] / 255
        out[i] = bleed(np.dstack([np.where(a > 0.01, im[..., :3] / np.maximum(a, 0.01), 0), im[..., 3:]]).clip(0, 255).round().astype(np.uint8))
    return out


def keep_original(parts, layers, base):
    """Where a sheet part is the visible one, use the base drawing's own pixels: a sheet draws each part smaller and a
    little differently. Its paint stays where the part was covered, and near other parts' edges, where the two drawings
    do not line up exactly and a copied pixel could belong to the neighbour."""
    H, W = base.shape[:2]
    owner = np.full((H, W), -1)
    for i, (p, im) in enumerate(zip(parts, layers)):
        if p.get("show") != "eyes":
            owner[im[..., 3] > 128] = i
    B = base[..., :3].astype(float)
    soft = np.dstack([ndi.gaussian_filter(B[..., c], 3) for c in range(3)])
    out = []
    for i, (p, im) in enumerate(zip(parts, layers)):
        if "from" not in p or p.get("show") == "eyes" or p.get("own") == "sheet":
            out.append(im)
            continue
        mine = (owner == i) & (base[..., 3] > 250)
        inner = ndi.distance_transform_edt(mine)
        P = im[..., :3].astype(float)
        same = np.abs(np.dstack([ndi.gaussian_filter(P[..., c], 3) for c in range(3)]) - soft).mean(-1)
        w = np.clip((inner - 3) / 6, 0, 1) * np.clip((40 - same) / 16, 0, 1)
        whole = p["id"] == "head" or any(b.startswith("foot_") for b in p["bones"])
        if p.get("own", "base" if whole else "") == "base":  # a face or a shoe drawn twice must not be mixed: all of it from the base
            w = np.clip((inner - 1) / 2, 0, 1)
        w = ndi.gaussian_filter(w, 1.2) * mine
        new = im.copy()
        new[..., :3] = (P * (1 - w[..., None]) + B * w[..., None]).round()
        out.append(new)
    return follow_outline(parts, out, base)


def follow_outline(parts, layers, base):
    """In the bind pose the outline is the base's own: no part reaches over empty background, and slivers of the figure
    that no part covers go, with the base's pixels, to the part nearby whose color is closest."""
    H, W = base.shape[:2]
    reach = 0.03 * H
    room = ndi.maximum_filter(base[..., 3], 3)
    owner = np.full((H, W), -1)
    for i, (p, im) in enumerate(zip(parts, layers)):
        if "from" in p and p.get("own") != "sheet":
            im[..., 3] = np.minimum(im[..., 3], room)
        if p.get("show") != "eyes":
            owner[im[..., 3] > 128] = i
    free, best, near = (owner < 0) & (base[..., 3] > 8), np.full((H, W), np.inf), np.full((H, W), -1)
    for i, im in enumerate(layers):
        if not (owner == i).any():
            continue
        solid = (owner == i)[..., None] * im[..., :3].astype(float)
        share = ndi.uniform_filter((owner == i).astype(float), 5)
        mean = np.dstack([ndi.uniform_filter(solid[..., c], 5) for c in range(3)]) / np.maximum(share, 0.04)[..., None]
        d, (y, x) = ndi.distance_transform_edt(owner != i, return_indices=True)
        cost = np.where(free & (d <= reach), d * 12 + np.minimum(np.abs(mean[y, x] - base[..., :3]).mean(-1), 60), np.inf)
        near, best = np.where(cost < best, i, near), np.minimum(cost, best)
    for i, (p, im) in enumerate(zip(parts, layers)):
        k = near == i
        if "from" in p and p.get("own") != "sheet" and k.any():
            im[k] = base[k]
    return layers


# ---------------------------------------------------------------- skeleton

# A leg lands when cycle + phase is whole. Walk: hind foot, then the front foot on the same side a quarter cycle later.
LEGS = {
    "biped": ["near", "far"],
    "quadruped": [{"id": "bn", "bend": -1, "phase": {"walk": 0, "run": 0}}, {"id": "fn", "parent": "chest", "phase": {"walk": 0.75, "run": 0.5}},
                  {"id": "bf", "bend": -1, "phase": {"walk": 0.5, "run": 0.12}}, {"id": "ff", "parent": "chest", "phase": {"walk": 0.25, "run": 0.62}}],
    "floating": []
}


def skeleton(spec):
    """Turn the named joints into bones, limbs and chains."""
    J, bones, legs, arms, chains, wings = spec["joints"], [], [], [], [], []

    def need(*names):
        miss = [n for n in names if n not in J]
        if miss:
            die(f"character.json: joints missing: {', '.join(miss)}")

    def bone(i, parent, a, b, **kw):
        if np.hypot(b[0] - a[0], b[1] - a[1]) < 1:
            die(f"bone {i} has no length")
        bones.append({"id": i, "parent": parent, "a": list(a), "b": list(b), **kw})

    need("hips", "chest", "neck", "head")
    bone("hips", None, J["hips"], J["chest"])
    bone("chest", "hips", J["chest"], J["neck"])
    bone("head", "chest", J["neck"], J["head"])
    phase, plan = {"near": 0.0, "far": 0.5}, spec.get("plan", "biped")
    if plan not in LEGS:
        die(f"plan must be one of {', '.join(LEGS)}")
    for s in spec.get("arms", ["near", "far"] if plan == "biped" else []):
        s = s if isinstance(s, dict) else {"id": s}
        k = s["id"]
        need(f"shoulder_{k}", f"elbow_{k}", f"wrist_{k}")
        ids = [f"uarm_{k}", f"farm_{k}"]
        bone(ids[0], "chest", J[f"shoulder_{k}"], J[f"elbow_{k}"])
        bone(ids[1], ids[0], J[f"elbow_{k}"], J[f"wrist_{k}"])
        # arms swing against the leg on their own side
        arms.append({"id": k, "bones": ids, "phase": s.get("phase", phase.get(k, 0) + 0.5), **({"hold": True} if s.get("hold") else {})})
    for s in spec.get("legs", LEGS[plan]):
        s = s if isinstance(s, dict) else {"id": s}
        k = s["id"]
        need(f"hip_{k}", f"knee_{k}", f"ankle_{k}", f"heel_{k}", f"toe_{k}")
        ids = [f"thigh_{k}", f"shin_{k}", f"foot_{k}"]
        bone(ids[0], s.get("parent", "hips"), J[f"hip_{k}"], J[f"knee_{k}"])
        bone(ids[1], ids[0], J[f"knee_{k}"], J[f"ankle_{k}"])
        bone(ids[2], ids[1], J[f"ankle_{k}"], J[f"toe_{k}"])
        legs.append({"id": k, "bones": ids, "heel": J[f"heel_{k}"], "toe": J[f"toe_{k}"], "phase": s.get("phase", phase.get(k, 0)), "bend": s.get("bend", 1)})
    for c in spec.get("chains", []):
        pts, ids = c["points"], []
        if len(pts) < 2:
            die(f"chain {c['id']} needs at least two points")
        for i in range(len(pts) - 1):
            ids.append(f"{c['id']}_{i}")
            bone(ids[-1], ids[-2] if i else c.get("parent", "hips"), pts[i], pts[i + 1], **({"hang": c["hang"]} if c.get("hang") and not i else {}))
        chains.append({"bones": ids, **{k: v for k, v in c.items() if k in ("id", "kind", "lag", "offset", "blow")}})
    for w in spec.get("wings", []):
        pts, ids = w["points"], []
        for i in range(len(pts) - 1):
            ids.append(f"{w['id']}_{i}")
            bone(ids[-1], ids[-2] if i else w.get("parent", "chest"), pts[i], pts[i + 1])
        wings.append({"id": w["id"], "bones": ids, "side": w.get("side", 1)})
    known = {b["id"] for b in bones}
    for b in bones:
        if b["parent"] and b["parent"] not in known:
            die(f"bone {b['id']}: unknown parent {b['parent']}")
    return bones, legs, arms, chains, wings


# ---------------------------------------------------------------- hands

HAND_CELL, HAND_ZOOM = (134, 186), 3  # on a figure 1024 high

HAND_PROMPT = """Edit the attached image. It shows {n} separate lower arms on a flat green background, in 2 rows of {cols}. Redraw exactly the same image with one change only: every open hand becomes a loosely closed running fist. Each fist is relaxed and compact, about half as long as the open hand was, comes out of its own cuff in the same place and continues in the direction of the forearm. In the top row we see the back of the hand with the curled knuckles and the thumb resting on the side of the index finger, thumb on the right side. In the bottom row we see the thumb resting across the curled fingers, thumb on the left side. Keep each hand in its own art style, outline, skin color and shading. Keep every sleeve and cuff exactly the same: same position, same size, same colors. Keep the flat pure green #00FF00 background, the empty strip at the bottom, the same layout and the same aspect ratio. No text, no borders, no extra objects, no shadows on the background."""


def hands(out, folders):
    """The lower arms of built characters on one green sheet, near hands above far hands: one image request serves them all."""
    cells, tiles = [], []
    for c, folder in enumerate(folders):
        rig = json.loads((folder / "rig.json").read_text(encoding="utf-8"))
        text = (ASSETS / f"{rig['name']}.js").read_text(encoding="utf-8").split("] = ", 1)[1].rstrip(";\n")
        atlas = Image.open(io.BytesIO(base64.b64decode(json.loads(text)["atlas"].split(",")[1]))).convert("RGBA")
        q = rig["size"][1] / 1024
        w, h = round(HAND_CELL[0] * q), round(HAND_CELL[1] * q)
        for r, side in enumerate(("near", "far")):
            p = next((p for p in rig["parts"] if p["bones"][-1] == f"farm_{side}" and p.get("show") != "fist"), None)
            if not p:
                continue
            (x, y, pw, ph), (u, v), wrist = p["rect"], p["uv"], next(b["b"] for b in rig["bones"] if b["id"] == f"farm_{side}")
            arm = atlas.crop((u, v, u + pw, v + ph))
            cols = np.nonzero((np.array(arm)[max(0, int(wrist[1] - y - 20 * q)):, :, 3] > 100).any(0))[0]
            x0, y0 = int(x + (cols.min() + cols.max()) / 2 - w / 2), min(int(wrist[1] - 75 * q), int(y + ph - h + 22 * q))
            full = Image.new("RGBA", (w, h), (0, 255, 0, 255))
            full.alpha_composite(arm, (max(0, x - x0), max(0, y - y0)), (max(0, x0 - x), max(0, y0 - y)))
            cw, ch = HAND_CELL[0] * HAND_ZOOM, HAND_CELL[1] * HAND_ZOOM
            tiles.append((full.resize((cw, ch), Image.LANCZOS).convert("RGB"), (c * cw, r * ch)))
            cells.append({"folder": str(folder.resolve()), "side": side, "at": [c * cw, r * ch], "size": [cw, ch], "x0": x0, "y0": y0, "w": w, "h": h})
    if not cells:
        die("no arms with hands in these characters")
    high = 2 * HAND_CELL[1] * HAND_ZOOM + 130  # the image model signs the bottom right corner: keep it empty
    size = (max(len(folders) * HAND_CELL[0] * HAND_ZOOM, round(high * 0.75)), high)  # and it cannot draw a very narrow sheet
    sheet = Image.new("RGB", size, (0, 255, 0))
    for im, at in tiles:
        sheet.paste(im, at)
    sheet.save(out)
    out.with_suffix(".json").write_text(json.dumps({"size": size, "cells": cells}, indent=1), encoding="utf-8")
    out.with_suffix(".prompt.txt").write_text(HAND_PROMPT.format(n=len(cells), cols=len(folders)) + "\n", encoding="utf-8")
    print(f"attach {out} with {out.with_suffix('.prompt.txt')}; then: rig_character.py fists {out.with_suffix('.json')} <drawn.png>")


def fists(layout, drawn):
    """Put every redrawn hand back where it was: one full-size picture per arm, next to character.json."""
    L, im = json.loads(layout.read_text(encoding="utf-8")), rgba(drawn)
    kx, ky = im.shape[1] / L["size"][0], im.shape[0] / L["size"][1]
    if abs(kx / ky - 1) > 0.02:
        die(f"the drawing is {im.shape[1]}x{im.shape[0]}, another shape than the sheet {L['size'][0]}x{L['size'][1]}: ask again for the same aspect ratio")
    cut = Image.fromarray(bleed(cut_background(im, hexrgb("#00FF00"))))
    for c in L["cells"]:
        (x, y), (w, h), folder = c["at"], c["size"], Path(c["folder"])
        inset = 2 / kx  # the neighbour cell must not leak in
        tile = cut.resize((c["w"], c["h"]), Image.LANCZOS, box=((x + inset) * kx, (y + inset) * ky, (x + w - inset) * kx, (y + h - inset) * ky))
        W, H = json.loads((folder / "rig.json").read_text(encoding="utf-8"))["size"]
        full = Image.new("RGBA", (W, H))
        full.paste(tile, (c["x0"], c["y0"]))
        full.save(folder / f"fist_{c['side']}.png")
        print("wrote", folder / f"fist_{c['side']}.png")


def fist_layer(arm, fist, elbow, wrist):
    """The arm with its hand exchanged: the sleeve stays, the drawings change over inside the cuff."""
    H, W = arm.shape[:2]
    q = H / 1024
    yy, xx = np.mgrid[:H, :W]
    dx, dy = np.subtract(wrist, elbow) / np.hypot(*np.subtract(wrist, elbow))
    d = (xx - wrist[0]) * dx + (yy - wrist[1]) * dy
    A, F = arm / 255.0, fist / 255.0
    cuff = (np.abs(d + 34 * q) < 24 * q) & (A[..., 3] > 0.9) & (F[..., 3] > 0.9)  # the sheet shows only part of a wide sleeve
    if not cuff.any():
        return arm, (1.0, 0, 0)
    y, x = np.nonzero(cuff)
    best, seen, most = (9.0, 0, 0), A[y, x], range(-9, 10)
    for sy in most:
        for sx in most:
            there = F[np.clip(y - sy, 0, H - 1), np.clip(x - sx, 0, W - 1)]
            best = min(best, (float(np.abs(there - seen).mean()) + 1.5e-3 * np.hypot(sx, sy), sx, sy))
    F = np.roll(F, best[:0:-1], (0, 1))
    t = np.clip((d + 14 * q) / (9 * q), 0, 1)[..., None]
    t = t * t * (3 - 2 * t)
    # Skin and its outline have about as much green as red and blue together have on average: any more is background, seen between thumb
    # and fingers. Take that share out of the color and the opacity alike, or a dark green dot stays there.
    green = np.clip((F[..., 1] - F[..., [0, 2]].mean(-1) - 0.03) / 0.97, 0, 1)
    left = np.maximum(1 - green, 0.05)
    g = np.minimum((F[..., 1] - green) / left, np.maximum(F[..., 0], F[..., 2]) / left)
    F = np.clip(np.dstack([F[..., 0] / left, g, F[..., 2] / left, F[..., 3] * np.clip(1 - 1.5 * green, 0, 1)]), 0, 1)
    a = A[..., 3:] * (1 - t) + F[..., 3:] * t
    rgb = (A[..., :3] * A[..., 3:] * (1 - t) + F[..., :3] * F[..., 3:] * t) / np.maximum(a, 1e-6)
    return (np.dstack([rgb, a]) * 255).round().astype(np.uint8), best


# ---------------------------------------------------------------- build

def cut_part(p, base):
    """A part cut straight from the base drawing: `cut` outlines what is visible, `fill` what continues under other parts."""
    H, W = base.shape[:2]
    m = polygon(p["cut"], W, H)
    if p.get("minus"):
        m = m * (1 - polygon(p["minus"], W, H))
    out = base.copy()
    out[..., 3] = (base[..., 3] * m).round().astype(np.uint8)
    if p.get("fill"):
        f = polygon(p["fill"], W, H)
        solid = (out[..., 3] > 230)
        # take color from a little inside the cut, past the line art at its rim
        inner = ndi.binary_erosion(solid, iterations=5)
        inner = inner if inner.any() else solid
        i = ndi.distance_transform_edt(~inner, return_distances=False, return_indices=True)
        col = np.dstack([ndi.gaussian_filter(base[i[0], i[1], c].astype(float), 6) for c in range(3)])
        under = np.dstack([col, f * 255])
        out = (over(under / 255, out / 255.0) * 255).round().astype(np.uint8)
    return out


def pack(crops):
    """Shelf-pack the part images into one power-of-two-ish atlas."""
    order = sorted(range(len(crops)), key=lambda i: -crops[i].shape[0])
    width = max(1024, max(c.shape[1] for c in crops) + 2 * PAD)
    area = sum((c.shape[0] + PAD) * (c.shape[1] + PAD) for c in crops)
    while width * width < area * 1.1:
        width += 256
    x = y = PAD
    row, pos = 0, [None] * len(crops)
    for i in order:
        h, w = crops[i].shape[:2]
        if x + w + PAD > width:
            x, y, row = PAD, y + row + PAD, 0
        pos[i] = (x, y)
        x += w + PAD
        row = max(row, h)
    height = y + row + PAD
    sheet = np.zeros((height, width, 4), np.uint8)
    for c, (px, py) in zip(crops, pos):
        sheet[py:py + c.shape[0], px:px + c.shape[1]] = c
    return sheet, pos


def data_url(im):
    b = io.BytesIO()
    im.save(b, "WEBP", quality=93, method=6, exact=True)
    return "data:image/webp;base64," + base64.b64encode(b.getvalue()).decode()


def check_pattern(w, h, k=16):
    y, x = np.mgrid[:h, :w]
    v = np.where((x // k + y // k) % 2, 88, 112).astype(np.uint8)
    return Image.fromarray(np.dstack([v, v, np.minimum(v + 14, 255)]))


def build(folder):
    spec = json.loads((folder / "character.json").read_text(encoding="utf-8"))
    # art on a pale background needs a small bg_tol and islands off, or pale clothes are cut away with it
    base = cut_background(rgba(folder / spec["base"]), hexrgb(spec["bg"]) if spec.get("bg") else None, spec.get("bg_islands", True), spec.get("bg_tol", 52))
    if spec.get("crop"):
        x0, y0, x1, y1 = spec["crop"]
        base = base[y0:y1, x0:x1].copy()
    H, W = base.shape[:2]
    bones, legs, arms, chains, wings = skeleton(spec)
    hat = spec.get("hat")  # where a hat sits: {size, x, y, tilt}
    if (folder / "joints.json").exists():  # joints moved by hand in the studio (관절 편집 → 관절 위치 JSON)
        edit = json.loads((folder / "joints.json").read_text(encoding="utf-8"))
        moved, hat = edit.get("joints", {}), edit.get("hat", hat)
        if edit.get("name") != spec["name"]:
            die(f"joints.json belongs to {edit.get('name')}, not {spec['name']}")
        print(f"joints.json overrides: {', '.join([*moved, *('heel_' + k for k in edit.get('heels', {}))]) or 'nothing'}")
        for b in bones:
            if b["id"] in moved:
                b["a"], b["b"] = moved[b["id"]]["a"], moved[b["id"]]["b"]
        for leg in legs:
            leg["toe"] = next(b["b"] for b in bones if b["id"] == leg["bones"][2])
            leg["heel"] = edit.get("heels", {}).get(leg["id"], leg["heel"])
    for b in bones:
        for x, y in (b["a"], b["b"]):
            if not (-0.1 * W <= x <= 1.1 * W and -0.1 * H <= y <= 1.1 * H):
                die(f"bone {b['id']} lies outside the {W}x{H} drawing: {x},{y}")
    known = {b["id"]: b for b in bones}

    def around(p):
        """Where to look for a part: at its own bones. A skirt hangs far below its bone, so it is searched everywhere."""
        if p.get("at") or p.get("mode") == "skirt" or any(b not in known for b in p["bones"]):
            return p.get("at"), p.get("reach", 110)
        q = np.array([c for b in p["bones"] for c in (known[b]["a"], known[b]["b"])], float)
        lo, hi = q.min(0), q.max(0)
        return tuple((lo + hi) / 2), p.get("reach", max(0.05 * H, 0.12 * float((hi - lo).max())))

    sheets = load_sheets(folder, spec)
    layers, report, notes, placed = [], [], [], {}
    used = {(p["from"].get("sheet", next(iter(sheets), None)), n) for p in spec["parts"] if "from" in p for n in np.atleast_1d(p["from"].get("n", 0))}
    for name, (_, _, comps) in sheets.items():
        spare = [n for n in range(1, len(comps) + 1) if (name, n) not in used]
        if spare:
            notes.append(f"sheet {name}: drawings {spare} belong to no part, check the numbers")
    scale = spec.get("sheet_scale")
    todo = [p for p in spec["parts"] if "from" in p]
    if todo and not scale:  # every drawing on a sheet shares one scale: vote on it with the largest parts
        # start from the areas: the parts together cover the figure about 1.35 times
        votes, seen = [], [piece(sheets, p["from"]) for p in todo if p.get("show") != "eyes"]
        guess = np.sqrt(1.35 * (base[..., 3] > 128).sum() / sum((s[..., 3] > 128).sum() for s in seen))
        span = np.geomspace(guess * 0.6, guess * 1.7, 19)
        for p in sorted((p for p in todo if p.get("show") != "eyes"), key=lambda p: -piece(sheets, p["from"]).size)[:4]:
            r = fit(piece(sheets, p["from"]), base, span, [0], *around(p))
            if r:
                votes.append((r[1], max(r[0], 0.01)))
        votes.sort()
        w = np.cumsum([v[1] for v in votes])
        scale = votes[int(np.searchsorted(w, w[-1] / 2))][0]
        if not span[0] * 1.01 < scale < span[-1] * 0.99:
            notes.append(f"the sheet scale {scale:.2f} is at the end of the searched range: set sheet_scale (base pixels per sheet pixel)")
    for p in spec["parts"]:
        for b in p["bones"]:
            if b not in known:
                die(f"part {p['id']}: unknown bone {b}")

    def search(p, scale, span):
        # an arm hangs at another angle on the sheet more often than not
        turn, src = p.get("turn", [-12, -6, 0, 6, 12] if p["bones"][0].startswith("uarm_") else [0]), piece(sheets, p["from"])
        r = fit(src, base, np.linspace(scale * (1 - span), scale * (1 + span), 9), turn, *around(p))
        return r and (refine(src, base, *r[1:], (-4, -2, 0, 2, 4) if len(turn) > 1 else (0,)) or r)

    found = {p["id"]: search(p, scale, p.get("spread", 0.14)) for p in todo if not p.get("place") and p.get("show") != "eyes"}
    for p in todo:  # an arm half hidden by the body fits badly and comes out too small: give it the scale of the other arm
        first = p["bones"][0]
        limb = first.split("_")[0]
        pair = [q for q in todo if q["bones"][0].split("_")[0] == limb]
        if p["id"] not in found or limb not in ("uarm", "thigh") or len(pair) != 2:
            continue
        twin = pair[pair[0] is p]
        if twin.get("place") or found.get(twin["id"]):
            s, sure = (twin["place"][0], 9) if twin.get("place") else (found[twin["id"]][1], found[twin["id"]][0])
            mine = found[p["id"]]
            if not mine or (sure > mine[0] and abs(mine[1] / s - 1) > 0.06):
                found[p["id"]] = search(p, s, 0.05) or mine
    for p in spec["parts"]:
        row = {"id": p["id"]}
        if "from" in p:
            src = piece(sheets, p["from"])
            if p.get("place"):
                s, ang, cx, cy = p["place"]
                score = None
            elif p.get("show") == "eyes" and "head" in placed:  # the same head again: find it on the head already placed
                (s, ang, cx, cy), head = placed["head"]
                score, s, ang, cx, cy = refine(src, head, s, ang, cx, cy, span=0.06) or (0, s, ang, cx, cy)
            else:
                if p["id"] not in found:
                    found[p["id"]] = search(p, scale, p.get("spread", 0.14))
                if not found.get(p["id"]):
                    die(f"part {p['id']}: no place found; give \"at\": [x, y] or \"place\": [scale, angle, x, y]")
                score, s, ang, cx, cy = found[p["id"]]
            im = place(src, s, ang, cx, cy, W, H)
            placed[p["id"]] = ((s, ang, cx, cy), im)
            if p.get("cut"):  # what the sheet left out, taken from the base
                im = (over(im / 255.0, cut_part(p, base) / 255.0) * 255).round().astype(np.uint8)
            if p.get("show") == "eyes" and not p.get("box"):
                notes.append(f"{p['id']}: give \"box\": [x0, y0, x1, y1] around both eyes on the base, or the whole head changes at every blink")
            row.update(placed=[round(float(v), 3) for v in (s, ang, cx, cy)], match=None if score is None else round(float(score), 2))
        else:
            im = cut_part(p, base)
        if not (im[..., 3] > 20).any():
            die(f"part {p['id']} is empty")
        layers.append(im)
        report.append(row)

    # a bone must lie on the part it moves: catches swapped drawing numbers and misread joints
    by_id = {b["id"]: b for b in bones}
    for p, im in zip(spec["parts"], layers):
        if p.get("show") == "eyes":
            continue
        on = ndi.binary_dilation(im[..., 3] > 60, iterations=max(3, H // 120))
        for b in (by_id[i] for i in p["bones"]):
            pts = np.linspace(b["a"], b["b"], 24).round().astype(int)
            hit = np.mean([on[y, x] if 0 <= y < H and 0 <= x < W else False for x, y in pts])
            if hit < 0.5:
                notes.append(f"bone {b['id']} lies {1 - hit:.0%} outside part {p['id']}: wrong drawing number or joint")
    layers = align(spec["parts"], layers, base)
    for p, im in zip(spec["parts"], layers):  # shapes on the base: applied after the bend
        if "from" in p and p.get("minus"):  # what the drawing has too much of, such as a neck under the chin
            im[..., 3] = (im[..., 3] * (1 - polygon(p["minus"], W, H))).round().astype(np.uint8)
        if p.get("show") == "eyes" and p.get("box"):  # only the eyes change, or the whole head would shimmer at every blink
            x0, y0, x1, y1 = p["box"]
            soft = ndi.gaussian_filter(polygon([[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]], W, H), max(1.5, H / 400))
            im[..., 3] = (im[..., 3] * soft).round().astype(np.uint8)
    layers = keep_original(spec["parts"], layers, base)
    for p in list(spec["parts"]):  # a second drawing of the hand, shown while the character runs
        side = p["bones"][-1].removeprefix("farm_")
        if p["bones"][-1].startswith("farm_") and (folder / f"fist_{side}.png").exists():
            i, b = spec["parts"].index(p), by_id[p["bones"][-1]]
            im, (err, sx, sy) = fist_layer(layers[i], rgba(folder / f"fist_{side}.png"), b["a"], b["b"])
            if err > 0.09:
                notes.append(f"fist_{side}.png: its cuff does not match the arm ({err:.2f}), check review.png")
            p["show"] = "open"
            spec["parts"].insert(i + 1, {"id": p["id"], "bones": p["bones"], "show": "fist"})
            layers.insert(i + 1, im)
            report.insert(i + 1, {"id": p["id"], "fist": {"cuff_error": round(err, 3), "moved": [sx, sy]}})

    # restack in the bind pose and compare with the base drawing
    stack = np.zeros((H, W, 4))
    for p, im in zip(spec["parts"], layers):
        if p.get("show") not in ("eyes", "fist"):
            stack = over(stack, im / 255.0)
    B = base / 255.0
    fa, sa = B[..., 3], stack[..., 3]
    diff = np.abs(stack[..., :3] * sa[..., None] - B[..., :3] * fa[..., None]).mean(-1) + np.abs(sa - fa) * 0.5
    body = fa > 0.5
    missing, extra = float((body & (sa < 0.5)).sum() / body.sum()), float(((fa < 0.5) & (sa > 0.5)).sum() / body.sum())
    changed = float((ndi.uniform_filter(diff, 5) > 0.16)[body].mean())

    crops, rects = [], []
    for im in layers:
        x0, y0, x1, y1 = bbox(im[..., 3] > 6, 3)
        crops.append(bleed(im[y0:y1, x0:x1]))
        rects.append([int(x0), int(y0), int(x1 - x0), int(y1 - y0)])
    atlas, pos = pack(crops)
    parts = []
    for p, r, xy in zip(spec["parts"], rects, pos):
        parts.append({"id": p["id"], "bones": p["bones"], "rect": r, "uv": list(xy), **{k: p[k] for k in ("mode", "follow", "from_y", "shade", "show") if k in p}})
        if "from_y" in p:
            parts[-1]["from"] = p["from_y"]
            del parts[-1]["from_y"]
    ys = np.nonzero(body.any(1))[0]
    head = next(b for b in bones if b["id"] == "head")
    rig = {"version": 1, "name": spec["name"], "title": spec.get("title", spec["name"]), "plan": spec.get("plan", "biped"), "mood": spec.get("mood", "calm"), "hat": hat, "size": [W, H],
           "ground": int(ys.max()), "face": spec.get("face", [int(head["b"][0] - 0.16 * H), int(head["b"][1]), int(0.32 * H)]),
           "notes": spec.get("analysis", {}), "bones": bones, "legs": legs, "arms": arms, "chains": chains, "wings": wings,
           "parts": parts, "atlas": [int(atlas.shape[1]), int(atlas.shape[0])]}
    (folder / "rig.json").write_text(json.dumps(rig, ensure_ascii=False, indent=1), encoding="utf-8")
    src = Image.open(folder / spec["source"]).convert("RGB") if spec.get("source") else None
    if src:
        src.thumbnail((900, 900), Image.LANCZOS)
    ASSETS.mkdir(parents=True, exist_ok=True)
    bundle = {"rig": rig, "atlas": data_url(Image.fromarray(atlas)), "source": data_url(src) if src else None}
    out = ASSETS / f"{spec['name']}.js"
    out.write_text(f"(window.RIGS = window.RIGS || {{}})[{json.dumps(spec['name'])}] = {json.dumps(bundle, ensure_ascii=False)};\n", encoding="utf-8")
    index = []
    for f in sorted(ASSETS.glob("*.js")):
        if f.stem != "index":
            r = json.loads(f.read_text(encoding="utf-8").split("] = ", 1)[1].rstrip(";\n"))["rig"]
            index.append({"name": f.stem, "title": r["title"], "plan": r["plan"]})
    (ASSETS / "index.js").write_text(f"window.RIG_LIST = {json.dumps(index, ensure_ascii=False)};\n", encoding="utf-8")

    review(folder, spec, base, stack, diff, layers, bones)
    rep = {"name": spec["name"], "size": [W, H], "sheet_scale": None if not scale else round(float(scale), 3),
           "restack": {"missing": round(missing, 4), "extra": round(extra, 4), "changed": round(changed, 4)}, "parts": report}
    weak = [r["id"] for r in report if r.get("match") is not None and r["match"] < 0.5]
    rep["warnings"] = notes + ([f"weak match: {', '.join(weak)}"] if weak else []) + ([f"{missing:.1%} of the figure is covered by no part"] if missing > 0.02 else []) \
        + ([f"{extra:.1%} sticks out of the figure"] if extra > 0.03 else []) + ([f"{changed:.0%} of the figure looks different after restacking"] if changed > 0.2 else [])
    (folder / "report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    print(f"studio bundle: {out}  ({out.stat().st_size / 1e6:.1f} MB)\nlook at: {folder / 'review.png'}")


def review(folder, spec, base, stack, diff, layers, bones):
    """One picture to judge the rig by: base, restacked parts, difference, skeleton, then every part on its own."""
    H, W = base.shape[:2]
    k = 560 / H
    size = (round(W * k), 560)

    def cell(im, label):
        c = check_pattern(*size)
        c.paste(im.resize(size, Image.LANCZOS), (0, 0), im.resize(size, Image.LANCZOS))
        ImageDraw.Draw(c).text((6, 4), label, fill=(255, 255, 255))
        return c

    st = Image.fromarray((np.clip(stack, 0, 1) * 255).astype(np.uint8))
    sk = Image.fromarray(base).copy()
    d = ImageDraw.Draw(sk)
    for b in bones:
        c = {"t": (255, 170, 0), "s": (255, 170, 0), "f": (255, 90, 90), "u": (0, 200, 255)}.get(b["id"][0], (120, 255, 120))
        d.line([tuple(b["a"]), tuple(b["b"])], fill=(0, 0, 0), width=9)
        d.line([tuple(b["a"]), tuple(b["b"])], fill=c, width=5)
        d.ellipse([b["a"][0] - 7, b["a"][1] - 7, b["a"][0] + 7, b["a"][1] + 7], fill=(255, 255, 255), outline=(0, 0, 0))
    heat = np.dstack([np.clip(diff * 2.5, 0, 1) * 255, np.zeros_like(diff), 60 * (base[..., 3] > 128), np.full_like(diff, 255)]).astype(np.uint8)
    cells = [cell(Image.fromarray(base), "base"), cell(st, "restacked"), cell(Image.fromarray(heat), "difference"), cell(sk, "skeleton")]
    cells += [cell(Image.fromarray(im), p["id"] + (" (fist)" if p.get("show") == "fist" else "")) for p, im in zip(spec["parts"], layers)]
    cols = min(len(cells), max(4, 2200 // (size[0] + 6)))
    rows = -(-len(cells) // cols)
    out = Image.new("RGB", (cols * (size[0] + 6), rows * 566), (20, 22, 30))
    for i, c in enumerate(cells):
        out.paste(c, (i % cols * (size[0] + 6), i // cols * 566))
    out.save(folder / "review.png")


COLOR = {"#00FF00": "pure green #00FF00", "#FF00FF": "pure magenta #FF00FF", "#0000FF": "pure blue #0000FF"}


def prompts(folder):
    """Write base.prompt.txt (redraw in a neutral pose) and parts.prompt.txt (every part on its own, hidden areas painted)."""
    spec = json.loads((folder / "character.json").read_text(encoding="utf-8"))
    d, bg = spec["draw"], COLOR.get(spec.get("bg", "#00FF00").upper(), spec.get("bg"))
    flat = f"Background: one flat solid {bg} everywhere, with no shadow, no ground line, no gradient, no texture, no frame and no text."
    base = f"""Redraw the character from the attached concept art as ONE single full-body figure in a neutral pose for 2D cutout animation. This is the same character: keep the face, hair, colors, outfit, body proportions, line art and shading style of the attached art exactly. Subject: {d['subject']}.
View: body and face turned three-quarter toward the viewer's right, looking right.
Pose: standing upright and relaxed. Legs straight and slightly apart, both feet flat on the same level, background visible between the two legs all the way up to the clothing. {d.get('arms', 'Both arms hang straight down, held about 25 degrees away from the body, so background is visible between each arm and the torso from the armpit to the hand; hands open, relaxed and empty.')}
{' '.join(d.get('features', []))}
{('Leave out: ' + d['leave_out'] + '.') if d.get('leave_out') else ''} Eyes open, calm closed mouth.
The whole figure is inside the image, about 88 percent of its height, with background on every side. Draw only this one figure, once. {flat} Square image."""
    drawn = [p for p in spec["parts"] if p.get("draw")]
    lines = "\n".join(f"{i}. {p['draw']}" for i, p in enumerate(drawn, 1))
    parts = f"""The attached image is a finished character. Take it apart into separate cutout pieces for 2D skeletal animation, like a paper puppet kit laid out on a table. Draw exactly these {len(drawn)} separate pieces, each once, in this order from left to right and top to bottom:
{lines}
Rules: every piece keeps the same angle, colors, line art, shading and relative size as in the attached image, as if it was cut out of it and moved. Do not turn, mirror, restyle or redesign anything. Every piece is complete: paint the areas that were hidden behind other pieces, and give each limb a rounded end that reaches well past the joint, so the pieces overlap when put back together. No piece includes any part of another piece. Pieces never touch or overlap each other; leave a wide gap of background between them. Use the whole image so the pieces are as large as possible. Do not draw the assembled character. No labels, numbers, lines or arrows. {flat} Square image."""
    for name, text in (("base", base), ("parts", parts)):
        text = "\n".join(" ".join(line.split()) for line in text.splitlines() if line.strip())
        (folder / f"{name}.prompt.txt").write_text(text + "\n", encoding="utf-8")
        print(folder / f"{name}.prompt.txt", f"({len(text)} characters)")


def number_parts(folder):
    spec = json.loads((folder / "character.json").read_text(encoding="utf-8"))
    for name, (im, lab, comps) in load_sheets(folder, spec).items():
        o = check_pattern(im.shape[1], im.shape[0])
        o.paste(Image.fromarray(im), (0, 0), Image.fromarray(im))
        d = ImageDraw.Draw(o)
        for i, (_, (x0, y0, x1, y1)) in enumerate(comps, 1):
            d.rectangle([x0, y0, x1, y1], outline=(255, 230, 0), width=2)
            d.rectangle([x0, y0, x0 + 26, y0 + 18], fill=(0, 0, 0))
            d.text((x0 + 5, y0 + 3), str(i), fill=(255, 230, 0))
            print(name, i, [int(v) for v in (x0, y0, x1, y1)])
        out = folder / f"{name}_numbered.png"
        o.save(out)
        print("look at:", out)


def grid(src, out, step=50):
    im = Image.open(src).convert("RGBA")
    k = max(1, round(1500 / max(im.size)))
    b = check_pattern(im.width * k, im.height * k)
    big = im.resize(b.size, Image.LANCZOS)
    b.paste(big, (0, 0), big)
    d = ImageDraw.Draw(b)
    for v in range(0, max(im.size), step):
        c = (255, 60, 60) if v % (step * 4) == 0 else (0, 190, 90)
        d.line([(v * k, 0), (v * k, b.height)], fill=c)
        d.line([(0, v * k), (b.width, v * k)], fill=c)
        for xy in ((v * k + 2, 1), (2, v * k + 1)):
            d.rectangle([xy[0] - 1, xy[1], xy[0] + 22, xy[1] + 11], fill=(0, 0, 0))
            d.text(xy, str(v), fill=(255, 255, 255))
    b.save(out)
    print("look at:", out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("key"); p.add_argument("image", type=Path); p.add_argument("out", type=Path); p.add_argument("--bg")
    p = sub.add_parser("grid"); p.add_argument("image", type=Path); p.add_argument("out", type=Path)
    p = sub.add_parser("prompts"); p.add_argument("folder", type=Path)
    p = sub.add_parser("parts"); p.add_argument("folder", type=Path)
    p = sub.add_parser("hands"); p.add_argument("out", type=Path); p.add_argument("folders", type=Path, nargs="+")
    p = sub.add_parser("fists"); p.add_argument("layout", type=Path); p.add_argument("drawn", type=Path)
    p = sub.add_parser("build"); p.add_argument("folder", type=Path)
    a = ap.parse_args()
    if a.cmd == "key":
        Image.fromarray(cut_background(rgba(a.image), hexrgb(a.bg) if a.bg else None)).save(a.out)
        print("look at:", a.out)
    elif a.cmd == "grid":
        grid(a.image, a.out)
    elif a.cmd == "prompts":
        prompts(a.folder)
    elif a.cmd == "parts":
        number_parts(a.folder)
    elif a.cmd == "hands":
        hands(a.out, a.folders)
    elif a.cmd == "fists":
        fists(a.layout, a.drawn)
    else:
        build(a.folder)


if __name__ == "__main__":
    main()
