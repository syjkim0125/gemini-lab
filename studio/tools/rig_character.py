#!/usr/bin/env python3
"""Build a layered cutout rig for Pixel Rig Studio from a character folder.

  rig_character.py key   <image> <out.png> [--bg "#FF00FF"]    cut the background off
  rig_character.py grid  <image> <out.png>                     the image with a coordinate grid, for reading joints off
  rig_character.py prompts <folder>                            write the two image requests from character.json
  rig_character.py parts <folder>                              number the drawings on the parts sheet(s)
  rig_character.py hands <out.png> <folder> [<folder> ...]     lay the built hands out on one sheet, to be redrawn as fists
  rig_character.py shoes <out.png> <folder> [<folder> ...]     lay the built feet out on one sheet, to be redrawn pointing the way they walk
  rig_character.py fists <out.json> <drawn.png>                cut a redrawn sheet into fist_near.png, shoe_near.png ...; then build again
  rig_character.py faces <out.png> <folder>                    lay the built face out four times, to be redrawn without eyes and with other mouths
  rig_character.py face  <folder> <drawn.png>                  take the redrawn sheet in as faces.png; then build again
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
        cost = np.where(free & (d <= reach), d * 12 + np.minimum(np.abs(mean[y, x] - base[..., :3]).mean(-1) * 2.5, 200), np.inf)
        near, best = np.where(cost < best, i, near), np.minimum(cost, best)
    for i, (p, im) in enumerate(zip(parts, layers)):
        k = near == i
        if "from" in p and p.get("own") != "sheet" and k.any():
            im[k] = base[k]
    return layers


def join_neck(parts, layers, base, bones):
    """The head comes with a piece of neck that ends in a straight cut: a line across the throat, which looks like a head
    set on top. The trunk gets the base's own pixels around that cut, and the head fades out above it."""
    head = next((i for i, p in enumerate(parts) if p["bones"] == ["head"] and "from" in p and not p.get("show")), None)
    trunk = next((i for i, p in enumerate(parts) if {"hips", "chest"} <= set(p["bones"])), None)
    if head is None or trunk is None or trunk > head or parts[head].get("minus"):  # with minus the neck was already taken off by hand
        return
    H, W = base.shape[:2]
    top, body, k = layers[head], layers[trunk], H / 1024
    solid, x0, y0 = top[..., 3] > 128, int(bones["head"]["a"][0]), int(bones["head"]["a"][1])
    low = {}
    for step in (1, -1):  # along the cut, as far as the neck goes
        x, last = x0, None
        while abs(x - x0) < 0.05 * H:
            ys = np.nonzero(solid[y0 - round(30 * k):y0 + round(30 * k), x])[0]
            if not len(ys):
                break
            y = y0 - round(30 * k) + int(ys.max())
            if last is not None and abs(y - last) > 3 * k or body[min(H - 1, y + round(4 * k)), x, 3] < 250 or body[y - round(8 * k), x, 3] < 250:
                break
            low[x], last, x = y, y, x + step
    fade = float(parts[head].get("neck_fade", 11)) * k
    if not low:
        return
    seen = np.zeros((H, W), bool)  # the inside of the collar beside the neck, which a sheet often draws in another color
    seen[round(min(low.values()) - 30 * k):round(max(low.values()) + 5 * k), round(x0 - 0.06 * H):round(x0 + 0.06 * H)] = True
    seen &= (ndi.distance_transform_edt(top[..., 3] < 20) > 4 * k) & (base[..., 3] > 250) & (body[..., 3] > 250)  # not the outline of hair in front
    seen = ndi.binary_opening(seen, np.ones((3, 3)), iterations=max(1, round(2 * k)))
    soft = (ndi.gaussian_filter(seen.astype(float), 2.5 * k) * seen)[..., None]
    body[..., :3] = (body[..., :3] * (1 - soft) + base[..., :3] * soft).round()
    for x, y in low.items():
        a, b = round(y - fade - 4 * k), round(y + 16 * k)
        rows = np.arange(a, b)
        ok = (base[rows, x, 3] > 250) & (body[rows, x, 3] > 250)
        w = (np.clip((y + 16 * k - rows) / (14 * k), 0, 1) * ok)[:, None]  # the two drawings may differ in shade: no hard border
        body[rows, x, :3] = (body[rows, x, :3] * (1 - w) + base[rows, x, :3] * w).round()
        t = np.clip((y - 3 * k - np.arange(a, H)) / fade, 0, 1)
        top[a:, x, 3] = (top[a:, x, 3] * np.where(np.arange(a, H) < b, t * t * (3 - 2 * t), 1)).round()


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

HAND_PROMPT = """Edit the attached image. It shows {n} separate lower arms on a flat green background, in 2 rows of {cols}. Redraw exactly the same image with one change only: every open hand becomes a loosely closed running fist. Each fist is relaxed and compact, about half as long as the open hand was, comes out of its own cuff in the same place and continues in the direction of the forearm. In the top row we see the back of the hand with the curled knuckles and the thumb resting on the side of the index finger, thumb on the right side. In the bottom row we see the other side of the fist, the palm side: the four curled fingers with their fingertips tucked into the palm face us, and the thumb is on the RIGHT side, lying along the index finger; the back of the hand is not visible. The fists are closed, with no gap between thumb and fingers. Keep each hand in its own art style, outline, skin color and shading. Keep every sleeve and cuff exactly the same: same position, same size, same colors. Keep the flat pure green #00FF00 background, the empty strip at the bottom, the same layout and the same aspect ratio. No text, no borders, no extra objects, no shadows on the background."""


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


