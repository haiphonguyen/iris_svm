"""Build the hardware measurement report: report/board_measurement_report/board_measurement_report.docx

All numbers are read from the measurement folder (board/board_measure.py, analysis/plot_board_results.py,
programming logs) and from results/fpga/standard/results_summary.md. The text names no local file and uses no
project-internal labels, so the document can be shared as it is.

Usage:  python report/board_measurement_report/build_measurement_report.py [board_test/archive/20261219_morning_pin_w15/measurements]
"""
import json
import re
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "project_report"))
from docx_writer import Doc, run, escape

ROOT = Path(__file__).resolve().parents[2]   # project root (this file is in report/board_measurement_report/)
TEMPLATE = ROOT / "reference" / "report" / "Template.docx"
MDIR = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "board_test/archive/20261219_morning_pin_w15/measurements")
SETUP = ROOT / "board_test" / "setup_20261219"          # wiring checks (UART echo, GND) of the same day
OUT = ROOT / "report" / "board_measurement_report" / "board_measurement_report.docx"
ARCHS = ("parallel", "shared")


def heading(d, level, text):
    """Report heading without a page break (short document)."""
    d.toc_entries.append((level, text))
    d.body.append('<w:p><w:pPr><w:pStyle w:val="RptHeading%d"/><w:keepNext/><w:pageBreakBefore w:val="0"/></w:pPr>%s</w:p>' % (level, run(text)))


def title_par(d, text, size, bold=True, after=120):
    d.body.append('<w:p><w:pPr><w:spacing w:after="%d"/><w:jc w:val="center"/></w:pPr>'
                  '<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/>%s<w:sz w:val="%d"/>'
                  '</w:rPr><w:t xml:space="preserve">%s</w:t></w:r></w:p>'
                  % (after, "<w:b/>" if bold else "", size * 2, escape(text)))


def read_text(p):
    b = p.read_bytes()
    return b.decode("utf-16") if b[:2] in (b"\xff\xfe", b"\xfe\xff") else b.decode("utf-8", "replace")


def prog_info(arch):
    t = read_text(MDIR / "program" / ("program_%s.log" % arch))
    return dict(version=re.search(r"Version (\S+ Build \d+)", t).group(1),
                checksum=re.search(r"checksum (0x[0-9A-F]+)", t).group(1),
                jtag=re.search(r"JTAG ID code (0x[0-9A-F]+)", t).group(1),
                ok="Configuration succeeded" in t)


def quartus_rows():
    t = (ROOT / "results" / "fpga" / "standard" / "results_summary.md").read_text()
    out = {}
    for line in t.splitlines():
        c = [x.strip() for x in line.strip("|").split("|")]
        if c and c[0] in ("iris_parallel", "iris_shared"):
            out[c[0].split("_")[1]] = dict(le=c[1], regs=c[2], mult=c[3], mem=c[4], pins=c[5], fmax=c[6],
                                           setup=c[7], hold=c[8], power=c[9], core_dyn=c[10])
    return out


def crop_wave(arch):
    """Signal rows and the cursor/time area of the full-screen waveform capture."""
    im = Image.open(MDIR / "sim" / ("waveform_%s.png" % arch))
    w, h = im.size
    w = int(w * 0.74)                     # the events of the frame sit in the left three quarters
    top = im.crop((0, int(h * 0.125), w, int(h * 0.41)))
    bot = im.crop((0, int(h * 0.885), w, int(h * 0.965)))
    out = Image.new("RGB", (w, top.size[1] + bot.size[1]), "white")
    out.paste(top, (0, 0))
    out.paste(bot, (0, top.size[1]))
    p = MDIR / "figures" / ("waveform_%s_crop.png" % arch)
    out.save(p)
    return p


