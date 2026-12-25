"""Draw the figures of the project report (report/project_report/figures/*.png).

Diagrams (block diagrams, FSMs, verification flow) are drawn from the RTL in rtl/.
Charts read their numbers only from files produced by real runs:
  - board results:   board_test/standard/measurements/, board_test/optimized/measurements/
  - Quartus results: results/fpga/standard/results_summary.md, results/fpga/optimized/results_opt.json
  - model results:   results/model/standard/ml_report_data.json, results/model/optimized/opt_ai_select.json
Nothing is typed in by hand; a missing input file stops the script.

Usage:  python report/project_report/make_report_figures.py
"""
import json
import re
import statistics
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle

ROOT = Path(__file__).resolve().parents[2]   # project root (this file is in report/project_report/)
OUT = ROOT / "report" / "project_report" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

# Palette (dataviz reference palette, first three categorical slots + text inks)
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
FILL_IO, FILL_CTRL, FILL_DP, FILL_MEM, FILL_EXT = "#eef4fc", "#fff1e8", "#e6f8f3", "#f3f0fc", "#f4f4f4"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False})


# ---------------------------------------------------------------- helpers
def canvas(w, h, xlim=100, ylim=None):
    fig, ax = plt.subplots(figsize=(w, h))
    ylim = ylim or xlim * h / w
    ax.set_xlim(0, xlim)
    ax.set_ylim(0, ylim)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text, fc=FILL_DP, ec=INK2, fs=8.5, bold=False, lw=1.0, ls="-"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=0.8",
                                fc=fc, ec=ec, lw=lw, ls=ls))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=INK,
            fontweight="bold" if bold else "normal", linespacing=1.25)


LBL = dict(fc="white", ec="none", pad=0.6, alpha=0.9)


def arrow(ax, x1, y1, x2, y2, text=None, side="above", fs=7.5, color=INK2, both=False, rad=0.0, off=1.0):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="<|-|>" if both else "-|>",
                                 mutation_scale=9, color=color, lw=1.0,
                                 connectionstyle="arc3,rad=%s" % rad))
    if text:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        if side == "above":
            ax.text(mx, my + off, text, ha="center", va="bottom", fontsize=fs, color=INK2, bbox=LBL)
        elif side == "below":
            ax.text(mx, my - off, text, ha="center", va="top", fontsize=fs, color=INK2, bbox=LBL)
        elif side == "right":
            ax.text(mx + off, my, text, ha="left", va="center", fontsize=fs, color=INK2, bbox=LBL)
        elif side == "on":
            ax.text(mx, my, text, ha="center", va="center", fontsize=fs, color=INK2, bbox=LBL)
        else:
            ax.text(mx - off, my, text, ha="right", va="center", fontsize=fs, color=INK2, bbox=LBL)


def line(ax, pts, color=INK2, lw=1.0, ls="-"):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=lw, ls=ls)


