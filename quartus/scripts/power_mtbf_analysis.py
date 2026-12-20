"""Power-estimate sensitivity and synchronizer MTBF, on COPIES of compiled projects.

1. Power: the Power Analyzer is run with a fixed default toggle rate (vectorless estimation
   off) of 6.25 %, 12.5 %, 25 % and 50 %, plus the default vectorless run, for the two board
   images and the two 16-bit cores. The copies live in quartus/pw_<name> (board images, same depth
   as the original so the relative .sdc path still resolves) and quartus/pw/<name> (cores), so the
   reports of the original projects (used elsewhere) are not overwritten.
2. MTBF: the parallel board image is compiled again in quartus/mtbf_parallel with
   SYNCHRONIZER_IDENTIFICATION = "FORCED IF ASYNCHRONOUS", so that the Timing Analyzer computes
   the MTBF of every 2-flip-flop synchronizer. The board image itself is not changed.

Usage:  python quartus/scripts/power_mtbf_analysis.py              (power sweep + MTBF; build once, --rebuild to redo)
        python quartus/scripts/power_mtbf_analysis.py --power-only (power sweep, keep the MTBF result)
Output: results/fpga/standard/power_mtbf.json
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_quartus as RQ

ROOT = Path(__file__).resolve().parents[2]   # project root (this file is in quartus/scripts/)
Q = RQ.QBIN
RATES = ["6.25%", "12.5%", "25%", "50%"]
TARGETS = [("iris_parallel", "iris_parallel"), ("iris_shared", "iris_shared"),
           ("core_sweep/par_q4_12", "core_par_q4_12"), ("core_sweep/sh_q4_12", "core_sh_q4_12")]


def pow_summary(d, name):
    t = (d / "output_files" / (name + ".pow.summary")).read_text()
    g = lambda k: float(re.search(k + r" : ([\d.]+) mW", t).group(1))
    return dict(total=g("Total Thermal Power Dissipation"), core_dyn=g("Core Dynamic Thermal Power Dissipation"),
                core_static=g("Core Static Thermal Power Dissipation"), io=g("I/O Thermal Power Dissipation"),
                confidence=re.search(r"Power Estimation Confidence : (.*)", t).group(1).strip())


def main():
    out = dict(power={}, mtbf=None)
    for src, name in TARGETS:
        # same directory depth as the original, so the relative paths in the .qsf (.sdc file) still resolve
        dst = RQ.QDIR / ("pw_" + src) if "/" not in src else RQ.QDIR / "pw" / src.replace("/", "_")
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(RQ.QDIR / src, dst)
        runs = {}
        for rate in ["vectorless"] + RATES:
            args = [str(Q / "quartus_pow"), name]
            if rate != "vectorless":
                args += ["--use_vectorless_estimation=off", "--default_toggle_rate=" + rate]
            r = subprocess.run(args, cwd=dst, capture_output=True, text=True)
            runs[rate] = pow_summary(dst, name) if r.returncode == 0 else dict(error=r.returncode)
            if runs[rate].get("core_dyn") == 0.0:
                sys.exit("core dynamic power 0 in %s: the copy did not find its timing constraints" % dst)
            print("%-16s %-10s %s" % (name, rate, runs[rate]), flush=True)
        out["power"][name] = runs

    if "--power-only" in sys.argv:
        old = json.loads((ROOT / "results" / "fpga" / "standard" / "power_mtbf.json").read_text()) if (ROOT / "results" / "fpga" / "standard" / "power_mtbf.json").exists() else {}
        out["mtbf"] = old.get("mtbf")
        (ROOT / "results" / "fpga" / "standard" / "power_mtbf.json").write_text(json.dumps(out, indent=1))
        return
    p = dict(next(x for x in RQ.PROJECTS if x["name"] == "iris_parallel"))
    p.update(name="mtbf_parallel", dir="mtbf_parallel")
    d = RQ.QDIR / p["dir"]
    code = 0
    if "--rebuild" in sys.argv or not (d / "output_files" / "metastability.txt").exists():
        RQ.write_project(p)
        qsf = d / "mtbf_parallel.qsf"
        qsf.write_text(qsf.read_text() + 'set_global_assignment -name SYNCHRONIZER_IDENTIFICATION "FORCED IF ASYNCHRONOUS"\n')
        code = RQ.compile_project(p)
        tcl = (ROOT / "quartus" / "scripts" / "timing_detail.tcl").as_posix()
        subprocess.run([str(Q / "quartus_sta"), "-t", tcl, "mtbf_parallel",
                        (ROOT / "results" / "fpga" / "standard" / "timing" / "mtbf_parallel.txt").as_posix()], cwd=d, capture_output=True, text=True)
    rep = (d / "output_files" / "metastability.txt").read_text()
    chains = re.findall(r"^; (\S+)\s+; (\S+)\s+; ([^;]+?)\s+; (Yes|No)\s+;$", rep, re.M)
    m = re.search(r"Typical MTBF of Design is (.*?)\.?\s*$", rep, re.M)
    out["mtbf"] = dict(compile_exit=code, design_mtbf=m.group(1) if m else None,
                       settling_ns=float(re.search(r"Worst Case Available Settling Time: ([\d.]+) ns", rep).group(1)),
                       n_chains=int(re.search(r"Number of Synchronizer Chains Found: (\d+)", rep).group(1)),
                       per_100ps=re.search(r"increase MTBF values by a factor of ([\d.]+)", rep).group(1),
                       chains=[dict(source=c[0], node=c[1], mtbf_years=c[2]) for c in chains],
                       metrics=RQ.metrics(p))
    (ROOT / "results" / "fpga" / "standard" / "power_mtbf.json").write_text(json.dumps(out, indent=1))
    print("MTBF:", {k: v for k, v in out["mtbf"].items() if k not in ("metrics", "chains")},
          "| chains:", sorted(set(c["mtbf_years"] for c in out["mtbf"]["chains"])))


if __name__ == "__main__":
    main()
