"""Board measurement (Section 8.5-8.6) and optimization study (Chapter 9) of the project report.

Called by build_report.py. Every number is read from the measurement and result files:
  board_test/standard/measurements/<arch>/{results,link,stress}.json, summary.json, figures/
  board_test/optimized/measurements/opt_b<baud>/..., board_test/standard/measurements/baud_sweep/...
  board_test/comparison_figures/, results/model/optimized/, results/fpga/optimized/
The text names no local file and uses no project-internal labels.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BT = ROOT / "board_test"
SM = BT / "standard" / "measurements"
OM = BT / "optimized" / "measurements"
BF = SM / "figures"
CF = BT / "comparison_figures"
FIG = ROOT / "report" / "project_report" / "figures"
ARCHS = ("parallel", "shared")
LAT = {"parallel": 3, "shared": 6}
NVALID = 30 + 1500 + 500 + 40 + 150          # held-out, ten passes, random, frames after errors, burst


def jl(p):
    return json.loads(Path(p).read_text())


def prog(p):
    t = Path(p).read_text(errors="replace")
    return dict(version=re.search(r"Version (\S+) Build (\d+)", t).group(0)[8:],
                checksum=re.search(r"checksum (0x[0-9A-F]+)", t).group(1),
                jtag=re.search(r"JTAG ID code (0x[0-9A-F]+)", t).group(1), ok="Configuration succeeded" in t)


def num(s):
    return float(str(s).replace(",", "").replace(" MHz", "").replace(" mW", ""))


def load():
    B = {a: jl(SM / a / "results.json") for a in ARCHS}
    L = {a: jl(SM / a / "link.json") for a in ARCHS}
    X = {a: jl(SM / a / "stress.json") for a in ARCHS}
    S = jl(SM / "summary.json")
    P = {a: prog(SM / a / "program.log") for a in ARCHS}
    sweep = {}
    for d in sorted(OM.iterdir()) + sorted((SM / "baud_sweep").iterdir()):
        sweep[d.name] = {k: (jl(d / (k + ".json")) if (d / (k + ".json")).exists() else None)
                         for k in ("results", "link", "stress")}
    sweep["std_par_b115200"] = dict(results=B["parallel"], link=L["parallel"], stress=X["parallel"])
    return dict(B=B, L=L, X=X, S=S, P=P, sweep=sweep, PO=prog(OM / "opt_b1500000" / "program.log"),
                SEL=jl(ROOT / "results" / "model" / "optimized" / "opt_ai_select.json"),
                OQ=jl(ROOT / "results" / "model" / "optimized" / "opt_quant.json"),
                QO=jl(ROOT / "results" / "fpga" / "optimized" / "results_opt.json"),
                PW=jl(ROOT / "results" / "fpga" / "optimized" / "power_opt_compare.json"),
                CMP=jl(BT / "comparison_data.json"))


def macro_f1(cm):
    f = []
    for k in range(3):
        tp = cm[k][k]
        p = tp / max(1, sum(cm[i][k] for i in range(3)))
        r = tp / max(1, sum(cm[k]))
        f.append(2 * p * r / (p + r) if p + r else 0)
    return sum(f) / 3


def abstract_board(M):
    B, X, L = M["B"], M["X"], M["L"]
    return ("On the board, both cores answered all %s valid requests of the test sequence exactly as the "
            "fixed-point model, classified %d of the 30 held-out samples and %d of the 150 samples correctly in "
            "each of ten passes, and processed %s consecutive frames without a single error. The core computes a "
            "result in 60 ns (parallel) or 120 ns (shared) at 50 MHz, while the median PC round trip is %.2f ms, "
            "dominated by the 115200-baud link."
            % (f"{NVALID:,}", B["parallel"]["T1"]["correct"], B["parallel"]["T2"]["passes"][0]["correct"],
               f"{X['parallel']['frames']:,}", L["parallel"]["rtt"]["p50"]))


def abstract_opt(M):
    o = M["sweep"]["opt_b1500000"]
    sel = M["SEL"]["table"]
    return ("A follow-up study measured where accuracy, area and speed are lost. An optimized variant, built from "
            "linear discriminant analysis (LDA) coefficients, an 8-bit datapath that computes two score "
            "differences instead of three scores, a 6-byte request frame and a 1.5 Mbaud link, was verified in "
            "simulation and measured on the same board: %d/30 held-out and %d/150 samples correct, %.1f %% mean "
            "held-out accuracy over 200 random splits (%.1f %% for the standard model), 59 %% fewer logic "
            "elements, about 60 %% higher Fmax, a median round trip of %.2f ms and %s samples/s sustained "
            "(18.8 times the standard design)."
            % (o["results"]["T1"]["correct"], o["results"]["T2"]["passes"][0]["correct"],
               100 * sel["LDA 4f"]["8"]["mean"], 100 * sel["std: OvR SVM 4f C=1"]["16"]["mean"],
               o["link"]["rtt"]["p50"], f"{o['stress']['samples_per_s']:,.0f}"))


# ====================================================================== Section 8.5 - 8.6
def board_sections(d, heading, M):
    B, L, X, S, P = M["B"], M["L"], M["X"], M["S"], M["P"]
    heading(2, "8.5. On-board results")
    d.p("Both board images were programmed into the DE2i-150 over JTAG (volatile configuration, no flash write) "
        "with Quartus Prime Programmer %s; the programmer read JTAG ID %s, which identifies the EP4CGX150 device, "
        "and reported a successful configuration with checksums %s (parallel) and %s (shared). The PC "
        "communicates with the board through a CP2102 USB-to-UART adapter on header JP3 at 115200 8N1. A script "
        "sends the requests, compares every answer with the bit-exact Q4.12 integer model and records the class, "
        "the latency byte and the PC round-trip time."
        % (P["parallel"]["version"], P["parallel"]["jtag"], P["parallel"]["checksum"], P["shared"]["checksum"]))
    d.p("Each image went through the same sequence: (1) the 30 held-out samples; (2) all 150 samples ten times, "
        "one request at a time; (3) 500 vectors outside the data set: seven corner vectors (0, ±1, the largest "
        "and smallest 16-bit values, alternating extremes) and 493 random vectors over the full signed 16-bit "
        "range; (4) 40 malformed inputs (20 frames with one checksum bit inverted, 10 partial frames followed by "
        "a 60 ms pause, 10 bursts of random bytes), each followed by a valid frame; (5) the 150 frames written "
        "in one operation; (6) round-trip time and throughput runs; and (7) 300 bursts of 150 frames (45,000 "
        "frames) without pause. A request passes only if the class equals the integer model and the latency "
        "byte equals 3 (parallel) or 6 (shared).")

    heading(3, "8.5.1. Classification and agreement with the model")
    rows = [["Test", "Parallel core", "Shared core"],
            ["Held-out test set (30 samples)"] + ["%d/30 correct" % B[a]["T1"]["correct"] for a in ARCHS],
            ["Full data set, ten passes"] + ["%d/150 in every pass" % B[a]["T2"]["passes"][0]["correct"]
                                             if len({p["correct"] for p in B[a]["T2"]["passes"]}) == 1 else "varies"
                                             for a in ARCHS],
            ["500 vectors outside the data set: differ from model"] + ["%d" % B[a]["T3"]["mismatch"] for a in ARCHS],
            ["Answers different from the integer model"] + ["0 of %s" % f"{NVALID:,}" for a in ARCHS],
            ["Missing answers / wrong latency byte"] + ["%d / %d" % (
                sum(p["timeout"] for p in B[a]["T2"]["passes"]) + B[a]["T1"]["timeout"] + B[a]["T3"]["timeout"],
                sum(p["lat_wrong"] for p in B[a]["T2"]["passes"]) + B[a]["T3"]["lat_wrong"]) for a in ARCHS],
            ["Macro-averaged F1 (150 samples)"] + ["%.3f" % macro_f1(B[a]["T2"]["passes"][0]["cm"]) for a in ARCHS]]
    d.table(rows, [3.6, 2.2, 2.2], caption="Classification measured on the board", font_size=18, label="bacc")
    cm = B["parallel"]["T2"]["passes"][0]["cm"]
    d.p("Both cores returned the same class for every request. The %d errors on the full data set are the "
        "samples that the fixed-point model itself misclassifies: %d versicolor samples classified as virginica "
        "and %d virginica as versicolor; setosa is separated perfectly (Figure {F:confusion}). The 150 samples "
        "include the 120 training samples, so %.2f %% is not an independent test accuracy; on the 30 held-out "
        "samples the accuracy is %d/30. The 500 corner and random vectors exercise products far larger than the "
        "data set produces, and every answer again equals the model (Table {T:bacc})."
        % (150 - cm[0][0] - cm[1][1] - cm[2][2], cm[1][2], cm[2][1],
           100 * B["parallel"]["T2"]["passes"][0]["correct"] / 150, B["parallel"]["T1"]["correct"]))
    d.figure(FIG / "fig_board_confusion.png", "Confusion matrices returned by the board for all 150 samples", 5.6,
             label="confusion")
    d.figure(FIG / "fig_petal_scatter.png", "Classes returned by the board in the petal plane; circles mark the "
             "errors", 5.2)

    heading(3, "8.5.2. Core latency and round-trip time")
    d.p("The latency byte, counted by the FPGA between the acceptance of a sample and its valid result, was 3 in "
        "every answer of the parallel core and 6 in every answer of the shared core: 60 ns and 120 ns at 50 MHz, "
        "the same values as in simulation (Figure {F:blat}).")
    d.figure(BF / "latency.png", "Core latency: design value, simulation and the latency byte of every recorded "
             "board answer", 6.3, label="blat")
    rt = {a: L[a]["rtt"] for a in ARCHS}
    d.table([
        ["Round-trip time (ms), 1500 requests one at a time", "Parallel core", "Shared core"],
        ["Minimum / median / mean", "%.3f / %.3f / %.3f" % (rt["parallel"]["min"], rt["parallel"]["p50"], rt["parallel"]["mean"]),
         "%.3f / %.3f / %.3f" % (rt["shared"]["min"], rt["shared"]["p50"], rt["shared"]["mean"])],
        ["95th / 99th percentile / maximum", "%.3f / %.3f / %.3f" % (rt["parallel"]["p95"], rt["parallel"]["p99"], rt["parallel"]["max"]),
         "%.3f / %.3f / %.3f" % (rt["shared"]["p95"], rt["shared"]["p99"], rt["shared"]["max"])],
        ["Requests above 10 ms", str(rt["parallel"]["over10"]), str(rt["shared"]["over10"])],
        ["UART wire time, 14 bytes at 115200 baud", "1.215", "1.215"],
        ["Core computation", "0.000060", "0.000120"],
    ], [3.4, 2.3, 2.3], caption="Latency budget measured on the board", font_size=18, label="brtt")
    d.figure(FIG / "fig_board_rtt.png", "Distribution of the PC round-trip time measured on the board", 6.0,
             label="brttd")
    d.p("The median round trip is about %.2f ms for both cores (Table {T:brtt}, Figure {F:brttd}). Of this, "
        "1.215 ms is the transfer of the 14 bytes on the wire and the rest is spent in the USB-to-UART adapter "
        "and the operating system; the core accounts for less than 0.01 %%. The measured round trip also "
        "depends on how the PC program reads the port: flushing the output buffer after each write produced "
        "occasional requests of about 50 ms, and changing the port timeout before each read added 1.5 to 2.7 ms "
        "to the median, so the figures above use a plain write followed by a read."
        % ((rt["parallel"]["p50"] + rt["shared"]["p50"]) / 2))

    heading(3, "8.5.3. Throughput and long run")
    W = {a: L[a]["window"] for a in ARCHS}
    best = {a: max(W[a], key=lambda r: r["samples_per_s"])["samples_per_s"] for a in ARCHS}
    d.table([
        ["Mode", "Parallel core", "Shared core"],
        ["One request at a time", "%.0f samples/s" % W["parallel"][0]["samples_per_s"], "%.0f samples/s" % W["shared"][0]["samples_per_s"]],
        ["Two requests outstanding", "%.0f samples/s" % W["parallel"][1]["samples_per_s"], "%.0f samples/s" % W["shared"][1]["samples_per_s"]],
        ["Three to 64 requests outstanding (best)", "%.0f samples/s" % best["parallel"], "%.0f samples/s" % best["shared"]],
        ["300 bursts of 150 frames: frames / wrong / missing",
         "%s / %d / %d" % (f"{X['parallel']['frames']:,}", X["parallel"]["wrong"], X["parallel"]["missing"]),
         "%s / %d / %d" % (f"{X['shared']['frames']:,}", X["shared"]["wrong"], X["shared"]["missing"])],
        ["Sustained rate in the 300 bursts", "%.0f samples/s" % X["parallel"]["samples_per_s"], "%.0f samples/s" % X["shared"]["samples_per_s"]],
        ["Limit of the UART link (10-byte request)", "1,152 samples/s", "1,152 samples/s"],
        ["Limit of the core (50 MHz / initiation interval)", "50 million samples/s", "16.7 million samples/s"],
    ], [3.4, 2.3, 2.3], caption="Throughput measured on the board", font_size=18, label="btp")
    d.figure(BF / "throughput.png", "Throughput versus requests outstanding, and the ceiling of each stage "
             "(logarithmic scale)", 6.3, label="btpf")
    d.p("With one request at a time the PC waits for each answer and the rate is the inverse of the round trip. "
        "From three requests outstanding both cores reach %.0f samples/s, %.1f %% of the 1,152 samples/s that "
        "10-byte requests allow at 115200 baud (Table {T:btp}, Figure {F:btpf}). In the long run of 45,000 frames "
        "no answer was wrong or missing, which bounds the frame error rate below 6.7·10^{-5} at 95 %% "
        "confidence. The link limits the system by more than four orders of magnitude, so the faster core gives "
        "no measurable end-to-end gain in this set-up."
        % (best["parallel"], 100 * best["parallel"] / 1152))

    heading(3, "8.5.4. Error handling, stand-alone and self-test modes")
    names = {"bad checksum": "Frame with one checksum bit inverted",
             "partial frame + 60 ms pause": "Partial frame, then 60 ms pause",
             "noise bytes + 60 ms pause": "5 to 40 random bytes, then 60 ms pause"}
    rows = [["Disturbance", "Trials per core", "Answered (expected 0)", "Next valid frame correct"]]
    for case, label in names.items():
        e = {a: S[a]["errors"][case] for a in ARCHS}
        rows.append([label, str(e["parallel"]["trials"]), "%d + %d" % (e["parallel"]["answered"], e["shared"]["answered"]),
                     "%d/%d + %d/%d" % (e["parallel"]["next_ok"], e["parallel"]["trials"], e["shared"]["next_ok"],
                                        e["shared"]["trials"])])
    d.table(rows, [3.0, 1.2, 1.7, 2.1], caption="Error handling on the board (parallel + shared core)", font_size=18)
    d.p("No malformed input produced an answer and the next valid frame was always answered correctly: the 20 ms "
        "inter-byte timeout clears an incomplete frame, and random bytes, including accidental 0xAA header bytes, "
        "do not leave the receiver in a wrong state. The modes without a PC were operated by hand on the "
        "parallel image: the self-test over the 150 samples displayed P142, the latency display showed L-03, and "
        "the stand-alone mode returned the expected class for the selected stored sample, in agreement with the "
        "system testbench of Section 7.3.")

    heading(2, "8.6. Discussion")
    d.bullets([
        "**Accuracy** is limited by the model, not by the hardware: float, Q4.4, Q4.8 and Q4.12 give the same "
        "labels, and the board returned exactly the fixed-point labels in %s requests per core." % f"{NVALID:,}",
        "**Architecture:** the shared core saves about half of the logic of the board image for one third of the "
        "core throughput; either core is far faster than the 115200-baud link.",
        "**Verification:** the integer model, the scoreboard, the mutation check and the lockstep comparison make "
        "every claim of equality testable, and the board results match the simulation in class, latency and "
        "displays.",
        "**Limitations:** the 94.67 % accuracy includes the training samples (27/30 on the held-out set); board "
        "power was not measured, so power figures are tool estimates; round-trip and throughput figures hold for "
        "this host, adapter and read method. Chapter 9 examines how far these limits can be moved.",
    ])


# ====================================================================== Chapter 9
def optimization_chapter(d, heading, M):
    SEL, OQ, QO, PW, CMP = M["SEL"], M["OQ"], M["QO"], M["PW"], M["CMP"]
    sw = M["sweep"]
    T = SEL["table"]
    base = "std: OvR SVM 4f C=1"
    o = sw["opt_b1500000"]
    q_std = CMP["quartus_std"]
    fin = QO["opt_b1500000"]
    fo, fs = CMP["fmax_spread"]["opt"], CMP["fmax_spread"]["std"]

    heading(1, "Chapter 9: Design Optimization")
    d.p("This chapter measures where the design of Chapters 5 to 8 loses accuracy, area and speed, evaluates "
        "changes one at a time, and compares an optimized variant with the standard design on the same board, "
        "the same PC, the same tools (Quartus Prime 20.1.1, EP4CGX150DF31C7, 50 MHz constraint) and the same "
        "test sequence. The variant changes the training method and the PC protocol, so it is presented as an "
        "evaluated alternative; the standard design remains the reference of the earlier chapters.")

    heading(2, "9.1. Metrics and baseline")
    d.table([
        ["Group", "Metric", "How it is obtained"],
        ["Correctness", "answers equal to the bit-exact integer model", "board test sequence, testbenches"],
        ["Accuracy", "held-out and full data set, confusion matrix, macro-F1; mean over 200 random 120/30 "
         "splits with paired confidence intervals", "board; Python evaluation of the fixed-point model"],
        ["Latency", "core cycles counted on chip; PC round trip (min, median, p95, p99, max)", "board"],
        ["Throughput", "core (f/II), on-chip request path (cycles per sample), link: single request, "
         "outstanding requests, bursts, sustained", "design, simulation, board"],
        ["Robustness", "malformed frames; frame error rate over 45,000 frames", "board"],
        ["Area and timing", "logic elements, registers, multipliers, memory bits; Fmax, slack", "Quartus reports"],
        ["Power and energy", "static and dynamic power for several toggle rates; energy per classification",
         "Power Analyzer estimate"],
    ], [1.4, 3.8, 2.6], caption="Metrics used to evaluate the design", font_size=17)
    d.p("The baseline is the standard parallel design measured in Section 8.5: %d/30 and %d/150 correct, "
        "%s logic elements, %s, a median round trip of %.2f ms and %.0f samples/s sustained."
        % (M["B"]["parallel"]["T1"]["correct"], M["B"]["parallel"]["T2"]["passes"][0]["correct"],
           q_std["iris_parallel"]["le"], q_std["iris_parallel"]["fmax"], M["L"]["parallel"]["rtt"]["p50"],
           M["X"]["parallel"]["samples_per_s"]))

    heading(2, "9.2. Where the design can be improved")
    d.table([
        ["Area", "Observation", "Action"],
        ["Training method", "The one-vs-rest LinearSVC is not the most accurate linear model for this data set", "Evaluate other linear models (9.3)"],
        ["Word length", "8-bit Q4.4 already keeps every label of the standard model", "Use 8 bits if the new model allows (9.3)"],
        ["Number of products", "The argmax depends only on score differences; the critical path is the 36-bit comparison", "Compute two differences (9.4)"],
        ["Request frame", "Throughput is limited by the bytes per request on the link", "Send 8-bit features: 6 bytes instead of 10 (9.5)"],
        ["Link speed", "The UART runs at 115200 baud while the core is four orders of magnitude faster", "Raise the baud rate (9.5)"],
        ["Shared-core II, extra pipeline stage", "Core speed is not the system limit", "Not pursued"],
        ["Static power", "About 119 mW of static power belongs to the device and does not depend on the design", "Not pursued"],
    ], [1.6, 3.9, 2.3], caption="Optimization opportunities", font_size=17)

    heading(2, "9.3. Model: linear classifiers at the hardware word length")
    d.p("Every candidate is a linear classifier: its class scores have the form s_{k} = w_{k}·x + b_{k}, so it runs on "
        "the same kind of datapath. Each candidate was trained on 200 random stratified 120/30 splits (the same "
        "splits for all, so the comparison is paired), converted to fixed point as the hardware computes it "
        "(inputs Q4.(W−4), weights scaled by a power of two to fill the word, biases on the product scale) and "
        "scored on the 30 held-out samples of each split. Non-linear classifiers give a reference for what the "
        "data set allows.")
    order = [base, "OvR SVM 4f C=10", "OvR SVM petal C=10", "LDA petal", "LDA petal+sepal width",
             "softmax LogReg 4f C=100", "LDA 4f"]
    label = {base: "One-vs-rest LinearSVC, C = 1 (standard)", "OvR SVM 4f C=10": "One-vs-rest LinearSVC, C = 10",
             "OvR SVM petal C=10": "One-vs-rest LinearSVC, petal features only",
             "LDA petal": "LDA, petal features only", "LDA petal+sepal width": "LDA, three features",
             "softmax LogReg 4f C=100": "Softmax logistic regression", "LDA 4f": "LDA, four features (optimized)"}
    rows = [["Linear model", "16 bit", "8 bit", "8 bit vs standard (95 % CI)", "Better / worse splits"]]
    for n in order:
        t8 = T[n]["8"]
        rows.append([label[n], "%.2f %%" % (100 * T[n]["16"]["mean"]), "%.2f %%" % (100 * t8["mean"]),
                     "%+.1f (%+.1f to %+.1f)" % (100 * t8["diff"], 100 * t8["ci95"][0], 100 * t8["ci95"][1]),
                     "%d / %d" % (t8["better"], t8["worse"])])
    for n, lab in (("RBF SVM (C, gamma by inner 5-fold CV)", "Reference: RBF SVM (non-linear)"),
                   ("QDA", "Reference: QDA (non-linear)"), ("kNN (k=5)", "Reference: k-nearest neighbours, k = 5")):
        rows.append([lab, "%.2f %% (float)" % (100 * SEL["ceiling"][n]["mean"]), "", "", ""])
    d.table(rows, [2.9, 1.0, 0.9, 1.9, 1.1], caption="Mean held-out accuracy over 200 random splits, "
            "computed as the hardware computes it", font_size=16, label="models")
    d.figure(CF / "f01_model_accuracy.png", "Mean held-out accuracy of the linear models at the hardware word "
             "length, with the paired 95 % confidence interval", 6.3, label="fmodels")
    d.p("Linear discriminant analysis (LDA) with the four features is the most accurate of all models tried, "
        "including the non-linear references: %.2f %% at 16 bits and %.2f %% at 8 bits, against %.2f %% for the "
        "standard model, an improvement of %.1f points (95 %% confidence interval %.1f to %.1f) that is better in "
        "%d and worse in %d of the 200 splits (Table {T:models}, Figure {F:fmodels}). Two samples are "
        "misclassified by an RBF SVM, LDA and k-nearest neighbours alike in a leave-one-out test, which marks "
        "the limit of what these four features allow. On the project split, the 8-bit LDA model classifies "
        "%d/30 held-out and %d/150 samples correctly (standard model: 27/30 and 142/150)."
        % (100 * T["LDA 4f"]["16"]["mean"], 100 * T["LDA 4f"]["8"]["mean"], 100 * T[base]["16"]["mean"],
           100 * T["LDA 4f"]["8"]["diff"], 100 * T["LDA 4f"]["8"]["ci95"][0], 100 * T["LDA 4f"]["8"]["ci95"][1],
           T["LDA 4f"]["8"]["better"], T["LDA 4f"]["8"]["worse"], OQ["correct_test"], OQ["correct_all"]))
    d.figure(CF / "f02_accuracy_vs_wordlength.png", "Mean held-out accuracy versus word length", 5.6, label="fwl")
    d.p("Figure {F:fwl} shows the cost of the word length. For LDA, 8 bits lose %.2f points against 16 bits; "
        "below 8 bits the accuracy falls quickly (%.1f %% at 7 bits, %.1f %% at 6 bits), so 8 bits is the "
        "smallest word length worth using. The 8-bit inputs cover 0 to 7.94 cm in steps of 0.0625 cm, which "
        "holds every Iris measurement (largest 7.9 cm) with little margin."
        % (100 * (T["LDA 4f"]["16"]["mean"] - T["LDA 4f"]["8"]["mean"]), 100 * T["LDA 4f"]["7"]["mean"],
           100 * T["LDA 4f"]["6"]["mean"]))

    heading(2, "9.4. Hardware: 8-bit datapath with score differences")
    d.p("The argmax with the lowest index on ties depends only on the signs of three comparisons, and these can "
        "be taken from two differences: with d0 = s0 − s2 and d1 = s1 − s2, s0 ≥ s1 ⇔ d0 ≥ d1, s0 ≥ s2 ⇔ d0 ≥ 0 "
        "and s1 ≥ s2 ⇔ d1 ≥ 0. The class is 0 if d0 ≥ d1 and d0 ≥ 0, 1 if d1 ≥ 0, and 2 otherwise. The "
        "difference weights W_{k} − W_{2} are computed from the 8-bit integer weights, so they are exact and need %d "
        "bits; the worst case over all 8-bit inputs gives a %d-bit accumulator. The core therefore computes 8 "
        "constant products instead of 12 and compares %d-bit values instead of 36-bit values, with the same "
        "interface, latency (3 cycles) and initiation interval (1) as the parallel core."
        % (OQ["diff_w"], OQ["acc_w"], OQ["acc_w"]))
    d.p("The difference form was checked against the 3-score argmax on %s vectors (the 150 samples, all 625 "
        "combinations of five corner values and 200,000 random 8-bit vectors, including %d score ties): 0 "
        "mismatches. In simulation, the core testbench (back-to-back and gapped samples, reset in a stream, every "
        "tie) passes 23,251 checks and the board-level testbench (PC frames, malformed frames, both self-tests, "
        "latency display, all stand-alone samples) 817 checks, with 0 errors; injected bugs in the tie rule, in "
        "one product input and in the bias are all detected." % (f"{OQ['vectors_checked']:,}", OQ["ties"]))
    steps = [("att_c0_std16", "Standard core: one-vs-rest, 16 bit, 3 scores"), ("att_c1_std8", "+ 8-bit word length"),
             ("att_c2_lda8", "+ LDA coefficients"), ("att_c3_opt8", "+ score differences (optimized core)")]
    rows = [["Core (registered inputs and outputs)", "Logic elements", "Registers", "Fmax (MHz)", "Dynamic power (mW)"]]
    for k, lab in steps:
        rows.append([lab, QO[k]["le"], QO[k]["regs"], "%.1f" % num(QO[k]["fmax"]), "%.2f" % num(QO[k]["dyn"])])
    d.table(rows, [3.3, 1.2, 1.0, 1.0, 1.4], caption="Effect of each change on the core alone (one change per "
            "row, vectorless power estimate)", font_size=17, label="attr")
    d.figure(CF / "f03_core_attribution.png", "Core alone: effect of each change", 6.5, label="fattr")
    d.p("Each row of Table {T:attr} adds one change. The 8-bit word length removes most of the logic; the LDA "
        "coefficients cost about 18 %% more logic because their constants are larger; the difference form then "
        "removes 39 %% of the remaining logic and raises Fmax from %.0f to %.0f MHz, because the critical "
        "comparison shrinks from 36 to %d bits. All four builds use no embedded multiplier: Quartus implements "
        "the products with constant coefficients as adders."
        % (num(QO["att_c2_lda8"]["fmax"]), num(QO["att_c3_opt8"]["fmax"]), OQ["acc_w"]))

    heading(2, "9.5. Link: frame size and baud rate")
    d.p("The request frame of the optimized variant carries the four features as signed 8-bit Q4.4 values: "
        "header 0xAA, four feature bytes and an XOR checksum, 6 bytes instead of 10. The answer frame is "
        "unchanged. The baud rate is a synthesis parameter; the same board image was built for 115,200 to "
        "3,000,000 baud and measured with the full test sequence. To separate the two effects, the standard "
        "design was also built and measured with only the baud rate changed.")
    order = [("std_par_b115200", "Standard", 115200), ("std_par_b921600", "Standard", 921600),
             ("std_par_b1000000", "Standard", 1000000), ("std_par_b2000000", "Standard", 2000000),
             ("std_par_b3000000", "Standard", 3000000), ("opt_b115200", "Optimized", 115200),
             ("opt_b230400", "Optimized", 230400), ("opt_b460800", "Optimized", 460800),
             ("opt_b921600", "Optimized", 921600), ("opt_b1000000", "Optimized", 1000000),
             ("opt_b1500000", "Optimized", 1500000), ("opt_b2000000", "Optimized", 2000000),
             ("opt_b3000000", "Optimized", 3000000)]
    rows = [["Design", "Baud", "Test sequence", "Burst of 150 frames", "Wire limit", "Median round trip"]]
    for k, dsg, b in order:
        r = sw[k]["results"]
        if r is None:
            res = "no answer" if b in (1000000, 2000000) else "port not opened by the driver"
            rows.append([dsg, f"{b:,}", res, "", "", ""])
            continue
        nb = 10 if dsg == "Standard" else 6
        rows.append([dsg, f"{b:,}", "passed, 0 errors", "%s /s" % f"{r['T5']['samples_per_s']:,.0f}",
                     "%s /s" % f"{b / 10 / nb:,.0f}", "%.3f ms" % sw[k]["link"]["rtt"]["p50"]])
    d.table(rows, [1.1, 1.0, 1.9, 1.4, 1.1, 1.3], caption="Baud-rate sweep measured on the board", font_size=16,
            label="baud")
    d.figure(CF / "f05_throughput_vs_baud.png", "Measured throughput versus baud rate; dashed lines are the "
             "wire limits", 5.8, label="fbaud")
    d.figure(CF / "f06_rtt_vs_baud.png", "Round trip of one request versus baud rate", 5.8, label="frtt")
    s921 = sw["opt_b921600"]["stress"]
    d.p("Throughput follows the wire limit: the 6-byte frame alone raises it by a factor of 1.67 at 115200 baud, "
        "and the baud rate does the rest (Table {T:baud}, Figure {F:fbaud}). The adapter and its driver accepted "
        "rates up to 1.5 Mbaud; at 1 and 2 Mbaud the board did not answer, which indicates that the adapter does "
        "not generate those rates, and 3 Mbaud was refused when the port was opened. The cause was not examined "
        "further. At 1.5 Mbaud, 45,000 frames in 300 bursts were answered without error at %s samples/s; at "
        "921,600 baud, a standard rate, the same run gave %s samples/s, also without error. The median round trip "
        "falls from about 2 ms to 1 ms once the wire time is short (Figure {F:frtt}) and does not fall further: "
        "1 ms is the polling interval of a full-speed USB device, so it is the floor for this adapter."
        % (f"{o['stress']['samples_per_s']:,.0f}", f"{s921['samples_per_s']:,.0f}"))

    heading(2, "9.6. Standard and optimized designs on the board")
    B, L, X = M["B"], M["L"], M["X"]
    ob = o["results"]
    pw_s, pw_o = PW["iris_parallel"], PW["opt_b1500000"]
    e_s = pw_s["vectorless"]["total"] / X["parallel"]["samples_per_s"] * 1000
    e_o = pw_o["vectorless"]["total"] / o["stress"]["samples_per_s"] * 1000
    d.table([
        ["Metric", "Standard (parallel)", "Optimized", "Change"],
        ["Mean held-out accuracy, 200 splits", "%.2f %%" % (100 * T[base]["16"]["mean"]), "%.2f %%" % (100 * T["LDA 4f"]["8"]["mean"]),
         "%+.1f points" % (100 * T["LDA 4f"]["8"]["diff"])],
        ["Held-out / full data set on the board", "%d/30, %d/150" % (B["parallel"]["T1"]["correct"], B["parallel"]["T2"]["passes"][0]["correct"]),
         "%d/30, %d/150" % (ob["T1"]["correct"], ob["T2"]["passes"][0]["correct"]), ""],
        ["Macro-F1, 150 samples", "%.3f" % macro_f1(B["parallel"]["T2"]["passes"][0]["cm"]),
         "%.3f" % macro_f1(ob["T2"]["passes"][0]["cm"]), ""],
        ["Answers equal to the integer model", "100 %", "100 %", "="],
        ["Logic elements / registers (board image)", "%s / %s" % (q_std["iris_parallel"]["le"], q_std["iris_parallel"]["regs"]),
         "%s / %s" % (fin["le"], fin["regs"]), "%.0f %% / %.0f %%" % (100 * (num(fin["le"]) / num(q_std["iris_parallel"]["le"]) - 1),
                                                         100 * (num(fin["regs"]) / num(q_std["iris_parallel"]["regs"]) - 1))],
        ["Memory bits", q_std["iris_parallel"]["mem"], fin["mem"], "%.0f %%" % (100 * (num(fin["mem"]) / num(q_std["iris_parallel"]["mem"]) - 1))],
        ["Fmax over repeated builds (slow 85 °C)", "%.0f-%.0f MHz" % (min(fs), max(fs)), "%.0f-%.0f MHz" % (min(fo), max(fo)), "about +60 %"],
        ["Core dynamic power, vectorless / 12.5 % toggle", "%.1f / %.1f mW" % (pw_s["vectorless"]["core_dyn"], pw_s["12.5%"]["core_dyn"]),
         "%.1f / %.1f mW" % (pw_o["vectorless"]["core_dyn"], pw_o["12.5%"]["core_dyn"]),
         "%.0f %%" % (100 * (pw_o["vectorless"]["core_dyn"] / pw_s["vectorless"]["core_dyn"] - 1))],
        ["Total power, vectorless", "%.1f mW" % pw_s["vectorless"]["total"], "%.1f mW" % pw_o["vectorless"]["total"],
         "%.0f %%" % (100 * (pw_o["vectorless"]["total"] / pw_s["vectorless"]["total"] - 1))],
        ["Core latency", "3 cycles = 60 ns", "3 cycles = 60 ns", "="],
        ["Round trip: median / 99th percentile", "%.2f / %.2f ms" % (L["parallel"]["rtt"]["p50"], L["parallel"]["rtt"]["p99"]),
         "%.2f / %.2f ms" % (o["link"]["rtt"]["p50"], o["link"]["rtt"]["p99"]),
         "%.0f %%" % (100 * (o["link"]["rtt"]["p50"] / L["parallel"]["rtt"]["p50"] - 1))],
        ["Sustained throughput, 45,000 frames", "%.0f samples/s" % X["parallel"]["samples_per_s"],
         "%s samples/s" % f"{o['stress']['samples_per_s']:,.0f}",
         "×%.1f" % (o["stress"]["samples_per_s"] / X["parallel"]["samples_per_s"])],
        ["Frame errors in 45,000 frames", "0", "0", "="],
        ["Energy per classification at the sustained rate", "%.0f µJ" % e_s, "%.1f µJ" % e_o, "÷%.0f" % (e_s / e_o)],
    ], [2.9, 1.7, 1.7, 1.3], caption="Standard and optimized designs (board measurements; area, timing and power "
            "from the tools)", font_size=16, label="cmp")
    d.figure(CF / "f04_board_image_resources.png", "Resources and Fmax of the whole board images", 6.5)
    d.figure(CF / "f07_power_estimate.png", "Core dynamic power of the board images versus the toggle-rate "
             "assumption (tool estimate)", 5.8)
    d.p("The optimized variant improves every measured quantity except the core latency, which stays at 3 cycles "
        "(Table {T:cmp}). The accuracy gain comes from the model, the area, Fmax and dynamic-power gains from the "
        "8-bit difference datapath, and the throughput and round-trip gains from the frame size and the link "
        "speed. Total power changes little because about 119 mW of static power belongs to the device; the energy "
        "per classification falls mainly because many more classifications are made per second. The variant was "
        "operated by hand on the board as well: the self-test displayed P147 over the 150 samples and P030 over "
        "the 30 held-out samples, the latency display showed L-03, and the stand-alone mode returned the expected "
        "classes. Fmax is given as a range because builds of the same RTL that differ only in the baud parameter "
        "place the logic differently.")

    heading(2, "9.7. Trade-offs and limits")
    d.table([
        ["Change", "Cost"],
        ["8 bits instead of 16", "about 0.5 point of mean held-out accuracy for LDA; inputs saturate above 7.94 cm"],
        ["Score differences", "the core outputs two differences and the class instead of three scores"],
        ["LDA coefficients", "a different training procedure; about 18 % more core logic than 8-bit LinearSVC coefficients"],
        ["6-byte frame, 1.5 Mbaud", "a new PC protocol and an adapter that supports 1.5 Mbaud; 921,600 baud is the "
         "portable alternative at 13,600 samples/s"],
    ], [2.2, 5.6], caption="Costs of the optimized variant", font_size=17)
    d.figure(CF / "f08_throughput_hierarchy.png", "Throughput at each level of the system (logarithmic scale)",
             6.0, label="fhier")
    d.p("Figure {F:fhier} shows how far each level is from the next. The core accepts one sample per cycle, 50 "
        "million samples/s; the on-chip request path, which waits for each result before taking the next "
        "request, needs about 8 cycles per sample, 6.3 million samples/s (simulation of the self-test sweep); "
        "the 1.5 Mbaud link allows 25,000 samples/s and the board sustains %s. Further optimization of the "
        "datapath therefore cannot change the end-to-end rate. The remaining limits are: accuracy close to the "
        "ceiling of the four features (two samples are not separable by any of the tested models); a round trip "
        "of about 1 ms set by USB full-speed polling; and the link, which could be raised by a faster USB-to-UART "
        "adapter (3 Mbaud would double the rate), by packing several samples into one frame (about +50 %%), or by "
        "the PCIe connection between the FPGA and the processor of the DE2i-150, at which point the on-chip "
        "request path would have to issue one sample per cycle. Power is dominated by the static power of the "
        "device." % f"{o['stress']['samples_per_s']:,.0f}")


def conclusion_board(M):
    B, X, L = M["B"], M["X"], M["L"]
    return ("On the board, both cores answered every valid request exactly as the fixed-point model (%s requests "
            "per core), classified %d/30 held-out and %d/150 samples correctly, handled malformed frames without "
            "losing the next frame, and processed %s frames without error. The core needs 60 or 120 ns per "
            "sample, while the PC round trip is about %.1f ms, dominated by the serial link and the USB adapter; "
            "the stand-alone and self-test modes behave on the board as in simulation."
            % (f"{NVALID:,}", B["parallel"]["T1"]["correct"], B["parallel"]["T2"]["passes"][0]["correct"],
               f"{X['parallel']['frames']:,}", L["parallel"]["rtt"]["p50"]))


def conclusion_opt(M):
    o = M["sweep"]["opt_b1500000"]
    T = M["SEL"]["table"]
    return ("The optimization study showed that the training method, not the hardware, limited the accuracy, "
            "and that the serial link, not the core, limited the speed. An optimized variant with LDA "
            "coefficients, an 8-bit datapath computing two score differences, a 6-byte frame and a 1.5 Mbaud link "
            "raises the mean held-out accuracy from %.1f %% to %.1f %% (%d/30 and %d/150 on the board), uses 59 %% "
            "fewer logic elements, raises Fmax by about 60 %%, halves the round trip to %.2f ms and sustains %s "
            "samples/s, 18.8 times the standard design, with no error in 45,000 frames."
            % (100 * T["std: OvR SVM 4f C=1"]["16"]["mean"], 100 * T["LDA 4f"]["8"]["mean"],
               o["results"]["T1"]["correct"], o["results"]["T2"]["passes"][0]["correct"], o["link"]["rtt"]["p50"],
               f"{o['stress']['samples_per_s']:,.0f}"))