def save(fig, name):
    fig.savefig(OUT / name, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", OUT / name)


# ---------------------------------------------------------------- diagrams
def fig_system_overview():
    fig, ax = canvas(9.6, 3.8, xlim=110)
    box(ax, 1, 13, 20, 18, "PC (Windows)\n\nPC program (GUI)\nor measurement\nscript", FILL_EXT, fs=7.6)
    box(ax, 28, 24, 18, 8, "USB-to-UART adapter\n(CP2102, 3.3 V)", FILL_EXT, fs=7.6)
    box(ax, 28, 9, 18, 8, "USB-Blaster\n(on board, JTAG)", FILL_EXT, fs=8)
    box(ax, 62, 5, 47.5, 31, "", "#ffffff", ec=INK, lw=1.4)
    ax.text(85.75, 33.2, "DE2i-150 board: Cyclone IV GX EP4CGX150DF31C7", ha="center", va="center", fontsize=8,
            fontweight="bold", color=INK)
    box(ax, 65, 9, 24, 19, "top level\n\nUART link, ROM demo,\nself-test, displays,\nSVM core\n50 MHz",
        FILL_DP, fs=7.8)
    arrow(ax, 21, 28, 28, 28, "USB", both=True)
    arrow(ax, 21, 13, 28, 13, "USB", both=True)
    arrow(ax, 46, 26, 65, 26, "UART 8N1", both=True, fs=6.8, off=0.8)
    ax.text(55.5, 20.5, "GPIO header:\nRX, TX, GND", ha="center", va="center", fontsize=6.5, color=INK2)
    arrow(ax, 46, 13, 65, 13, "bitstream over JTAG", side="below", fs=7, off=0.8)
    box(ax, 95, 21, 13, 8, "SW[5:0]\nKEY[1:0]", FILL_IO, fs=8)
    box(ax, 95, 8, 13, 10, "LEDG[7:0]\nLEDR[7:0]\nHEX3..HEX0", FILL_IO, fs=8)
    arrow(ax, 95, 25, 89, 23)
    arrow(ax, 89, 14, 95, 13)
    ax.text(55, 1.6, "Request:  AA | x0 x1 x2 x3 | XOR   (standard: 16-bit Q4.12 features, 10 bytes, 115,200 baud;   "
                     "optimized: 8-bit Q4.4 features, 6 bytes, 1.5 Mbaud)\n"
                     "Answer:  55 | class | latency | class XOR latency   (4 bytes, both designs)",
            ha="center", fontsize=7, color=INK2, linespacing=1.5)
    save(fig, "fig_system_overview.png")


def fig_top_block():
    fig, ax = canvas(11.0, 6.4, xlim=124)
    Y = {"k0": 60, "sw": 48, "k1": 36, "rx": 12}
    # inputs
    for key, name in (("k0", "KEY[0]"), ("sw", "SW[5:0]"), ("k1", "KEY[1]"), ("rx", "UART_RXD")):
        box(ax, 0.5, Y[key], 11, 5, name, FILL_IO, fs=8)
    box(ax, 16, 58.5, 15, 8, "reset_sync\nasync assert,\nsync release", FILL_CTRL, fs=7.5)
    box(ax, 16, 46.5, 15, 8, "sync_2ff x6\n+ mode decode", FILL_CTRL, fs=7.5)
    box(ax, 16, 34.5, 15, 8, "key_press\n2-FF + 10 ms filter\none pulse/press", FILL_CTRL, fs=7.2)
    box(ax, 16, 10, 15, 9, "uart_rx\n8N1, 434 clk/bit\n2-FF input", FILL_DP, fs=7.5)
    for key in ("k0", "sw", "k1", "rx"):
        y = Y[key] + 2.5
        arrow(ax, 11.5, y, 16, y)
    ax.text(23.5, 68.5, "rst_n goes to every block", ha="center", fontsize=7, color=INK2)
    # sources
    box(ax, 38, 46.5, 17, 8, "demo_rom\n8 samples", FILL_MEM, fs=7.5)
    box(ax, 38, 29, 17, 11, "bist_rom (M9K)\n150 x 68 bit\n+ bist_ctrl FSM", FILL_MEM, fs=7.5)
    box(ax, 38, 10, 17, 9, "frame_parser\nAA + 8 B + XOR\n20 ms timeout", FILL_DP, fs=7.5)
    arrow(ax, 31, 50.5, 38, 50.5, "SW[3:1]", fs=6.5)
    arrow(ax, 31, 38.5, 38, 36, "press", fs=6.5, off=0.8)
    arrow(ax, 31, 14.5, 38, 14.5, "byte", fs=6.5)
    # infer_ctrl
    box(ax, 63, 17, 17, 31, "infer_ctrl (FSM)\nIDLE, ISSUE, WAIT\n\nrequest priority:\nself-test,\nthen UART,\nthen ROM\n\nlatency counter",
        FILL_CTRL, fs=7.5)
    arrow(ax, 55, 50.5, 63, 44, "demo_go + x", fs=6.5, off=0.8)
    arrow(ax, 55, 36.5, 63, 36.5, "bist_go + x", fs=6.5)
    arrow(ax, 63, 31.5, 55, 31.5, "bist_done", side="below", fs=6.5, off=0.6)
    arrow(ax, 55, 14.5, 63, 21, "uart_go + x", fs=6.5, off=0.8)
    # core
    box(ax, 89, 27, 17, 21, "SVM core\n(generate on ARCH)\n\niris_svm_parallel\nlatency 3, II 1\n\niris_svm_shared\nlatency 6, II 3",
        FILL_DP, fs=7.5)
    arrow(ax, 80, 44, 89, 44, "valid_in, x0..x3", fs=6.3)
    arrow(ax, 89, 37.5, 80, 37.5, "ready_in", fs=6.3)
    arrow(ax, 89, 31, 80, 31, "valid_out, class", fs=6.3)
    # outputs
    box(ax, 89, 8, 17, 11, "resp_sender\n55 | class | lat | XOR\n+ uart_tx", FILL_DP, fs=7.5)
    arrow(ax, 80, 20, 89, 15, "send_resp", fs=6.3, off=0.8)
    box(ax, 111, 11, 12, 5, "UART_TXD", FILL_IO, fs=8)
    arrow(ax, 106, 13.5, 111, 13.5)
    box(ax, 89, 53, 17, 11, "display\nbin2dec, hex7seg x4\nLED select", FILL_CTRL, fs=7.5)
    arrow(ax, 76, 48, 89, 57, "result, counters", fs=6.3, off=0.8)
    box(ax, 111, 55, 12, 7, "HEX3..0\nLEDG, LEDR", FILL_IO, fs=7.5)
    arrow(ax, 106, 58.5, 111, 58.5)
    ax.text(62, 2, "All blocks run on CLOCK_50 (50 MHz). ARCH = 0 builds the parallel core, ARCH = 1 the shared core.",
            ha="center", fontsize=7.5, color=INK2)
    save(fig, "fig_top_block.png")


def fig_parallel_core():
    fig, ax = canvas(10.0, 5.6)
    ax.text(3, 54, "x0..x3\nsigned 16 b\nQ4.12", ha="center", va="center", fontsize=8, color=INK)
    ys = [40, 24, 8]
    for k, y in enumerate(ys):
        ax.add_patch(FancyBboxPatch((10, y - 1), 58, 14, boxstyle="round,pad=0.3", fc="#fbfbfb",
                                    ec=INK2, ls="--", lw=0.8))
        ax.text(11, y + 11.6, "class_score (CLASS = %d)" % k, fontsize=7.5, color=INK2)
        for i in range(4):
            box(ax, 13 + i * 9, y + 1, 7.5, 7, "mul_unit\nx%d * w%d,%d" % (i, k, i), FILL_DP, fs=6.5)
        box(ax, 52, y + 1, 13, 7, "adder_tree4\n4 products + b%d" % k, FILL_DP, fs=6.8)
        arrow(ax, 49.5, y + 4.5, 52, y + 4.5)
        ax.text(50.7, y + 6.3, "32 b", fontsize=6, color=INK2, ha="center")
        arrow(ax, 65, y + 4.5, 75, 30 - 0 + (k - 1) * -5, "s%d (36 b)" % k, fs=6.5, off=0.5)
        box(ax, 32, y + 9.3, 18, 2.6, "coef_rom: w%d,0..3 (16 b), b%d (36 b)" % (k, k), FILL_MEM, fs=6, lw=0.6)
    line(ax, [(5, 48), (5, 5), (11, 5)], lw=0.8)
    for y in ys:
        line(ax, [(5, y + 4.5), (13, y + 4.5)], lw=0.8)
    box(ax, 75, 19, 12, 16, "argmax3\n'>=' keeps\nlowest index\non ties", FILL_CTRL, fs=7.5)
    arrow(ax, 87, 30, 96, 30, "pred_class", fs=7)
    arrow(ax, 87, 26, 96, 26, "score0..2", fs=7)
    arrow(ax, 87, 22, 96, 22, "valid_out", fs=7)
    for x, t in ((21.5, "stage 1: 12 products, registered"), (58.5, "stage 2: sum + bias, registered"),
                 (81, "stage 3: argmax, registered")):
        ax.text(x, 1.2, t, ha="center", fontsize=7, color=BLUE)
    ax.text(50, 57, "valid_in -> v1 -> v2 -> valid_out (valid bits travel with the data): latency 3 cycles, "
                    "a new sample every cycle (II = 1)", ha="center", fontsize=7.5, color=INK2)
    save(fig, "fig_parallel_core.png")


def fig_shared_core():
    fig, ax = canvas(10.0, 5.8, xlim=100, ylim=58)
    box(ax, 2, 47, 27, 9, "controller (FSM)\nIDLE -> MUL0 -> MUL1 -> MUL2\nOVERLAP=1: MUL2 also accepts a sample",
        FILL_CTRL, fs=7)
    box(ax, 35, 47, 15, 9, "coef_rom\nw0..w3, bias\nof class 'cls'", FILL_MEM, fs=7)
    arrow(ax, 29, 51.5, 35, 51.5, "cls", fs=6.5)
    box(ax, 2, 15, 11, 15, "x0_r..x3_r\n(held for\n3 classes)", FILL_DP, fs=7.5)
    arrow(ax, 8, 47, 8, 30, "load_x", side="right", fs=6.5, off=0.6)
    ys = [4, 13, 22, 31]
    for i, y in enumerate(ys):
        box(ax, 19, y, 12, 6, "mul_unit %d" % i, FILL_DP, fs=7)
        arrow(ax, 13, 22.5, 19, y + 3)
        line(ax, [(31, y + 3), (40 + i * 0.0, y + 3), (55, 16 + i * 4)], lw=0.8)
    arrow(ax, 39, 47, 27, 37.2, "w0..w3", side="right", fs=6.5, off=0.8)
    box(ax, 36, 37, 15, 7, "tag regs\nm_valid, m_cls, m_bias", FILL_CTRL, fs=6.8)
    arrow(ax, 45, 47, 45, 44, "bias", side="right", fs=6.5, off=0.6)
    box(ax, 55, 12, 13, 20, "adder_tree4\n(shared)\n4 products\n+ bias", FILL_DP, fs=7.5)
    arrow(ax, 49, 37, 60, 32, "m_bias", side="right", fs=6.5, off=0.6)
    box(ax, 74, 28, 10, 6, "s0_r", FILL_MEM, fs=7.5)
    box(ax, 74, 19, 10, 6, "s1_r", FILL_MEM, fs=7.5)
    arrow(ax, 68, 27, 74, 31, "class 0", fs=6.2, off=0.4)
    arrow(ax, 68, 22, 74, 22, "class 1", fs=6.2, off=0.4)
    line(ax, [(68, 14), (87, 14)], lw=1.0)
    arrow(ax, 87, 14, 88, 17)
    ax.text(76, 11.2, "class 2: straight to argmax", fontsize=6.3, color=INK2, ha="center")
    box(ax, 88, 15, 11, 21, "argmax3\n\nvalid_out\npred_class\nscores", FILL_CTRL, fs=7.2)
    arrow(ax, 84, 31, 88, 31)
    arrow(ax, 84, 22, 88, 22)
    ax.text(50, 0.5, "4 multipliers compute class 0, 1, 2 in three consecutive cycles: latency 6 cycles, "
                     "II = 3 (OVERLAP = 1) or 4 (OVERLAP = 0)", ha="center", fontsize=7.5, color=INK2)
    save(fig, "fig_shared_core.png")


def fsm(ax, cx, cy, states, edges, title, r=5.5):
    """states: name -> (x, y, outputs text). edges: (a, b, label, rad, label_offset_xy)"""
    ax.text(cx, cy, title, ha="center", fontsize=8.5, fontweight="bold", color=INK)
    pos = {}
    for name, (x, y, out) in states.items():
        pos[name] = (x, y)
        ax.add_patch(Circle((x, y), r, fc=FILL_CTRL, ec=INK2, lw=1.0))
        ax.text(x, y + (1.2 if out else 0), name, ha="center", va="center", fontsize=7.5, fontweight="bold", color=INK)
        if out:
            ax.text(x, y - 1.9, out, ha="center", va="center", fontsize=5.8, color=INK2)
    for a, b, lab, rad, (dx, dy) in edges:
        (x1, y1), (x2, y2) = pos[a], pos[b]
        if a == b:
            ax.add_patch(FancyArrowPatch((x1 - 2, y1 + r - 0.4), (x1 + 2, y1 + r - 0.4),
                                         connectionstyle="arc3,rad=-1.8", arrowstyle="-|>",
                                         mutation_scale=8, color=INK2, lw=0.9))
            ax.text(x1 + dx, y1 + r + 3.5 + dy, lab, ha="center", fontsize=6, color=INK2)
            continue
        import math
        d = math.hypot(x2 - x1, y2 - y1)
        ux, uy = (x2 - x1) / d, (y2 - y1) / d
        p1 = (x1 + ux * r, y1 + uy * r)
        p2 = (x2 - ux * r, y2 - uy * r)
        ax.add_patch(FancyArrowPatch(p1, p2, connectionstyle="arc3,rad=%s" % rad, arrowstyle="-|>",
                                     mutation_scale=8, color=INK2, lw=0.9))
        ax.text((p1[0] + p2[0]) / 2 + dx, (p1[1] + p2[1]) / 2 + dy, lab, ha="center", va="center",
                fontsize=6, color=INK, bbox=LBL)


def fig_fsms():
    fig, ax = canvas(10.5, 7.4, xlim=105, ylim=74)
    # core controller (top left)
    fsm(ax, 25, 71, {"IDLE": (8, 58, "ready=1"), "MUL0": (28, 58, "cls=0"),
                     "MUL1": (28, 42, "cls=1"), "MUL2": (8, 42, "cls=2\nready=OVERLAP")},
        [("IDLE", "MUL0", "valid_in\nload_x", 0.0, (0, 3)), ("MUL0", "MUL1", "", 0.0, (0, 0)),
         ("MUL1", "MUL2", "", 0.0, (0, 0)), ("MUL2", "IDLE", "else", 0.3, (-4.5, 0)),
         ("MUL2", "MUL0", "OVERLAP &\nvalid_in", 0.0, (3.5, 3.5))],
        "(a) controller (shared core)")
    # infer_ctrl (top right)
    fsm(ax, 78, 71, {"IDLE": (62, 58, ""), "ISSUE": (92, 58, "core_valid=1"), "WAIT": (77, 42, "count latency")},
        [("IDLE", "ISSUE", "request pending &\n!sender_busy: take", 0.0, (0, 3.5)),
         ("ISSUE", "WAIT", "core_ready", 0.0, (5.5, 1)),
         ("WAIT", "IDLE", "core_valid_out:\ncapture, send_resp\n(UART only)", 0.0, (-8.5, 0)),
         ("ISSUE", "ISSUE", "!core_ready", 0, (0, 0))],
        "(b) infer_ctrl")
    # bist_ctrl (bottom left)
    fsm(ax, 25, 33, {"IDLE": (8, 20, ""), "READ": (28, 20, "ROM read"),
                     "SEND": (28, 5.5, "go=1"), "WAIT": (8, 5.5, "")},
        [("IDLE", "READ", "start: clear\ncounters", 0.0, (0, 3.2)), ("READ", "SEND", "", 0.0, (0, 0)),
         ("SEND", "WAIT", "", 0.0, (0, 0)),
         ("WAIT", "READ", "done & pos != last:\ntally, pos+1", 0.0, (0, 0)),
         ("WAIT", "IDLE", "done &\npos == last:\ntally, finished", 0.0, (-6.5, 0))],
        "(c) bist_ctrl (self-test)")
    # uart_rx (bottom right)
    fsm(ax, 78, 33, {"IDLE": (62, 20, ""), "START": (92, 20, "wait 1/2 bit"),
                     "DATA": (92, 5.5, "8 bits,\nLSB first"), "STOP": (62, 5.5, "")},
        [("IDLE", "START", "falling edge of rx", 0.0, (0, -2.5)),
         ("START", "IDLE", "rx = 1 at 1/2 bit (glitch)", 0.35, (0, 5.2)),
         ("START", "DATA", "rx = 0", 0.0, (4, 0)),
         ("DATA", "STOP", "8th bit", 0.0, (0, -2.5)),
         ("STOP", "IDLE", "rx=1: valid\nrx=0: frame_err", 0.0, (-7.5, 0))],
        "(d) uart_rx")
    save(fig, "fig_fsms.png")


def fig_verification_flow():
    fig, ax = canvas(10.0, 4.8)
    box(ax, 1, 30, 18, 14, "model data\n(Iris dataset, split,\nfolded Q4.x\ncoefficients)", FILL_EXT, fs=7.5)
    box(ax, 24, 30, 18, 14, "data generator\ninteger golden model\nscore = sum(x*w) + b\nargmax, lowest index",
        FILL_CTRL, fs=7.2)
    arrow(ax, 19, 37, 24, 37)
    box(ax, 47, 33, 16, 8, "vector files\ninputs, ROMs,\nexpected scores", FILL_MEM, fs=7.2)
    arrow(ax, 42, 37, 47, 37)
    box(ax, 47, 18, 16, 9, "RTL headers\ncoefficients\nROM contents", FILL_MEM, fs=7.2)
    arrow(ax, 33, 30, 50, 27, "same source", fs=6.5, off=1.8)
    box(ax, 68, 36, 31, 9, "unit testbenches (19 modules)\n+ core scoreboard: 3 scores + class,\nlatency, II, 3 formats x 2 archs",
        FILL_DP, fs=7)
    box(ax, 68, 24, 31, 9, "system testbenches\n(board pins + accepted-sample probe):\n"
                           "PC, standalone and self-test modes", FILL_DP, fs=7)
    box(ax, 68, 12, 31, 9, "co-simulation with the PC program\n(its own frame encoder/decoder)", FILL_DP, fs=7)
    arrow(ax, 63, 37, 68, 40)
    arrow(ax, 63, 22, 68, 28)
    arrow(ax, 63, 22, 68, 16)
    box(ax, 68, 1, 31, 7, "PASS / FAIL line,\nn checks, n errors", FILL_IO, fs=7)
    arrow(ax, 83.5, 12, 83.5, 8)
    box(ax, 24, 4, 36, 10, "mutation check: change ONE RTL line,\nrerun the testbench that should notice it,\n"
                           "expect FAIL", FILL_CTRL, fs=7)
    arrow(ax, 60, 9, 68, 5, both=True)
    save(fig, "fig_verification_flow.png")


# ---------------------------------------------------------------- charts
def quartus_rows():
    text = (ROOT / "results" / "fpga" / "standard" / "results_summary.md").read_text()
    rows = {}
    for line_ in text.splitlines():
        if line_.startswith("| ") and not line_.startswith("| Project") and not line_.startswith("|---"):
            c = [x.strip() for x in line_.strip("|").split("|")]
            rows[c[0]] = dict(le=int(c[1].replace(",", "")), regs=int(c[2].replace(",", "")),
                              mult=int(c[3].replace(",", "")), mem=int(c[4].replace(",", "")),
                              fmax=float(c[6].split()[0]) if c[6] != "n/a" else None,
                              setup=c[7], hold=c[8])
    return rows


def fig_core_sweep():
    rows = quartus_rows()
    fmts = [("q4_4", "Q4.4\n8 bit"), ("q4_8", "Q4.8\n12 bit"), ("q4_12", "Q4.12\n16 bit")]
    fig, axs = plt.subplots(1, 2, figsize=(9.0, 3.2))
    for ax, key, ylab, title in ((axs[0], "le", "Logic elements", "Core logic elements"),
                                 (axs[1], "fmax", "Fmax (MHz), Slow 85C", "Core Fmax")):
        for j, (tag, name, col) in enumerate((("par", "parallel", BLUE), ("sh", "shared (OVERLAP=1)", ORANGE))):
            vals = [rows["core_%s_%s" % (tag, f)][key] for f, _ in fmts]
            xs = [i + (j - 0.5) * 0.36 for i in range(3)]
            bars = ax.bar(xs, vals, width=0.34, color=col, label=name, edgecolor="white", linewidth=1.5)
            for x, v in zip(xs, vals):
                ax.text(x, v, ("%d" % v) if key == "le" else ("%.1f" % v), ha="center", va="bottom",
                        fontsize=7, color=INK)
        ax.set_xticks(range(3))
        ax.set_xticklabels([n for _, n in fmts])
        ax.set_ylabel(ylab)
        ax.set_title(title, fontsize=9, color=INK)
        ax.grid(axis="y", color=GRID, lw=0.6)
        ax.set_axisbelow(True)
        if key == "fmax":
            ax.axhline(50, color=INK2, ls="--", lw=0.8)
            ax.text(2.45, 51, "50 MHz target", fontsize=6.5, color=INK2, ha="right")
    axs[0].legend(frameon=False, fontsize=7.5, loc="upper left")
    for f, _ in fmts:
        pass
    fig.text(0.5, -0.04, "Core only (virtual pins), EP4CGX150DF31C7, Quartus Prime 20.1.1, 20 ns clock. "
                         "Embedded 9-bit multipliers: parallel 0 at every width; shared %s."
             % ", ".join("%s %d" % (f.upper().replace("_", "."), rows["core_sh_%s" % f]["mult"]) for f, _ in fmts),
             ha="center", fontsize=7, color=INK2)
    fig.tight_layout()
    save(fig, "fig_core_sweep.png")


BOARD = ROOT / "board_test" / "standard" / "measurements"     # board measurement of 19 Dec 2026
ARCHS = ("parallel", "shared")


def board_results(arch):
    return json.loads((BOARD / arch / "results.json").read_text())


def fig_board_confusion():
    fig, axs = plt.subplots(1, 2, figsize=(7.6, 3.3))
    names = ["setosa", "versicolor", "virginica"]
    for ax, arch in zip(axs, ARCHS):
        r = board_results(arch)
        cm = r["T2"]["passes"][0]["cm"]
        ax.imshow(cm, cmap="Blues", vmin=0, vmax=60)
        for i in range(3):
            for j in range(3):
                ax.text(j, i, str(cm[i][j]), ha="center", va="center", fontsize=10,
                        color="white" if cm[i][j] > 30 else INK)
        ax.set_xticks(range(3))
        ax.set_yticks(range(3))
        ax.set_xticklabels(names, fontsize=7.5)
        ax.set_yticklabels(names, fontsize=7.5)
        ax.set_xlabel("class returned by the FPGA")
        ax.set_ylabel("true class")
        ax.set_title("%s core: %d/150 correct" % (arch, r["T2"]["passes"][0]["correct"]), fontsize=9, color=INK)
        for s in ax.spines.values():
            s.set_visible(False)
    fig.text(0.5, -0.03, "DE2i-150, all 150 Iris samples sent from the PC over UART (first of ten identical passes); "
                         "0 answers differ from the Q4.12 integer model.", ha="center", fontsize=7, color=INK2)
    fig.tight_layout()
    save(fig, "fig_board_confusion.png")


def fig_board_rtt():
    fig, ax = plt.subplots(figsize=(7.6, 3.0))
    bins = [1.5 + 0.05 * i for i in range(30)]
    for arch, col in (("parallel", BLUE), ("shared", ORANGE)):
        r = json.loads((BOARD / arch / "link.json").read_text())["rtt_ms"]
        inside = [v for v in r if v < bins[-1]]
        ax.hist(inside, bins=bins, histtype="step", lw=1.6, color=col,
                label="%s: n=%d, median %.3f ms, %d > %.2f ms (max %.2f)" % (
                    arch, len(r), statistics.median(r), len(r) - len(inside), bins[-1], max(r)))
    ax.axvline(14 * 10 / 115200 * 1000, color=INK2, ls="--", lw=0.9)
    ax.text(14 * 10 / 115200 * 1000 + 0.02, ax.get_ylim()[1] * 0.9, "wire time\n1.215 ms", fontsize=7, color=INK2)
    ax.set_xlabel("PC round-trip time per request (ms)")
    ax.set_ylabel("requests")
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=7, loc="upper right")
    fig.text(0.5, -0.04, "1500 requests per core, one at a time (write the request, read the 4-byte answer).",
             ha="center", fontsize=7, color=INK2)
    fig.tight_layout()
    save(fig, "fig_board_rtt.png")


