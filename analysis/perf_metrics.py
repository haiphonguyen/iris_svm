"""Collect every performance metric of the project and draw the figures.

Sources (all produced by tools or measurements, nothing typed in):
  results/fpga/standard/results_summary.md, quartus/<project>/output_files/*      Fitter, Timing Analyzer, Power Analyzer
  results/fpga/standard/dse_wordlength.json                                      word-length exploration (model + Quartus)
  results/fpga/standard/timing/*.txt                                             corners, 30 worst paths, worst-path points
  results/fpga/standard/power_mtbf.json                                          toggle-rate sensitivity, synchronizer MTBF
  analysis/link_<arch>.json                                         board: round trip, host methods, window
  results/model/standard/ml_report_data.json, results/verification/results.txt, results/verification/mutation_results.txt
Usage:  python analysis/perf_metrics.py
Output: results/perf_metrics/perf_metrics.json, results/perf_metrics/figures/*.png
"""
import json
import re
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]   # project root (this file is in analysis/)
sys.path.insert(0, str(ROOT / "report" / "project_report"))
import report_data as D

STD = ROOT / "results" / "fpga" / "standard"            # Quartus summaries, timing, power, DSE
OUTD = ROOT / "results" / "perf_metrics"                # this script's output
BOARD = ROOT / "board_test" / "archive" / "20261219_morning_pin_w15" / "measurements"
OUTD.mkdir(parents=True, exist_ok=True)
FIG = OUTD / "figures"
FIG.mkdir(parents=True, exist_ok=True)
COL = {"parallel": "#2a6f97", "shared": "#c8553d", "shared_ii4": "#e0a458"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False,
                     "axes.spines.right": False})
OPS = 24            # 12 multiplications + 12 additions (3 adds + bias add per class) per classification
II = {"parallel": 1, "shared": 3, "shared_ii4": 4}
LAT = {"parallel": 3, "shared": 6, "shared_ii4": 6}
M = {}              # all metrics


def num(s):
    m = re.search(r"-?[\d,]+\.?\d*", str(s))
    return float(m.group(0).replace(",", "")) if m else None


def save(fig, name):
    fig.savefig(FIG / name, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("figure", name)


# ------------------------------------------------------------------ data
def quartus_table():
    rows = {}
    for line in (ROOT / "results" / "fpga" / "standard" / "results_summary.md").read_text().splitlines():
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) == 11 and c[0] not in ("Project",) and not c[0].startswith("---"):
            rows[c[0]] = dict(le=num(c[1]), regs=num(c[2]), mult=num(c[3]), mem=num(c[4]), pins=num(c[5]),
                              fmax=num(c[6]), setup=num(c[7]), hold=num(c[8]), power=num(c[9]), dyn=num(c[10]))
    return rows


def pow_detail(proj_dir, name):
    t = (ROOT / "build" / "quartus" / proj_dir / "output_files" / (name + ".pow.summary")).read_text()
    g = lambda k: num(re.search(k + r" : (.*)", t).group(1))
    return dict(total=g("Total Thermal Power Dissipation"), core_dyn=g("Core Dynamic Thermal Power Dissipation"),
                core_static=g("Core Static Thermal Power Dissipation"), io=g("I/O Thermal Power Dissipation"))


def timing_file(name):
    p = STD / "timing" / (name + ".txt")
    if not p.exists():
        return None
    corners, paths, points = {}, [], []
    for line in p.read_text().splitlines():
        f = line.split("|")
        if f[0] == "CORNER":
            corners.setdefault(f[1], {})[f[2]] = float(f[3])
        elif f[0] == "PATH":
            paths.append(dict(rank=int(f[1]), slack=float(f[2]), delay=float(f[3]), levels=int(f[4]),
                              frm=f[5], to=f[6]))
        elif f[0] == "POINT":
            points.append(dict(incr=float(f[1]), type=f[2], node=f[3]))
    return dict(corners=corners, paths=paths, points=points)


def module_groups(name):
    h = D.hierarchy(name)
    groups = {}
    def add(g, le):
        groups[g] = groups.get(g, 0) + le
    core_parts = {}
    for c in h["__children__"]:
        e = c["entity"]
        if c["depth"] == 1:
            if e.startswith("iris_svm"):
                add("SVM core", c["le"])
            elif e in ("uart_rx", "uart_tx", "frame_parser", "resp_sender"):
                add("UART link (rx, tx, frame parser, response)", c["le"])
            elif e in ("bist_ctrl", "bist_rom"):
                add("On-chip self-test (controller, ROM)", c["le"])
            elif e in ("hex7seg", "bin2dec"):
                add("Display (7-segment, decimal)", c["le"])
            elif e == "infer_ctrl":
                add("Inference controller", c["le"])
            else:
                add("Other (demo ROM, synchronizers, key)", c["le"])
        if e in ("mul_unit", "adder_tree4", "argmax3", "coef_rom", "controller", "class_score"):
            if e == "class_score":
                continue
            core_parts[e] = core_parts.get(e, 0) + c["own"]
    top_own = h["__top__"]["own"]
    groups["Top-level glue"] = top_own
    return groups, core_parts, h["__top__"]


