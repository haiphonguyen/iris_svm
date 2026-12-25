"""Slide version of the simulated PC-mode transaction: same trace as notes/figures/wave_top_pc_frame.svg
(drawn by analysis/make_figures.py from the ModelSim VCD), without title, with larger labels, as vector PDF."""
import re
from pathlib import Path
import pymupdf as fitz

HERE = Path(__file__).resolve().parent
svg = (HERE.parents[2] / "notes" / "figures" / "wave_top_pc_frame.svg").read_text(encoding="utf-8")
svg = re.sub(r"<text [^>]*font-size='15'.*?</text>", "", svg)                 # title
svg = re.sub(r"<text [^>]*font-size='10'.*?</text>", "", svg)                 # source line
svg = svg.replace("font-size='12'", "font-size='21'").replace("font-size='11'", "font-size='18'")
w, h = map(int, re.search(r"width='(\d+)' height='(\d+)'", svg).groups())
doc = fitz.open(stream=fitz.open(stream=svg.encode("utf-8"), filetype="svg").convert_to_pdf(), filetype="pdf")
page = doc[0]
k = page.rect.width / w
page.set_cropbox(fitz.Rect(20 * k, 46 * k, page.rect.width - 10 * k, page.rect.height - 8 * k))
doc.save(HERE / "wave_pc_frame.pdf")
print("wave_pc_frame.pdf", page.rect)