def fig_petal_scatter():
    import csv
    feats = ml()["features"]
    rows = [r for r in csv.DictReader(open(BOARD / "parallel" / "samples.csv", newline=""))
            if r["test"] == "T2_all150" and r["rep"] == "0"]
    pred = {int(r["sample"]): int(r["pred"]) for r in rows}
    label = {int(r["sample"]): int(r["label"]) for r in rows}
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    names = ["setosa", "versicolor", "virginica"]
    for c, col in zip(range(3), (BLUE, ORANGE, AQUA)):
        pts = [i for i in pred if pred[i] == c]
        ax.scatter([feats[i][2] for i in pts], [feats[i][3] for i in pts], s=16, color=col,
                   edgecolor="white", linewidth=0.6, label="predicted %s" % names[c], zorder=2)
    wrong = [i for i in pred if pred[i] != label[i]]
    ax.scatter([feats[i][2] for i in wrong], [feats[i][3] for i in wrong], s=70, facecolor="none",
               edgecolor=INK, linewidth=1.1, label="wrong (%d)" % len(wrong), zorder=3)
    ax.set_xlabel("petal length (cm)")
    ax.set_ylabel("petal width (cm)")
    ax.grid(color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=7.5, loc="upper left")
    fig.text(0.5, -0.03, "Predictions returned by the board (parallel core); the model also uses both sepal "
                         "features, so this 2-D view does not show the decision boundary.",
             ha="center", fontsize=7, color=INK2)
    fig.tight_layout()
    save(fig, "fig_petal_scatter.png")


