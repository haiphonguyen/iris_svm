"""Render the TikZ block diagrams of figures/*.tex as cropped PDF and PNG for the Word report.

Usage (from anywhere):  python report/slides/figures/export.py [name ...]
Output: report/slides/build/diagrams/<name>.pdf and .png (300 dpi at 16 cm width).
The slides use the same .tex files directly, so slides and report always show the same diagram.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pymupdf as fitz

SLIDES = Path(__file__).resolve().parents[1]
OUT = SLIDES / "build" / "diagrams"
TECTONIC = r"C:\tools\tectonic\tectonic.exe"
WRAP = r"""\documentclass[border=2pt]{standalone}
\usepackage{fontspec}\setmainfont{Lato-Regular.ttf}[BoldFont=Lato-Bold.ttf,ItalicFont=Lato-Italic.ttf]
\usepackage{amsmath,amssymb,tikz,array,booktabs}
\usetikzlibrary{arrows.meta,positioning,calc,fit,backgrounds}
\definecolor{hustprimary}{HTML}{C02034}\definecolor{hustaccent}{HTML}{E59C0A}
\definecolor{hustink}{HTML}{1A1A1A}\definecolor{hustgray}{HTML}{5F5F66}\definecolor{hustlight}{HTML}{F3F3F5}
\definecolor{seriesA}{HTML}{00528F}\definecolor{seriesB}{HTML}{C4450A}\definecolor{seriesC}{HTML}{3A7D44}
\input{../../diagram_style.tex}\newcommand{\figdir}{../../figures}
\begin{document}\input{../../figures/%s.tex}\end{document}
"""


def export(name):
    (OUT / (name + ".tex")).write_text(WRAP % name, encoding="utf-8")
    r = subprocess.run([TECTONIC, "--outdir", ".", name + ".tex"], cwd=OUT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    pdf = OUT / (name + ".pdf")
    if r.returncode or not pdf.exists():
        return name + ": FAILED\n" + "\n".join(l for l in r.stderr.splitlines() if "error" in l)[:1500]
    page = fitz.open(pdf)[0]
    zoom = 1890 / page.rect.width                      # 16 cm at 300 dpi
    page.get_pixmap(matrix=fitz.Matrix(zoom, zoom)).save(OUT / (name + ".png"))
    return "%s: %.1f x %.1f cm" % (name, page.rect.width / 28.35, page.rect.height / 28.35)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    names = sys.argv[1:] or sorted(p.stem for p in (SLIDES / "figures").glob("*.tex"))
    with ThreadPoolExecutor(3) as pool:
        for line in pool.map(export, names):
            print(line, flush=True)
