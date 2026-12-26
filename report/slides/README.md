# Slide deck of Group 47 (LaTeX Beamer, HUST theme)

- `main.tex`: preamble, cover, task assignment, contents. The slides are in `sections/`, one file per section:
  `1_specification`, `2_system`, `3_modules`, `4_verification`, `5_results`, `6_optimization`, `7_conclusion`.
  54 pages: contents slide, one title page per section (`\sect{n}`, titles in `\sectitle` in `main.tex`), no backup part. Block diagrams of the Verilog modules and of the testbenches carry the content. The Vietnamese speaker text is in `\note{...}`.
- `figures/*.tex`: block diagrams (TikZ). `figures/export.py` renders the same files as PNG for the Word report.
- `figures/waves.py`: simulated waveforms `wave_parallel.pdf` (slide 19) and `wave_pc_frame.pdf` (slide 34),
  from the SVG files in `notes/figures/`.
- `figures/board_topview.jpg`: top view of the board, cropped from the picture on the Terasic product page
  (https://www.terasic.com.tw/cgi-bin/page/archive.pl?Language=English&No=529); the labels are in `board_topview.tex`.
- Reference numbers are the same as in the report; only the cited ones are listed.
- Build: `python <hust-latex-slide skill>/scripts/build.py report/slides --notes` -> `build/main.pdf`, `build/notes.pdf`.
- Delivered copy: `GROUP 47_IRIS FLOWER CLASSIFIER USING SVM ON FPGA.pdf` in the project root. Slide 51 opens
  `group47_demo.mp4`, which must stay in the same folder as the PDF.
- `archive/`: the earlier 33-page deck with backup slides, for comparison only (`slides_33_pages.pdf`, `main_33_pages.tex`).
  To rebuild it, copy `main_33_pages.tex` over `main.tex` in a copy of this folder.
