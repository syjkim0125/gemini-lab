#!/usr/bin/env python3
"""Bundle a pixelbanana-anim result for Pixel Rig Studio.

  python3 studio/tools/bundle_sprite.py <pixelbanana out/eight/NAME folder> [--as sleepy_ammonite] [--art model_sheet.png]

Writes studio/assets/sprites/<as>_sheet.png and <as>.js. The .js holds the sheet as a data URL, so the studio
also works when opened as a local file (Chrome blocks fetch and canvas reads of file:// images).
--art adds the artwork for the compare button: a sheet with the front view on the left and the side view on the right
(needs numpy, scipy and pillow). It goes into its own file, NAME_art.js, which git ignores: the repository is public.
"""
import argparse
import base64
import json
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("folder", type=Path)
p.add_argument("--as", dest="alias", default="sleepy_ammonite")
p.add_argument("--art", type=Path)
a = p.parse_args()

meta = json.loads((a.folder / "sheet.json").read_text(encoding="utf-8"))
png = (a.folder / f"{meta['name']}_sheet.png").read_bytes()
keep = {k: meta[k] for k in ("name", "frame_size", "rows", "cols", "mirrored", "anims", "ms", "stride", "palette") if k in meta}
out = Path(__file__).resolve().parent.parent / "assets" / "sprites"
out.mkdir(parents=True, exist_ok=True)
(out / f"{a.alias}_sheet.png").write_bytes(png)
bundle = {"meta": keep, "png": "data:image/png;base64," + base64.b64encode(png).decode()}
js = out / f"{a.alias}.js"
if a.art:
    from PIL import Image
    from rig_character import bbox, cut_background, data_url, rgba
    im, refs = rgba(a.art), {}
    for key, half in (("front", im[:, :im.shape[1] // 2]), ("side", im[:, im.shape[1] // 2:])):
        fig = cut_background(half, islands=False, tol=13)
        x0, y0, x1, y1 = bbox(fig[..., 3] > 20)
        refs[key] = data_url(Image.fromarray(fig[y0:y1, x0:x1]))
    (out / f"{a.alias}_art.js").write_text("window.PIXEL_SPRITE_ART = " + json.dumps(refs) + ";\n", encoding="utf-8")
js.write_text(f"window.PIXEL_SPRITE = {json.dumps(bundle)};\n", encoding="utf-8")
print(f"{out / (a.alias + '.js')}  {len(png)} byte sheet, frame {keep['frame_size']}")