SHOE_CELL, SHOE_ZOOM = (200, 215), 2

SHOE_PROMPT = """Edit the attached image. It shows {n} separate lower legs with shoes on a flat green background, in {rows} rows of {cols}. Each neighbouring pair is the two feet of one character. Redraw exactly the same image with one change only: turn every foot so that the shoe points to the RIGHT of the picture, in the direction the character walks. All {n} shoes point the same way: a three-quarter side view from the front left, like a sneaker in a shop catalogue, with the heel at the left, the toe cap at the right and a little nearer to us, the long side of the shoe and the whole length of the sole visible. No shoe points toward the viewer. The soles stand flat on the same level as before. The heel stays where it was, the toe reaches further to the right, without leaving its own cell. Keep each shoe's own design, colors, laces, buckle, sole, size, art style, outline and shading. Keep the leg, the sock and the ankle above the shoe exactly the same: same position, same width, same colors. Keep the flat pure green #00FF00 background, the empty strip at the bottom, the same layout and the same aspect ratio. No text, no borders, no extra objects, no shadows on the background."""


def shoes(out, folders):
    """The feet of built characters on one green sheet, so that both point the way the character walks. Standing figures are drawn with their
    toes apart, and a near foot that points at the viewer looks wrong as soon as the character moves sideways."""
    cells, tiles, cols = [], [], 4
    for folder in folders:
        rig = json.loads((folder / "rig.json").read_text(encoding="utf-8"))
        text = (ASSETS / f"{rig['name']}.js").read_text(encoding="utf-8").split("] = ", 1)[1].rstrip(";\n")
        atlas = Image.open(io.BytesIO(base64.b64decode(json.loads(text)["atlas"].split(",")[1]))).convert("RGBA")
        q = rig["size"][1] / 1024
        w, h = round(SHOE_CELL[0] * q), round(SHOE_CELL[1] * q)
        for leg in rig["legs"]:
            p = next(p for p in rig["parts"] if p["bones"][-1] == leg["bones"][2] and p.get("show") != "step")
            (x, y, pw, ph), (u, v) = p["rect"], p["uv"]
            x0, y0 = int(leg["heel"][0] - 32 * q), int(y + ph - h + 14 * q)
            full = Image.new("RGBA", (w, h), (0, 255, 0, 255))
            full.alpha_composite(atlas.crop((u, v, u + pw, v + ph)), (max(0, x - x0), max(0, y - y0)), (max(0, x0 - x), max(0, y0 - y)))
            cw, ch = SHOE_CELL[0] * SHOE_ZOOM, SHOE_CELL[1] * SHOE_ZOOM
            at = [len(cells) % cols * cw, len(cells) // cols * ch]
            tiles.append((full.resize((cw, ch), Image.LANCZOS).convert("RGB"), at))
            cells.append({"folder": str(folder.resolve()), "side": leg["id"], "file": f"shoe_{leg['id']}.png", "at": at, "size": [cw, ch], "x0": x0, "y0": y0, "w": w, "h": h})
    rows = -(-len(cells) // cols)
    wide = cols * SHOE_CELL[0] * SHOE_ZOOM
    size = (wide, max(wide, rows * SHOE_CELL[1] * SHOE_ZOOM + 130))  # the image model signs the bottom right corner: keep it empty
    sheet = Image.new("RGB", size, (0, 255, 0))
    for im, at in tiles:
        sheet.paste(im, tuple(at))
    sheet.save(out)
    out.with_suffix(".json").write_text(json.dumps({"size": size, "cells": cells}, indent=1), encoding="utf-8")
    out.with_suffix(".prompt.txt").write_text(SHOE_PROMPT.format(n=len(cells), cols=cols, rows=rows) + "\n", encoding="utf-8")
    print(f"attach {out} with {out.with_suffix('.prompt.txt')}; then: rig_character.py fists {out.with_suffix('.json')} <drawn.png>")


def unpale(im, x0, y0, x1, y1):
    """The same mark on a small area of skin, where its outline cannot be told from the fingers: white takes away the difference between red
    and blue, so each pixel in the box shows by itself how much white to take off to be as warm as the skin above the box."""
    H = im.shape[0]
    warm = im[..., 0].astype(float) - im[..., 2]
    above = np.s_[max(0, y0 - (y1 - y0) // 2):y0, x0:x1]
    skin = np.percentile(warm[above][im[above][..., 3] > 250], 80)
    box = np.zeros(warm.shape)
    box[y0:y1, x0:x1] = 1
    w = np.clip(1 - warm / skin, 0, 0.45) * box
    solid = (im[..., 3] > 200).astype(float)
    w = ndi.gaussian_filter(w * solid, 1.5 * H / 1024) / np.maximum(ndi.gaussian_filter(solid, 1.5 * H / 1024), 0.2)
    im[..., :3] = np.clip((im[..., :3] - 255 * w[..., None]) / (1 - w[..., None]), 0, 255).round()


def unspill(im):
    """Edges and thin laces keep a green tinge of the background: give them no more green than the solid paint around them has."""
    C, solid = im[..., :3].astype(float), ndi.distance_transform_edt(im[..., 3] > 250)
    other = C[..., [0, 2]].mean(-1) + 8
    share = (C[..., 1] + 8) / other
    inner = (solid > 4) & (share < 1.6)
    around = ndi.gaussian_filter(np.where(inner, share, 0), 9) / np.maximum(ndi.gaussian_filter(inner.astype(float), 9), 1e-3)
    far = ndi.gaussian_filter(inner.astype(float), 9) < 0.02
    most = np.where(far, 1.04, around) * 1.04
    k = np.clip((6.5 - solid) / 2.5, 0, 1) * (im[..., 3] > 0)
    out = im.copy()
    out[..., 1] = np.clip(C[..., 1] - np.maximum(C[..., 1] - (most * other - 8), 0) * k, 0, 255).round()
    return out


def fists(layout, drawn):
    """Put every redrawn hand or shoe back where it was: one full-size picture per limb, next to character.json."""
    L, im = json.loads(layout.read_text(encoding="utf-8")), rgba(drawn)
    kx, ky = im.shape[1] / L["size"][0], im.shape[0] / L["size"][1]
    if abs(kx / ky - 1) > 0.02:
        die(f"the drawing is {im.shape[1]}x{im.shape[0]}, another shape than the sheet {L['size'][0]}x{L['size'][1]}: ask again for the same aspect ratio")
    cut = Image.fromarray(bleed(cut_background(im, hexrgb("#00FF00"))))
    cut = Image.fromarray(unspill(np.array(cut)))
    for c in L["cells"]:
        (x, y), (w, h), folder = c["at"], c["size"], Path(c["folder"])
        inset = 2 / kx  # the neighbour cell must not leak in
        tile = cut.resize((c["w"], c["h"]), Image.LANCZOS, box=((x + inset) * kx, (y + inset) * ky, (x + w - inset) * kx, (y + h - inset) * ky))
        W, H = json.loads((folder / "rig.json").read_text(encoding="utf-8"))["size"]
        full = Image.new("RGBA", (W, H))
        full.paste(tile, (c["x0"], c["y0"]))
        file = folder / c.get("file", f"fist_{c['side']}.png")
        full.save(file)
        print("wrote", file)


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
    solid = ndi.binary_opening(F[..., 3] > 0.5, iterations=1)
    gap, n = ndi.label(ndi.binary_fill_holes(solid) & (F[..., 3] < 0.97) & (d > -10 * q))  # a fist is closed: the inside of the hand shows behind the thumb
    for k in range(1, n + 1):
        hole = gap == k
        if 6 < hole.sum() < 700 * q * q:
            near = ndi.binary_dilation(hole, iterations=max(2, round(7 * q))) & (F[..., 3] > 0.97)
            skin = near & (F[..., :3].sum(-1) >= np.median(F[near][:, :3].sum(-1)))
            under = np.median(F[skin][:, :3], 0) * (0.84, 0.72, 0.70)
            alpha = F[..., 3:][hole]
            F[hole] = np.hstack([F[hole][:, :3] * alpha + under * (1 - alpha), np.ones((hole.sum(), 1))])
    a = A[..., 3:] * (1 - t) + F[..., 3:] * t
    rgb = (A[..., :3] * A[..., 3:] * (1 - t) + F[..., :3] * F[..., 3:] * t) / np.maximum(a, 1e-6)
    return (np.dstack([rgb, a]) * 255).round().astype(np.uint8), best


def shoe_layer(leg, shoe):
    """The leg with its shoe exchanged, the sole at the same height, and where the heel and the toe of the new sole are."""
    H, W = leg.shape[:2]
    q = H / 1024
    A, F = leg / 255.0, shoe / 255.0
    top = np.nonzero((F[..., 3] > 0.9).any(1))[0][0]
    yy, xx = np.mgrid[:H, :W]
    band = (yy > top + 4 * q) & (yy < top + 44 * q) & (A[..., 3] > 0.9) & (F[..., 3] > 0.9)
    y, x = np.nonzero(band)
    best, seen = (9.0, 0, 0), A[y, x]
    for sy in range(-8, 9):
        for sx in range(-10, 11):
            there = F[np.clip(y - sy, 0, H - 1), np.clip(x - sx, 0, W - 1)]
            best = min(best, (float(np.abs(there - seen).mean()) + 1e-3 * np.hypot(sx, sy), sx, sy))
    lowest = lambda im: np.nonzero((im[..., 3] > 0.5).any(1))[0][-1]
    F = np.roll(F, (best[2], best[1]), (0, 1))
    drop = lowest(A) - lowest(F)  # the floor stays where it was: what is missing comes off or onto the leg under the knee
    F = np.roll(F, drop, 0)
    at = top + best[2] + drop
    # The drawn leg is a few pixels wider or narrower than ours: stretch its rows to our width at the seam, less and less down to the shoe.
    low, high, middle = at + 2 * q, at + 20 * q, int(x.mean())
    first, last = int(at), min(int(at + 56 * q), H)
    def sides(im):
        gone = [np.nonzero(line < 0.5)[0] for line in im[first:last, :, 3]]
        edge = np.array([(g[g < middle].max(initial=-1) + 0.5, g[g > middle].min(initial=W) - 0.5) for g in gone])
        return ndi.gaussian_filter1d(ndi.median_filter(edge, (7, 1)), 2, axis=0)
    flat = F.copy()
    ours, theirs = sides(A), sides(flat)
    for row in range(first, last):
        k = int(np.clip(row, low, high)) - first
        (al, ar), (bl, br), (l, r) = ours[k], theirs[k], theirs[row - first]
        w = np.clip((at + 56 * q - row) / (36 * q), 0, 1)
        w = w * w * (3 - 2 * w)
        nl, nr = l + np.clip(al - bl, -20 * q, 20 * q) * w, r + np.clip(ar - br, -20 * q, 20 * q) * w
        src = np.clip(l + (np.arange(W) - nl) * (r - l) / max(nr - nl, 1), 0, W - 1)
        F[row] = np.column_stack([np.interp(src, np.arange(W), flat[row, :, c]) for c in range(4)])
    t = np.clip((yy - at - 8 * q) / (12 * q), 0, 1)[..., None]
    t = t * t * (3 - 2 * t)
    a = A[..., 3:] * (1 - t) + F[..., 3:] * t
    rgb = (A[..., :3] * A[..., 3:] * (1 - t) + F[..., :3] * F[..., 3:] * t) / np.maximum(a, 1e-6)
    y, x = np.nonzero((a[..., 0] > 0.5) & (yy > lowest(F) - 60 * q))
    heel, toe = np.argmax(y - 0.6 * x), np.argmax(y + 0.6 * x)
    return (np.dstack([rgb, a]) * 255).round().astype(np.uint8), (*best, int(drop)), [int(x[heel]), int(y[heel])], [int(x[toe]), int(y[toe])]


def unmark(im, cx, cy, r=24.5, white=0.303):
    """Take the image model's pale four-pointed star off a part. It is white mixed in at one strength, so the colors under it come back."""
    yy, xx = np.mgrid[:im.shape[0], :im.shape[1]]
    near = (np.abs(xx - cx) / r) ** 0.64 + (np.abs(yy - cy) / r) ** 0.64
    w = white * np.clip((1.07 - near) * 14, 0, 1)[..., None]
    im[..., :3] = np.clip((im[..., :3] - 255 * w) / (1 - w), 0, 255).round()
    edge = np.abs(near - 1.05) < 0.12  # the star's rim was blurred: what stays of it is a thin line
    calm = ndi.median_filter(im[..., :3], (7, 7, 1))
    im[edge, :3] = np.minimum(im[..., :3], calm)[edge]


# ---------------------------------------------------------------- faces

# Gaze, expressions and a talking mouth, after the face parts of mbuild-live2d (MIT, (c) 2026 Mbuild_Live2d contributors, see THIRD_PARTY.md,
# https://github.com/junsoul1972-del/mbuild-live2d). There: four drawings, one per request. Here: four faces on one sheet, one request.
FACE_CELL = 512
FACES = ("blank", "talk", "joy", "cold")
AT_REST = ("white", "iris0", "iris1", "mouth", "brow0", "brow1")  # with the head these add up to the untouched face

FACE_PROMPT = """Edit the attached image. It shows the same close-up of one character's face four times, in 2 rows of 2. Redraw exactly the same image and change only the eyes, eyebrows and mouth as told here.
Top left: remove both eyebrows completely, leaving clean skin and hair; remove the mouth completely, leaving clean smooth skin; inside both eyes remove the irises, pupils and highlights, leaving plain empty off-white eye whites. The eyelashes, eyelid lines and eye outlines stay exactly as they are.
Top right: change only the mouth: it is open while speaking a soft "ah", {talk}. Eyes and eyebrows stay exactly as they are.
Bottom left: change only the eyes and the mouth: both eyes are closed in a happy smile, each one a single upward curved arc of lashes with clean eyelid skin and no iris; the mouth is {joy}. Eyebrows stay exactly as they are.
Bottom right: change only the mouth: {cold}. Eyes and eyebrows stay exactly as they are.
In all four, everything else stays exactly the same: the position, size and tilt of the head, the hair, the nose, the sticker on the cheek, the face outline, the colors, the line work and the art style. Each new mouth sits where the old mouth was. Keep the same 2 by 2 layout, the same flat background and the same aspect ratio. No text, no borders, no extra objects."""

FACE_WORDS = {"talk": "small, with a thin lip line, a dark warm red inside and a simple tongue shape, about as wide as the present mouth",
              "joy": "a wide delighted open smile with raised corners", "cold": "closed and displeased, a small thin line with both corners turned down"}


def face_box(rig):
    """The square around the eyes and the mouth that is drawn again, in rig pixels."""
    e = next((p["rect"] for p in rig["parts"] if p.get("show") == "eyes"), None)
    if not e:
        die(f"{rig['name']}: no closed eyes part, the face cannot be found")
    r = round(0.74 * e[2])
    return [round(e[0] + e[2] / 2 - r), round(e[1] + e[3] / 2 + 0.2 * e[2] - r), 2 * r]


def face_crop(head, box, flat=(150, 150, 160)):
    """The head layer inside the box, on a flat color, enlarged to one cell."""
    x, y, s = box
    im = Image.new("RGBA", head.size, (*flat, 255))
    im.alpha_composite(head)
    return im.crop((x, y, x + s, y + s)).resize((FACE_CELL,) * 2, Image.LANCZOS).convert("RGB")


def faces(out, folder):
    """The face of a built character four times on one sheet, with the request to redraw it."""
    rig, spec = (json.loads((folder / n).read_text(encoding="utf-8")) for n in ("rig.json", "character.json"))
    text = (ASSETS / f"{rig['name']}.js").read_text(encoding="utf-8").split("] = ", 1)[1].rstrip(";\n")
    atlas = Image.open(io.BytesIO(base64.b64decode(json.loads(text)["atlas"].split(",")[1]))).convert("RGBA")
    head = Image.new("RGBA", tuple(rig["size"]))
    for p in rig["parts"]:
        if p["bones"] == ["head"] and (not p.get("show") or p.get("face") in AT_REST):
            (x, y, w, h), (u, v) = p["rect"], p["uv"]
            head.alpha_composite(atlas.crop((u, v, u + w, v + h)), (x, y))
    cell = face_crop(head, face_box(rig))
    sheet = Image.new("RGB", (2 * FACE_CELL,) * 2)
    for i in range(4):
        sheet.paste(cell, (i % 2 * FACE_CELL, i // 2 * FACE_CELL))
    sheet.save(out)
    out.with_suffix(".prompt.txt").write_text(FACE_PROMPT.format(**{**FACE_WORDS, **spec.get("expressions", {})}) + "\n", encoding="utf-8")
    print(f"attach {out} with {out.with_suffix('.prompt.txt')}; then: rig_character.py face {folder} <drawn.png>")


def face(folder, drawn):
    im = Image.open(drawn).convert("RGB")
    if abs(im.width / im.height - 1) > 0.02:
        die(f"the drawing is {im.width}x{im.height}, not square: ask again for the same aspect ratio")
    im.resize((2 * FACE_CELL,) * 2, Image.LANCZOS).save(folder / "faces.png")
    print(f"wrote {folder / 'faces.png'}; now build {folder} again")


def register(a, src, steps=12):
    """Lay a redrawn face over the original: shift and scale by least squares over everything that did not change."""
    Z = src.shape[0]
    g, yy, xx = src.mean(-1), *np.mgrid[:Z, :Z].astype(float)
    gy, gx = np.gradient(ndi.gaussian_filter(g, 1.5))
    k, dx, dy, c = 1.0, 0.0, 0.0, Z / 2
    moved = lambda ch: ndi.map_coordinates(ch, [(yy - c) * k + c + dy, (xx - c) * k + c + dx], order=1, mode="nearest")
    for _ in range(steps):
        d = ndi.gaussian_filter(moved(a.mean(-1)) - g, 1.5)
        ok = (np.abs(d) < 25).ravel()
        A = np.stack([gx, gy, gx * (xx - c) + gy * (yy - c)], -1).reshape(-1, 3)[ok]
        ux, uy, uk = np.linalg.lstsq(A, -d.ravel()[ok], rcond=None)[0]
        dx, dy, k = dx + ux, dy + uy, k + uk
    return np.dstack([moved(a[..., i]) for i in range(3)]), (dx, dy, k)


def face_layers(head, eyes, box, sheet, notes):
    """Cut the four redrawn faces into moving parts: eye whites and irises for behind the head, which gets holes for the eyes; mouths, brows and
    laughing eyes for in front. What was visible stays the original drawing; the new drawing shows only where something moved away."""
    Z = FACE_CELL
    H, W = head.shape[:2]
    f = Z / box[2]
    src = np.asarray(face_crop(Image.fromarray(head), box), float)
    G, off = {}, {}
    for i, n in enumerate(FACES):
        x, y = i % 2 * Z, i // 2 * Z
        G[n], (dx, dy, k) = register(np.asarray(sheet.crop((x, y, x + Z, y + Z)), float), src)
        if np.median(np.abs(G[n] - src).max(-1)) > 12:
            die(f"faces.png: the {n} face is not this character or not in its place (the parts that should be the same differ)")
        off[n] = round(float(np.hypot(dx, dy) / f + abs(k - 1) * 60), 2)
        if off[n] > 4:
            notes.append(f"faces.png: the {n} face was drawn {off[n]} px off its place, check the mouth and eyes")
    yy, xx = np.mgrid[:Z, :Z]
    blur = lambda m, s: ndi.gaussian_filter(np.asarray(m, float), (s, s, 0) if np.ndim(m) == 3 else s)
    ball = lambda n: np.hypot(*np.mgrid[-n:n + 1, -n:n + 1]) <= n + 0.3
    grow = lambda m, n: ndi.distance_transform_edt(~m) <= n
    shrink = lambda m, n: ndi.distance_transform_edt(m) > n
    opened, closed = (lambda m, n: grow(shrink(m, n), n)), (lambda m, n: shrink(grow(m, n), n))
    diff = lambda a, b=src: blur(np.abs(a - b).max(-1), 1.2)

    def blobs(m, least):
        lab, n = ndi.label(m)
        size = ndi.sum_labels(m, lab, np.arange(1, n + 1)) if n else []
        return [lab == i + 1 for i in np.argsort(size)[::-1] if size[i] >= least]

    def spread(rgb, ok):  # colors continue from the nearest good pixel
        i = ndi.distance_transform_edt(~ok, return_distances=False, return_indices=True)
        return rgb[i[0], i[1]]

    def match(a, m):  # the new drawing takes on the colors around the place it goes to
        near = (grow(m, 5 * f) & ~grow(m, 0.8 * f) & (np.abs(a - src).max(-1) < 40)).astype(float)
        r = np.log((src + 8) / (a + 8)).clip(-0.3, 0.3)
        return ((a + 8) * np.exp(blur(r * near[..., None], 3 * f) / (blur(near, 3 * f)[..., None] + 0.01)) - 8).clip(0, 255)

    # the eyes: where the irises were wiped out, the eye white of the blank face shows
    B, d = G["blank"], diff(G["blank"])
    ex, ey, ew, eh = ((eyes[0] - box[0]) * f, (eyes[1] - box[1]) * f, eyes[2] * f, eyes[3] * f)
    inside = (xx > ex) & (xx < ex + ew) & (yy > ey) & (yy < ey + eh)
    b = blur(B, 1)
    sat, light = b.max(-1) - b.min(-1), b.mean(-1)
    seeds = sorted(blobs(opened(inside & (d > 30) & (light > 170) & (sat < 60), 3), 60), key=np.sum)[::-1][:2]
    if len(seeds) < 2:
        die("faces.png, top left: the wiped irises of both eyes were not found. Ask again for empty eye whites")
    seeds.sort(key=lambda m: xx[m].mean())
    mid = [np.array([xx[m].mean(), yy[m].mean()]) for m in seeds]
    gap = float(np.hypot(*(mid[1] - mid[0])))
    white, wa, holes, irises, E = src.copy(), np.zeros((Z, Z)), np.zeros((Z, Z), bool), [], []
    for m, c in zip(seeds, mid):
        area, most = inside & (np.abs(xx - c[0]) < 0.42 * gap) & (light > 150), float(np.median(sat[m]))
        for more in (26, 20, 15, 11, 8, 5):  # tighten until the white no longer runs into the skin
            hole = [q for q in blobs(shrink(area & (sat < most + more), 1), 40) if (q & m).sum() > 0.3 * m.sum()]
            if hole and hole[0].sum() < 3.5 * m.sum():
                break
        hole = ndi.binary_fill_holes(closed(grow(hole[0] if hole else m, 1) | m, 4))
        iris = blobs(opened(hole & (d > 30), 3), 40)
        iris = iris[0] if iris else m
        x0, x1, y0, y1 = np.quantile(xx[iris], 0.005), np.quantile(xx[iris], 0.995), yy[iris].min(), yy[iris].max()
        rx, cx = (x1 - x0) / 2 + 1, (x0 + x1) / 2
        ry = max((y1 - y0) / 2 + 1, 1.12 * rx)  # lids hide the top and bottom of most irises
        row = np.array([np.ptp(xx[iris & (yy == r)]) if (iris & (yy == r)).any() else 0 for r in range(y0, y1 + 1)])
        cy = (y0 + y1) / 2 if (y1 - y0) / 2 + 1 >= 1.1 * rx else y0 + float(np.median(np.nonzero(row >= 0.94 * row.max())[0]))
        disc = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
        seen = hole & (disc < 1.05)
        rgb = spread(src, shrink(seen, 3) if shrink(seen, 3).sum() > 50 else seen)
        edge = blur(~seen, 2)[..., None]
        irises.append((src * (1 - edge) + blur(rgb, 2) * edge, blur(disc < 1, 1.3)))
        # eye white: the original beside the iris, the new drawing under it
        ring = hole & (disc > 1.25)
        tone = (np.median(src[ring], 0) + 4) / (np.median(B[ring], 0) + 4) if ring.sum() > 60 else np.ones(3)
        new = spread((B * tone).clip(0, 255), shrink(hole, 2) if shrink(hole, 2).any() else hole)
        under = blur(grow(disc < 1, 4), 2)[..., None]
        w = np.where(shrink(hole, 1)[..., None], new * under + src * (1 - under), new)
        reach = grow(hole, 6)
        white = np.where(reach[..., None], w, white)
        wa = np.maximum(wa, blur(grow(hole, 4), 1.2))
        holes |= shrink(hole, 0.5)
        E.append({"c": [round(box[0] + cx / f, 1), round(box[1] + cy / f, 1)], "r": round(float(rx / f), 1)})

    # mouth and brows: where the wiped face differs from the original
    below = (yy > max(c[1] for c in mid) + 0.3 * gap) & (np.abs(xx - (mid[0][0] + mid[1][0]) / 2) < 0.75 * gap) & (yy < mid[0][1] + 1.5 * gap)
    lips = blobs(closed(below & (d > 12), 3), 60)
    if not lips:
        die("faces.png, top left: the mouth was not wiped out. Ask again")
    lips = np.any([q for q in lips if np.hypot(*(np.array([xx[q].mean() - xx[lips[0]].mean(), yy[q].mean() - yy[lips[0]].mean()]))) < 0.5 * gap], axis=0)  # a thin line breaks up
    mc = np.array([xx[lips].mean(), yy[lips].mean()])
    mouths = {}
    for n in ("talk", "joy", "cold"):
        m = np.any([q for q in blobs(closed((below & (diff(G[n]) > 12)) | lips, 3), 60) if (q & lips).any()], axis=0)
        mouths[n] = m & (np.hypot(xx - mc[0], yy - mc[1]) < 0.8 * gap)
    brows = []
    for i, c in enumerate(mid):
        top = yy[holes & (np.abs(xx - c[0]) < 0.3 * gap)].min()
        m = blobs((d > 14) & (np.abs(xx - c[0]) < 0.48 * gap) & (yy < top - 0.06 * gap) & (yy > c[1] - 1.05 * gap) & ~grow(wa > 0.1, 3), 30)
        # strands of hair cut a brow into pieces; the crease of the eyelid below and what sits in the hair above are not among them
        brows.append(np.any([q for q in m if abs(yy[q].mean() - yy[m[0]].mean()) < 0.13 * gap], axis=0) if m else np.zeros((Z, Z), bool))
    if not all(m.any() for m in brows):
        notes.append("faces.png: an eyebrow was not found, it stays still")
    wipe = grow(lips | brows[0] | brows[1], 1.2 * f)
    soft = blur(wipe, 2.5)[..., None]
    plain = src * (1 - soft) + match(B, wipe) * soft

    def matte(a, m):  # a shape on skin: as solid as it differs from the bare face
        df = blur(np.abs(a - plain).max(-1), 0.8)
        k = ((df - 7) / 19).clip(0, 1)
        k = k * k * (3 - 2 * k) * blur(grow(m, 2 * f), 2)
        k = np.maximum(k, blur(shrink(ndi.binary_fill_holes(closed((df > 22) & m, 2 * f)), 2), 1.3))
        return (plain + (a - plain) / np.maximum(k, 0.15)[..., None]).clip(0, 255), k

    out = {"white": (white, wa), "iris0": irises[0], "iris1": irises[1], "mouth": matte(src, lips)}
    for n, m in mouths.items():
        out[n] = matte(match(G[n], m), m)
    for i, m in enumerate(brows):
        if m.any():
            out[f"brow{i}"] = matte(src, m)
    ink = np.maximum(*(out.get(f"brow{i}", (0, np.zeros((Z, Z))))[1] for i in (0, 1)))
    pad = (xx > ex - 0.12 * ew) & (xx < ex + 1.12 * ew) & (yy > ey - 0.2 * eh) & (yy < ey + 1.1 * eh)
    laugh = closed((grow(holes, 2.5 * f) | (diff(G["joy"]) > 14)) & pad, 3 * f)
    laugh = np.any([q for q in blobs(laugh, 60) if (q & holes).any()], axis=0)
    glad, raised = G["joy"], np.zeros((Z, Z), bool)
    for c in mid:  # a laughing face may come with raised brows: skin goes there, the character's own brows are drawn on top
        top = yy[holes & (np.abs(xx - c[0]) < 0.3 * gap)].min()
        for q in blobs((src.mean(-1) - G["joy"].mean(-1) > 18) & (np.abs(xx - c[0]) < 0.5 * gap), 12):
            raised |= q if yy[q].max() < top + 0.04 * gap else False
    if raised.any():
        glad = spread(glad, ~grow(raised | (ink > 0.1), 2.5 * f))
    out["laugh"] = (np.where((ink > 0.1)[..., None], plain, match(glad, laugh)), blur(grow(laugh, 2), 2.5))

    def back(rgb, a):  # from the enlarged cell to the full drawing
        s = box[2]
        a = np.asarray(a, float)
        small = lambda q: np.asarray(Image.fromarray(q.astype(np.float32)).resize((s, s), Image.BOX))
        al = small(a)
        col = np.dstack([small(rgb[..., i] * a) for i in range(3)]) / np.maximum(al, 1e-4)[..., None]
        full = np.zeros((H, W, 4), np.uint8)
        x0, y0, x1, y1 = max(0, box[0]), max(0, box[1]), min(W, box[0] + s), min(H, box[1] + s)
        cut = (slice(y0 - box[1], y1 - box[1]), slice(x0 - box[0], x1 - box[0]))
        full[y0:y1, x0:x1] = np.dstack([col.clip(0, 255), al.clip(0, 1) * 255])[cut].round().astype(np.uint8)
        full[..., 3][full[..., 3] < 4] = 0
        return full

    layers = {n: back(*v) for n, v in out.items()}
    for n, im in layers.items():  # nothing beyond the head's own outline
        im[..., 3] = np.minimum(im[..., 3], head[..., 3])
    bare, gone = back(plain, blur(wipe, 2.5) > 0.002), back(plain, blur(holes, 1.0))[..., 3] / 255.0
    new = head.copy()
    use = bare[..., 3] > 250
    new[use, :3] = bare[use, :3]
    new[..., 3] = (head[..., 3] * (1 - gone)).round().astype(np.uint8)
    inkf = back(plain, grow(ink > 0.08, 2))[..., 3] / 255.0
    lean = float(np.arctan2(*(np.array(E[1]["c"]) - E[0]["c"])[::-1]))
    at = lambda m: [round(float(box[0] + xx[m].mean() / f), 1), round(float(box[1] + yy[m].mean() / f), 1)]
    expr = {"lean": round(lean, 3), "gap": round(gap / f, 1), "eyes": E, "brows": [at(m) if m.any() else None for m in brows], "mouth": at(lips), "half": round(float(np.ptp(xx[lips]) / 2 / f), 1)}
    return new, layers, expr, inkf, off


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
    for p, im in zip(spec["parts"], layers):  # threads of a neighbour's outline left on the trunk float in the air once that neighbour moves
        if set(p["bones"]) <= {"hips", "chest"} and "from" in p:
            r = max(1, round(2.5 * H / 1024))
            disk = np.hypot(*np.mgrid[-r:r + 1, -r:r + 1]) <= r + 0.3
            body = ndi.binary_dilation(ndi.binary_opening(im[..., 3] > 100, disk), disk, iterations=1)
            im[..., 3] = np.where(ndi.binary_dilation(body), im[..., 3], 0)
    for p, im in zip(spec["parts"], layers):
        if p.get("mark"):
            unmark(im, *p["mark"])
        if p.get("pale"):
            unpale(im, *p["pale"])
        if p.get("trim"):  # leftovers of a neighbour, outlined by hand
            im[..., 3] = (im[..., 3] * (1 - polygon(p["trim"], W, H))).round().astype(np.uint8)
        if "from" in p and not set(p["bones"]) & {"hips", "chest", "head"}:  # specks that hang in the air beside a limb, hair or a tail once it moves
            lab, n = ndi.label(im[..., 3] > 6, np.ones((3, 3)))
            size = np.bincount(lab.ravel(), minlength=n + 1)
            size[0] = 0
            im[..., 3] = np.where((size < 0.005 * size.max())[lab], 0, im[..., 3])
        if "from" in p:  # a yellowish green rim is background that shone into the edge; teal and dark green cloth is not
            c, edge = im[..., :3].astype(float), ndi.distance_transform_edt(im[..., 3] > 250) < 4 * H / 1024
            tint = edge & (c[..., 1] > 1.04 * c[..., 0]) & (c[..., 2] < 0.85 * c[..., 1])
            im[tint, 1] = np.maximum(c[..., 0], c[..., 2])[tint].round().astype(np.uint8)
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

    for leg in legs:  # a second drawing of the shoe, turned the way the character walks, shown in the gaits
        if (folder / f"shoe_{leg['id']}.png").exists():
            i, p = next((i, p) for i, p in enumerate(spec["parts"]) if p["bones"][-1] == leg["bones"][2])
            im, (err, sx, sy, drop), heel, toe = shoe_layer(layers[i], rgba(folder / f"shoe_{leg['id']}.png"))
            if err > 0.09:
                notes.append(f"shoe_{leg['id']}.png: its leg does not match ({err:.2f}), check review.png")
            if not (folder / "joints.json").exists():
                leg["heel"], leg["toe"] = heel, toe
                by_id[leg["bones"][2]]["b"] = toe
            p["show"] = "stand"
            spec["parts"].insert(i + 1, {**{k: p[k] for k in ("id", "bones", "mode", "follow", "from_y", "shade") if k in p}, "show": "step"})
            layers.insert(i + 1, im)
            report.insert(i + 1, {"id": p["id"], "shoe": {"leg_error": round(err, 3), "moved": [sx, sy, drop], "heel": heel, "toe": toe}})

    expr = None
    if (folder / "faces.png").exists():  # eyes that look around, brows, and mouths for talking and for moods
        h, e = (next(i for i, p in enumerate(spec["parts"]) if p["bones"] == ["head"] and p.get("show") == s) for s in (None, "eyes"))
        x0, y0, x1, y1 = bbox(layers[e][..., 3] > 6, 3)
        box = face_box({"name": spec["name"], "parts": [{"show": "eyes", "rect": [int(x0), int(y0), int(x1 - x0), int(y1 - y0)]}]})
        whole = layers[h]
        layers[h], cut, expr, ink, off = face_layers(whole, [x0, y0, x1 - x0, y1 - y0], box, Image.open(folder / "faces.png").convert("RGB"), notes)
        layers[e][..., 3] = (layers[e][..., 3] * (1 - ink)).round().astype(np.uint8)  # the closed eyes were drawn with the brows
        rest = np.zeros((H, W, 4))
        for n in ("white", "iris0", "iris1", None, "mouth", "brow0", "brow1"):
            if n is None or n in cut:
                rest = over(rest, (layers[h] if n is None else cut[n]) / 255.0)
        on = whole[..., 3] > 250
        off["changed_px"] = int((np.abs(rest[..., :3] - whole[..., :3] / 255.0).max(-1)[on] > 0.13).sum())
        report.append({"id": "face", "off": off, **expr})
        front = max(h, e)
        for n in ("brow1", "brow0", "laugh"):
            if n in cut:
                spec["parts"].insert(front + 1, {"id": n, "bones": ["head"], "show": "face", "face": n})
                layers.insert(front + 1, cut[n])
        for n in ("joy", "cold", "talk", "mouth"):
            spec["parts"].insert(h + 1, {"id": n, "bones": ["head"], "show": "face", "face": n})
            layers.insert(h + 1, cut[n])
        for n in ("iris1", "iris0", "white"):
            spec["parts"].insert(h, {"id": n, "bones": ["head"], "show": "face", "face": n})
            layers.insert(h, cut[n])

    join_neck(spec["parts"], layers, base, by_id)

    # restack in the bind pose and compare with the base drawing
    stack = np.zeros((H, W, 4))
    for p, im in zip(spec["parts"], layers):
        if p.get("show") not in ("eyes", "fist", "step") and p.get("face", "mouth") in AT_REST:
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
        parts.append({"id": p["id"], "bones": p["bones"], "rect": r, "uv": list(xy), **{k: p[k] for k in ("mode", "follow", "from_y", "shade", "show", "face") if k in p}})
        if "from_y" in p:
            parts[-1]["from"] = p["from_y"]
            del parts[-1]["from_y"]
    ys = np.nonzero(body.any(1))[0]
    head = next(b for b in bones if b["id"] == "head")
    rig = {"version": 1, "name": spec["name"], "title": spec.get("title", spec["name"]), "plan": spec.get("plan", "biped"), "mood": spec.get("mood", "calm"), "hat": hat, "size": [W, H],
           "ground": int(ys.max()), "face": spec.get("face", [int(head["b"][0] - 0.16 * H), int(head["b"][1]), int(0.32 * H)]),
           "notes": spec.get("analysis", {}), "bones": bones, "legs": legs, "arms": arms, "chains": chains, "wings": wings,
           "parts": parts, "atlas": [int(atlas.shape[1]), int(atlas.shape[0])], **({"expr": expr} if expr else {})}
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
    cells += [cell(Image.fromarray(im), p["id"] + ({"fist": " (fist)", "step": " (walking)"}.get(p.get("show"), ""))) for p, im in zip(spec["parts"], layers)]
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
    p = sub.add_parser("shoes"); p.add_argument("out", type=Path); p.add_argument("folders", type=Path, nargs="+")
    p = sub.add_parser("fists"); p.add_argument("layout", type=Path); p.add_argument("drawn", type=Path)
    p = sub.add_parser("faces"); p.add_argument("out", type=Path); p.add_argument("folder", type=Path)
    p = sub.add_parser("face"); p.add_argument("folder", type=Path); p.add_argument("drawn", type=Path)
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
    elif a.cmd == "shoes":
        shoes(a.out, a.folders)
    elif a.cmd == "fists":
        fists(a.layout, a.drawn)
    elif a.cmd == "faces":
        faces(a.out, a.folder)
    elif a.cmd == "face":
        face(a.folder, a.drawn)
    else:
        build(a.folder)


if __name__ == "__main__":
    main()