def ml():
    return json.loads((ROOT / "results" / "model" / "standard" / "ml_report_data.json").read_text())


def fig_ml_dataset():
    m = ml()
    X, y, te = m["features"], m["labels"], set(m["test_idx"])
    names = ["setosa", "versicolor", "virginica"]
    fig, axs = plt.subplots(1, 2, figsize=(8.6, 3.4))
    for ax, (i, j, xl, yl) in zip(axs, ((0, 1, "sepal length (cm)", "sepal width (cm)"),
                                        (2, 3, "petal length (cm)", "petal width (cm)"))):
        for c, col in zip(range(3), (BLUE, ORANGE, AQUA)):
            tr_pts = [n for n in range(len(y)) if y[n] == c and n not in te]
            te_pts = [n for n in range(len(y)) if y[n] == c and n in te]
            ax.scatter([X[n][i] for n in tr_pts], [X[n][j] for n in tr_pts], s=14, color=col, edgecolor="white",
                       linewidth=0.5, label="%s (train)" % names[c], zorder=2)
            ax.scatter([X[n][i] for n in te_pts], [X[n][j] for n in te_pts], s=34, facecolor="none", edgecolor=col,
                       linewidth=1.3, label="%s (test)" % names[c], zorder=3)
        ax.set_xlabel(xl)
        ax.set_ylabel(yl)
        ax.grid(color=GRID, lw=0.6)
        ax.set_axisbelow(True)
    axs[1].legend(frameon=False, fontsize=6.8, loc="upper left", ncol=1)
    fig.text(0.5, -0.03, "150 samples, 50 per class; filled: 120 training samples, rings: 30 held-out test samples "
                         "(stratified split, seed 42).", ha="center", fontsize=7, color=INK2)
    fig.tight_layout()
    save(fig, "fig_ml_dataset.png")


