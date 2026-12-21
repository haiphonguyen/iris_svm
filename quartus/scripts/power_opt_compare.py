"""Power estimate of the standard and optimized designs with ONE method (Quartus Power Analyzer).

Each compiled project is copied (same directory depth, so the relative .sdc path resolves) and the
Power Analyzer is run vectorless and with fixed default toggle rates 6.25 / 12.5 / 25 / 50 %.
The standard board images are rebuilt with the SW3 pin fix, so they are estimated again here.
Not a measurement: the DE2i-150 has no current sense point for the FPGA core rail.

Usage:  python quartus/scripts/power_opt_compare.py <final optimized project, e.g. opt_b921600> [project names to update]
Output: results/fpga/optimized/power_opt_compare.json
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_quartus as RQ
from power_mtbf_analysis import RATES, pow_summary

ROOT = Path(__file__).resolve().parents[2]   # project root (this file is in quartus/scripts/)


def main():
    final = sys.argv[1]
    targets = [("iris_parallel", "iris_parallel", "pw2_iris_parallel"),
               ("iris_shared", "iris_shared", "pw2_iris_shared"),
               ("opt/opt_b115200", "opt_b115200", "opt/pw_opt_b115200"),
               ("opt/%s" % final, final, "opt/pw_%s" % final),
               ("opt/att_c0_std16", "att_c0_std16", "opt/pw_att_c0_std16"),
               ("opt/att_c1_std8", "att_c1_std8", "opt/pw_att_c1_std8"),
               ("opt/att_c2_lda8", "att_c2_lda8", "opt/pw_att_c2_lda8"),
               ("opt/att_c3_opt8", "att_c3_opt8", "opt/pw_att_c3_opt8"),
               ("opt/opt_shared_b1500000", "opt_shared_b1500000", "opt/pw_opt_shared_b1500000"),
               ("opt/att_c4_opt8_shared", "att_c4_opt8_shared", "opt/pw_att_c4_opt8_shared")]
    jpath = ROOT / "results" / "fpga" / "optimized" / "power_opt_compare.json"
    out = {}
    if sys.argv[2:]:                                 # only the named projects; keep the others
        out = json.loads(jpath.read_text())
        targets = [t for t in targets if t[1] in sys.argv[2:]]
    for src, name, dst in targets:
        s, d = RQ.QDIR / src, RQ.QDIR / dst
        if d.exists():
            shutil.rmtree(d)
        shutil.copytree(s, d, ignore=shutil.ignore_patterns("incremental_db"))
        runs = {}
        for rate in ["vectorless"] + RATES:
            args = [str(RQ.QBIN / "quartus_pow"), name]
            if rate != "vectorless":
                args += ["--use_vectorless_estimation=off", "--default_toggle_rate=" + rate]
            r = subprocess.run(args, cwd=d, capture_output=True, text=True)
            runs[rate] = pow_summary(d, name) if r.returncode == 0 else dict(error=r.returncode)
            if runs[rate].get("core_dyn") == 0.0:
                sys.exit("core dynamic power 0 in %s: the copy did not find its timing constraints" % d)
        out[name] = runs
        print("%-16s " % name + "  ".join("%s %.2f" % (k, v.get("core_dyn", -1)) for k, v in runs.items()), flush=True)
    jpath.write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