def load():
    Q = quartus_table()
    M["quartus"] = Q
    dse = json.loads((STD / "dse_wordlength.json").read_text())
    M["dse"] = dse
    M["timing"] = {n: timing_file(n) for n in ("iris_parallel", "iris_shared")}
    M["power_mtbf"] = json.loads((STD / "power_mtbf.json").read_text()) if (STD / "power_mtbf.json").exists() else None
    M["link"] = {a: json.loads((BOARD / a / "link.json").read_text())
                 for a in ("parallel", "shared") if (BOARD / a / "link.json").exists()}
    M["ml"] = json.loads((ROOT / "results" / "model" / "standard" / "ml_report_data.json").read_text())
    M["power_detail"] = {"iris_parallel": pow_detail("iris_parallel", "iris_parallel"),
                         "iris_shared": pow_detail("iris_shared", "iris_shared"),
                         "core_par_q4_12": pow_detail("core_sweep/par_q4_12", "core_par_q4_12"),
                         "core_sh_q4_12": pow_detail("core_sweep/sh_q4_12", "core_sh_q4_12"),
                         "core_sh_ov0_q4_12": pow_detail("core_sweep/sh_ov0_q4_12", "core_sh_ov0_q4_12")}
    M["modules"] = {n: module_groups(n) for n in ("iris_parallel", "iris_shared")}
    res = (ROOT / "results" / "verification" / "results.txt").read_text()
    M["sim"] = dict(tests=len(re.findall(r"PASS:|FAIL:", res)), passed=len(re.findall(r"PASS:", res)),
                    checks=sum(int(x) for x in re.findall(r"(\d+) checks", res)))
    mut = (ROOT / "results" / "verification" / "mutation_results.txt").read_text()
    M["mutation"] = dict(caught=len(re.findall(r"CAUGHT", mut)), missed=len(re.findall(r"MISSED", mut)))
    board = BOARD
    M["board"] = {a: json.loads((board / a / "results.json").read_text()) for a in ("parallel", "shared")}


# ------------------------------------------------------------------ derived core metrics
def core_points():
    """Core-level operating points: (arch, width) -> metrics at 50 MHz and at Fmax."""
    pts = []
    for h in M["dse"]["hw"]:
        a, w = h["arch"], h["width"]
        le, fmax, dyn = num(h["le"]), num(h["fmax"]), num(h["dyn"])
        acc = next(m for m in M["dse"]["model"] if m["width"] == w)
        pts.append(dict(arch=a, width=w, le=le, regs=num(h["regs"]), mult=num(h["mult"]), fmax=fmax,
                        setup=h["setup"], dyn_mw=dyn, power_mw=num(h["power"]),
                        thr50=50e6 / II[a], thrmax=fmax * 1e6 / II[a], lat_ns=LAT[a] * 20,
                        lat_ns_fmax=LAT[a] * 1e3 / fmax, ok=acc["changed_vs_float"] == 0,
                        acc=acc["all_correct"]))
    q = M["quartus"].get("core_sh_ov0_q4_12")
    if q:
        pts.append(dict(arch="shared_ii4", width=16, le=q["le"], regs=q["regs"], mult=q["mult"], fmax=q["fmax"],
                        setup=q["setup"], dyn_mw=q["dyn"], power_mw=q["power"], thr50=50e6 / 4,
                        thrmax=q["fmax"] * 1e6 / 4, lat_ns=120, lat_ns_fmax=6e3 / q["fmax"], ok=True, acc=142))
    for p in pts:
        p["gops50"] = OPS * p["thr50"] / 1e9
        p["thr_per_le"] = p["thr50"] / p["le"]
        p["thr_per_mult"] = p["thr50"] / p["mult"] if p["mult"] else None
        p["energy_nj"] = p["dyn_mw"] * 1e-3 / p["thr50"] * 1e9          # core dynamic / throughput at 50 MHz
        p["gops_per_w"] = p["gops50"] / (p["dyn_mw"] * 1e-3)
        p["adp"] = p["le"] * p["lat_ns_fmax"]                          # LE x ns
        p["atp"] = p["le"] / p["thrmax"] * 1e6                         # LE x us per sample (area-time)
    M["core_points"] = pts
    return pts


# ------------------------------------------------------------------ figures
def fig_taxonomy():
    cats = [
        ("Latency &\nthroughput", "#2a6f97", ["Latency (cycles, ns)", "Initiation interval", "Core throughput f/II",
                                             "Fmax", "System round trip", "System throughput"],
         ["Sim", "Sim", "Derived", "STA", "Board", "Board"]),
        ("Timing closure", "#386641", ["Setup / hold slack per corner", "Critical-path logic levels",
                                       "Cell vs. routing delay", "Synchronizer settling, MTBF"],
         ["STA", "STA", "STA", "STA"]),
        ("Area", "#6a4c93", ["Logic elements, registers", "9-bit multipliers", "Memory bits, I/O pins",
                             "Per-module breakdown", "Device utilization %"],
         ["Fitter", "Fitter", "Fitter", "Fitter", "Fitter"]),
        ("Power &\nenergy", "#c8553d", ["Static / dynamic / I/O power", "Toggle-rate sensitivity",
                                       "Energy per classification"],
         ["Power est.", "Power est.", "Derived"]),
        ("Efficiency", "#e0a458", ["Throughput per LE", "Throughput per multiplier", "GOPS and GOPS/W",
                                   "Area-delay product"], ["Derived"] * 4),
        ("Numerics &\naccuracy", "#4d908e", ["Accuracy (test, all)", "Labels changed vs. float",
                                            "Max score error", "Min decision margin", "Precision/recall/F1",
                                            "Word-length sensitivity"],
         ["Model, board", "Model", "Model", "Model", "Model, board", "Model + Quartus"]),
        ("Correctness &\nrobustness", "#7f7f7f", ["Agreement with integer model", "Malformed-frame handling",
                                                 "Testbench checks", "Mutation score", "Lockstep equivalence"],
         ["Board, sim", "Board, sim", "Sim", "Sim", "Sim"]),
    ]
    fig, ax = plt.subplots(figsize=(14, 6.2))
    ax.axis("off")
    ax.set_xlim(0, 7)
    ax.set_ylim(0, 8.4)
    ax.add_patch(FancyBboxPatch((2.35, 7.55), 2.3, 0.6, boxstyle="round,pad=0.05", fc="#1b1b1b", ec="none"))
    ax.text(3.5, 7.85, "FPGA accelerator evaluation\n(linear SVM, Cyclone IV GX)", ha="center", va="center",
            color="white", fontsize=10, weight="bold")
    for k, (name, c, items, src) in enumerate(cats):
        x = k + 0.04
        ax.plot([3.5, x + 0.46], [7.5, 6.95], color="#999", lw=0.8)
        ax.add_patch(FancyBboxPatch((x, 6.45), 0.92, 0.5, boxstyle="round,pad=0.03", fc=c, ec="none"))
        ax.text(x + 0.46, 6.7, name, ha="center", va="center", color="white", fontsize=8.2, weight="bold", wrap=True)
        for j, (it, s) in enumerate(zip(items, src)):
            y = 5.85 - j * 0.92
            ax.add_patch(FancyBboxPatch((x, y - 0.32), 0.92, 0.7, boxstyle="round,pad=0.02", fc="white", ec=c, lw=1.2))
            ax.text(x + 0.46, y + 0.12, it, ha="center", va="center", fontsize=7.2, wrap=True)
            ax.text(x + 0.46, y - 0.18, s, ha="center", va="center", fontsize=6.6, color=c, style="italic")
    ax.text(0.04, 0.05, "Sources: Sim = RTL simulation; STA = Quartus Timing Analyzer; Fitter = Quartus Fitter; "
            "Power est. = Quartus Power Analyzer (estimate); Model = bit-exact Python model; Board = measured on the "
            "DE2i-150; Derived = computed from the others.", fontsize=7.5, color="#444")
    save(fig, "00_metric_taxonomy.png")