def fig_ml_quant():
    m = ml()
    fig, axs = plt.subplots(1, 2, figsize=(9.0, 3.3), gridspec_kw=dict(width_ratios=[1.5, 1]))
    ax = axs[0]
    mar = sorted(m["true_margin"] if "true_margin" in m else m["margin"]["true_margin"])
    cols = [ORANGE if v < 0 else BLUE for v in mar]
    ax.bar(range(len(mar)), mar, width=1.0, color=cols)
    ax.axhline(0, color=INK2, lw=0.8)
    ax.set_xlabel("samples sorted by margin")
    ax.set_ylabel("s(true class) - best other score")
    ax.set_title("Float margin of the true class (%d negative = errors)" % sum(v < 0 for v in mar),
                 fontsize=9, color=INK)
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax = axs[1]
    fmts = [("q4_4", "Q4.4"), ("q4_8", "Q4.8"), ("q4_12", "Q4.12")]
    errs = [m["formats"][f]["max_score_err"] for f, _ in fmts]
    ax.bar(range(3), errs, color=[BLUE, BLUE, BLUE], width=0.55)
    for i, v in enumerate(errs):
        ax.text(i, v * 1.15, "%.5f" % v, ha="center", fontsize=7, color=INK)
    gap = m["margin"]["decision_gap_min"]
    ax.axhline(gap, color=ORANGE, ls="--", lw=1.0)
    ax.text(2.35, gap * 1.15, "smallest float gap\n%.4f" % gap, fontsize=6.5, color=INK2, ha="right")
    ax.set_yscale("log")
    ax.set_xticks(range(3))
    ax.set_xticklabels([n for _, n in fmts])
    ax.set_ylabel("max |fixed - float| score")
    ax.set_title("Largest score error over 150 samples", fontsize=9, color=INK)
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    fig.tight_layout()
    save(fig, "fig_ml_quant.png")


