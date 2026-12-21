"""Quartus builds for the optimization study (same device, tool, .sdc and pin table as the standard).

Board images (de2i150_top_opt unless noted), copied to build/quartus/sof/:
  opt_b<BAUD>          optimized design at one UART speed (baud sweep)
  std_par_b<BAUD>      standard parallel design with only BAUD changed (isolates the link speed)
Core-only builds (virtual pins, register to register), one factor changed per step:
  att_c0_std16         standard core, OvR SVM, 16 bit, 3 scores      (= core_par_q4_12)
  att_c1_std8          standard core, OvR SVM,  8 bit, 3 scores      (word length)
  att_c2_lda8          standard core, LDA,      8 bit, 3 scores      (model coefficients)
  att_c3_opt8          optimized core, LDA,     8 bit, difference form (8 products, 17-bit compare)
  att_c4_opt8_shared   shared version of att_c3_opt8 (4 multipliers, II 2)
opt_shared_b1500000    optimized design with the shared core (simulated and compiled, not measured on the board)

Usage: python quartus/scripts/run_quartus_opt.py [name filters...]   (no filter = everything)
Results: results/fpga/optimized/results_opt.md and results_opt.json
"""
import json
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_quartus as RQ

OPT_FILES = ["rtl/optimized/frame_parser8.v", "rtl/optimized/diff_score.v", "rtl/optimized/decide3.v",
             "rtl/optimized/iris_svm_diff.v", "rtl/optimized/iris_svm_diff_shared.v",
             "rtl/optimized/de2i150_top_opt.v"]
BAUDS = (115200, 230400, 460800, 921600, 1000000, 1500000, 2000000, 3000000)
STD_BAUDS = (921600, 1000000, 2000000, 3000000)

PROJ = []
for b in BAUDS:
    PROJ.append(dict(name="opt_b%d" % b, dir="opt/opt_b%d" % b, top="de2i150_top_opt",
                     files=RQ.SYS + OPT_FILES, params={"BAUD": b}, fmt="q4_4", board=True,
                     ports=RQ.PORTS_SVM, uart="gpio", opt_paths=True))
for b in STD_BAUDS:
    PROJ.append(dict(name="std_par_b%d" % b, dir="opt/std_par_b%d" % b, top="de2i150_top",
                     files=RQ.SVM_FILES, params={"ARCH": 0, "BAUD": b}, fmt="q4_12", board=True,
                     ports=RQ.PORTS_SVM, uart="gpio"))
# Shared version of the optimized design: simulated and compiled, never loaded on the board.
PROJ.append(dict(name="opt_shared_b1500000", dir="opt/opt_shared_b1500000", top="de2i150_top_opt",
                 files=RQ.SYS + OPT_FILES, params={"ARCH": 1, "BAUD": 1500000}, fmt="q4_4", board=True,
                 ports=RQ.PORTS_SVM, uart="gpio", opt_paths=True))
PROJ += [
    dict(name="att_c0_std16", dir="opt/att_c0_std16", top="core_synth_wrap", files=RQ.CORE + ["quartus/wrappers/core_synth_wrap.v"],
         params={"ARCH": 0, "OVERLAP": 1, "DATA_W": 16}, fmt="q4_12", board=False),
    dict(name="att_c1_std8", dir="opt/att_c1_std8", top="core_synth_wrap", files=RQ.CORE + ["quartus/wrappers/core_synth_wrap.v"],
         params={"ARCH": 0, "OVERLAP": 1, "DATA_W": 8}, fmt="q4_4", board=False),
    dict(name="att_c2_lda8", dir="opt/att_c2_lda8", top="core_synth_wrap", files=RQ.CORE + ["quartus/wrappers/core_synth_wrap.v"],
         params={"ARCH": 0, "OVERLAP": 1, "DATA_W": 8}, fmt="../optimized/coef_lda3", board=False),
    dict(name="att_c3_opt8", dir="opt/att_c3_opt8", top="core_opt_wrap",
         files=["rtl/optimized/diff_score.v", "rtl/optimized/decide3.v", "rtl/optimized/iris_svm_diff.v",
                "rtl/optimized/iris_svm_diff_shared.v", "quartus/wrappers/core_opt_wrap.v"],
         params={}, fmt="q4_4", board=False, opt_paths=True),
    dict(name="att_c4_opt8_shared", dir="opt/att_c4_opt8_shared", top="core_opt_wrap",
         files=["rtl/optimized/diff_score.v", "rtl/optimized/decide3.v", "rtl/optimized/iris_svm_diff.v",
                "rtl/optimized/iris_svm_diff_shared.v", "quartus/wrappers/core_opt_wrap.v"],
         params={"ARCH": 1}, fmt="q4_4", board=False, opt_paths=True),
]


