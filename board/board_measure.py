"""Full PC-side measurement of the Iris SVM on the DE2i-150 (one architecture per run).

The board must hold the SVM image and be in PC mode (SW4 = 0, SW0 = 0). Every answer is
compared with the bit-exact Q4.12 integer model computed from the same coefficient file as
the RTL (rtl/generated/standard/q4_12/coef_data.vh). Frame format: request AA x0 x1 x2 x3 XOR (16-bit
big-endian Q4.12), answer 55 class latency class^latency.

Tests
  T1  30 held-out samples, one pass             accuracy, confusion matrix, model agreement
  T2  150 samples x REPEAT passes               accuracy, agreement, latency byte, round-trip time
  T3  random feature vectors over the full      agreement with the integer model outside the
      signed 16-bit range (fixed seed)          data set (saturation-free exact arithmetic)
  T4  error handling                            bad checksum, partial frame (> 20 ms gap), noise
                                                bytes: no answer, and the next frame is correct
  T5  burst                                     all 150 frames sent back to back without waiting;
                                                correctness of the 150 answers
Round-trip time and throughput figures for reports come from board/board_link_metrics.py, which
measures them with the simple write-then-read method (no flush, fixed port timeout).

Usage:
  python board/board_measure.py --port COM8 --arch parallel --out board_test/archive/20261219_morning_pin_w15/measurements/parallel
  python board/board_measure.py --mock --arch shared --out <dir>     (no board: model answers)
"""
import argparse
import csv
import importlib.util
import json
import random
import statistics
import struct
import sys
import time
from datetime import datetime
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]   # project root (this file is in board/)
REF = ROOT / "reference" / "iris_svm_de2i_150_last_run"
sys.path.insert(0, str(ROOT / "board"))
import board_proto as BP                                           # noqa: E402
pc = BP.pc

EXP_LAT = {"parallel": 3, "shared": 6, "opt": 3, "opt_shared": 5}
P = None                                  # protocol (std / opt), set in main()
BAUD = 115200
REQ_S = RESP_S = 0.0


def frame(xq):
    return P.frame(xq)


class Board:
    def __init__(self, port):
        import serial
        self.ser = serial.Serial(port=port, baudrate=BAUD, bytesize=8, parity="N", stopbits=1, timeout=0.3)
        self.ser.reset_input_buffer()

    def write(self, data):
        self.ser.write(data)          # no flush(): on Windows it sometimes blocks for about 50 ms

    def read(self, n, timeout):
        if self.ser.timeout != timeout:   # changing the timeout reconfigures the port (adds about 1.5 ms)
            self.ser.timeout = timeout
        return self.ser.read(n)

    def drain(self, wait=0.05):
        time.sleep(wait)
        self.ser.reset_input_buffer()

    def close(self):
        self.ser.close()


class Mock:
    """Answers like the RTL (integer model), to test this script without a board."""
    def __init__(self, arch, W, B):
        self.lat, self.W, self.B, self.buf, self.rx = EXP_LAT[arch], W, B, b"", b""

    def write(self, data):
        self.rx += data
        while True:
            i = self.rx.find(b"\xAA")
            n = P.req_bytes
            if i < 0 or len(self.rx) - i < n:
                break
            f, self.rx = self.rx[i:i + n], self.rx[i + n:]
            chk = 0
            for b in f[1:n - 1]:
                chk ^= b
            if chk == f[n - 1]:
                body = f[1:n - 1]
                xq = list(struct.unpack(">hhhh", body)) if n == 10 else [b - 256 if b > 127 else b for b in body]
                c = P.ref(xq)
                self.buf += bytes([0x55, c, self.lat, c ^ self.lat])

    def read(self, n, timeout):
        out, self.buf = self.buf[:n], self.buf[n:]
        if timeout >= 0.02:                  # the RTL drops a partial frame after 20 ms of silence
            self.rx = b""
        return out

    def drain(self, wait=0.05):
        self.buf, self.rx = b"", b""

    def close(self):
        pass


def exchange(link, req, timeout=0.3):
    t0 = time.perf_counter()
    link.write(req)
    resp = link.read(4, timeout)
    rtt = (time.perf_counter() - t0) * 1000
    if len(resp) != 4:
        link.drain()
    return resp, rtt


def decode(resp):
    try:
        return pc.decode_response_frame(resp)
    except ValueError:
        return None