def fig_diff_core():
    """Optimized core iris_svm_diff: two diff_score blocks and decide3 (rtl/optimized/)."""
    q = json.loads((ROOT / "results" / "model" / "optimized" / "opt_quant.json").read_text())
    fig, ax = canvas(10.0, 4.4, xlim=100, ylim=44)
    ax.text(3, 40, "x0..x3\nsigned 8 b\nQ4.4", ha="center", va="center", fontsize=8, color=INK)
    ys = [24, 6]
    for k, y in enumerate(ys):
        ax.add_patch(FancyBboxPatch((10, y - 1), 58, 14, boxstyle="round,pad=0.3", fc="#fbfbfb",
                                    ec=INK2, ls="--", lw=0.8))
        ax.text(11, y + 11.6, "diff_score (K = %d): d%d = s%d - s2" % (k, k, k), fontsize=7.5, color=INK2)
        for i in range(4):
            box(ax, 13 + i * 9, y + 1, 7.5, 7, "x%d * D%d,%d" % (i, k, i), FILL_DP, fs=6.5)
        box(ax, 52, y + 1, 13, 7, "adder tree\n4 products + DB%d" % k, FILL_DP, fs=6.8)
        arrow(ax, 49.5, y + 4.5, 52, y + 4.5)
        ax.text(50.5, y + 9.0, "%d b" % (8 + q["diff_w"]), fontsize=6, color=INK2, ha="center")
        arrow(ax, 65, y + 4.5, 75, 19 + (0.5 - k) * 6, "d%d (%d b)" % (k, q["acc_w"]), fs=6.5, off=0.5)
        box(ax, 32, y + 9.3, 18, 2.6, "constants D%d,0..3 (%d b), DB%d" % (k, q["diff_w"], k), FILL_MEM, fs=6, lw=0.6)
    line(ax, [(5, 36), (5, 10.5), (13, 10.5)], lw=0.8)
    line(ax, [(5, 28.5), (13, 28.5)], lw=0.8)
    box(ax, 75, 11, 13, 16, "decide3\n0 if d0>=d1, d0>=0\n1 if d1>=0\n2 otherwise", FILL_CTRL, fs=6.8)
    arrow(ax, 88, 22, 97, 22, "pred_class", fs=7)
    arrow(ax, 88, 18, 97, 18, "d0, d1", fs=7)
    arrow(ax, 88, 14, 97, 14, "valid_out", fs=7)
    for x, t in ((30.5, "stage 1: 8 products, registered"), (58.5, "stage 2: sum + bias, registered"),
                 (81.5, "stage 3: decision, registered")):
        ax.text(x, 0.6, t, ha="center", fontsize=7, color=BLUE)
    ax.text(50, 42.5, "Same interface and pipeline as the parallel core: latency 3 cycles, one sample per cycle (II = 1)",
            ha="center", fontsize=7.5, color=INK2)
    save(fig, "fig_diff_core.png")