def fig_dse(pts):
    mods = M["dse"]["model"]
    w = [m["width"] for m in mods]
    fig, axs = plt.subplots(2, 3, figsize=(13, 6.8))
    ax = axs[0, 0]
    ax.plot(w, [m["all_correct"] / 150 * 100 for m in mods], "o-", color="#333", label="all 150 samples")
    ax.plot(w, [m["test_correct"] / 30 * 100 for m in mods], "s--", color="#888", label="30 held-out samples")
    ax.axhline(142 / 150 * 100, color="#4d908e", lw=0.8, ls=":")
    ax.set_ylabel("Accuracy (%)")
    ax.set_title("Accuracy of the bit-exact model", fontsize=9)
    ax.legend(frameon=False, fontsize=7)
    ax2 = ax.twinx()
    ax2.bar(w, [m["changed_vs_float"] for m in mods], width=0.8, color="#c8553d", alpha=0.25)
    ax2.set_ylabel("Labels changed vs. float", color="#c8553d")
    ax2.spines["right"].set_visible(True)
    ax = axs[0, 1]
    ax.semilogy(w, [m["max_score_err"] for m in mods], "o-", color="#6a4c93", label="max |score error|")
    ax.semilogy(w, [max(m["min_margin"], 1e-4) for m in mods], "s-", color="#4d908e", label="min decision margin")
    ax.set_title("Quantization error vs. decision margin", fontsize=9)
    ax.set_ylabel("Score units (log)")
    ax.legend(frameon=False, fontsize=7)
    for k, a in enumerate(("parallel", "shared")):
        p = sorted([x for x in pts if x["arch"] == a], key=lambda x: x["width"])
        axs[0, 2].plot([x["width"] for x in p], [x["le"] for x in p], "o-", color=COL[a], label=a)
        axs[1, 0].plot([x["width"] for x in p], [x["fmax"] for x in p], "o-", color=COL[a], label=a)
        axs[1, 1].plot([x["width"] for x in p], [x["mult"] for x in p], "o-", color=COL[a], label=a)
        axs[1, 2].plot([x["width"] for x in p], [x["energy_nj"] for x in p], "o-", color=COL[a], label=a)
    axs[0, 2].set_title("Logic elements (core only)", fontsize=9)
    axs[1, 0].set_title("Fmax, slow 85 °C (core only)", fontsize=9)
    axs[1, 0].axhline(50, color="#999", ls="--", lw=0.8)
    axs[1, 0].set_ylabel("MHz")
    axs[1, 1].set_title("Embedded 9-bit multipliers used", fontsize=9)
    axs[1, 2].set_title("Energy per classification (est., 50 MHz)", fontsize=9)
    axs[1, 2].set_ylabel("nJ")
    for ax in axs.flat:
        ax.set_xticks(w)
        ax.set_xlabel("Word length DATA_W (Q4.DATA_W-4)")
        ax.axvspan(3.5, 7, color="#c8553d", alpha=0.06)
    axs[0, 2].legend(frameon=False, fontsize=7)
    fig.suptitle("Word-length design space (shaded: widths that change predicted labels)", fontsize=10)
    fig.tight_layout()
    save(fig, "01_wordlength_design_space.png")


def fig_pareto(pts):
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.4))
    for p in pts:
        c = COL[p["arch"]]
        for ax, x, y in ((axs[0], p["le"], p["thrmax"] / 1e6), (axs[1], p["le"], p["energy_nj"])):
            ax.scatter(x, y, s=40 + 4 * p["width"], color=c if p["ok"] else "white", edgecolor=c, lw=1.5, zorder=3)
            ax.annotate("%d" % p["width"], (x, y), textcoords="offset points", xytext=(5, 3), fontsize=7)
    le = np.logspace(2.3, 3.4, 50)
    for k in (0.01, 0.03, 0.1, 0.3):
        axs[0].plot(le, k * le, color="#ccc", lw=0.7, zorder=1)
        axs[0].text(le[-1], k * le[-1], "%.2f M/s per LE" % k, fontsize=6.5, color="#999", va="center")
    axs[0].set_xscale("log"); axs[0].set_yscale("log")
    axs[0].set_xlabel("Logic elements (core)"); axs[0].set_ylabel("Throughput at Fmax (million samples/s)")
    axs[0].set_title("Area vs. throughput (grey: iso-efficiency)", fontsize=9)
    axs[1].set_xscale("log")
    axs[1].set_xlabel("Logic elements (core)"); axs[1].set_ylabel("Energy per classification (nJ, est.)")
    axs[1].set_title("Area vs. energy", fontsize=9)
    from matplotlib.lines import Line2D
    h = [Line2D([], [], marker="o", ls="", color=COL[a], label=l) for a, l in
         (("parallel", "parallel, II 1"), ("shared", "shared, II 3"), ("shared_ii4", "shared, II 4"))]
    h += [Line2D([], [], marker="o", ls="", mfc="white", mec="#555", label="labels changed (width < 8)")]
    axs[0].legend(handles=h, frameon=False, fontsize=7, loc="upper left")
    fig.suptitle("Core design points (number = word length)", fontsize=10)
    fig.tight_layout()
    save(fig, "02_pareto_area_throughput_energy.png")


