# Slide deck of Group 47 (LaTeX Beamer, HUST theme)

- `main.tex`: 22 slides + backup slides; the Vietnamese speaker text is in `\note{...}`.
- `figures/*.tex`: block diagrams (TikZ). `figures/export.py` renders the same files as PNG for the Word report.
- `figures/wave_pc_frame.py`: simulated waveform for slide 14, from `notes/figures/wave_top_pc_frame.svg`.
- Build: `python <hust-latex-slide skill>/scripts/build.py report/slides --notes` -> `build/main.pdf`, `build/notes.pdf`.
- Delivered copy: `GROUP 47_IRIS FLOWER CLASSIFIER USING SVM ON FPGA.pdf` in the project root. Slide 20 opens
  `group47_demo.mp4`, which must stay in the same folder as the PDF.