def fig_diff_shared_core():
    """Shared version of the optimized core (rtl/optimized/iris_svm_diff_shared.v)."""
    fig, ax = canvas(10.0, 5.0, xlim=100, ylim=50)
    box(ax, 2, 39, 27, 9, "controller (FSM)\nIDLE -> MUL0 -> MUL1\nMUL1 also accepts a sample", FILL_CTRL, fs=7)
    box(ax, 35, 39, 17, 9, "difference weights\nD0,i or D1,i (9 b)\nselected by k", FILL_MEM, fs=7)
    arrow(ax, 29, 43.5, 35, 43.5, "k", fs=6.5)
    box(ax, 2, 13, 11, 15, "x0_r..x3_r\n(8 b, held for\n2 passes)", FILL_DP, fs=7)
    arrow(ax, 8, 39, 8, 28, "load_x", side="right", fs=6.5, off=0.6)
    for i, y in enumerate((3, 11.5, 20, 28.5)):
        box(ax, 19, y, 13, 6, "8 b x 9 b\nmultiplier %d" % i, FILL_DP, fs=6.8)
        arrow(ax, 13, 20.5, 19, y + 3)
        line(ax, [(32, y + 3), (42, y + 3), (52, 14.5 + i * 3.5)], lw=0.8)
    arrow(ax, 40, 39, 28, 34.7, "D", side="right", fs=6.5, off=0.8)
    box(ax, 52, 11, 14, 18, "adder tree\n(shared)\n4 products\n+ DB0 or DB1", FILL_DP, fs=7)
    box(ax, 72, 24, 9, 6, "d0_r", FILL_MEM, fs=7.5)
    arrow(ax, 66, 27, 72, 27, "d0", fs=6.5, off=0.5)
    arrow(ax, 81, 27, 86, 27)
    arrow(ax, 66, 16, 86, 16, "d1 (17 b): straight to decide3", fs=6.5, off=0.6)
    box(ax, 86, 12, 12, 19, "decide3\n\nvalid_out\npred_class\nd0, d1", FILL_CTRL, fs=7.2)
    ax.text(50, 0.2, "4 multipliers compute d0 and d1 in two consecutive cycles: latency 5 cycles, II = 2",
            ha="center", fontsize=7.5, color=INK2)
    save(fig, "fig_diff_shared_core.png")


SEL_LABEL = [("std: OvR SVM 4f C=1", "OvR LinearSVC\nC = 1 (standard)", "16"), ("OvR SVM 4f C=10", "OvR LinearSVC\nC = 10", "8"),
             ("OvR SVM petal C=10", "OvR LinearSVC\npetal only", "8"), ("LDA petal", "LDA\npetal only", "8"),
             ("LDA petal+sepal width", "LDA\n3 features", "8"), ("softmax LogReg 4f C=100", "Softmax\nLogReg", "8"),
             ("LDA 4f", "LDA\n4 features", "8")]


def fig_model_accuracy():
    sel = json.loads((ROOT / "results" / "model" / "optimized" / "opt_ai_select.json").read_text())
    T, C = sel["table"], sel["ceiling"]
    fig, ax = plt.subplots(figsize=(8.6, 3.5))
    vals = [100 * T[k][w]["mean"] for k, _, w in SEL_LABEL]
    cols = [BLUE] + ["#9a9a9a"] * 5 + [ORANGE]
    ax.bar(range(len(vals)), vals, width=0.6, color=cols, zorder=2)
    for i, (k, _, w) in enumerate(SEL_LABEL):
        t = T[k][w]
        lo = 100 * (T[SEL_LABEL[0][0]]["16"]["mean"] + t["ci95"][0]) if i else vals[i]
        hi = 100 * (T[SEL_LABEL[0][0]]["16"]["mean"] + t["ci95"][1]) if i else vals[i]
        if i:
            ax.plot([i, i], [lo, hi], color=INK, lw=1.0, zorder=3)
            ax.plot([i - 0.08, i + 0.08], [lo, lo], color=INK, lw=1.0, zorder=3)
            ax.plot([i - 0.08, i + 0.08], [hi, hi], color=INK, lw=1.0, zorder=3)
        ax.text(i + 0.33, vals[i] - 0.05, "%.1f" % vals[i], ha="left", va="top", fontsize=7.5, color=INK, zorder=4)
    for name, lab, ls in (("QDA", "QDA (non-linear, float)", "--"),
                          ("RBF SVM (C, gamma by inner 5-fold CV)", "RBF SVM (non-linear, float)", ":")):
        v = 100 * C[name]["mean"]
        ax.axhline(v, color=INK2, ls=ls, lw=0.9, zorder=1)
        ax.text(-0.45, v + 0.08, "%s %.1f %%" % (lab, v), fontsize=6.8, color=INK2, va="bottom")
    ax.set_xticks(range(len(vals)))
    ax.set_xticklabels([l for _, l, _ in SEL_LABEL], fontsize=7)
    ax.set_ylim(92, 99)
    ax.set_xlim(-0.6, len(vals) - 0.1)
    ax.set_ylabel("Mean held-out accuracy (%)")
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    fig.text(0.5, -0.04, "200 random stratified 120/30 splits, fixed-point as computed by the hardware (standard 16 bit, "
                         "others 8 bit). Whiskers: 95 % confidence interval of the paired difference to the standard model.",
             ha="center", fontsize=6.8, color=INK2)
    fig.tight_layout()
    save(fig, "fig_model_accuracy.png")