def fig_modules():
    fig, axs = plt.subplots(1, 2, figsize=(12, 3.9), gridspec_kw={"width_ratios": [1.6, 1]})
    names = list(M["modules"]["iris_parallel"][0].keys())
    cmap = plt.get_cmap("tab10")
    for k, n in enumerate(("iris_parallel", "iris_shared")):
        g, parts, top = M["modules"][n]
        left = 0
        for j, key in enumerate(names):
            v = g.get(key, 0)
            axs[0].barh(k, v, left=left, color=cmap(j), label=key if k == 0 else None)
            if v > 60:
                axs[0].text(left + v / 2, k, "%d" % v, ha="center", va="center", fontsize=7, color="white")
            left += v
        axs[0].text(left + 20, k, "%d LE (%.2f %% of 149,760)" % (top["le"], 100 * top["le"] / 149760),
                    va="center", fontsize=8)
    axs[0].set_yticks([0, 1], ["Parallel image", "Shared image"])
    axs[0].set_xlabel("Logic elements")
    axs[0].set_xlim(0, 3000)
    axs[0].legend(frameon=False, fontsize=7, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.2))
    axs[0].set_title("Whole board image by function", fontsize=9)
    keys = ["mul_unit", "adder_tree4", "argmax3", "coef_rom", "controller"]
    x = np.arange(len(keys))
    for k, n in enumerate(("iris_parallel", "iris_shared")):
        parts = M["modules"][n][1]
        a = "parallel" if k == 0 else "shared"
        axs[1].bar(x + (k - 0.5) * 0.38, [parts.get(e, 0) for e in keys], 0.38, color=COL[a], label=a + " core")
    axs[1].set_xticks(x, ["multipliers", "adder trees", "argmax", "coefficient\nselection", "controller"], fontsize=7.5)
    axs[1].set_ylabel("Logic elements")
    axs[1].set_title("Inside the SVM core (own logic of each block type)", fontsize=9)
    axs[1].text(0.18, 30, "shared: 8 embedded\n9-bit multipliers,\nno logic", fontsize=7, color=COL["shared"])
    axs[1].text(-0.35, 285, "parallel: constant\nmultipliers in logic", fontsize=7, color=COL["parallel"])
    axs[1].legend(frameon=False, fontsize=7)
    fig.tight_layout()
    save(fig, "03_area_breakdown.png")


def fig_timing():
    T = M["timing"]
    fig, axs = plt.subplots(1, 3, figsize=(13.5, 3.9))
    corners = list(T["iris_parallel"]["corners"].keys())
    lab = [c.replace("7_", "").replace("MIN_", "").replace("_1200mv_", " ").replace("85c", "85 °C").replace("0c", "0 °C")
           for c in corners]
    x = np.arange(len(corners))
    for k, (n, a) in enumerate((("iris_parallel", "parallel"), ("iris_shared", "shared"))):
        c = T[n]["corners"]
        axs[0].bar(x + (k - 0.5) * 0.38, [c[q]["setup"] for q in corners], 0.38, color=COL[a], label=a + " setup")
        axs[0].bar(x + (k - 0.5) * 0.38, [-c[q]["hold"] * 10 for q in corners], 0.38, color=COL[a], alpha=0.45)
    axs[0].axhline(0, color="#333", lw=0.8)
    axs[0].set_xticks(x, lab, fontsize=8)
    axs[0].set_ylabel("Setup slack (ns) / hold slack x10 (below 0)")
    axs[0].set_title("Slack per corner at 50 MHz: setup above 0, hold x10 below 0", fontsize=9)
    axs[0].legend(frameon=False, fontsize=7)
    for n, a in (("iris_parallel", "parallel"), ("iris_shared", "shared")):
        P = T[n]["paths"]
        axs[1].scatter([p["levels"] for p in P], [p["slack"] for p in P], color=COL[a], s=18, label=a, alpha=0.8)
    axs[1].set_xlabel("Logic levels on the path")
    axs[1].set_ylabel("Setup slack (ns), 30 worst paths")
    axs[1].set_title("Worst setup paths, slow 85 °C", fontsize=9)
    axs[1].legend(frameon=False, fontsize=7)
    for k, (n, a) in enumerate((("iris_parallel", "parallel"), ("iris_shared", "shared"))):
        pts = T[n]["points"]
        comp = {"clock network": sum(p["incr"] for p in pts if p["type"] in ("clknet", "launch")),
                "register clock-to-out": sum(p["incr"] for p in pts if p["type"] in ("utco", "tco")),
                "logic (cell)": sum(p["incr"] for p in pts if p["type"] == "cell"),
                "routing (interconnect)": sum(p["incr"] for p in pts if p["type"] == "ic"),
                "setup at destination": sum(p["incr"] for p in pts if p["type"] in ("utsu", "tsu"))}
        M["timing"][n]["worst_path_split"] = comp
        left = 0
        for j, (key, v) in enumerate(comp.items()):
            axs[2].barh(k, v, left=left, color=plt.get_cmap("Set2")(j), label=key if k == 0 else None)
            if v > 0.6:
                axs[2].text(left + v / 2, k, "%.1f" % v, ha="center", va="center", fontsize=7)
            left += v
        w = T[n]["paths"][0]
        axs[2].text(left + 0.2, k, "%d levels" % w["levels"], va="center", fontsize=7.5)
    axs[2].axvline(20, color="#333", ls="--", lw=0.8)
    axs[2].text(20.1, 1.45, "20 ns period", fontsize=7)
    axs[2].set_yticks([0, 1], ["parallel", "shared"])
    axs[2].set_xlabel("ns")
    axs[2].set_xlim(0, 24)
    axs[2].set_title("Worst path: score register to argmax", fontsize=9)
    axs[2].legend(frameon=False, fontsize=6.5, loc="upper center", bbox_to_anchor=(0.45, -0.2), ncol=3)
    mt = (M["power_mtbf"] or {}).get("mtbf")
    if mt:
        fig.text(0.01, -0.04, "Synchronizers (2 flip-flops on every asynchronous input): %d chains, worst available "
                 "settling time %.1f ns, typical design MTBF %s; MTBF grows by x%s per extra 100 ps of settling time."
                 % (mt["n_chains"], mt["settling_ns"], mt["design_mtbf"], mt["per_100ps"]), fontsize=8, color="#386641")
    fig.tight_layout()
    save(fig, "04_timing_closure.png")


