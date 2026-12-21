"""System-level metrics of the PC <-> FPGA link, measured on the board (the loaded SVM image).

1. Round-trip time, one request at a time, read the simple way (write, then read 4 bytes; no
   flush and no change of the port timeout between requests: both add host-side delay, see
   method comparison) -- N_RTT requests over the 150 samples.
2. Host method comparison: the same requests with flush() and/or a timeout change per request.
3. Throughput versus the number of outstanding requests (sliding window W = 1..64): W frames are
   sent first, then one new frame for every answer received; every answer is checked against
   the bit-exact Q4.12 model.

Usage:  python board/board_link_metrics.py --port COM8 --arch shared --out analysis/link_shared.json
"""
import argparse
import importlib.util
import json
import statistics
import sys
import time
from collections import deque
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]   # project root (this file is in board/)
REF = ROOT / "reference" / "iris_svm_de2i_150_last_run"
sys.path.insert(0, str(ROOT / "board"))
import board_proto as BP                                           # noqa: E402
pc = BP.pc
import serial                                                      # noqa: E402

EXP_LAT = {"parallel": 3, "shared": 6, "opt": 3, "opt_shared": 5}


def pct(q, p):
    return q[min(len(q) - 1, int(round(p / 100 * (len(q) - 1))))]


def stats(v):
    q = sorted(v)
    return dict(n=len(q), min=q[0], p5=pct(q, 5), p50=pct(q, 50), mean=statistics.mean(q), p95=pct(q, 95),
                p99=pct(q, 99), max=q[-1], stdev=statistics.pstdev(q), over10=sum(x > 10 for x in q))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True)
    ap.add_argument("--arch", choices=["parallel", "shared", "opt", "opt_shared"], required=True)
    ap.add_argument("--proto", choices=["std", "opt"], default="std")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--skip-method", action="store_true", help="skip the host read-method comparison")
    ap.add_argument("--out", required=True)
    ap.add_argument("--n-rtt", type=int, default=1500)
    a = ap.parse_args()
    rows = pc.load_csv_dataset(REF / "data" / "iris.csv")
    P = BP.get(a.proto)
    xs = [P.quant(r[0]) for r in rows]
    frames = [P.frame(x) for x in xs]
    refs = [P.ref(x) for x in xs]
    s = serial.Serial(a.port, a.baud, bytesize=8, parity="N", stopbits=1, timeout=1.0)
    s.reset_input_buffer()
    res = dict(arch=a.arch, proto=a.proto, baud=a.baud, req_bytes=P.req_bytes, date=time.strftime("%Y-%m-%dT%H:%M:%S"), errors=0)

    def check(i, r):
        ok = len(r) == 4 and r[0] == 0x55 and r[1] == refs[i] and r[2] == EXP_LAT[a.arch] and r[3] == r[1] ^ r[2]
        res["errors"] += not ok

    # 1. round-trip time, simple read
    rtt = []
    for k in range(a.n_rtt):
        i = k % 150
        t0 = time.perf_counter()
        s.write(frames[i])
        r = s.read(4)
        rtt.append((time.perf_counter() - t0) * 1000)
        check(i, r)
    res["rtt_ms"] = rtt
    res["rtt"] = stats(rtt)
    print("RTT (write, read): min %.3f p50 %.3f mean %.3f p95 %.3f p99 %.3f max %.3f ms, >10 ms: %d, n=%d"
          % tuple(res["rtt"][k] for k in ("min", "p50", "mean", "p95", "p99", "max", "over10", "n")), flush=True)

    # 2. host method comparison (450 requests each)
    def m_flush(f):
        s.write(f); s.flush(); return s.read(4)

    def m_tmo(f):
        s.write(f); s.timeout = 0.3; r = s.read(4); return r

    def m_both(f):
        s.write(f); s.flush(); s.timeout = 0.3; return s.read(4)

    res["method"] = {}
    for name, fn in () if a.skip_method else (("write+read", lambda f: (s.write(f), s.read(4))[1]), ("write+flush+read", m_flush),
                     ("write+set timeout+read", m_tmo), ("write+flush+set timeout+read", m_both)):
        v = []
        for k in range(450):
            i = k % 150
            t0 = time.perf_counter()
            r = fn(frames[i])
            v.append((time.perf_counter() - t0) * 1000)
            check(i, r)
        s.timeout = 1.0
        res["method"][name] = stats(v)
        print("method %-30s p50 %.3f p99 %.3f max %.3f >10 ms %d" % (name, res["method"][name]["p50"],
              res["method"][name]["p99"], res["method"][name]["max"], res["method"][name]["over10"]), flush=True)

    # 3. sliding window
    res["window"] = []
    for win in (1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64):
        n = 600
        s.reset_input_buffer()
        pend, sent, got, lat = deque(), 0, 0, []
        buf = b""
        t0 = time.perf_counter()
        while sent < min(win, n):
            s.write(frames[sent % 150]); pend.append((sent % 150, time.perf_counter())); sent += 1
        while got < n:
            buf += s.read(4 - len(buf) if len(buf) < 4 else 4)
            if len(buf) < 4:
                break                                    # timeout: stop this window size
            i, ts = pend.popleft()
            check(i, buf[:4])
            lat.append((time.perf_counter() - ts) * 1000)
            buf = buf[4:]
            got += 1
            if sent < n:
                s.write(frames[sent % 150]); pend.append((sent % 150, time.perf_counter())); sent += 1
        el = time.perf_counter() - t0
        row = dict(window=win, answers=got, seconds=el, samples_per_s=got / el, latency_p50=pct(sorted(lat), 50),
                   latency_p99=pct(sorted(lat), 99))
        res["window"].append(row)
        print("window %2d: %d answers in %.3f s -> %.0f samples/s, latency p50 %.2f ms p99 %.2f ms"
              % (win, got, el, row["samples_per_s"], row["latency_p50"], row["latency_p99"]), flush=True)
    s.close()
    res["line_limit_per_s"] = a.baud / 10 / P.req_bytes
    out = ROOT / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1))
    print("answer errors: %d   written %s" % (res["errors"], out.relative_to(ROOT)))


if __name__ == "__main__":
    main()
