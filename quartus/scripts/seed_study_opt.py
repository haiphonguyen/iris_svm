"""Fitter-seed study of the optimized design: parallel (ARCH = 0) versus shared (ARCH = 1) core.

One build gives one placement; LE, Fmax and the power estimate move by a few percent between
placements. Each variant is therefore compiled with seeds 1, 2, 3 (core alone and board design)
so that a difference between the two cores can be told from placement noise.

Usage:  python quartus/scripts/seed_study_opt.py
Builds: build/quartus/seed/   Output: results/fpga/optimized/seed_study.json
"""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_quartus as RQ
import run_quartus_opt as RO
from power_mtbf_analysis import RATES, pow_summary

BASE = {("core", "parallel"): "att_c3_opt8", ("core", "shared"): "att_c4_opt8_shared",
        ("board", "parallel"): "opt_b1500000", ("board", "shared"): "opt_shared_b1500000"}


def one(job):
    (kind, arch), src, seed = job
    name = "%s_%s_s%d" % (kind, arch, seed)
    p = dict(next(x for x in RO.PROJ if x["name"] == src), name=name, dir="seed/" + name)
    RO.write(p)
    qsf = RQ.QDIR / p["dir"] / (name + ".qsf")
    qsf.write_text(qsf.read_text() + "set_global_assignment -name SEED %d\n" % seed)
    code = RQ.compile_project(p)
    m = dict(RQ.metrics(p), kind=kind, arch=arch, seed=seed, exit=code, power_mw={})
    d = RQ.QDIR / p["dir"]
    m["power_mw"]["vectorless"] = pow_summary(d, name)
    for r in RATES:
        subprocess.run([str(RQ.QBIN / "quartus_pow"), name, "--use_vectorless_estimation=off",
                        "--default_toggle_rate=" + r], cwd=d, capture_output=True, check=True)
        m["power_mw"][r] = pow_summary(d, name)
    print(name, code, m["le"], m["regs"], m["mult"], m["fmax"], m["power_mw"]["vectorless"]["core_dyn"], flush=True)
    return m


def main():
    jobs = [(k, src, s) for k, src in BASE.items() for s in (1, 2, 3)]
    with ThreadPoolExecutor(max_workers=4) as ex:
        out = list(ex.map(one, jobs))
    (RQ.ROOT / "results" / "fpga" / "optimized" / "seed_study.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
