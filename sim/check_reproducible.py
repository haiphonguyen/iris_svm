"""Reproducibility check: rebuild everything from sources in an empty folder and compare.

Copies ONLY source files (RTL, testbenches, scripts, pin table, constraints and the
reference data the generator reads) to a temporary folder, then runs:
  1. model/standard/gen_data.py      -> generated headers / vectors must be byte-identical
  2. sim/run_all.py           -> every testbench must PASS with the same check counts
  3. quartus/scripts/run_quartus.py iris  -> LE, registers, multipliers, Fmax, slack must match
                                     results/fpga/standard/results_summary.md
Usage:  python sim/check_reproducible.py [--no-quartus]
Result: results/verification/reproducibility.txt
"""
import filecmp
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]   # project root (this file is in sim/)
SOURCES = ["rtl/common", "rtl/standard", "rtl/optimized", "rtl/board_tools", "model", "quartus/scripts",
           "quartus/wrappers", "quartus/constraints", "sim/run_all.py", "sim/run_mutation.py",
           "reference/iris_svm_de2i_150_last_run/data", "reference/iris_svm_de2i_150_last_run/rtl",
           "reference/iris_svm_de2i_150_last_run/tb/vectors",
           # inputs of the optimized generator (made by the scikit-learn scripts, not re-run here)
           "results/model/optimized/opt_model.json", "results/model/standard/ml_report_data.json"]
GENERATED = ["rtl/generated", "tb/vectors"]


def copy(src, dst):
    if src.is_dir():
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"))
    else:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def rows(md):
    out = {}
    for line in md.splitlines():
        m = re.match(r"\| (iris_\w+|core_\w+|board_io_test) \|(.*)\|$", line)
        if m:
            out[m.group(1)] = [c.strip() for c in m.group(2).split("|")][:8]   # resources, Fmax, slacks
    return out


def main():
    tmp = Path(tempfile.mkdtemp(prefix="repro_"))
    lines = ["Reproducibility check (sim/check_reproducible.py), clean folder: %s" % tmp]
    ok = True
    try:
        for s in SOURCES:
            copy(ROOT / s, tmp / s)
        shutil.copytree(ROOT / "tb", tmp / "tb", ignore=shutil.ignore_patterns("vectors"))
        lines.append("copied sources only; generated folders absent: %s"
                     % all(not (tmp / g).exists() for g in GENERATED))

        r = subprocess.run([sys.executable, "-I", "model/standard/gen_data.py"], cwd=tmp, capture_output=True, text=True)
        if r.returncode == 0:
            r = subprocess.run([sys.executable, "-I", "model/optimized/gen_opt_data.py"], cwd=tmp,
                               capture_output=True, text=True)
        diff = []
        for g in GENERATED:
            for f in (ROOT / g).rglob("*"):
                if f.is_file():
                    twin = tmp / f.relative_to(ROOT)
                    if not twin.exists() or not filecmp.cmp(f, twin, shallow=False):
                        diff.append(str(f.relative_to(ROOT)))
        lines.append("1. gen_data.py + gen_opt_data.py exit %d; generated files differing from the project: %s"
                     % (r.returncode, diff or "none"))
        ok &= r.returncode == 0 and not diff

        r = subprocess.run([sys.executable, "-I", "sim/run_all.py"], cwd=tmp, capture_output=True, text=True)
        same = (tmp / "results" / "verification" / "results.txt").read_text() == (ROOT / "results" / "verification" / "results.txt").read_text()
        lines.append("2. run_all.py exit %d; %s; results.txt identical to the project's: %s"
                     % (r.returncode, r.stdout.strip().splitlines()[-1], same))
        ok &= r.returncode == 0 and same

        if "--no-quartus" not in sys.argv:
            r = subprocess.run([sys.executable, "-I", "quartus/scripts/run_quartus.py", "iris"], cwd=tmp,
                               capture_output=True, text=True)
            new = rows((tmp / "results" / "fpga" / "standard" / "results_partial.md").read_text())
            ref = rows((ROOT / "results" / "fpga" / "standard" / "results_summary.md").read_text())
            for k, v in new.items():
                match = v == ref.get(k)
                ok &= match
                lines.append("3. %s: %s -> %s" % (k, ", ".join(v), "identical" if match else "DIFFERENT from %s" % ref.get(k)))
        lines.append("OVERALL: %s" % ("PASS" if ok else "FAIL"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    (ROOT / "results" / "verification" / "reproducibility.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
