"""Figures and summary tables from a board measurement (board/board_measure.py output).

Usage:  python analysis/plot_board_results.py <measurement dir> [<dir with sim/transcript_<arch>.log>]
Reads   <dir>/<arch>/{results.json,samples.csv} (accuracy, latency, error handling; board_measure.py)
        <dir>/<arch>/link.json (round-trip time, host method, throughput; board_link_metrics.py)
Writes  <dir>/figures/*.png (confusion matrices, latency, round-trip time, time budget, throughput) and <dir>/summary.json (numbers used by the measurement report)
"""
import csv
import json
import statistics
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ARCHS = ("parallel", "shared")
NAME = {"parallel": "Parallel core (12 multipliers)", "shared": "Shared core (4 multipliers)"}
COL = {"parallel": "#2a6f97", "shared": "#c8553d"}
CLASSES = ("setosa", "versicolor", "virginica")
WIRE_MS = 14 * 10 / 115200 * 1000
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.dpi": 100})


def load(d, arch):
    res = json.loads((d / arch / "results.json").read_text())
    rows = list(csv.DictReader(open(d / arch / "samples.csv", newline="")))
    return res, rows


def stats(v):
    q = np.array(sorted(v))
    return dict(n=len(q), min=q.min(), p5=np.percentile(q, 5), p50=np.percentile(q, 50), mean=q.mean(),
                p95=np.percentile(q, 95), p99=np.percentile(q, 99), max=q.max(), stdev=q.std(),
                over10=int((q > 10).sum()))


