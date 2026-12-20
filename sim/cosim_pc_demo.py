"""Co-simulation: the reference PC program talking to our RTL (no board needed).

1. Builds request frames with the PC program's own functions
   (reference/iris_svm_de2i_150_last_run/pc_demo/iris_fpga_gui.py: quantize_q4_12, encode_request_frame)
   for the 150 Iris samples, plus out-of-range inputs (values the PC saturates).
2. Runs tb/standard/tb_pc_link.v (ModelSim/Questa) for each architecture: the testbench sends
   the bytes into de2i150_top over the UART pin and records the 4-byte answers.
3. Decodes every answer with the PC program's decode_response_frame and compares the
   class with the PC program's own Q4.12 reference (predict_q4_12_ref), exactly as the
   GUI does when it reports "Mismatches vs Q4.12 RTL".

Usage (project root, normal Python):  python sim/cosim_pc_demo.py
Result: results/verification/cosim_pc_demo.txt
"""
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]   # project root (this file is in sim/)
REF = ROOT / "reference" / "iris_svm_de2i_150_last_run"
sys.path.insert(0, str(ROOT / "sim"))
import run_all  # noqa: E402  (reuses file lists and simulator lookup)

sys.dont_write_bytecode = True   # never write __pycache__ into reference/ (read-only)
spec = importlib.util.spec_from_file_location("pc_demo", REF / "pc_demo" / "iris_fpga_gui.py")
pc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pc)


def main():
    rows = pc.load_csv_dataset(REF / "data" / "iris.csv")
    test_idx = set(json.loads((REF / "data" / "split_indices.json").read_text())["test_indices"])
    W, B = pc.load_rtl_q4_12_model(REF / "rtl" / "generated" / "coeffs_folded_q4_12.vh")
    samples = [(i, feats, lbl) for i, (feats, lbl) in enumerate(rows)]
    extra = [[9.0, 9.0, 9.0, 9.0], [-9.0, 0.0, 9.0, -9.0], [0.0, 0.0, 0.0, 0.0], [7.9, 4.4, 6.9, 2.5]]
    samples += [(1000 + j, f, None) for j, f in enumerate(extra)]

    frames, refs = [], []
    for _, feats, _ in samples:
        xq = [pc.quantize_q4_12(v) for v in feats]
        frames.append(" ".join("%02x" % b for b in pc.encode_request_frame(xq)))
        refs.append(pc.predict_q4_12_ref(xq, W, B))
    (ROOT / "sim").mkdir(exist_ok=True)
    (ROOT / "results" / "verification" / "cosim" / "pc_frames.hex").write_text("\n".join(frames) + "\n")

    binp = run_all.sim_bin()
    lines = ["Co-simulation of the reference PC program with de2i150_top (sim/cosim_pc_demo.py)",
             "%d frames: 150 Iris samples + %d out-of-range/edge inputs" % (len(frames), len(extra))]
    ok_all = True
    for arch, exp_lat in ((0, 3), (1, 6)):
        t = run_all.T("pc_link_arch%d" % arch, "tb_pc_link",
                      run_all.CORE + run_all.SYS + ["rtl/standard/de2i150_top.v"],
                      gen={"ARCH": arch},
                      plus={"FRAMES": "results/verification/cosim/pc_frames.hex", "OUT": "results/verification/cosim/pc_responses_arch%d.hex" % arch})
        verdict, text = run_all.run(t, binp)
        (ROOT / "results" / "verification" / "logs").mkdir(exist_ok=True)
        (ROOT / "results" / "verification" / "logs" / (t["name"] + ".log")).write_text(text)
        resp = (ROOT / "results" / "verification" / "cosim" / ("pc_responses_arch%d.hex" % arch)).read_text().split("\n")
        mism = bad = lat_bad = correct = labeled = 0
        cm = [[0] * 3 for _ in range(3)]
        cm_test = [[0] * 3 for _ in range(3)]
        for (idx, _, lbl), ref, line in zip(samples, refs, resp):
            try:
                pred, lat = pc.decode_response_frame(bytes(int(h, 16) for h in line.split()))
            except Exception:
                bad += 1
                continue
            mism += pred != ref
            lat_bad += lat != exp_lat
            if lbl is not None:
                labeled += 1
                correct += pred == lbl
                cm[lbl][pred] += 1
                if idx in test_idx:
                    cm_test[lbl][pred] += 1
        ok = verdict.startswith("PASS") and bad == 0 and mism == 0 and lat_bad == 0
        ok_all &= ok
        lines += ["", "ARCH=%d (%s): testbench %s" % (arch, "parallel" if arch == 0 else "shared", verdict),
                  "  answers rejected by decode_response_frame: %d" % bad,
                  "  class differs from the PC program's Q4.12 reference: %d (the GUI expects 0)" % mism,
                  "  latency byte different from %d: %d" % (exp_lat, lat_bad),
                  "  accuracy as the GUI would report it: %d/%d (all 150), test-set confusion %s" % (correct, labeled, cm_test),
                  "  verdict: %s" % ("PASS" if ok else "FAIL")]
    lines.append("\nOVERALL: %s" % ("PASS" if ok_all else "FAIL"))
    (ROOT / "results" / "verification" / "cosim_pc_demo.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