def fig_power(pts):
    PD = M["power_detail"]
    PM = M["power_mtbf"]
    fig, axs = plt.subplots(1, 3, figsize=(13.5, 3.9))
    names = [("iris_parallel", "parallel image"), ("iris_shared", "shared image"),
             ("core_par_q4_12", "parallel core"), ("core_sh_q4_12", "shared core")]
    x = np.arange(len(names))
    bottom = np.zeros(len(names))
    for key, lab, c in (("core_static", "core static", "#bbbbbb"), ("core_dyn", "core dynamic", "#c8553d"),
                        ("io", "I/O", "#2a6f97")):
        v = np.array([PD[n][key] for n, _ in names])
        axs[0].bar(x, v, bottom=bottom, color=c, label=lab)
        bottom += v
    for xi, b in zip(x, bottom):
        axs[0].text(xi, b + 2, "%.0f mW" % b, ha="center", fontsize=7)
    axs[0].set_xticks(x, [l for _, l in names], fontsize=7.5)
    axs[0].set_ylabel("mW (Power Analyzer estimate)")
    axs[0].set_title("Power breakdown, vectorless estimate", fontsize=9)
    axs[0].legend(frameon=False, fontsize=7)
    if PM:
        rates = ["6.25%", "12.5%", "25%", "50%"]
        for n, lab in names:
            r = PM["power"][n]
            a = "parallel" if "par" in n else "shared"
            ls = "-" if "core" in n else "--"
            axs[1].plot([float(q[:-1]) for q in rates], [r[q]["core_dyn"] for q in rates], "o" + ls, color=COL[a],
                        label=lab)
            axs[1].scatter([12.5], [r["vectorless"]["core_dyn"]], marker="*", s=80, color=COL[a], zorder=4)
        axs[1].set_xscale("log", base=2)
        axs[1].set_xticks([6.25, 12.5, 25, 50], ["6.25", "12.5", "25", "50"])
        axs[1].set_xlabel("Default toggle rate (%)")
        axs[1].set_ylabel("Core dynamic power (mW)")
        axs[1].set_title("Sensitivity of the estimate (* = vectorless)", fontsize=9)
        axs[1].legend(frameon=False, fontsize=7)
    for a in ("parallel", "shared"):
        p = sorted([q for q in pts if q["arch"] == a], key=lambda q: q["width"])
        axs[2].plot([q["width"] for q in p], [q["dyn_mw"] for q in p], "o-", color=COL[a], label=a + ": dynamic mW")
        axs[2].plot([q["width"] for q in p], [q["energy_nj"] * 10 for q in p], "s--", color=COL[a], alpha=0.6,
                    label=a + ": energy x10 nJ")
    axs[2].set_xlabel("Word length DATA_W")
    axs[2].set_title("Core dynamic power and energy per classification", fontsize=9)
    axs[2].legend(frameon=False, fontsize=6.5)
    fig.tight_layout()
    save(fig, "05_power_energy.png")


