"""Standard vs optimized: collect every number and draw the comparison figures.

Sources (all produced earlier in the study):
  AI       results/model/optimized/opt_ai_select.json, results/model/optimized/opt_quant.json
  Quartus  quartus/<iris_parallel|iris_shared>/output_files (standard, SW3 pin fixed),
           results/fpga/optimized/results_opt.json (optimized images, baud variants, attribution builds)
  Power    results/fpga/optimized/power_opt_compare.json (Power Analyzer estimate, one method for all)
  Board    board_test/standard/measurements/<arch>/{results,link,stress}.json
           board_test/optimized/measurements/<project>/ and board_test/standard/measurements/baud_sweep/<project>/
Output: board_test/comparison_figures/*.png, board_test/comparison_data.json
"""
import json
import re
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "quartus" / "scripts"))
import run_quartus as RQ

ROOT = Path(__file__).resolve().parents[1]   # project root (this file is in analysis/)
BT = ROOT / "board_test"
FIG = BT / "comparison_figures"
FIG.mkdir(parents=True, exist_ok=True)
STD, OPT, SH, GREY = "#2a6f97", "#c8553d", "#7aa6c2", "#8a8a8a"
OSH = "#e3a08f"                                  # optimized design with the shared core
FINAL = "opt_b1500000"
FINAL_SH = "opt_shared_b1500000"                 # simulated and compiled, not measured on the board
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.6, "axes.axisbelow": True})


def jl(p):
    p = Path(p)
    return json.loads(p.read_text()) if p.exists() else None


def num(s):
    try:
        return float(str(s).replace(",", "").replace(" MHz", "").replace(" mW", ""))
    except ValueError:
        return None


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIG / name, dpi=160)
    plt.close(fig)