def pct(q, p):
    return q[min(len(q) - 1, int(round(p / 100 * (len(q) - 1))))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port")
    ap.add_argument("--arch", choices=["parallel", "shared", "opt", "opt_shared"], required=True)
    ap.add_argument("--proto", choices=["std", "opt"], default="std")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--out", required=True)
    ap.add_argument("--repeat", type=int, default=10)
    ap.add_argument("--random", type=int, default=500)
    ap.add_argument("--mock", action="store_true")
    a = ap.parse_args()
    global P, BAUD, REQ_S, RESP_S
    P, BAUD = BP.get(a.proto), a.baud
    REQ_S, RESP_S = P.req_bytes * 10 / BAUD, 4 * 10 / BAUD

    rows = pc.load_csv_dataset(REF / "data" / "iris.csv")
    test_idx = json.loads((REF / "data" / "split_indices.json").read_text())["test_indices"]
    W, B = pc.load_rtl_q4_12_model(ROOT / "rtl" / "generated" / "standard" / "q4_12" / "coef_data.vh")
    link = Mock(a.arch, W, B) if a.mock else Board(a.port)
    out = ROOT / a.out if not Path(a.out).is_absolute() else Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    exp_lat = EXP_LAT[a.arch]
    samples, res = [], dict(arch=a.arch, proto=a.proto, baud=a.baud, port="mock" if a.mock else a.port,
                            date=datetime.now().isoformat(timespec="seconds"), mock=a.mock)
    say = lambda s: print(s, flush=True)
    say("=== Iris SVM on DE2i-150, %s core, %s ===" % (a.arch.upper(), res["port"]))

    # probe: is the board answering at all?
    x0 = P.quant(rows[0][0])
    r, _ = exchange(link, frame(x0), 0.5)
    if len(r) != 4:
        link.close()
        sys.exit("no answer from the board: check the image (SVM .sof), PC mode (SW4 = 0, SW0 = 0), COM port")

    def run_set(name, idx, rep):
        cm = [[0] * 3 for _ in range(3)]
        st = dict(sent=0, timeout=0, bad=0, mismatch=0, lat_wrong=0)
        for i in idx:
            feats, label = rows[i]
            xq = P.quant(feats)
            ref = P.ref(xq)
            resp, rtt = exchange(link, frame(xq))
            st["sent"] += 1
            d = decode(resp) if len(resp) == 4 else None
            rec = dict(test=name, rep=rep, sample=i, label=label, ref=ref, pred="", lat="", rtt_ms=round(rtt, 4))
            if len(resp) != 4:
                st["timeout"] += 1
            elif d is None:
                st["bad"] += 1
            else:
                pred, lat = d
                rec.update(pred=pred, lat=lat)
                st["mismatch"] += pred != ref
                st["lat_wrong"] += lat != exp_lat
                cm[label][pred] += 1
            samples.append(rec)
        st["correct"] = sum(cm[k][k] for k in range(3))
        st["cm"] = cm
        return st

    # T1
    t1 = run_set("T1_test30", test_idx, 0)
    res["T1"] = t1
    say("T1 30 held-out samples : %d/30 correct, %d differ from the integer model, %d timeouts, CM %s"
        % (t1["correct"], t1["mismatch"], t1["timeout"], t1["cm"]))

    # T2
    t2 = dict(passes=[])
    for rep in range(a.repeat):
        st = run_set("T2_all150", range(150), rep)
        t2["passes"].append(st)
        say("T2 150 samples, pass %2d: %d/150 correct, %d differ, %d timeouts, %d wrong latency bytes"
            % (rep + 1, st["correct"], st["mismatch"], st["timeout"], st["lat_wrong"]))
    rtts = sorted(s["rtt_ms"] for s in samples if s["test"] == "T2_all150" and s["pred"] != "")
    t2["rtt_ms"] = dict(n=len(rtts), min=rtts[0], p50=pct(rtts, 50), mean=statistics.mean(rtts),
                        p95=pct(rtts, 95), p99=pct(rtts, 99), max=rtts[-1], stdev=statistics.pstdev(rtts))
    t2["wire_ms"] = (REQ_S + RESP_S) * 1000
    res["T2"] = t2
    say("   round trip (ms): min %.3f  median %.3f  mean %.3f  p95 %.3f  p99 %.3f  max %.3f  (n=%d; wire time %.3f)"
        % (rtts[0], t2["rtt_ms"]["p50"], t2["rtt_ms"]["mean"], t2["rtt_ms"]["p95"], t2["rtt_ms"]["p99"],
           rtts[-1], len(rtts), t2["wire_ms"]))

    # T3: random vectors over the full input range, plus corners
    rnd = random.Random(20261219)
    lo, hi = P.lo, P.hi
    vecs = [[v] * 4 for v in (0, 1, -1, hi, lo)]
    vecs += [[hi, lo, hi, lo], [lo, hi, lo, hi]]
    while len(vecs) < a.random:
        vecs.append([rnd.randint(lo, hi) for _ in range(4)])
    t3 = dict(sent=0, timeout=0, mismatch=0, lat_wrong=0, classes=[0, 0, 0])
    for xq in vecs:
        ref = P.ref(xq)
        resp, rtt = exchange(link, frame(xq))
        d = decode(resp) if len(resp) == 4 else None
        t3["sent"] += 1
        if d is None:
            t3["timeout"] += 1
            continue
        pred, lat = d
        t3["mismatch"] += pred != ref
        t3["lat_wrong"] += lat != exp_lat
        t3["classes"][pred] += 1
        samples.append(dict(test="T3_random", rep=0, sample="x=%s" % xq, label="", ref=ref, pred=pred, lat=lat,
                            rtt_ms=round(rtt, 4)))
    res["T3"] = t3
    say("T3 %d random/corner vectors (full input range): %d differ from the model, %d timeouts, classes %s"
        % (t3["sent"], t3["mismatch"], t3["timeout"], t3["classes"]))

    # T4: error handling
    good = P.quant(rows[60][0])
    good_ref = P.ref(good)

    def follow_up():
        resp, _ = exchange(link, frame(good), 0.3)
        d = decode(resp) if len(resp) == 4 else None
        return d is not None and d[0] == good_ref and d[1] == exp_lat

    t4 = []
    for k in range(20):                                       # bad checksum
        f = bytearray(frame(P.quant(rows[k * 7][0])))
        f[P.chk_index] ^= 1 << (k % 8)
        link.write(bytes(f))
        extra = link.read(4, 0.1)
        t4.append(dict(case="bad checksum", answered=len(extra), next_ok=follow_up()))
    for k in range(10):                                       # partial frame, then a pause > 20 ms
        f = frame(P.quant(rows[k * 13][0]))
        link.write(f[:1 + k % (P.req_bytes - 1)])
        extra = link.read(4, 0.06)
        t4.append(dict(case="partial frame + 60 ms pause", answered=len(extra), next_ok=follow_up()))
    for k in range(10):                                       # random noise bytes, then a pause
        noise = bytes(rnd.randint(0, 255) for _ in range(rnd.randint(5, 40)))
        link.write(noise)
        extra = link.read(4, 0.06)
        link.drain(0.01)
        t4.append(dict(case="noise bytes + 60 ms pause", answered=len(extra), next_ok=follow_up()))
    res["T4"] = t4
    for case in ("bad checksum", "partial frame + 60 ms pause", "noise bytes + 60 ms pause"):
        rs = [r for r in t4 if r["case"] == case]
        say("T4 %-28s: %2d trials, %d answered, next valid frame correct in %d/%d"
            % (case, len(rs), sum(r["answered"] > 0 for r in rs), sum(r["next_ok"] for r in rs), len(rs)))

    # T5: burst
    link.drain()
    reqs, refs = [], []
    for i in range(150):
        xq = P.quant(rows[i][0])
        reqs.append(frame(xq))
        refs.append(P.ref(xq))
    t0 = time.perf_counter()
    link.write(b"".join(reqs))
    data = b""
    while len(data) < 600 and time.perf_counter() - t0 < 5:
        data += link.read(600 - len(data), 0.5)
    el = time.perf_counter() - t0
    ok = sum(1 for k in range(len(data) // 4) if decode(data[4 * k:4 * k + 4]) and
             decode(data[4 * k:4 * k + 4])[0] == refs[k])
    t5 = dict(frames=150, bytes_received=len(data), answers_correct=ok, seconds=el,
              samples_per_s=150 / el if len(data) == 600 else None, line_limit_per_s=1 / REQ_S)
    res["T5"] = t5
    say("T5 burst of 150 frames: %d/600 bytes back, %d/150 answers correct, %.1f ms -> %.0f samples/s "
        "(line limit %.0f samples/s)" % (len(data), ok, el * 1000, 150 / el, 1 / REQ_S))
    link.close()

    with open(out / "samples.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(samples[0]))
        wr.writeheader()
        wr.writerows(samples)
    (out / "results.json").write_text(json.dumps(res, indent=1))
    errs = (t1["timeout"] + t1["mismatch"] + sum(p["timeout"] + p["mismatch"] + p["lat_wrong"] for p in t2["passes"])
            + t3["mismatch"] + t3["timeout"] + t3["lat_wrong"] + sum(r["answered"] > 0 or not r["next_ok"] for r in t4)
            + (150 - ok))
    say("RESULT: %s (%d problems)   data: %s" % ("PASS" if errs == 0 else "CHECK", errs, out))
    sys.exit(0 if errs == 0 else 1)


if __name__ == "__main__":
    main()