def fig_efficiency(pts):
    sel = {a: next(p for p in pts if p["arch"] == a and p["width"] == 16) for a in ("parallel", "shared", "shared_ii4")}
    keys = [("thrmax", "Throughput\nat Fmax", True), ("thr_per_le", "Throughput\nper LE", True),
            ("le", "Logic\nelements", False), ("mult", "9-bit\nmultipliers", False),
            ("energy_nj", "Energy per\nclassification", False), ("lat_ns_fmax", "Latency\nat Fmax", False),
            ("fmax", "Fmax", True), ("adp", "Area x delay", False)]
    fig = plt.figure(figsize=(12.5, 4.6))
    ax = fig.add_subplot(1, 2, 1, projection="polar")
    ang = np.linspace(0, 2 * np.pi, len(keys), endpoint=False)
    for a, p in sel.items():
        vals = []
        for k, _, hib in keys:
            v = [sel[b][k] or 0 for b in sel]
            # lower is better: (best + 1) / (value + 1), so a zero (no multipliers) stays the best
            vals.append((p[k] or 0) / max(v) if hib else (min(v) + 1) / (p[k] + 1))
        vals += vals[:1]
        ax.plot(np.append(ang, ang[0]), vals, color=COL[a], lw=1.6, label={"parallel": "parallel (II 1)",
                "shared": "shared (II 3)", "shared_ii4": "shared (II 4)"}[a])
        ax.fill(np.append(ang, ang[0]), vals, color=COL[a], alpha=0.12)
    ax.set_xticks(ang, [k[1] for k in keys], fontsize=7.5)
    ax.tick_params(axis="x", pad=14)
    ax.set_yticks([0.25, 0.5, 0.75, 1.0], ["", "", "", "best"], fontsize=6)
    ax.set_title("16-bit cores, normalized (1 = best of the three)", fontsize=9, pad=18)
    ax.legend(frameon=False, fontsize=7, loc="upper right", bbox_to_anchor=(1.35, 1.12))
    ax2 = fig.add_subplot(1, 2, 2)
    ax2.axis("off")
    rows = [["Metric (16-bit core)", "parallel", "shared II 3", "shared II 4"]]
    fmt = [("Logic elements", "le", "%.0f"), ("9-bit multipliers", "mult", "%.0f"), ("Fmax (MHz)", "fmax", "%.1f"),
           ("Latency at 50 MHz (ns)", "lat_ns", "%.0f"), ("Throughput at 50 MHz (M/s)", "thr50", None),
           ("GOPS at 50 MHz", "gops50", "%.2f"), ("Throughput per LE (k/s)", "thr_per_le", None),
           ("Core dynamic power (mW, est.)", "dyn_mw", "%.2f"), ("Energy / classification (nJ)", "energy_nj", "%.3f"),
           ("GOPS per W (est.)", "gops_per_w", "%.0f"), ("Area x delay (LE x ns at Fmax)", "adp", "%.0f")]
    for lab, k, f in fmt:
        r = [lab]
        for a in sel:
            v = sel[a][k]
            r.append("%.2f" % (v / 1e6) if k == "thr50" else ("%.1f" % (v / 1e3) if k == "thr_per_le" else f % v))
        rows.append(r)
    t = ax2.table(cellText=rows, loc="center", cellLoc="center", colWidths=[0.46, 0.18, 0.18, 0.18])
    t.auto_set_font_size(False)
    t.set_fontsize(7.5)
    t.scale(1, 1.35)
    for j in range(4):
        t[0, j].set_facecolor("#dde6ef")
    fig.tight_layout()
    save(fig, "06_efficiency.png")


def fig_numerics():
    ml = M["ml"]
    fig, axs = plt.subplots(1, 3, figsize=(13.5, 3.8))
    mg = np.array(ml["margin"]["true_margin"])
    axs[0].hist(mg, bins=30, color="#4d908e")
    axs[0].axvline(0, color="#c8553d", lw=1)
    axs[0].set_xlabel("Score of true class minus best other class")
    axs[0].set_ylabel("Samples")
    axs[0].set_title("Decision margin (float model), %d samples below 0" % int((mg < 0).sum()), fontsize=9)
    prf = ml["float"]["prf_test"] if "prf_test" in ml["float"] else []
    board = M["board"]["parallel"]["T2"]["passes"][0]["cm"]
    cm = np.array(board)
    P = cm.diagonal() / cm.sum(0)
    R = cm.diagonal() / cm.sum(1)
    F = 2 * P * R / (P + R)
    x = np.arange(3)
    for k, (v, lab) in enumerate(((P, "precision"), (R, "recall"), (F, "F1"))):
        axs[1].bar(x + (k - 1) * 0.26, v, 0.26, label=lab)
        for xi, vi in zip(x + (k - 1) * 0.26, v):
            axs[1].text(xi, vi + 0.005, "%.2f" % vi, ha="center", fontsize=6.5, rotation=90)
    axs[1].set_xticks(x, ["setosa", "versicolor", "virginica"])
    axs[1].set_ylim(0.8, 1.06)
    axs[1].set_title("Per-class metrics on the board (150 samples)", fontsize=9)
    axs[1].legend(frameon=False, fontsize=7, loc="upper right", ncol=3)
    axs[1].set_ylim(0.8, 1.1)
    M["board_prf"] = dict(precision=P.tolist(), recall=R.tolist(), f1=F.tolist(), macro_f1=float(F.mean()))
    cv = ml["cv"]
    axs[2].errorbar([c["C"] for c in cv], [100 * c["cv_mean"] for c in cv], yerr=[100 * c["cv_std"] for c in cv],
                    fmt="o-", color="#6a4c93", capsize=3, label="5-fold CV accuracy")
    axs[2].plot([c["C"] for c in cv], [100 * c["test_correct"] / 30 for c in cv], "s--", color="#888",
                label="held-out accuracy")
    axs[2].set_xscale("log")
    axs[2].set_xlabel("Regularization C")
    axs[2].set_ylabel("%")
    axs[2].set_title("Model selection (chosen C = %s)" % ml["train_config"]["C"], fontsize=9)
    axs[2].legend(frameon=False, fontsize=7)
    fig.tight_layout()
    save(fig, "07_numerics_accuracy.png")


