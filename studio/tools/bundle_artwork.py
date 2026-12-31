#!/usr/bin/env python3
"""Write studio/assets/sleepy_ammonite_curator_sheet.js: the artwork as a data URL, used only when the studio is opened
as a local file (Chrome does not let a file:// page read the pixels of a file:// image). Run again if the PNG changes."""
import base64
from pathlib import Path

src = Path(__file__).resolve().parent.parent / "assets" / "sleepy_ammonite_curator_sheet.png"
out = src.with_suffix(".js")
out.write_text(f'window.RIG_ARTWORK = "data:image/png;base64,{base64.b64encode(src.read_bytes()).decode()}";\n', encoding="utf-8")
print(out)