def main():
    d = Path(sys.argv[1])
    simd = Path(sys.argv[2]) if len(sys.argv) > 2 else d / "sim"   # simulation transcripts (same RTL)
    out = d / "figures"
    out.mkdir(exist_ok=True)
    data = {a: load(d, a) for a in ARCHS}
    summ = {}

    # 1. confusion matrices (identical for both cores: checked below)
    for a in ARCHS:
        res, _ = data[a]
        summ[a] = dict(test30=res["T1"], passes=[(p["correct"], p["mismatch"], p["timeout"], p["lat_wrong"])
                                                   for p in res["T2"]["passes"]], cm150=res["T2"]["passes"][0]["cm"],
                       random=res["T3"], burst=res["T5"])
    same = (summ["parallel"]["test30"]["cm"] == summ["shared"]["test30"]["cm"]
            and summ["parallel"]["cm150"] == summ["shared"]["cm150"])
    fig, axs = plt.subplots(1, 2, figsize=(9, 3.9))
    for ax, (cm, title) in zip(axs, ((summ["parallel"]["test30"]["cm"], "Held-out test set (30 samples)"),
                                     (summ["parallel"]["cm150"], "Full data set (150 samples)"))):
        m = np.array(cm)
        ax.imshow(m, cmap="Blues", vmin=0, vmax=m.max() * 1.15)
        for i in range(3):
            for j in range(3):
                ax.text(j, i, str(m[i, j]), ha="center", va="center", fontsize=13,
                        color="white" if m[i, j] > m.max() * 0.6 else "#1b1b1b")
        ax.set_xticks(range(3), CLASSES)
        ax.set_yticks(range(3), CLASSES)
        ax.set_xlabel("Class returned by the FPGA")
        ax.set_ylabel("True class")
        acc = np.trace(m) / m.sum()
        ax.set_title("%s\naccuracy %d/%d = %.2f %%" % (title, np.trace(m), m.sum(), 100 * acc), fontsize=10)
        ax.spines[:].set_visible(False)
    fig.suptitle("Confusion matrices measured on the board (%s)" %
                 ("identical for both cores" if same else "parallel core"), fontsize=11)
    fig.tight_layout()
    fig.savefig(out / "confusion_matrices.png", dpi=200)
    plt.close(fig)

    # 2. round-trip time, measured by board_link_metrics.py (write, then read 4 bytes; no flush,
    #    fixed port timeout): <dir>/<arch>/link.json
    link = {a: json.loads((d / a / "link.json").read_text()) for a in ARCHS}
    r = {a: link[a]["rtt_ms"] for a in ARCHS}
    for a in ARCHS:
        summ[a]["rtt"] = stats(r[a])
        summ[a]["link_errors"] = link[a]["errors"]
        summ[a]["method"] = link[a]["method"]
        summ[a]["window"] = link[a]["window"]
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.9))
    bins = np.linspace(1.0, 4.0, 61)
    for a in ARCHS:
        v = np.array(r[a])
        axs[0].hist(v, bins=bins, alpha=0.55, color=COL[a], label=NAME[a])
        q = np.sort(v)
        axs[1].plot(q, np.arange(1, len(q) + 1) / len(q), color=COL[a], label=NAME[a], lw=1.6)
    for ax in axs:
        ax.axvline(WIRE_MS, color="#555", ls="--", lw=1)
    axs[0].text(WIRE_MS + 0.05, axs[0].get_ylim()[1] * 0.92, "UART wire time\n1.215 ms", fontsize=8, color="#555")
    axs[0].set_xlabel("Round-trip time (ms)")
    axs[0].set_ylabel("Number of requests")
    axs[0].set_title("Histogram (1500 requests per core)", fontsize=10)
    axs[0].legend(frameon=False, fontsize=8)
    axs[1].set_xlim(1.0, 4.0)
    axs[1].set_xlabel("Round-trip time (ms)")
    axs[1].set_ylabel("Cumulative fraction")
    axs[1].set_title("Cumulative distribution", fontsize=10)
    axs[1].grid(True, alpha=0.25)
    fig.tight_layout()
    fig.savefig(out / "rtt_distribution.png", dpi=200)
    plt.close(fig)

    # 3. round-trip time of every request, in the order sent
    fig, ax = plt.subplots(figsize=(10, 3.0))
    for a in ARCHS:
        ax.plot(np.arange(len(r[a])), r[a], ".", ms=2.5, color=COL[a], label=NAME[a], alpha=0.8)
    ax.axhline(WIRE_MS, color="#555", ls="--", lw=1)
    ax.set_ylim(0, 4.5)
    ax.set_xlabel("Request number (150 samples x 10 passes)")
    ax.set_ylabel("Round-trip time (ms)")
    ax.set_title("Round-trip time of every request", fontsize=10)
    ax.legend(frameon=False, fontsize=8, markerscale=4)
    ax.grid(True, alpha=0.25)
    fig.tight_layout()
    fig.savefig(out / "rtt_trace.png", dpi=200)
    plt.close(fig)

    # 4. host read method: same board, same frames, four ways of reading the port
    fig, ax = plt.subplots(figsize=(9, 3.2))
    names = list(link["parallel"]["method"].keys())
    x = np.arange(len(names))
    k = 0
    for a in ARCHS:
        for q, alpha, lab in (("p50", 1.0, "median"), ("p99", 0.45, "99th percentile")):
            ax.bar(x + (k - 1.5) * 0.2, [link[a]["method"][n][q] for n in names], 0.2, color=COL[a], alpha=alpha,
                   label="%s, %s" % (a, lab))
            k += 1
    ax.set_yscale("log")
    ax.set_xticks(x, ["write, read", "write, flush, read", "write, set timeout,\nread",
                      "write, flush, set\ntimeout, read"], fontsize=8)
    ax.set_ylabel("Round-trip time (ms, log)")
    ax.set_title("Effect of the host read method on the measured round trip (450 requests each)", fontsize=10)
    ax.legend(frameon=False, fontsize=7, ncol=2)
    fig.tight_layout()
    fig.savefig(out / "rtt_host_method.png", dpi=200)
    plt.close(fig)

    # 5. time budget of one request (log scale)
    fig, ax = plt.subplots(figsize=(9, 3.3))
    labels, vals, cols = [], [], []
    for a in ARCHS:
        lat = 3 if a == "parallel" else 6
        labels += ["%s: SVM core\n(%d cycles at 50 MHz)" % (a.capitalize(), lat)]
        vals += [lat * 20e-6]
        cols += [COL[a]]
    labels += ["UART transfer\n(14 bytes, 115200 baud)"]
    vals += [WIRE_MS]
    cols += ["#888"]
    for a in ARCHS:
        labels += ["%s: measured\nround trip (median)" % a.capitalize()]
        vals += [summ[a]["rtt"]["p50"]]
        cols += [COL[a]]
    y = np.arange(len(vals))
    ax.barh(y, vals, color=cols)
    for yi, v in zip(y, vals):
        ax.text(v * 1.15, yi, ("%.0f ns" % (v * 1e6)) if v < 0.001 else ("%.3f ms" % v), va="center", fontsize=9)
    ax.set_yticks(y, labels, fontsize=8)
    ax.set_xscale("log")
    ax.set_xlim(1e-5, 30)
    ax.set_xlabel("Time (ms, log scale)")
    ax.set_title("Where the time of one classification goes", fontsize=10)
    ax.invert_yaxis()
    fig.tight_layout()
    fig.savefig(out / "time_budget.png", dpi=200)
    plt.close(fig)

    # 6. throughput: versus outstanding requests, and the ceiling of each stage
    fig, axs = plt.subplots(1, 2, figsize=(11, 3.6), gridspec_kw={"width_ratios": [1, 1.2]})
    for a in ARCHS:
        w = link[a]["window"]
        axs[0].plot([q["window"] for q in w], [q["samples_per_s"] for q in w], "s--" if a == "parallel" else "o-",
                    color=COL[a], label=NAME[a], ms=7 if a == "parallel" else 5)
    axs[0].axhline(1152, color="#555", ls="--", lw=0.8)
    axs[0].text(1.05, 1165, "UART line limit 1152 samples/s", fontsize=7.5)
    axs[0].set_xscale("log", base=2)
    axs[0].set_xlabel("Requests outstanding (sent before the answer)")
    axs[0].set_ylabel("Samples per second")
    axs[0].set_ylim(400, 1250)
    axs[0].set_title("Throughput vs. outstanding requests (600 per point)", fontsize=10)
    axs[0].legend(frameon=False, fontsize=8, loc="lower right")
    names = ["One request\nat a time", "Requests\noutstanding (best)", "UART line\nlimit", "SVM core alone\n(50 MHz / II)"]
    x = np.arange(len(names))
    for k, a in enumerate(ARCHS):
        ii = 1 if a == "parallel" else 3
        v = [link[a]["window"][0]["samples_per_s"], max(q["samples_per_s"] for q in link[a]["window"]), 1152.0, 50e6 / ii]
        summ[a]["throughput"] = dict(single=v[0], pipelined=v[1], line=v[2], core=v[3])
        axs[1].bar(x + (k - 0.5) * 0.36, v, 0.36, color=COL[a], label=NAME[a])
        for xi, vi in zip(x + (k - 0.5) * 0.36, v):
            axs[1].text(xi, vi * 1.12, ("%.0f" % vi) if vi < 1e5 else ("%.1f M" % (vi / 1e6)), ha="center", fontsize=8)
    axs[1].set_yscale("log")
    axs[1].set_ylim(50, 2e8)
    axs[1].set_xticks(x, names, fontsize=8)
    axs[1].set_ylabel("Samples per second (log)")
    axs[1].set_title("Throughput ceiling of each stage", fontsize=10)
    fig.tight_layout()
    fig.savefig(out / "throughput.png", dpi=200)
    plt.close(fig)

    # 7. core latency: latency byte of every recorded answer (board) next to design and simulation
    import re
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.6), gridspec_kw={"width_ratios": [1, 1.25]})
    lat_cnt, sim_ns = {}, {}
    for a in ARCHS:
        vals = [int(x["lat"]) for x in data[a][1] if x["lat"] != ""]
        lat_cnt[a] = {v: vals.count(v) for v in sorted(set(vals))}
        t = (simd / ("transcript_%s.log" % a)).read_text(errors="replace")
        m = re.search(r"Core latency = (\d+) ns = (\d+) clock cycles", t)
        sim_ns[a] = int(m.group(1)) if m else None
        summ[a]["latency"] = dict(board_counts=lat_cnt[a], answers=len(vals), sim_ns=sim_ns[a])
    xs = np.arange(0, 9)
    for k, a in enumerate(ARCHS):
        ys = [lat_cnt[a].get(int(x), 0) for x in xs]
        ax = axs[0]
        ax.bar(xs, ys, 0.6, color=COL[a], label=NAME[a])          # the two cores never share a value
        for x, y in zip(xs, ys):
            if y:
                ax.text(x, y * 1.02, "%d" % y, ha="center", fontsize=8)
    axs[0].set_xticks(xs)
    axs[0].set_xlabel("Latency byte returned by the FPGA (clock cycles)")
    axs[0].set_ylabel("Number of answers")
    axs[0].set_title("Latency measured on the board\n(every recorded answer; no other value occurred)", fontsize=10)
    axs[0].legend(frameon=False, fontsize=8, loc="upper left")
    axs[0].set_ylim(0, max(max(c.values()) for c in lat_cnt.values()) * 1.45)
    src = ["Design value", "Simulation\n(waveform cursors)", "Board\n(latency byte)"]
    x = np.arange(len(src))
    for k, a in enumerate(ARCHS):
        design = 60 if a == "parallel" else 120
        board = 20 * max(lat_cnt[a], key=lat_cnt[a].get)
        v = [design, sim_ns[a], board]
        axs[1].bar(x + (k - 0.5) * 0.36, v, 0.36, color=COL[a], label=NAME[a])
        for xi, vi in zip(x + (k - 0.5) * 0.36, v):
            axs[1].text(xi, vi + 2, "%d ns\n(%d cycles)" % (vi, vi // 20), ha="center", fontsize=8)
    axs[1].set_xticks(x, src, fontsize=9)
    axs[1].set_ylabel("Core latency (ns at 50 MHz)")
    axs[1].set_ylim(0, 150)
    axs[1].set_title("Core latency: design, simulation and board", fontsize=10)
    fig.tight_layout()
    fig.savefig(out / "latency.png", dpi=200)
    plt.close(fig)
    for a in ARCHS:
        print("%-8s latency byte counts on the board: %s (%d answers); simulation %s ns"
              % (a, lat_cnt[a], summ[a]["latency"]["answers"], sim_ns[a]))

    # 8. robustness table numbers
    for a in ARCHS:
        t4 = data[a][0]["T4"]
        summ[a]["errors"] = {c: dict(trials=sum(1 for x in t4 if x["case"] == c),
                                     answered=sum(1 for x in t4 if x["case"] == c and x["answered"] > 0),
                                     next_ok=sum(1 for x in t4 if x["case"] == c and x["next_ok"]))
                             for c in ("bad checksum", "partial frame + 60 ms pause", "noise bytes + 60 ms pause")}
    summ["confusion_identical"] = same
    summ["parallel_vs_shared_answers_identical"] = all(
        x["pred"] == y["pred"] for x, y in zip(data["parallel"][1], data["shared"][1]) if x["test"] == y["test"])
    (d / "summary.json").write_text(json.dumps(summ, indent=1, default=float))
    for a in ARCHS:
        s = summ[a]["rtt"]
        print("%-8s RTT ms: min %.3f p50 %.3f mean %.3f p95 %.3f p99 %.3f max %.3f; >10 ms: %d; throughput %s"
              % (a, s["min"], s["p50"], s["mean"], s["p95"], s["p99"], s["max"], s["over10"],
                 {k: round(v) for k, v in summ[a]["throughput"].items()}))
    print("confusion matrices identical:", same, "| per-request answers identical:",
          summ["parallel_vs_shared_answers_identical"])
    print("figures:", ", ".join(p.name for p in sorted(out.glob("*.png"))))


if __name__ == "__main__":
    main()