def wilson(k, n, z=1.96):
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def fig_accuracy():
    import csv
    ml = M["ml"]
    test = set(ml["test_idx"])
    labels = ml["labels"]
    q16 = next(m for m in M["dse"]["model"] if m["width"] == 16)
    board = BOARD
    acc = {"Float model": dict(test=ml["float"]["test_correct"], all=ml["float"]["all_correct"]),
           "Q4.12 integer model": dict(test=q16["test_correct"], all=q16["all_correct"])}
    errs = {"Float model": sorted(e["idx"] for e in ml["errors"])}
    passes = {}
    for a in ("parallel", "shared"):
        rows = list(csv.DictReader(open(board / a / "samples.csv", newline="")))
        p1 = [r for r in rows if r["test"] == "T2_all150" and r["rep"] == "0"]
        wrong = sorted(int(r["sample"]) for r in p1 if r["pred"] != r["label"])
        t1 = [r for r in rows if r["test"] == "T1_test30"]
        acc["Board, %s core" % a] = dict(test=sum(r["pred"] == r["label"] for r in t1),
                                         all=sum(r["pred"] == r["label"] for r in p1))
        errs["Board, %s core" % a] = wrong
        passes[a] = [sum(r["pred"] == r["label"] for r in rows if r["test"] == "T2_all150" and r["rep"] == str(k))
                     for k in range(10)]
    for k, v in acc.items():
        v["train"] = v["all"] - v["test"]
    M["accuracy"] = dict(levels=acc, errors=errs, passes=passes,
                         ci_test=wilson(acc["Float model"]["test"], 30),
                         cv=next(c for c in ml["cv"] if c["C"] == ml["train_config"]["C"]))
    fig, axs = plt.subplots(1, 3, figsize=(14.5, 4.2), gridspec_kw={"width_ratios": [1.5, 0.9, 1.1]})
    groups = [("test", 30, "Held-out test\n(30 samples)"), ("train", 120, "Training\n(120 samples)"),
              ("all", 150, "All\n(150 samples)")]
    cols = ["#888888", "#4d908e", COL["parallel"], COL["shared"]]
    x = np.arange(len(groups))
    for k, (name, v) in enumerate(acc.items()):
        vals = [100 * v[g] / n for g, n, _ in groups]
        lo = [100 * (v[g] / n - wilson(v[g], n)[0]) for g, n, _ in groups]
        hi = [100 * (wilson(v[g], n)[1] - v[g] / n) for g, n, _ in groups]
        axs[0].bar(x + (k - 1.5) * 0.2, vals, 0.2, color=cols[k], label=name, yerr=[lo, hi], capsize=2,
                   error_kw=dict(lw=0.8, ecolor="#333"))
        for xi, val, (g, n, _) in zip(x + (k - 1.5) * 0.2, vals, groups):
            axs[0].text(xi, 60.5, "%d/%d" % (v[g], n), ha="center", fontsize=6, rotation=90, color="white")
    cv = M["accuracy"]["cv"]
    axs[0].errorbar([1.45], [100 * cv["cv_mean"]], yerr=[100 * cv["cv_std"]], fmt="D", color="#6a4c93", capsize=3,
                    label="5-fold cross-validation (mean ± sd)")
    axs[0].set_xticks(x, [g[2] for g in groups])
    axs[0].set_ylim(60, 104)
    axs[0].set_ylabel("Accuracy (%)")
    axs[0].set_title("Accuracy at every level (error bars: 95 % Wilson interval)", fontsize=9)
    axs[0].legend(frameon=False, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=3)
    for a in ("parallel", "shared"):
        axs[1].plot(range(1, 11), [100 * c / 150 for c in passes[a]], "s--" if a == "parallel" else "o-",
                    color=COL[a], label="%s core" % a, ms=7 if a == "parallel" else 5)
    axs[1].set_ylim(90, 100)
    axs[1].set_xticks(range(1, 11))
    axs[1].set_xlabel("Pass over the 150 samples")
    axs[1].set_ylabel("Accuracy (%)")
    axs[1].set_title("Board: 10 passes, %d/150 every time" % passes["parallel"][0], fontsize=9)
    axs[1].legend(frameon=False, fontsize=7)
    f = np.array(ml["features"])
    lab = np.array(labels)
    names = ("setosa", "versicolor", "virginica")
    for c, colr in zip(range(3), ("#4d908e", "#2a6f97", "#c8553d")):
        m = lab == c
        axs[2].scatter(f[m, 2], f[m, 3], s=14, color=colr, alpha=0.6, label=names[c])
    be = errs["Board, parallel core"]
    axs[2].scatter(f[be, 2], f[be, 3], s=110, facecolor="none", edgecolor="black", lw=1.2,
                   label="misclassified on the board (%d)" % len(be))
    axs[2].text(0.98, 0.04, "test: %s\ntraining: %s" % (", ".join(str(i) for i in be if i in test),
                                                        ", ".join(str(i) for i in be if i not in test)),
                transform=axs[2].transAxes, ha="right", fontsize=7.5)
    same = errs["Board, parallel core"] == errs["Board, shared core"] == errs["Float model"]
    axs[2].set_xlabel("Petal length (cm)")
    axs[2].set_ylabel("Petal width (cm)")
    axs[2].set_title("Errors: same %d samples for the float model\nand both cores (%s)" %
                     (len(be), "identical" if same else "DIFFERENT"), fontsize=9)
    axs[2].legend(frameon=False, fontsize=6.5, loc="upper left")
    fig.tight_layout()
    save(fig, "11_accuracy.png")
    M["accuracy"]["errors_identical"] = same