def write(p):
    RQ.write_project(p)
    if p.get("opt_paths"):
        qsf = RQ.QDIR / p["dir"] / (p["name"] + ".qsf")
        lines = qsf.read_text().splitlines()
        out = []
        for l in lines:
            if "SEARCH_PATH" in l and (l.rstrip().endswith("/rtl/generated/standard/rom") or "/rtl/generated/standard/" in l):
                rel = l.split("SEARCH_PATH ")[1].split("/rtl/")[0]
                if l.rstrip().endswith("/rtl/generated/standard/rom"):
                    out.append("set_global_assignment -name SEARCH_PATH %s/rtl/generated/optimized/rom" % rel)
                    out.append("set_global_assignment -name SEARCH_PATH %s/rtl/generated/optimized" % rel)
                continue                           # the standard coefficient path is not used
            out.append(l)
        if not any(l.endswith("/rtl/generated/optimized") for l in out):
            rel = next(l.split("SEARCH_PATH ")[1].split("/rtl/")[0] for l in lines if "SEARCH_PATH" in l)
            out.append("set_global_assignment -name SEARCH_PATH %s/rtl/generated/optimized" % rel)
        qsf.write_text("\n".join(out) + "\n")


def main():
    filt = [a for a in sys.argv[1:] if not a.startswith("--")]
    sel = [p for p in PROJ if not filt or any(f in p["name"] for f in filt)]
    for p in sel:
        write(p)
    with ThreadPoolExecutor(max_workers=3) as ex:
        codes = list(ex.map(RQ.compile_project, sel))
    RES = RQ.ROOT / "results" / "fpga" / "optimized"
    RES.mkdir(parents=True, exist_ok=True)
    jpath = RES / "results_opt.json"
    allres = json.loads(jpath.read_text()) if jpath.exists() else {}
    for p, code in zip(sel, codes):
        m = RQ.metrics(p)
        m["exit"] = code
        allres[p["name"]] = m
        sof = RQ.QDIR / p["dir"] / "output_files" / (p["name"] + ".sof")
        if p["board"] and sof.exists():
            shutil.copy(sof, RQ.QDIR / "sof" / sof.name)
        print(p["name"], code, m["le"], m["regs"], m["mult"], m["mem"], m["fmax"], m["setup"], m["power"], m["dyn"],
              m["crit"] or "", flush=True)
    jpath.write_text(json.dumps(allres, indent=1))
    rows = ["| Project | LE | Registers | 9-bit mult | Memory bits | Fmax (Slow 85C) | Setup slack | Hold slack | Power (est.) | Core dynamic (est.) | exit |",
            "|---|---|---|---|---|---|---|---|---|---|---|"]
    for n, m in sorted(allres.items()):
        rows.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            n, m["le"], m["regs"], m["mult"], m["mem"], m["fmax"], m["setup"], m["hold"], m["power"], m["dyn"], m["exit"]))
    (RES / "results_opt.md").write_text("# Optimization builds (Quartus 20.1.1, EP4CGX150DF31C7)\n\n"
                                                     "Power: vectorless estimate, not a measurement.\n\n" + "\n".join(rows) + "\n")


if __name__ == "__main__":
    main()
