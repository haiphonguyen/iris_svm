"""Figures for the report, made from real simulation and Quartus results.

1. Waveforms: re-runs selected testbenches in ModelSim/Questa, dumps the chosen
   signals to VCD (results/verification/wave/*.vcd) and draws them as SVG timing diagrams.
2. Resource chart: logic elements vs word length for both cores, read from
   results/fpga/standard/results_summary.md.

Usage:  python analysis/make_figures.py          (needs the simulator, see sim/run_all.py)
Output: notes/figures/*.svg
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]   # project root (this file is in analysis/)
sys.path.insert(0, str(ROOT / "sim"))
import run_all  # noqa: E402

FIG = ROOT / "notes" / "figures"
WAVE = ROOT / "results" / "verification" / "wave"
INK, INK2, GRID, SURF = "#191919", "#666666", "#e5e5e5", "#ffffff"
HI = "#257de0"            # single accent for the trace lines
FONT = "font-family='Segoe UI, Arial, sans-serif'"

CTRL_STATES = {0: "IDLE", 1: "MUL0", 2: "MUL1", 3: "MUL2"}
RX_STATES = {0: "IDLE", 1: "START", 2: "DATA", 3: "STOP"}

# name, test (from sim/run_all.py), signals (path, label, format), anchor, window
WAVES = [
    dict(name="wave_parallel_pipeline", test="core_parallel_q4_12",
         title="iris_svm_parallel: samples back to back (latency 3, II 1); sample in c0 -> result in c3",
         sig=[("/tb_iris_core/clk", "clk", "clk"),
              ("/tb_iris_core/valid_in", "valid_in", "bit"),
              ("/tb_iris_core/ready_in", "ready_in", "bit"),
              ("/tb_iris_core/x0", "x0 (hex)", "hex"),
              ("/tb_iris_core/g_par/dut/v1", "v1 (products valid)", "bit"),
              ("/tb_iris_core/g_par/dut/v2", "v2 (scores valid)", "bit"),
              ("/tb_iris_core/valid_out", "valid_out", "bit"),
              ("/tb_iris_core/pred_class", "pred_class", "dec"),
              ("/tb_iris_core/score0", "score0", "sdec")],
         anchor=("/tb_iris_core/valid_in", 1, "after_rst"), before=1, cycles=8),
    dict(name="wave_shared_overlap", test="core_shared_q4_12",
         title="iris_svm_shared, OVERLAP=1: next sample accepted in MUL2 (latency 6, II 3)",
         sig=[("/tb_iris_core/clk", "clk", "clk"),
              ("/tb_iris_core/valid_in", "valid_in", "bit"),
              ("/tb_iris_core/ready_in", "ready_in", "bit"),
              ("/tb_iris_core/g_sh/dut/u_ctrl/state", "controller state", "ctrl"),
              ("/tb_iris_core/g_sh/dut/cls", "cls (ROM select)", "dec"),
              ("/tb_iris_core/g_sh/dut/m_valid", "m_valid", "bit"),
              ("/tb_iris_core/g_sh/dut/m_cls", "m_cls (products of)", "dec"),
              ("/tb_iris_core/g_sh/dut/a_valid", "a_valid", "bit"),
              ("/tb_iris_core/g_sh/dut/a_cls", "a_cls (sum of)", "dec"),
              ("/tb_iris_core/valid_out", "valid_out", "bit"),
              ("/tb_iris_core/pred_class", "pred_class", "dec")],
         anchor=("/tb_iris_core/valid_in", 1, "after_rst"), before=1, cycles=12),
    dict(name="wave_uart_rx_byte", test="uart_rx",
         title="uart_rx at 115200 baud: byte 0x00 (start, 8 data bits, stop; sampled mid-bit)",
         sig=[("/tb_uart_rx/rx", "rx (pin)", "bit"),
              ("/tb_uart_rx/dut/state", "state", "rx"),
              ("/tb_uart_rx/dut/bit_cnt", "bit_cnt", "dec"),
              ("/tb_uart_rx/dut/shift", "shift (sample)", "bit"),
              ("/tb_uart_rx/valid", "valid", "bit"),
              ("/tb_uart_rx/data", "data (hex)", "hex")],
         anchor=("/tb_uart_rx/rx", 0, "after_rst"), before_ns=800, span_ns=100000),
    dict(name="wave_top_pc_frame", test="top_parallel",
         title="de2i150_top, PC mode: one request frame in, core handshake, 4-byte answer out (UART at 3.125 Mbaud in this test)",
         sig=[("/tb_de2i150_top/rxd", "UART_RXD", "bit"),
              ("/tb_de2i150_top/dut/frame_valid", "frame_valid", "bit"),
              ("/tb_de2i150_top/dut/core_valid", "core valid_in", "bit"),
              ("/tb_de2i150_top/dut/core_ready", "core ready_in", "bit"),
              ("/tb_de2i150_top/dut/core_valid_out", "core valid_out", "bit"),
              ("/tb_de2i150_top/dut/core_class", "core pred_class", "dec"),
              ("/tb_de2i150_top/dut/send_resp", "send_resp", "bit"),
              ("/tb_de2i150_top/txd", "UART_TXD", "bit")],
         anchor=("/tb_de2i150_top/dut/frame_valid", 1, "second"), before_ns=33500, span_ns=48000),
]


# ---------------------------------------------------------------- simulation + VCD
def make_vcd(w, binp):
    t = next(x for x in run_all.TESTS if x["name"] == w["test"])
    lib = "build/sim/lib/fig_" + w["name"]
    subprocess.run([str(binp / "vlib"), lib], capture_output=True)
    r = subprocess.run([str(binp / "vlog")] + run_all.vlog_args(t, lib), capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    WAVE.mkdir(parents=True, exist_ok=True)
    vcd = "results/verification/wave/%s.vcd" % w["name"]
    paths = " ".join(s[0] for s in w["sig"]) + " /%s/rst_n" % t["tb"] if "rst" in w["anchor"][2] else \
        " ".join(s[0] for s in w["sig"])
    do = "vcd file %s; vcd add %s; run -all; vcd flush; quit -f" % (vcd, paths)
    r = subprocess.run([str(binp / "vsim"), "-c", "-voptargs=+acc"] + run_all.vsim_args(t, lib) + ["-do", do],
                       capture_output=True, text=True)
    if "PASS" not in r.stdout:
        sys.exit("simulation for %s did not PASS:\n%s" % (w["name"], r.stdout[-2000:]))
    return ROOT / vcd


def parse_vcd(path):
    """Return {signal: [(time_ns, binary string)]} and {signal: width}.
    ModelSim writes reg vectors whole ("b0101 id") but splits wire vectors into
    one 1-bit variable per bit ("$var wire 1 * score0 [35] $end"); those are joined here."""
    ids, scope, raw, t = {}, [], {}, 0
    timescale = 1.0
    lines = path.read_text().split("\n")
    i = 0
    while i < len(lines):
        tok = lines[i].split()
        i += 1
        if not tok:
            continue
        if tok[0] == "$timescale":
            text = " ".join(tok[1:]) if len(tok) > 1 else lines[i].strip()
            m = re.search(r"(\d+)\s*(s|ms|us|ns|ps|fs)", text)
            timescale = int(m.group(1)) * {"s": 1e9, "ms": 1e6, "us": 1e3, "ns": 1, "ps": 1e-3, "fs": 1e-6}[m.group(2)]
        elif tok[0] == "$scope":
            scope.append(tok[2])
        elif tok[0] == "$upscope":
            scope.pop()
        elif tok[0] == "$var":
            name = "/" + "/".join(scope + [tok[4]])
            bit = None
            if len(tok) > 6 and re.fullmatch(r"\[\d+\]", tok[5]) and tok[2] == "1":
                bit = int(tok[5][1:-1])
            ids.setdefault(tok[3], []).append((name, int(tok[2]), bit))
            raw.setdefault(tok[3], [])
        elif tok[0].startswith("#"):
            t = int(tok[0][1:]) * timescale
        elif tok[0][0] in "01xzXZ" and len(tok) == 1:
            raw.setdefault(tok[0][1:], []).append((t, tok[0][0]))
        elif tok[0][0] in "bB" and len(tok) == 2:
            raw.setdefault(tok[1], []).append((t, tok[0][1:]))
    sig, widths, bits = {}, {}, {}
    for vid, uses in ids.items():
        for name, w, bit in uses:
            if bit is None:
                sig[name] = [(tt, v.rjust(w, "0") if v[0] in "01" else v) for tt, v in raw[vid]]
                widths[name] = w
            else:
                bits.setdefault(name, {})[bit] = raw[vid]
    for name, b in bits.items():
        order = sorted(b, reverse=True)                 # MSB first
        times = sorted({tt for k in order for tt, _ in b[k]})
        cur = {k: "x" for k in order}
        pos = {k: 0 for k in order}
        ch = []
        for tt in times:
            for k in order:
                while pos[k] < len(b[k]) and b[k][pos[k]][0] <= tt:
                    cur[k] = b[k][pos[k]][1]
                    pos[k] += 1
            ch.append((tt, "".join(cur[k] for k in order)))
        sig[name] = ch
        widths[name] = len(order)
    return sig, widths


def value_at(ch, t):
    v = "x"
    for tt, vv in ch:
        if tt > t:
            break
        v = vv
    return v


def fmt(v, width, kind):
    if any(c in v.lower() for c in "xz"):
        return "x"
    n = int(v, 2)
    if kind == "hex":
        return format(n, "0%dx" % ((width + 3) // 4))
    if kind == "sdec":
        return str(n - (1 << width) if n >> (width - 1) else n)
    if kind == "ctrl":
        return CTRL_STATES.get(n, str(n))
    if kind == "rx":
        return RX_STATES.get(n, str(n))
    return str(n)


# ---------------------------------------------------------------- drawing
def draw_wave(w, sig, widths):
    names = [s[0] for s in w["sig"]]
    for n in names:
        if n not in sig:
            sys.exit("signal %s not in VCD (have: %s)" % (n, ", ".join(sorted(sig))[:400]))
    a_name, a_val, a_mode = w["anchor"]
    t_min = 0.0
    if a_mode == "after_rst":
        rst = [k for k in sig if k.endswith("/rst_n")][0]
        t_min = next(t for t, v in sig[rst] if v == "1")
    hits = [t for t, v in sig[a_name] if t > t_min and v == str(a_val)]
    t_anchor = hits[1] if a_mode == "second" else hits[0]
    clk = [k for k in sig if k.endswith("/clk")]
    if clk:
        rises = [t for t, v in sig[clk[0]] if v == "1"]
        k0 = max(i for i, t in enumerate(rises) if t <= t_anchor)      # cycle c0 = [rises[k0], rises[k0+1])
        t0, t1 = rises[k0 - w["before"]], rises[k0 + w["cycles"]]
        cyc = [(rises[k], k - k0) for k in range(k0 - w["before"], k0 + w["cycles"])]
    else:
        t0, t1, cyc = t_anchor - w["before_ns"], t_anchor - w["before_ns"] + w["span_ns"], []

    L, R, ROW, TOP = 200, 20, 30, 58
    width = 980
    plot = width - L - R
    height = TOP + ROW * len(w["sig"]) + 34

    def X(t):
        return L + (min(max(t, t0), t1) - t0) / (t1 - t0) * plot

    p = ["<svg xmlns='http://www.w3.org/2000/svg' width='%d' height='%d' viewBox='0 0 %d %d'>" % (width, height, width, height),
         "<rect width='100%%' height='100%%' fill='%s'/>" % SURF,
         "<text x='%d' y='24' %s font-size='15' font-weight='600' fill='%s'>%s</text>" % (L - 190, FONT, INK, w["title"])]
    # cycle grid and labels
    for t, c in cyc:
        x = X(t)
        p.append("<line x1='%.1f' y1='%d' x2='%.1f' y2='%d' stroke='%s' stroke-width='1'/>" % (x, TOP - 8, x, height - 30, GRID))
        nxt = X(t + (cyc[1][0] - cyc[0][0]) if len(cyc) > 1 else t)
        p.append("<text x='%.1f' y='%d' %s font-size='11' text-anchor='middle' fill='%s'>c%d</text>" % ((x + nxt) / 2, TOP - 12, FONT, INK2, c))
    if not cyc:
        span_us = (t1 - t0) / 1000.0
        step = 10 if span_us <= 120 else 20
        k = 0
        while k * 1000 * step <= (t1 - t0) + 1:
            x = L + k * 1000 * step / (t1 - t0) * plot
            p.append("<line x1='%.1f' y1='%d' x2='%.1f' y2='%d' stroke='%s'/>" % (x, TOP - 8, x, height - 30, GRID))
            p.append("<text x='%.1f' y='%d' %s font-size='11' text-anchor='middle' fill='%s'>%d µs</text>" % (x, height - 14, FONT, INK2, k * step))
            k += 1
    for r, (name, label, kind) in enumerate(w["sig"]):
        y = TOP + r * ROW
        hi, lo = y + 5, y + ROW - 7
        p.append("<text x='%d' y='%d' %s font-size='12' text-anchor='end' fill='%s'>%s</text>" % (L - 12, y + ROW / 2 + 3, FONT, INK, label))
        ch = [(t, v) for t, v in sig[name]]
        pts = [(t0, value_at(ch, t0))] + [(t, v) for t, v in ch if t0 < t < t1]
        if kind in ("clk", "bit"):
            d = []
            for j, (t, v) in enumerate(pts):
                yy = hi if v == "1" else lo if v == "0" else (hi + lo) / 2
                x = X(t)
                d.append(("M" if j == 0 else "L") + "%.1f,%.1f" % (x, yy if j == 0 else d_prev))
                if j:
                    d.append("L%.1f,%.1f" % (x, yy))
                d_prev = yy
            d.append("L%.1f,%.1f" % (X(t1), d_prev))
            p.append("<path d='%s' fill='none' stroke='%s' stroke-width='%s'/>" % (" ".join(d), INK2 if kind == "clk" else HI,
                                                                                   "1.2" if kind == "clk" else "2"))
        else:
            segs = []
            for j, (t, v) in enumerate(pts):
                te = pts[j + 1][0] if j + 1 < len(pts) else t1
                txt = fmt(v, widths[name], kind)
                if segs and segs[-1][2] == txt:
                    segs[-1] = (segs[-1][0], te, txt)
                else:
                    segs.append((t, te, txt))
            for ts, te, txt in segs:
                xa, xb = X(ts), X(te)
                m = min(4, (xb - xa) / 2)
                mid = (hi + lo) / 2
                p.append("<path d='M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f Z' fill='%s' stroke='%s' stroke-width='1.2'/>"
                         % (xa, mid, xa + m, hi, xb - m, hi, xb, mid, xb - m, lo, xa + m, lo,
                            "#f2f2f2" if txt == "x" else SURF, INK2))
                size = 11 if xb - xa > 7 * len(txt) + 6 else 9 if xb - xa > 5.2 * len(txt) + 3 else 0
                if size:
                    p.append("<text x='%.1f' y='%.1f' %s font-size='%d' text-anchor='middle' fill='%s'>%s</text>"
                             % ((xa + xb) / 2, mid + 4, FONT, size, INK, txt))
    p.append("<text x='%d' y='%d' %s font-size='10' fill='%s'>Source: %s, test %s (results/verification/wave/%s.vcd)</text>"
             % (L - 190, height - 2 if cyc else height - 0, FONT, INK2, "ModelSim simulation", w["test"], w["name"]))
    p.append("</svg>")
    FIG.mkdir(parents=True, exist_ok=True)
    (FIG / (w["name"] + ".svg")).write_text("\n".join(p), encoding="utf-8")


# ---------------------------------------------------------------- resource chart
def resource_chart():
    txt = (ROOT / "results" / "fpga" / "standard" / "results_summary.md").read_text()
    le = {}
    for row in txt.splitlines():
        m = re.match(r"\| core_(par|sh)_(q4_\d+) \| ([\d,]+) \|", row)
        if m:
            le[(m.group(1), m.group(2))] = int(m.group(3).replace(",", ""))
    groups = [("q4_4", "8 bit (Q4.4)"), ("q4_8", "12 bit (Q4.8)"), ("q4_12", "16 bit (Q4.12)")]
    series = [("par", "Parallel (0 embedded multipliers)", "#257de0"),
              ("sh", "Shared, II 3 (embedded multipliers)", "#f47230")]
    W, H = 640, 400
    L, R, T, B = 70, 24, 92, 56
    ymax = 2000
    pw, ph = W - L - R, H - T - B

    def Y(v):
        return T + ph - v / ymax * ph

    p = ["<svg xmlns='http://www.w3.org/2000/svg' width='%d' height='%d' viewBox='0 0 %d %d'>" % (W, H, W, H),
         "<rect width='100%%' height='100%%' fill='%s'/>" % SURF,
         "<text x='%d' y='26' %s font-size='15' font-weight='600' fill='%s'>Logic elements per core vs word length</text>" % (L - 50, FONT, INK),
         "<text x='%d' y='45' %s font-size='11' fill='%s'>EP4CGX150DF31C7, Quartus Prime 20.1.1 Lite, 50 MHz constraint, cores wrapped with I/O registers</text>" % (L - 50, FONT, INK2)]
    for v in range(0, ymax + 1, 500):
        p.append("<line x1='%d' y1='%.1f' x2='%d' y2='%.1f' stroke='%s'/>" % (L, Y(v), W - R, Y(v), GRID if v else "#bdbdbd"))
        p.append("<text x='%d' y='%.1f' %s font-size='11' text-anchor='end' fill='%s'>%d</text>" % (L - 8, Y(v) + 4, FONT, INK2, v))
    p.append("<text x='16' y='%d' %s font-size='11' fill='%s' transform='rotate(-90 16 %d)' text-anchor='middle'>Logic elements (LE)</text>"
             % (T + ph / 2, FONT, INK2, T + ph / 2))
    gw = pw / len(groups)
    bw = 46
    for gi, (g, glabel) in enumerate(groups):
        cx = L + gw * gi + gw / 2
        p.append("<text x='%.1f' y='%d' %s font-size='12' text-anchor='middle' fill='%s'>%s</text>" % (cx, H - B + 20, FONT, INK, glabel))
        for si, (s, slabel, col) in enumerate(series):
            v = le[(s, g)]
            x = cx + (si - 1) * (bw + 2) + 1          # 2 px gap between the two bars
            y = Y(v)
            h = T + ph - y
            r = min(4, h)
            p.append("<path d='M%.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Z' fill='%s'><title>%s, %s: %d LE</title></path>"
                     % (x, T + ph, x, y + r, x, y, x + r, y, x + bw - r, y, x + bw, y, x + bw, y + r, x + bw, T + ph, col, slabel, glabel, v))
            p.append("<text x='%.1f' y='%.1f' %s font-size='11' text-anchor='middle' fill='%s'>%s</text>" % (x + bw / 2, y - 6, FONT, INK, format(v, ",")))
    lx = L
    for s, slabel, col in series:
        p.append("<rect x='%d' y='60' width='12' height='12' rx='2' fill='%s'/>" % (lx, col))
        p.append("<text x='%d' y='70' %s font-size='12' fill='%s'>%s</text>" % (lx + 18, FONT, INK, slabel))
        lx += 18 + 7 * len(slabel) + 24
    p.append("<text x='%d' y='%d' %s font-size='10' fill='%s'>Source: results/fpga/standard/results_summary.md (.fit.summary of each core_* project). Shared uses 3 / 8 / 8 nine-bit multiplier elements.</text>"
             % (L - 50, H - 8, FONT, INK2))
    p.append("</svg>")
    FIG.mkdir(parents=True, exist_ok=True)
    (FIG / "chart_le_vs_word_length.svg").write_text("\n".join(p), encoding="utf-8")


def to_png():
    """SVG -> PNG (2x) with a headless Edge/Chrome, for pasting into Word. Skipped if none found."""
    import shutil
    import tempfile
    cands = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
             r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
             r"C:\Program Files\Google\Chrome\Application\chrome.exe"]
    exe = next((c for c in cands if Path(c).exists()), None)
    if not exe:
        print("no Edge/Chrome found: PNG export skipped (SVG files are complete)")
        return
    for svg in sorted(FIG.glob("*.svg")):
        m = re.search(r"width='(\d+)' height='(\d+)'", svg.read_text(encoding="utf-8"))
        prof = tempfile.mkdtemp(prefix="edge_")
        try:
            subprocess.run([exe, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--user-data-dir=" + prof,
                            "--force-device-scale-factor=2", "--window-size=%s,%s" % (m.group(1), m.group(2)),
                            "--screenshot=" + str(svg.with_suffix(".png")), svg.resolve().as_uri()],
                           capture_output=True, timeout=120)
        finally:
            shutil.rmtree(prof, ignore_errors=True)
        print("wrote %s" % svg.with_suffix(".png").relative_to(ROOT))


def main():
    resource_chart()
    binp = run_all.sim_bin()
    for w in WAVES:
        if len(sys.argv) > 1 and not any(a in w["name"] for a in sys.argv[1:]):
            continue
        vcd = make_vcd(w, binp)
        sig, widths = parse_vcd(vcd)
        draw_wave(w, sig, widths)
        print("wrote notes/figures/%s.svg" % w["name"])
    print("wrote notes/figures/chart_le_vs_word_length.svg")
    to_png()


if __name__ == "__main__":
    main()
