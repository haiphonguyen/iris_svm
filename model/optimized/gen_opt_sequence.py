"""Stimulus of tb_opt_sequence: the test sequence of board/board_measure.py for the optimized design.

Same requests, in the same order and from the same random seed, as the sequence that was run on the
board (T1 30 held-out samples, T2 150 samples x 10, T3 500 corner/random vectors, T4 40 malformed
inputs, each followed by a valid frame, T5 burst). The pause after a cut frame or noise is shortened
from 60 ms to 21 ms (the parser timeout is 20 ms) to keep the simulation short.

Line format: kind wait_us answer label class nbytes b0 b1 ... (bytes in hex)
  kind 1..3 = T1..T3, 4 bad checksum, 5 cut frame, 6 noise, 7 valid frame after a malformed input, 8 burst
Writes tb/vectors/optimized/opt_sequence.mem
"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "board"))
import board_proto as BP  # noqa: E402


def main():
    P = BP.get("opt")
    ml = json.loads((ROOT / "results" / "model" / "standard" / "ml_report_data.json").read_text())
    X, Y = [P.quant(f) for f in ml["features"]], ml["labels"]
    out = []

    def add(kind, data, wait=0, xq=None, label=3):
        out.append("%d %d %d %d %d %d %s" % (kind, wait, xq is not None, label, P.ref(xq) if xq else 3, len(data),
                                             " ".join("%02x" % b for b in data)))

    for i in ml["test_idx"]:
        add(1, P.frame(X[i]), xq=X[i], label=Y[i])
    for _ in range(10):
        for i in range(150):
            add(2, P.frame(X[i]), xq=X[i], label=Y[i])
    rnd = random.Random(20261219)                     # seed and order of board_measure.py
    vecs = [[v] * 4 for v in (0, 1, -1, P.hi, P.lo)] + [[P.hi, P.lo] * 2, [P.lo, P.hi] * 2]
    while len(vecs) < 500:
        vecs.append([rnd.randint(P.lo, P.hi) for _ in range(4)])
    for v in vecs:
        add(3, P.frame(v), xq=v)
    good = X[60]
    for k in range(20):
        f = bytearray(P.frame(X[k * 7]))
        f[P.chk_index] ^= 1 << (k % 8)
        add(4, f, wait=1000)
        add(7, P.frame(good), xq=good)
    for k in range(10):
        add(5, P.frame(X[k * 13])[:1 + k % (P.req_bytes - 1)], wait=21000)
        add(7, P.frame(good), xq=good)
    for k in range(10):
        add(6, bytes(rnd.randint(0, 255) for _ in range(rnd.randint(5, 40))), wait=21000)
        add(7, P.frame(good), xq=good)
    for i in range(150):
        add(8, P.frame(X[i]), xq=X[i], label=Y[i])
    p = ROOT / "tb" / "vectors" / "optimized" / "opt_sequence.mem"
    p.write_text("\n".join(out) + "\n")
    print("wrote", p, len(out), "lines")


if __name__ == "__main__":
    main()