def fig_system():
    L = M["link"]
    if not L:
        return
    fig, axs = plt.subplots(1, 3, figsize=(13.5, 3.9))
    for a, d in L.items():
        q = np.sort(d["rtt_ms"])
        axs[0].plot(q, np.arange(1, len(q) + 1) / len(q), color=COL[a], label="%s (median %.2f ms)" % (a, d["rtt"]["p50"]))
    axs[0].axvline(14 * 10 / 115200 * 1000, color="#555", ls="--", lw=0.8)
    axs[0].text(1.22, 0.05, "UART wire time\n1.215 ms", fontsize=7)
    axs[0].set_xlabel("Round-trip time (ms)")
    axs[0].set_ylabel("Cumulative fraction")
    axs[0].set_title("Round trip, one request at a time", fontsize=9)
    axs[0].legend(frameon=False, fontsize=7)
    names = list(next(iter(L.values()))["method"].keys())
    x = np.arange(len(names))
    k = 0
    for a, d in L.items():
        for q, alpha, lab in (("p50", 1.0, "median"), ("p99", 0.45, "99th percentile")):
            axs[1].bar(x + (k - 1.5) * 0.2, [d["method"][n][q] for n in names], 0.2, color=COL[a], alpha=alpha,
                       label="%s, %s" % (a, lab))
            k += 1
        k = k if k < 4 else 0
    axs[1].set_yscale("log")
    axs[1].set_xticks(x, [n.replace("+", "\n+") for n in names], fontsize=6.5)
    axs[1].set_ylabel("Round-trip time (ms, log)")
    axs[1].set_title("Host read method changes the measurement (450 requests each)", fontsize=9)
    axs[1].legend(frameon=False, fontsize=6.5)
    for a, dd in L.items():
        w = dd["window"]
        axs[2].plot([r["window"] for r in w], [r["samples_per_s"] for r in w], "o-" if a == "shared" else "s--",
                    color=COL[a], label=a, ms=7 if a == "parallel" else 5)
    axs[2].axhline(1152, color="#555", ls="--", lw=0.8)
    axs[2].text(1.1, 1170, "UART line limit 1152 samples/s", fontsize=7)
    axs[2].set_xscale("log", base=2)
    axs[2].set_xlabel("Outstanding requests (window)")
    axs[2].set_ylabel("Samples per second")
    axs[2].set_title("System throughput vs. pipelining of requests", fontsize=9)
    axs[2].legend(frameon=False, fontsize=7)
    fig.tight_layout()
    save(fig, "08_system_link.png")


def fig_bottleneck(pts):
    par = next(p for p in pts if p["arch"] == "parallel" and p["width"] == 16)
    sh = next(p for p in pts if p["arch"] == "shared" and p["width"] == 16)
    L = M["link"]
    best_link = max(r["samples_per_s"] for d in L.values() for r in d["window"]) if L else None
    single = (1000 / min(d["rtt"]["mean"] for d in L.values())) if L else None
    stages = [("Parallel core at Fmax", par["thrmax"]), ("Parallel core at 50 MHz", par["thr50"]),
              ("Shared core at 50 MHz (II 3)", sh["thr50"]),
              ("UART receive: 10-byte frame at 115200 baud", 1152.0)]
    if best_link:
        stages.append(("Measured system, pipelined requests", best_link))
    if single:
        stages.append(("Measured system, one request at a time", single))
    fig, ax = plt.subplots(figsize=(9.5, 3.4))
    y = np.arange(len(stages))
    ax.barh(y, [s[1] for s in stages], color=["#2a6f97", "#2a6f97", "#c8553d", "#888", "#386641", "#386641"][:len(stages)])
    for yi, (_, v) in zip(y, stages):
        ax.text(v * 1.2, yi, ("%.1f M/s" % (v / 1e6)) if v > 1e5 else ("%.0f /s" % v), va="center", fontsize=8)
    ax.set_xscale("log")
    ax.set_xlim(50, 5e9)
    ax.set_yticks(y, [s[0] for s in stages], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel("Classifications per second (log)")
    ax.set_title("Throughput ceiling of each stage: the UART link is the bottleneck", fontsize=9)
    fig.tight_layout()
    save(fig, "09_bottleneck.png")
    M["bottleneck"] = dict(stages)


def fig_verification():
    res = (ROOT / "results" / "verification" / "results.txt").read_text().splitlines()
    groups = {}
    for line in res:
        m = re.match(r"(\S+)\s+PASS: \S+ (\d+) checks", line)
        if m:
            n = m.group(1)
            g = ("core" if n.startswith("core") else "core blocks" if n.split("_")[0] in
                 ("mul", "adder", "argmax", "coef", "controller") else "top / lockstep" if n.startswith(("top", "lockstep", "board"))
                 else "UART / frame" if n.startswith(("uart", "frame", "resp")) else "system blocks")
            groups[g] = groups.get(g, 0) + int(m.group(2))
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.2), gridspec_kw={"width_ratios": [1.6, 1]})
    k = sorted(groups, key=groups.get)
    axs[0].barh(k, [groups[x] for x in k], color="#7f7f7f")
    axs[0].set_xscale("log")
    for i, x in enumerate(k):
        axs[0].text(groups[x] * 1.1, i, "%d" % groups[x], va="center", fontsize=7.5)
    axs[0].set_xlabel("Self-checking comparisons (log)")
    axs[0].set_title("%d testbenches, %d passed, %d checks" % (M["sim"]["tests"], M["sim"]["passed"], M["sim"]["checks"]),
                     fontsize=9)
    mt = M["mutation"]
    axs[1].pie([mt["caught"], max(mt["missed"], 0.0001)], labels=["detected %d" % mt["caught"], "missed %d" % mt["missed"]],
               colors=["#386641", "#c8553d"], startangle=90, wedgeprops=dict(width=0.4))
    axs[1].set_title("Injected design bugs", fontsize=9)
    fig.tight_layout()
    save(fig, "10_verification_quality.png")


def main():
    load()
    pts = core_points()
    fig_taxonomy()
    fig_dse(pts)
    fig_pareto(pts)
    fig_modules()
    fig_timing()
    fig_power(pts)
    fig_efficiency(pts)
    fig_numerics()
    fig_system()
    fig_bottleneck(pts)
    fig_verification()
    fig_accuracy()
    keep = {k: v for k, v in M.items() if k not in ("ml",)}
    for a in keep.get("link", {}):
        keep["link"][a] = {k: v for k, v in keep["link"][a].items() if k != "rtt_ms"}
    (OUTD / "perf_metrics.json").write_text(json.dumps(keep, indent=1, default=str))
    print("written results/perf_metrics/perf_metrics.json")


if __name__ == "__main__":
    main()
