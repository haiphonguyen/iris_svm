"""Slide versions of the simulated waveforms: same traces as notes/figures/*.svg (drawn by analysis/make_figures.py
from the ModelSim VCD), without title, with larger labels, as vector PDF."""
import re
from pathlib import Path
import pymupdf as fitz

HERE = Path(__file__).resolve().parent
NOTES = HERE.parents[2] / "notes" / "figures"

# output name: (source, label size, value size, crop left, top, right, bottom)
WAVES = {
    "wave_pc_frame": ("wave_top_pc_frame", 21, 18, 20, 46, 10, 8),
    "wave_parallel": ("wave_parallel_pipeline", 16, 14, 40, 30, 10, 30),
}

for out, (src, big, small, left, top, right, bottom) in WAVES.items():
    svg = (NOTES / (src + ".svg")).read_text(encoding="utf-8")
    svg = re.sub(r"<text [^>]*font-size='15'.*?</text>", "", svg)                 # title
    svg = re.sub(r"<text [^>]*font-size='10'.*?</text>", "", svg)                 # source line
    svg = svg.replace("font-size='12'", f"font-size='{big}'").replace("font-size='11'", f"font-size='{small}'")
    w = int(re.search(r"width='(\d+)' height='(\d+)'", svg)[1])
    doc = fitz.open(stream=fitz.open(stream=svg.encode("utf-8"), filetype="svg").convert_to_pdf(), filetype="pdf")
    page = doc[0]
    k = page.rect.width / w
    page.set_cropbox(fitz.Rect(left * k, top * k, page.rect.width - right * k, page.rect.height - bottom * k))
    doc.save(HERE / (out + ".pdf"))
    print(out + ".pdf", page.rect)