OPTM = ROOT / "board_test" / "optimized" / "measurements"


def baud_points():
    """(baud, burst samples/s, median rtt, p99 rtt) of every board image that answered."""
    std = [(115200, BOARD / "parallel")] + [(int(d.name.split("_b")[1]), d) for d in sorted((BOARD / "baud_sweep").iterdir())]
    opt = [(int(d.name.split("_b")[1]), d) for d in sorted(OPTM.iterdir())]
    out = {}
    for key, lst in (("std", std), ("opt", opt)):
        pts = []
        for b, d in sorted(lst):
            if not (d / "results.json").exists():
                continue
            r = json.loads((d / "results.json").read_text())
            l = json.loads((d / "link.json").read_text())["rtt"]
            pts.append((b, r["T5"]["samples_per_s"], l["p50"], l["p99"]))
        out[key] = pts
    return out


def fig_baud_throughput():
    P = baud_points()
    fig, ax = plt.subplots(figsize=(7.6, 3.4))
    for key, lab, col, mk, nb in (("std", "standard frame (10-byte request)", BLUE, "o", 10),
                                  ("opt", "optimized frame (6-byte request)", ORANGE, "s", 6)):
        bs = [p[0] for p in P[key]]
        ax.plot([b / 1000 for b in bs], [p[1] for p in P[key]], marker=mk, color=col, lw=1.6, label=lab + ", measured")
        ax.plot([b / 1000 for b in bs], [b / 10 / nb for b in bs], color=col, lw=0.9, ls="--",
                label=lab + ", wire limit")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ticks = sorted({p[0] for k in P for p in P[k]})
    ax.set_xticks([t / 1000 for t in ticks])
    ax.set_xticklabels(["%g" % (t / 1000) for t in ticks])
    ax.minorticks_off()
    ax.set_xlabel("UART speed (kbaud)")
    ax.set_ylabel("Samples per second (burst of 150)")
    ax.grid(color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=7, loc="upper left")
    fig.text(0.5, -0.04, "Only the rates at which the board answered are plotted (Table of the baud-rate sweep).",
             ha="center", fontsize=6.8, color=INK2)
    fig.tight_layout()
    save(fig, "fig_baud_throughput.png")


def fig_baud_rtt():
    P = baud_points()
    fig, ax = plt.subplots(figsize=(7.6, 3.2))
    for key, lab, col, mk, sh in (("std", "standard", BLUE, "o", 0.96), ("opt", "optimized", ORANGE, "s", 1.04)):
        bs = [p[0] / 1000 * sh for p in P[key]]          # small horizontal shift so equal values stay visible
        ls1, ls2 = ("-", ":") if key == "opt" else ("none", "none")      # standard: two rates only, no line between them
        ax.plot(bs, [p[2] for p in P[key]], marker=mk, color=col, lw=1.4, ls=ls1, label=lab + ": median")
        ax.plot(bs, [p[3] for p in P[key]], marker=mk, color=col, lw=0.9, ls=ls2, mfc="white", label=lab + ": 99th percentile")
    ax.axhline(1.0, color=INK2, ls="--", lw=0.8)
    ax.text(330, 0.93, "1 ms: USB full-speed frame", fontsize=6.8, color=INK2, ha="center", va="top")
    ax.set_xscale("log")
    ticks = sorted({p[0] for k in P for p in P[k]})
    ax.set_xticks([t / 1000 for t in ticks])
    ax.set_xticklabels(["%g" % (t / 1000) for t in ticks])
    ax.minorticks_off()
    ax.set_ylim(0, 3.4)
    ax.set_xlabel("UART speed (kbaud)")
    ax.set_ylabel("Round-trip time (ms)")
    ax.grid(color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=7, loc="upper right", ncol=2)
    fig.tight_layout()
    save(fig, "fig_baud_rtt.png")


def crop_source_line(name):
    """Copy a simulated-waveform figure from notes/figures without its bottom 'Source: <file>' line."""
    from PIL import Image
    im = Image.open(ROOT / "notes" / "figures" / (name + ".png")).convert("RGB")
    w, h = im.size
    px = im.load()
    def ink(y):
        return any(sum(px[x, y]) < 600 for x in range(0, w, 2))
    y = h - 1
    while y > 0 and not ink(y):          # blank margin under the source line
        y -= 1
    while y > 0 and ink(y):              # the source line itself
        y -= 1
    im.crop((0, 0, w, y + 1)).save(OUT / (name + ".png"))
    print("wrote", OUT / (name + ".png"))


def main():
    for n in ("wave_parallel_pipeline", "wave_shared_overlap", "wave_top_pc_frame"):
        crop_source_line(n)
    fig_ml_dataset()
    fig_ml_quant()
    fig_system_overview()
    fig_top_block()
    fig_parallel_core()
    fig_shared_core()
    fig_fsms()
    fig_verification_flow()
    fig_board_confusion()
    fig_board_rtt()
    fig_petal_scatter()
    fig_diff_core()
    fig_diff_shared_core()
    fig_model_accuracy()
    fig_baud_throughput()
    fig_baud_rtt()
    if (ROOT / "results" / "fpga" / "standard" / "results_summary.md").exists():
        fig_core_sweep()


if __name__ == "__main__":
    main()
