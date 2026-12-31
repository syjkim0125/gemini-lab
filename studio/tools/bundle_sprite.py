#!/usr/bin/env python3
"""Bundle a pixelbanana-anim result for Pixel Rig Studio.

  python3 studio/tools/bundle_sprite.py <pixelbanana out/eight/NAME folder> [--as sleepy_ammonite]

Writes studio/assets/sprites/<as>_sheet.png and <as>.js. The .js holds the sheet as a data URL, so the studio
also works when opened as a local file (Chrome blocks fetch and canvas reads of file:// images).
"""
import argparse
import base64
import json
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("folder", type=Path)
p.add_argument("--as", dest="alias", default="sleepy_ammonite")
a = p.parse_args()

meta = json.loads((a.folder / "sheet.json").read_text(encoding="utf-8"))
png = (a.folder / f"{meta['name']}_sheet.png").read_bytes()
keep = {k: meta[k] for k in ("name", "frame_size", "rows", "cols", "mirrored", "anims", "ms", "stride", "palette") if k in meta}
out = Path(__file__).resolve().parent.parent / "assets" / "sprites"
out.mkdir(parents=True, exist_ok=True)
(out / f"{a.alias}_sheet.png").write_bytes(png)
bundle = {"meta": keep, "png": "data:image/png;base64," + base64.b64encode(png).decode()}
(out / f"{a.alias}.js").write_text(f"window.PIXEL_SPRITE = {json.dumps(bundle)};\n", encoding="utf-8")
print(f"{out / (a.alias + '.js')}  {len(png)} byte sheet, frame {keep['frame_size']}")