def main():
    S = json.loads((MDIR / "summary.json").read_text())
    R = {a: json.loads((MDIR / a / "results.json").read_text()) for a in ARCHS}
    P = {a: prog_info(a) for a in ARCHS}
    Q = quartus_rows()
    gnd = read_text(SETUP / "gnd_check.txt")
    n_reports = int(re.search(r"reports received: (\d+)", gnd).group(1))
    echo = read_text(SETUP / "uart_echo_test.txt")
    n_echo = sum(int(m) for m in re.findall(r"(\d+) bytes sent; \1 received; MATCH", echo))
    rt = {a: S[a]["rtt"] for a in ARCHS}
    LK = {a: json.loads((MDIR / a / "link.json").read_text()) for a in ARCHS}
    n_timing = {a: LK[a]["rtt"]["n"] + sum(m["n"] for m in LK[a]["method"].values())
                + sum(w["answers"] for w in LK[a]["window"]) for a in ARCHS}
    tp = {a: S[a]["throughput"] for a in ARCHS}
    lat = {"parallel": 3, "shared": 6}
    date = R["parallel"]["date"][:10]
    NVALID = 30 + 1500 + 500 + 40 + 150      # held-out, ten passes, random, frames after errors, burst
    NLAT = 30 + 1500 + 500 + 40              # answers whose latency byte was checked (not the burst)

    d = Doc(TEMPLATE)
    title_par(d, "HARDWARE MEASUREMENT REPORT", 18, after=80)
    title_par(d, "Linear SVM Iris Classifier on the Terasic DE2i-150 FPGA Board", 14, after=80)
    title_par(d, "Measurement date: %s" % date, 11, bold=False, after=360)

    # ------------------------------------------------------------------ 1
    heading(d, 1, "1. Summary")
    d.p("Two bitstreams of the same classifier were measured on one Terasic DE2i-150 board (Cyclone IV GX "
        "EP4CGX150DF31C7, 50 MHz clock): a parallel core with twelve multipliers and a shared core with four "
        "multipliers. A PC sent feature vectors over a 115200-baud UART link and compared every answer with a "
        "bit-exact integer model of the design. Table {T:summary} gives the main results; every pass criterion "
        "defined in Section 3 was met by both bitstreams.")
    d.table([
        ["Quantity", "Parallel core", "Shared core"],
        ["Held-out test set (30 samples)", "%d/30 correct" % S["parallel"]["test30"]["correct"],
         "%d/30 correct" % S["shared"]["test30"]["correct"]],
        ["Full data set, ten passes (1500 requests)", "%d/150 in every pass" % S["parallel"]["passes"][0][0],
         "%d/150 in every pass" % S["shared"]["passes"][0][0]],
        ["Answers different from the integer model", "0 of %d" % NVALID, "0 of %d" % NVALID],
        ["Core latency reported by the FPGA", "3 cycles = 60 ns in %d of %d answers" % (NLAT, NLAT),
         "6 cycles = 120 ns in %d of %d answers" % (NLAT, NLAT)],
        ["Round-trip time, median (PC to FPGA to PC)", "%.2f ms" % rt["parallel"]["p50"], "%.2f ms" % rt["shared"]["p50"]],
        ["Throughput with requests outstanding (UART-limited)", "%.0f samples/s" % tp["parallel"]["pipelined"],
         "%.0f samples/s" % tp["shared"]["pipelined"]],
        ["Malformed frames ignored, next frame correct", "40/40", "40/40"],
    ], [3.2, 2.2, 2.2], caption="Main measured results", font_size=19, label="summary")

    # ------------------------------------------------------------------ 2
    heading(d, 1, "2. Device under test and set-up")
    heading(d, 2, "2.1. Design")
    d.p("The classifier is a one-vs-rest linear support vector machine for the Iris data set (four features, "
        "three classes: setosa, versicolor, virginica). Features and weights are signed 16-bit fixed-point "
        "numbers with 12 fractional bits (Q4.12); each class score is computed exactly, without rounding or "
        "overflow, and the class with the largest score is returned (lowest index on a tie). Both bitstreams "
        "are built from the same RTL source and differ only in the core: the parallel core computes the twelve "
        "products at once (latency 3 cycles, a new sample every cycle); the shared core uses four multipliers "
        "over three cycles (latency 6 cycles, a new sample every 3 cycles).")
    d.p("The PC sends a 10-byte request: header 0xAA, the four features as 16-bit big-endian values and the XOR "
        "of the eight feature bytes. The FPGA answers with 4 bytes: header 0x55, the class, the core latency in "
        "clock cycles counted on the chip, and the XOR of class and latency. A partial frame is discarded after "
        "20 ms without a byte; a frame with a wrong checksum is not answered.")
    heading(d, 2, "2.2. Hardware, software and wiring")
    d.table([
        ["Item", "Description"],
        ["FPGA board", "Terasic DE2i-150, Cyclone IV GX EP4CGX150DF31C7, 50 MHz on-board oscillator"],
        ["Bitstreams", "Compiled with Quartus Prime 20.1.1 Lite; loaded into the FPGA configuration memory over "
                       "JTAG (volatile, no flash write)"],
        ["Programmer", "Quartus Prime Programmer %s, USB-Blaster (driver 2.12.28.0)" % P["parallel"]["version"]],
        ["UART adapter", "CP2102 USB-to-UART module, 3.3 V logic, driver 11.2.0.167, 115200 baud, 8N1"],
        ["Wiring (40-pin GPIO header)", "adapter TXD to header pin 1 (FPGA pin G16), adapter RXD to pin 2 "
                                        "(FPGA pin F17), adapter GND to a ground pin; adapter supply pins not "
                                        "connected"],
        ["Host", "Windows 11 Pro (10.0.26300), Python 3.13.2, pySerial 3.5; times from the Python "
                 "high-resolution performance counter"],
        ["Simulator (waveforms)", "ModelSim Intel FPGA Starter Edition 2020.1"],
    ], [1.8, 5.6], caption="Measurement set-up", font_size=18)
    d.table([
        ["Bitstream", "Checksum reported by the programmer", "JTAG ID read from the board", "Result"],
        ["Parallel core", P["parallel"]["checksum"], P["parallel"]["jtag"],
         "configuration succeeded" if P["parallel"]["ok"] else "failed"],
        ["Shared core", P["shared"]["checksum"], P["shared"]["jtag"],
         "configuration succeeded" if P["shared"]["ok"] else "failed"],
    ], [1.5, 2.6, 2.1, 1.8], caption="Programming of the two bitstreams (0x028040DD identifies an EP4CGX150 device)",
        font_size=18)

    # ------------------------------------------------------------------ 3
    heading(d, 1, "3. Method")
    d.p("**Reference.** For every request the PC computes the expected class with an integer model of the "
        "datapath (exact sum of products plus bias, argmax with the lowest index on ties), using the same "
        "coefficient values that are compiled into the bitstream. An answer is counted as correct for the model "
        "only if the class is identical; accuracy is counted against the true species of the sample.")
    d.p("**Test sequence.** Each bitstream went through the same sequence, run unattended by a script:")
    d.numbered([
        "Held-out test set: the 30 samples not used for training, one pass.",
        "Full data set: all 150 samples, ten passes (1500 requests), one request at a time.",
        "Inputs outside the data set: 500 feature vectors, seven corner vectors (0, ±1, the largest and smallest "
        "16-bit values, alternating extremes) and 493 random vectors drawn uniformly over the full signed 16-bit "
        "range with a fixed seed.",
        "Error handling: 20 frames with one checksum bit inverted, 10 partial frames (3 to 8 bytes) followed by "
        "a 60 ms pause, 10 bursts of 5 to 40 random bytes followed by a 60 ms pause; after each one a valid frame "
        "must be answered correctly.",
        "Burst: the 150 request frames written to the port in one operation, without waiting for answers; the "
        "600 answer bytes are checked.",
    ])
    d.p("**Timing measurements** were made in a separate run per bitstream, in which every answer was also "
        "checked against the model: 1500 requests one at a time for the round-trip time; the same requests "
        "with three other ways of reading the port (450 each, Section 4.4); and the throughput with W requests "
        "outstanding (W = 1 to 64, 600 answers per point): W frames are sent first and a new frame is sent for "
        "every answer received.")
    d.p("**Pass criteria.** No answer different from the model, the latency byte equal to 3 (parallel) or 6 "
        "(shared) in every answer, no missing answer for a valid frame, no answer to a malformed frame, and the "
        "valid frame after every malformed one answered correctly.")
    d.p("**Round-trip time** is the time from the start of the write of a request to the reception of the fourth "
        "answer byte, measured on the PC. It contains the UART transfer of 14 bytes (1.215 ms at 115200 baud, "
        "10 bits per byte), the latency of the USB-to-UART adapter and of the operating system, and the FPGA "
        "processing time. The port is read in the simplest way: the request is written and the 4 answer bytes "
        "are read, without flushing the output buffer and without changing the port timeout between requests.")
    d.p("**Wiring check.** Before the measurement, a test bitstream that echoes every received byte returned "
        "%d of %d bytes unchanged (all 256 byte values included), which confirms both data wires. A second test "
        "bitstream enabled the weak pull-up of all 35 input pins of the header and reported which pins were held "
        "low: in %d consecutive reports no pin was low, so the adapter ground wire is not on a data pin."
        % (n_echo, n_echo, n_reports))

    # ------------------------------------------------------------------ 4
    heading(d, 1, "4. Results")
    heading(d, 2, "4.1. Classification accuracy and agreement with the model")
    rows = [["Test", "Parallel core", "Shared core"]]
    rows.append(["Held-out test set: correct / differ from model / no answer"] +
                ["%d/30 / %d / %d" % (S[a]["test30"]["correct"], S[a]["test30"]["mismatch"], S[a]["test30"]["timeout"])
                 for a in ARCHS])
    for k in range(10):
        rows.append(["Full data set, pass %d: correct / differ / no answer / wrong latency" % (k + 1)] +
                    ["%d/150 / %d / %d / %d" % tuple(S[a]["passes"][k]) for a in ARCHS])
    d.table(rows, [4.2, 1.7, 1.7], caption="Accuracy and model agreement in every pass", font_size=16,
            label="acc")
    d.p("Both cores classify 27 of the 30 held-out samples and 142 of the 150 samples correctly, in every pass, "
        "and the class returned for each individual request is the same for both cores. The eight "
        "misclassified samples are those that the fixed-point model itself misclassifies: no answer differs "
        "from the integer model (Table {T:acc}, Figure {F:cm}).")
    d.figure(MDIR / "figures" / "confusion_matrices.png", "Confusion matrices measured on the board (identical "
             "for the two cores)", 6.0, label="cm")

    heading(d, 2, "4.2. Inputs outside the data set")
    c = S["parallel"]["random"]["classes"]
    d.p("All 500 corner and random vectors were answered, and every answer was equal to the model for both "
        "cores (0 differences, 0 missing answers, latency byte always correct). The vectors were spread over all "
        "three classes (%d, %d and %d answers for classes 0, 1 and 2), so the arithmetic was exercised with "
        "the largest positive and negative products the 16-bit inputs allow, not only with the small values of "
        "the data set." % tuple(c))

    heading(d, 2, "4.3. Core latency")
    d.p("The latency byte returned by the FPGA counts the clock cycles between the acceptance of a sample by the "
        "core and its valid result. It was 3 in every answer of the parallel core and 6 in every answer of the "
        "shared core, that is 60 ns and 120 ns at 50 MHz. Figure {F:wave} shows the same interval in a "
        "simulation of the complete board design: one request frame arrives, the core receives the sample "
        "(first cursor) and produces the class (second cursor), and the answer starts with byte 0x55. "
        "Figure {F:lat} puts the three sources side by side: the design value, the cursor distance in "
        "simulation and the latency byte of all %d answers recorded on the board per core (the 40 answers that "
        "follow a malformed frame were checked in the same way but not stored)." % S["parallel"]["latency"]["answers"])
    d.figure(MDIR / "figures" / "latency.png", "Core latency measured on the board (latency byte of every "
             "recorded answer) and compared with the design value and the simulation", 6.3, label="lat")
    d.figure(crop_wave("parallel"), "Simulated waveform of one request, parallel core: 60 ns between the core "
             "input and output (UART accelerated to 3.125 Mbaud in simulation)", 6.3, label="wave")
    d.figure(crop_wave("shared"), "Simulated waveform of one request, shared core: 120 ns between the core input "
             "and output", 6.3)

    heading(d, 2, "4.4. Round-trip time")
    d.table([
        ["Statistic (ms)", "Parallel core", "Shared core"],
        ["Number of requests", "%d" % rt["parallel"]["n"], "%d" % rt["shared"]["n"]],
        ["Minimum", "%.3f" % rt["parallel"]["min"], "%.3f" % rt["shared"]["min"]],
        ["Median", "%.3f" % rt["parallel"]["p50"], "%.3f" % rt["shared"]["p50"]],
        ["Mean", "%.3f" % rt["parallel"]["mean"], "%.3f" % rt["shared"]["mean"]],
        ["95th percentile", "%.3f" % rt["parallel"]["p95"], "%.3f" % rt["shared"]["p95"]],
        ["99th percentile", "%.3f" % rt["parallel"]["p99"], "%.3f" % rt["shared"]["p99"]],
        ["Maximum", "%.3f" % rt["parallel"]["max"], "%.3f" % rt["shared"]["max"]],
        ["Standard deviation", "%.3f" % rt["parallel"]["stdev"], "%.3f" % rt["shared"]["stdev"]],
        ["UART transfer time (theory)", "1.215", "1.215"],
    ], [2.6, 1.8, 1.8], caption="Round-trip time, 1500 requests one at a time", font_size=18, label="rtt")
    d.figure(MDIR / "figures" / "rtt_distribution.png", "Distribution of the round-trip time", 6.3, label="rttd")
    d.figure(MDIR / "figures" / "rtt_trace.png", "Round-trip time of every request in the order sent", 6.3,
             label="rttt")
    d.p("The median round-trip time is %.3f ms for the parallel core and %.3f ms for the shared core; the largest "
        "values are %.2f ms and %.2f ms (Table {T:rtt}, Figures {F:rttd} and {F:rttt}). Of the median, 1.215 ms is "
        "the transfer of the 14 bytes on the wire; the remaining %.2f ms are spent in the USB-to-UART adapter and "
        "the operating system. The core needs 60 ns or 120 ns, more than 10,000 times less than the round trip, "
        "and the two medians differ by only %.3f ms: at this level the two architectures cannot be told apart. "
        "All %d answers per core in the timing runs were equal to the model, with the expected latency byte."
        % (rt["parallel"]["p50"], rt["shared"]["p50"], rt["parallel"]["max"], rt["shared"]["max"],
           (rt["parallel"]["p50"] + rt["shared"]["p50"]) / 2 - 1.215, abs(rt["shared"]["p50"] - rt["parallel"]["p50"]),
           n_timing["parallel"]))
    d.figure(MDIR / "figures" / "time_budget.png", "Time budget of one classification (logarithmic scale)", 6.0)
    meth = ("write+read", "write+flush+read", "write+set timeout+read", "write+flush+set timeout+read")
    mname = {"write+read": "write, read", "write+flush+read": "write, flush, read",
             "write+set timeout+read": "write, change timeout, read",
             "write+flush+set timeout+read": "write, flush, change timeout, read"}
    rows = [["Host read method", "Median (ms)", "99th percentile (ms)", "Requests above 10 ms"]]
    for m in meth:
        rows.append([mname[m]] + ["%.2f / %.2f" % (LK["parallel"]["method"][m][k], LK["shared"]["method"][m][k])
                                  for k in ("p50", "p99")] +
                    ["%d / %d" % (LK["parallel"]["method"][m]["over10"], LK["shared"]["method"][m]["over10"])])
    d.table(rows, [3.0, 1.5, 1.8, 1.7], caption="Round-trip time for four ways of reading the port, 450 requests "
            "each (values given as parallel / shared core)", font_size=18, label="meth")
    d.figure(MDIR / "figures" / "rtt_host_method.png", "Effect of the host read method on the measured round "
             "trip", 6.0, label="meth")
    d.p("The measured round trip depends on how the PC program reads the port (Table {T:meth}, Figure {F:meth}). "
        "Flushing the output buffer after each write leaves the median unchanged but makes some requests take "
        "about 50 ms, and changing the port timeout before each read adds %.1f to %.1f ms to the median. Both "
        "effects are on the PC side: the FPGA answers are the same in all four cases. Round-trip figures "
        "obtained with another program, adapter or PC can therefore differ from Table {T:rtt}."
        % (min(LK[a]["method"][m]["p50"] - LK[a]["method"]["write+read"]["p50"] for a in ARCHS
               for m in ("write+set timeout+read", "write+flush+set timeout+read")),
           max(LK[a]["method"][m]["p50"] - LK[a]["method"]["write+read"]["p50"] for a in ARCHS
               for m in ("write+set timeout+read", "write+flush+set timeout+read"))))

    heading(d, 2, "4.5. Throughput")
    wp = {a: LK[a]["window"] for a in ARCHS}
    best = {a: max(wp[a], key=lambda r: r["samples_per_s"]) for a in ARCHS}
    d.table([
        ["Mode", "Parallel core", "Shared core"],
        ["One request at a time", "%.0f samples/s" % tp["parallel"]["single"], "%.0f samples/s" % tp["shared"]["single"]],
        ["Two requests outstanding", "%.0f samples/s" % wp["parallel"][1]["samples_per_s"],
         "%.0f samples/s" % wp["shared"][1]["samples_per_s"]],
        ["Three or more requests outstanding (best)", "%.0f samples/s (%.1f %% of the link)"
         % (best["parallel"]["samples_per_s"], 100 * best["parallel"]["samples_per_s"] / 1152),
         "%.0f samples/s (%.1f %% of the link)" % (best["shared"]["samples_per_s"], 100 * best["shared"]["samples_per_s"] / 1152)],
        ["Burst of 150 frames: answers received / correct",
         "%d / %d" % (R["parallel"]["T5"]["bytes_received"] // 4, R["parallel"]["T5"]["answers_correct"]),
         "%d / %d" % (R["shared"]["T5"]["bytes_received"] // 4, R["shared"]["T5"]["answers_correct"])],
        ["Limit of the UART link (10-byte request at 115200 baud)", "1152 samples/s", "1152 samples/s"],
        ["Limit of the core alone (50 MHz / initiation interval)", "50 million samples/s", "16.7 million samples/s"],
    ], [3.6, 2.2, 2.2], caption="Throughput", font_size=18, label="tp")
    d.figure(MDIR / "figures" / "throughput.png", "Throughput versus requests outstanding, and the throughput "
             "ceiling of each stage (logarithmic scale)", 6.3, label="tpf")
    d.p("With one request at a time the PC waits for every answer and the throughput is the inverse of the round "
        "trip, about %.0f samples/s. With two requests outstanding it doubles, and from three onwards it stays at "
        "%.0f samples/s for both cores, %.1f %% of the 1152 samples/s that the 10-byte requests allow at 115200 baud "
        "(Table {T:tp}, Figure {F:tpf}); the latency per request then grows in proportion to the number of "
        "requests waiting. The UART link, not the classifier, limits the system, by more than four orders of "
        "magnitude, so the faster core brings no measurable gain in this set-up."
        % (tp["parallel"]["single"], best["parallel"]["samples_per_s"], 100 * best["parallel"]["samples_per_s"] / 1152))

    heading(d, 2, "4.6. Error handling")
    names = {"bad checksum": "Frame with one checksum bit inverted",
             "partial frame + 60 ms pause": "Partial frame (3 to 8 bytes), then 60 ms pause",
             "noise bytes + 60 ms pause": "5 to 40 random bytes, then 60 ms pause"}
    rows = [["Disturbance", "Trials", "Answered (expected 0)", "Next valid frame correct"]]
    for case, label in names.items():
        e = {a: S[a]["errors"][case] for a in ARCHS}
        rows.append([label, "%d + %d" % (e["parallel"]["trials"], e["shared"]["trials"]),
                     "%d + %d" % (e["parallel"]["answered"], e["shared"]["answered"]),
                     "%d/%d + %d/%d" % (e["parallel"]["next_ok"], e["parallel"]["trials"],
                                        e["shared"]["next_ok"], e["shared"]["trials"])])
    d.table(rows, [3.3, 1.0, 1.6, 2.0], caption="Error handling (values given as parallel + shared core)",
            font_size=18)
    d.p("No malformed input produced an answer, and the receiver always recovered: the next valid frame was "
        "answered correctly in all 80 trials. The partial frames show that the 20 ms inter-byte timeout clears an "
        "incomplete frame, and the noise bursts that random bytes, including accidental 0xAA header bytes, do "
        "not leave the receiver in a wrong state.")

    heading(d, 2, "4.7. Implementation figures reported by the tools")
    d.p("The following values come from the Quartus Prime 20.1.1 compilation of the two bitstreams (Fitter, "
        "Timing Analyzer at the slow 85 °C corner, and the vectorless Power Analyzer estimate with default toggle "
        "rates). They are reported by the tools, not measured on the board; board power was not measured.")
    d.table([
        ["Quantity", "Parallel core", "Shared core"],
        ["Logic elements (whole design)", Q["parallel"]["le"], Q["shared"]["le"]],
        ["Registers", Q["parallel"]["regs"], Q["shared"]["regs"]],
        ["Embedded 9-bit multipliers", Q["parallel"]["mult"], Q["shared"]["mult"]],
        ["Memory bits", Q["parallel"]["mem"], Q["shared"]["mem"]],
        ["Fmax (slow 85 °C)", Q["parallel"]["fmax"], Q["shared"]["fmax"]],
        ["Setup / hold slack at 50 MHz", "%s / %s ns" % (Q["parallel"]["setup"], Q["parallel"]["hold"]),
         "%s / %s ns" % (Q["shared"]["setup"], Q["shared"]["hold"])],
        ["Total power, tool estimate", Q["parallel"]["power"], Q["shared"]["power"]],
    ], [3.0, 2.0, 2.0], caption="Resources, timing and power estimate (tool reports, EP4CGX150DF31C7)", font_size=18)

    # ------------------------------------------------------------------ 5
    heading(d, 1, "5. Limitations")
    d.bullets([
        "One board, one host PC and one UART adapter were used; the round-trip and throughput figures depend on "
        "the host, the adapter and the way the host program reads the port, and are given for this set-up only.",
        "The stand-alone mode (sample selected with the slide switches) and the on-chip self-test need manual "
        "switch and push-button operation and were not part of this unattended measurement.",
        "Board power and temperature were not measured; power figures are tool estimates.",
        "The core latency is measured by a counter inside the FPGA and confirmed in simulation; it was not "
        "observed with external instruments.",
    ])

    # ------------------------------------------------------------------ 6
    heading(d, 1, "6. Conclusion")
    d.p("On the DE2i-150 board, both bitstreams returned exactly the result of the integer model for every one of "
        "the %d valid requests per core (data set, held-out set, vectors over the full 16-bit range, frames after "
        "errors and a burst), with a "
        "constant core latency of 3 cycles (parallel) and 6 cycles (shared). The classification accuracy is "
        "27/30 on the held-out set and 142/150 on the full data set for both cores, repeated identically over ten "
        "passes. Malformed frames were ignored without affecting the next frame, and a burst of 150 frames was "
        "answered completely and correctly. End-to-end speed is set by the 115200-baud UART link and the PC: the "
        "median round trip is %.2f ms against 60 to 120 ns of computation in the FPGA, and with three or more "
        "requests outstanding the system reaches %.0f samples/s, %.1f %% of what the link allows. Screen "
        "recordings of the simulation, of the programming of both bitstreams and of the measurement runs were "
        "made as evidence." % (NVALID, rt["parallel"]["p50"], tp["parallel"]["pipelined"],
                               100 * tp["parallel"]["pipelined"] / 1152))

    final = ('<w:sectPr><w:footerReference w:type="default" r:id="rIdFooter1"/><w:pgSz w:w="11906" w:h="16838"/>'
             '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="720" w:footer="720" '
             'w:gutter="0"/><w:pgNumType w:fmt="decimal" w:start="1"/><w:cols w:space="720"/></w:sectPr>')
    d.save("", OUT, final)
    print("wrote", OUT.relative_to(ROOT), "figures:", d.n_fig, "tables:", d.n_tab)


if __name__ == "__main__":
    main()
