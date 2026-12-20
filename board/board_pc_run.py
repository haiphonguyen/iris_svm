"""Board-day measurement from the PC side (headless version of the reference PC demo).

Sends Iris samples to the DE2i-150 over the UART (115200 8N1; GPIO JP3 adapter or RS-232;
SW[4] = 0 and SW[0] = 0 = PC mode),
checks every answer and measures the PC round-trip time. Frame encoding, decoding
and the Q4.12 reference model are the reference PC program's own functions
(reference/iris_svm_de2i_150_last_run/pc_demo/iris_fpga_gui.py), imported read-only.

Differences from the GUI: no window; a timeout is recorded and the run continues;
results go to measurements/<timestamp>_<tag>/ (never into reference/); RTT is
reported as mean / median / 95th percentile / max next to the theoretical wire time.

Usage:
  python board/board_pc_run.py --port COM5 --arch parallel --scope all
  python board/board_pc_run.py --port COM5 --arch shared --scope test --repeat 10
  python board/board_pc_run.py --mock --arch parallel          (no board: simulated answers)
List COM ports:  python board/board_pc_run.py --list
"""
import argparse
import csv
import importlib.util
import json
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

sys.dont_write_bytecode = True          # never write __pycache__ into reference/
ROOT = Path(__file__).resolve().parents[1]   # project root (this file is in board/)
REF = ROOT / "reference" / "iris_svm_de2i_150_last_run"
sys.path.insert(0, str(REF / "pc_demo" / "vendor"))     # vendored pyserial 3.5

spec = importlib.util.spec_from_file_location("pc_demo", REF / "pc_demo" / "iris_fpga_gui.py")
pc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pc)

EXP_LAT = {"parallel": 3, "shared": 6}
WIRE_MS = 14 * 10 / 115200 * 1000      # 10-byte request + 4-byte answer, 10 bits per byte


class MockBoard:
    """Answers like the RTL would (integer model), for testing this script without hardware."""
    def __init__(self, arch, W, B):
        self.lat, self.W, self.B = EXP_LAT[arch], W, B

    def exchange(self, req):
        import struct
        x = list(struct.unpack(">hhhh", req[1:9]))
        c = pc.predict_q4_12_ref(x, self.W, self.B)
        return bytes([0x55, c, self.lat, c ^ self.lat])

    def close(self):
        pass


class Board:
    def __init__(self, port, timeout):
        import serial
        self.ser = serial.Serial(port=port, baudrate=115200, bytesize=8, parity="N", stopbits=1, timeout=timeout)
        self.ser.reset_input_buffer()
        self.ser.reset_output_buffer()

    def exchange(self, req):
        self.ser.write(req)
        self.ser.flush()
        resp = self.ser.read(4)
        if len(resp) != 4:
            time.sleep(0.05)
            self.ser.reset_input_buffer()          # drop a late or partial answer before the next frame
        return resp

    def close(self):
        self.ser.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port")
    ap.add_argument("--arch", choices=["parallel", "shared"], default="parallel")
    ap.add_argument("--scope", choices=["test", "all"], default="all")
    ap.add_argument("--repeat", type=int, default=1, help="send the whole set this many times")
    ap.add_argument("--timeout", type=float, default=0.5, help="seconds to wait for an answer")
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list:
        print("\n".join(pc.list_com_ports()) or "no COM port found")
        return
    if not a.mock and not a.port:
        ap.error("--port is required (or --mock)")

    rows = pc.load_csv_dataset(REF / "data" / "iris.csv")
    test_idx = json.loads((REF / "data" / "split_indices.json").read_text())["test_indices"]
    idx = test_idx if a.scope == "test" else list(range(len(rows)))
    W, B = pc.load_rtl_q4_12_model(ROOT / "rtl" / "generated" / "standard" / "q4_12" / "coef_data.vh")   # same file as the RTL
    try:
        link = MockBoard(a.arch, W, B) if a.mock else Board(a.port, a.timeout)
    except Exception as e:                     # wrong port, port busy, driver missing
        sys.exit("cannot open %s: %s\nUse --list; the USB-RS232 cable appears as a new COM port "
                 "(the Bluetooth ports listed on this PC are not it)." % (a.port, e))

    records, rtts = [], []
    cm = [[0] * 3 for _ in range(3)]
    n_timeout = n_bad = n_mism = n_lat = 0
    try:
        for rep in range(a.repeat):
            for i in idx:
                feats, label = rows[i]
                xq = [pc.quantize_q4_12(v) for v in feats]
                ref = pc.predict_q4_12_ref(xq, W, B)
                t0 = time.perf_counter()
                resp = link.exchange(pc.encode_request_frame(xq))
                rtt = (time.perf_counter() - t0) * 1000
                rec = dict(rep=rep, sample=i, label=label, ref=ref, pred="", lat="", rtt_ms=round(rtt, 4), status="")
                if len(resp) != 4:
                    n_timeout += 1
                    rec["status"] = "TIMEOUT (%d bytes)" % len(resp)
                else:
                    try:
                        pred, lat = pc.decode_response_frame(resp)
                    except ValueError as e:
                        n_bad += 1
                        rec["status"] = "BAD FRAME: %s" % e
                    else:
                        rtts.append(rtt)
                        rec.update(pred=pred, lat=lat)
                        n_mism += pred != ref
                        n_lat += lat != EXP_LAT[a.arch]
                        if rep == 0:
                            cm[label][pred] += 1
                        rec["status"] = "OK" if pred == ref else "MISMATCH vs Q4.12 reference"
                records.append(rec)
    finally:
        link.close()

    tag = "%s_%s_%s%s" % (datetime.now().strftime("%Y%m%d_%H%M%S"), a.arch, a.scope, "_mock" if a.mock else "")
    out = ROOT / "measurements" / tag
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "samples.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(records[0]))
        wr.writeheader()
        wr.writerows(records)
    correct = sum(cm[k][k] for k in range(3))
    labeled = sum(map(sum, cm))
    q = sorted(rtts)
    lines = [
        "Board measurement (board/board_pc_run.py)%s" % ("  *** MOCK: simulated answers, not a board result ***" if a.mock else ""),
        "date: %s   port: %s   architecture: %s   scope: %s x %d" % (datetime.now().isoformat(timespec="seconds"),
                                                                   "mock" if a.mock else a.port, a.arch, a.scope, a.repeat),
        "frames sent: %d   timeouts: %d   bad frames: %d" % (len(records), n_timeout, n_bad),
        "class differs from the Q4.12 reference: %d (expected 0)" % n_mism,
        "latency byte different from %d cycles: %d" % (EXP_LAT[a.arch], n_lat),
        "accuracy (first pass): %d/%d   confusion matrix: %s" % (correct, labeled, cm),
        "core latency: %d cycles = %d ns at 50 MHz (from the answer byte)" % (EXP_LAT[a.arch], EXP_LAT[a.arch] * 20),
        "UART wire time, theory: %.3f ms (14 bytes x 10 bits / 115200)" % WIRE_MS,
    ]
    if q:
        lines.append("PC round trip (measured): mean %.3f ms, median %.3f ms, p95 %.3f ms, max %.3f ms, n=%d"
                     % (statistics.mean(q), statistics.median(q), q[int(0.95 * (len(q) - 1))], q[-1], len(q)))
        lines.append("note: the round trip includes the USB-serial adapter and OS latency, not only the wire time")
    (out / "summary.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print("written: %s" % out.relative_to(ROOT))
    sys.exit(0 if (n_timeout + n_bad + n_mism + n_lat) == 0 else 1)


if __name__ == "__main__":
    main()