def main():
    ai = jl(ROOT / "results" / "model" / "optimized" / "opt_ai_select.json")
    oq = jl(ROOT / "results" / "model" / "optimized" / "opt_quant.json")
    qo = jl(ROOT / "results" / "fpga" / "optimized" / "results_opt.json")
    pw = jl(ROOT / "results" / "fpga" / "optimized" / "power_opt_compare.json") or {}
    qs = {n: RQ.metrics(dict(name=n, dir=n)) for n in ("iris_parallel", "iris_shared")}
    bstd = {a: dict(res=jl(BT / "standard/measurements" / a / "results.json"),
                    link=jl(BT / "standard/measurements" / a / "link.json"),
                    stress=jl(BT / "standard/measurements" / a / "stress.json")) for a in ("parallel", "shared")}
    bopt = {}
    sweep = sorted((BT / "optimized" / "measurements").iterdir()) + \
        sorted((BT / "standard" / "measurements" / "baud_sweep").iterdir())    # std_par_b*: standard, only BAUD changed
    for d in sweep:
        bopt[d.name] = dict(res=jl(d / "results.json"), link=jl(d / "link.json"), stress=jl(d / "stress.json"),
                            log=(d / "measure.log").read_text(errors="ignore")[-300:] if (d / "measure.log").exists() else "")
    data = dict(ai=dict(table=ai["table"], ceiling=ai["ceiling"], loo_hard=ai["loo_hard"], project=ai["project_split"]),
                quartus_std=qs, quartus_opt=qo, power=pw,
                board_std={a: {k: v for k, v in d.items() if k != "res" or v is None or True} for a, d in bstd.items()},
                board_opt=bopt)
    (BT / "comparison_data.json").write_text(json.dumps(data, indent=1, default=str))

    # ---------- F1: model accuracy (200 paired splits) ----------
    names = ["std: OvR SVM 4f C=1", "OvR SVM 4f C=10", "OvR SVM petal C=10", "LDA petal", "LDA petal+sepal width",
             "softmax LogReg 4f C=100", "LDA 4f"]
    labels = ["OvR SVM C=1\n(standard)", "OvR SVM\nC=10", "OvR SVM\npetal only", "LDA\npetal only", "LDA\n3 features",
              "Softmax\nLogReg", "LDA\n(optimized)"]
    fig, ax = plt.subplots(figsize=(7.4, 3.4))
    for i, n in enumerate(names):
        t = ai["table"][n]["8" if n != names[0] else "16"]
        half = (t["ci95"][1] - t["ci95"][0]) / 2
        col = STD if i == 0 else (OPT if n == "LDA 4f" else GREY)
        ax.bar(i, t["mean"] * 100, color=col, width=0.62)
        ax.errorbar(i, t["mean"] * 100, yerr=half * 100, color="#333", capsize=3, lw=0.8)
        ax.text(i, t["mean"] * 100 + 0.45, "%.1f" % (t["mean"] * 100), ha="center", fontsize=8)
    for k, (n, ls) in enumerate((("RBF SVM (C, gamma by inner 5-fold CV)", ":"), ("QDA", "--"))):
        v = ai["ceiling"][n]["mean"] * 100
        ax.axhline(v, color="#555", ls=ls, lw=0.8)
        ax.text(-0.45, v + 0.12, ("non-linear RBF SVM %.1f" if k == 0 else "non-linear QDA %.1f") % v, ha="left", fontsize=7, color="#555")
    ax.set_xticks(range(len(names)), labels, fontsize=7.5)
    ax.set_ylim(90, 100)
    ax.set_ylabel("Mean held-out accuracy (%)")
    ax.set_title("Accuracy of linear models on 200 random 120/30 splits, as run in hardware\n"
                 "(standard: 16-bit; others: 8-bit; bar = mean, whisker = 95 % CI of the paired difference)", fontsize=8.5)
    save(fig, "f01_model_accuracy.png")

    # ---------- F2: accuracy vs word length ----------
    fig, ax = plt.subplots(figsize=(6.2, 3.3))
    ws = [4, 5, 6, 7, 8, 10, 12, 16]
    for n, col, lab in ((names[0], STD, "OvR SVM C=1 (standard model)"), ("LDA 4f", OPT, "LDA (optimized model)"),
                        ("softmax LogReg 4f C=100", GREY, "Softmax LogReg")):
        ax.plot(ws, [ai["table"][n][str(w)]["mean"] * 100 for w in ws], "o-", color=col, label=lab, ms=4)
    ax.axvline(8, color="#333", lw=0.6, ls=":")
    ax.text(8.1, 80, "8 bit\n(optimized)", fontsize=7)
    ax.axvline(16, color="#333", lw=0.6, ls=":")
    ax.text(15.9, 80, "16 bit\n(standard)", fontsize=7, ha="right")
    ax.set_xlabel("Word length W (inputs Q4.(W-4))")
    ax.set_ylabel("Mean held-out accuracy (%)")
    ax.set_ylim(60, 100)
    ax.legend(fontsize=7.5, loc="lower right")
    ax.set_title("Accuracy versus word length (200 random splits)", fontsize=9)
    save(fig, "f02_accuracy_vs_wordlength.png")

    # ---------- F3: core attribution (one change per step) ----------
    steps = [("att_c0_std16", "standard\n16 bit"), ("att_c1_std8", "+ 8 bit"),
             ("att_c2_lda8", "+ LDA"), ("att_c3_opt8", "+ diff.\nform"),
             ("att_c4_opt8_shared", "shared\nversion")]
    mets = [("le", "Logic elements"), ("regs", "Registers"), ("mult", "9-bit multipliers"), ("fmax", "Fmax (MHz)"),
            ("dyn", "Dynamic power (mW, vectorless)")]
    fig, axs = plt.subplots(1, 5, figsize=(12.6, 3.0))
    for ax, (k, title) in zip(axs, mets):
        v = [num(qo[s][k]) for s, _ in steps]
        ax.bar(range(5), v, color=[STD, GREY, GREY, OPT, OSH], width=0.62)
        for i, x in enumerate(v):
            ax.text(i, x * 1.02 + (0.05 if x == 0 else 0), ("%.2f" if k == "dyn" else "%.0f") % x, ha="center", fontsize=7)
        ax.set_xticks(range(5), [l for _, l in steps], fontsize=6)
        ax.set_title(title, fontsize=8.5)
        ax.set_ylim(0, max(v) * 1.18)
    fig.suptitle("Core alone (registered I/O, virtual pins): each change applied one after another, and the shared version of the result", fontsize=9)
    save(fig, "f03_core_attribution.png")

    # ---------- F4: whole board image ----------
    fin = qo[FINAL]
    imgs = [("Standard\nparallel", qs["iris_parallel"], STD), ("Standard\nshared", qs["iris_shared"], SH),
            ("Optimized\nparallel", fin, OPT), ("Optimized\nshared", qo[FINAL_SH], OSH)]
    mets = [("le", "Logic elements"), ("regs", "Registers"), ("mult", "9-bit multipliers"), ("mem", "Memory bits"),
            ("fmax", "Fmax (MHz)")]
    fig, axs = plt.subplots(1, 5, figsize=(13, 2.8))
    for ax, (k, title) in zip(axs, mets):
        v = [num(m[k]) or 0 for _, m, _ in imgs]
        ax.bar(range(4), v, color=[c for *_, c in imgs], width=0.62)
        for i, x in enumerate(v):
            ax.text(i, x * 1.02 + (0.1 if x == 0 else 0), "%.0f" % x, ha="center", fontsize=7)
        ax.set_xticks(range(4), [l for l, *_ in imgs], fontsize=6.5)
        ax.set_title(title, fontsize=8.5)
        ax.set_ylim(0, max(max(v) * 1.18, 1))
    fig.suptitle("Whole board image (UART, self-test, displays and core), Quartus 20.1.1, EP4CGX150DF31C7", fontsize=9)
    save(fig, "f04_board_image_resources.png")

    # Fmax spread over the 8 optimized and 4+1 standard parallel builds (same RTL, different placement)
    fo = [num(qo["opt_b%d" % b]["fmax"]) for b in (115200, 230400, 460800, 921600, 1000000, 1500000, 2000000, 3000000)]
    fs = [num(qs["iris_parallel"]["fmax"])] + [num(qo["std_par_b%d" % b]["fmax"]) for b in (921600, 1000000, 2000000, 3000000)]
    data["fmax_spread"] = dict(opt=fo, std=fs)

    # ---------- F5: throughput vs baud ----------
    fig, ax = plt.subplots(figsize=(6.4, 3.5))
    pts_o, pts_s = [], [(115200, bstd["parallel"]["res"]["T5"]["samples_per_s"])]
    for n, d in bopt.items():
        if d["res"]:
            b = d["res"]["baud"]
            (pts_o if n.startswith("opt") else pts_s).append((b, d["res"]["T5"]["samples_per_s"]))
    pts_o.sort(); pts_s.sort()
    bb = [115200, 1500000]
    ax.plot([b / 1000 for b in bb], [b / 100 for b in bb], ls="--", color=STD, lw=0.8)
    ax.plot([b / 1000 for b in bb], [b / 60 for b in bb], ls="--", color=OPT, lw=0.8)
    ax.plot([p[0] / 1000 for p in pts_s], [p[1] for p in pts_s], "o-", color=STD, label="standard frame (10 B)")
    ax.plot([p[0] / 1000 for p in pts_o], [p[1] for p in pts_o], "s-", color=OPT, label="optimized frame (6 B)")
    for b in (1000000, 2000000):
        ax.axvline(b / 1000, color="#bbb", lw=0.6)
    ax.text(1000, 1300, "1 M: no answer", rotation=90, fontsize=6.5, color="#777", va="bottom", ha="right")
    ax.annotate("1.5 M: highest speed\nthe adapter accepts", (1500, pts_o[-1][1]), (1560, 4000), fontsize=6.5,
                color="#555", arrowprops=dict(arrowstyle="-", color="#999", lw=0.6))
    ax.text(2000, 1300, "2 M: no answer\n3 M: refused by driver", rotation=90, fontsize=6.5, color="#777", va="bottom", ha="right")
    ax.set_xscale("log"); ax.set_yscale("log")
    ticks = [115.2, 230.4, 460.8, 921.6, 1500]
    ax.set_xticks(ticks, ["115.2", "230.4", "460.8", "921.6", "1500"]); ax.minorticks_off()
    ax.set_xlabel("UART speed (kbaud)"); ax.set_ylabel("Samples per second (burst of 150 frames)")
    ax.set_title("Measured throughput on the board; dashed = wire limit baud / (10 x frame bytes)", fontsize=8.5)
    ax.legend(fontsize=7.5, loc="upper left")
    save(fig, "f05_throughput_vs_baud.png")
    data["throughput_points"] = dict(opt=pts_o, std=pts_s)

    # ---------- F6: RTT vs baud ----------
    fig, ax = plt.subplots(figsize=(6.4, 3.3))
    for pref, col, mk, lab in (("opt", OPT, "s", "optimized"), ("std", STD, "o", "standard")):
        pts = []
        if pref == "std":
            r = bstd["parallel"]["link"]["rtt"]
            pts.append((115200, r["p50"], r["p99"], r["min"]))
        for n, d in bopt.items():
            if n.startswith(pref) and d["link"]:
                r = d["link"]["rtt"]
                pts.append((d["link"]["baud"], r["p50"], r["p99"], r["min"]))
        pts.sort()
        x = [p[0] / 1000 for p in pts]
        ax.plot(x, [p[1] for p in pts], mk + "-", color=col, label=lab + " median")
        ax.plot(x, [p[2] for p in pts], mk + ":", color=col, label=lab + " p99", alpha=0.7)
        wire = [((10 if pref == "std" else 6) + 4) * 10 / p[0] * 1000 for p in pts]
        ax.plot(x, wire, "-", color=col, lw=0.6, alpha=0.5)
    ax.axhline(1.0, color="#333", lw=0.6, ls="--")
    ax.text(120, 1.04, "1 ms = one USB full-speed frame", fontsize=7)
    ax.set_xscale("log")
    ax.set_xticks([115.2, 230.4, 460.8, 921.6, 1500], ["115.2", "230.4", "460.8", "921.6", "1500"]); ax.minorticks_off()
    ax.set_xlabel("UART speed (kbaud)"); ax.set_ylabel("Round-trip time (ms)")
    ax.set_title("One request at a time: round trip measured on the PC (thin line = wire time only)", fontsize=8.5)
    ax.legend(fontsize=7, ncol=2)
    ax.set_ylim(0, 3.2)
    save(fig, "f06_rtt_vs_baud.png")

    # ---------- F7: power (estimate, toggle-rate sweep) ----------
    if pw:
        fig, ax = plt.subplots(figsize=(6.4, 3.2))
        rates = ["vectorless", "6.25%", "12.5%", "25%", "50%"]
        for n, col, lab in (("iris_parallel", STD, "standard parallel"), ("iris_shared", SH, "standard shared"),
                            (FINAL, OPT, "optimized parallel"), (FINAL_SH, OSH, "optimized shared")):
            if n in pw:
                ax.plot(range(5), [pw[n][r]["core_dyn"] for r in rates], "o-", color=col, label=lab)
        ax.set_xticks(range(5), rates)
        ax.set_xlabel("Toggle-rate assumption of the Power Analyzer")
        ax.set_ylabel("Dynamic power of the FPGA logic (mW)")
        ax.set_title("Whole board design (classifier, UART, self-test, display): Quartus estimate", fontsize=8.5)
        ax.legend(fontsize=7.5)
        save(fig, "f07_power_estimate.png")

    # ---------- F8: where the time goes (throughput hierarchy, log scale) ----------
    logs = ROOT / "results" / "verification" / "logs"
    cyc = {int(x): int(c) for x, c in re.findall(r"RESULT OPT=1 ARCH=(\d): (\d+) cycles", (logs / "run_opt.log").read_text())}
    shm = bopt.get(FINAL_SH, {}).get("stress")               # board measurement, once it exists
    lv = [("Core alone, 50 MHz", 50e6, 25e6), ("On-chip request path", 50e6 * 150 / cyc[0], 50e6 * 150 / cyc[1]),
          ("UART 1.5 Mbaud\nwire limit (6 B)", 25000, 25000),
          ("Sustained rate through the PC,\n1.5 Mbaud", bopt[FINAL]["stress"]["samples_per_s"], shm and shm["samples_per_s"])]
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    for i, (_, p, q) in enumerate(lv):
        ax.barh(i - 0.19, p, color=OPT, height=0.34, label="optimized parallel" if i == 0 else None)
        ax.text(p * 1.15, i - 0.19, "{:,.0f} /s".format(p), va="center", fontsize=7)
        if q:
            ax.barh(i + 0.19, q, color=OSH, height=0.34, label="optimized shared" if i == 0 else None)
            ax.text(q * 1.15, i + 0.19, "{:,.0f} /s".format(q), va="center", fontsize=7)
    v = bstd["parallel"]["stress"]["samples_per_s"]
    ax.barh(len(lv), v, color=STD, height=0.34, label="standard parallel")
    ax.text(v * 1.15, len(lv), "{:,.0f} /s".format(v), va="center", fontsize=7)
    ax.set_yticks(range(len(lv) + 1), [l for l, *_ in lv] + ["Sustained rate through the PC,\nstandard, 115,200 baud"], fontsize=7.2)
    ax.set_xscale("log"); ax.set_xlim(500, 2e9)
    ax.invert_yaxis()
    ax.set_xlabel("Samples per second (log scale)")
    ax.set_title("Throughput at each level: the link, not the logic, sets the limit", fontsize=8.5)
    ax.legend(fontsize=7, loc="lower right")
    save(fig, "f08_throughput_hierarchy.png")

    (BT / "comparison_data.json").write_text(json.dumps(data, indent=1, default=str))
    print("figures:", sorted(p.name for p in FIG.glob("*.png")))


if __name__ == "__main__":
    main()
