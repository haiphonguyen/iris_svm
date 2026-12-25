"""Board measurements and optimization results used by build_report.py (data only, no report text).

Every number is read from the measurement and result files:
  board_test/standard/measurements/<arch>/{results,link,stress}.json, baud_sweep/
  board_test/optimized/measurements/opt_b<baud>/{results,link,stress}.json
  board_test/comparison_data.json, results/model/optimized/, results/fpga/optimized/
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BT = ROOT / "board_test"
SM = BT / "standard" / "measurements"
OM = BT / "optimized" / "measurements"
BF = SM / "figures"
CF = BT / "comparison_figures"
ARCHS = ("parallel", "shared")
SHARED_OPT = "opt_shared_b1500000"
OPT = "opt_b1500000"                       # optimized board image used for the comparison


def jl(p):
    return json.loads(Path(p).read_text())


def num(s):
    return float(str(s).replace(",", "").replace(" MHz", "").replace(" mW", ""))


def load():
    run = {}                               # one entry per measured board image
    for a in ARCHS:
        run[a] = dict(results=jl(SM / a / "results.json"), link=jl(SM / a / "link.json"),
                      stress=jl(SM / a / "stress.json"))
    sweep = {}
    for d in sorted(OM.iterdir()) + sorted((SM / "baud_sweep").iterdir()):
        sweep[d.name] = {k: (jl(d / (k + ".json")) if (d / (k + ".json")).exists() else None)
                         for k in ("results", "link", "stress")}
    sweep["std_par_b115200"] = run["parallel"]
    run["optimized"] = sweep[OPT]
    return dict(run=run, sweep=sweep,
                SEL=jl(ROOT / "results" / "model" / "optimized" / "opt_ai_select.json"),
                OQ=jl(ROOT / "results" / "model" / "optimized" / "opt_quant.json"),
                QO=jl(ROOT / "results" / "fpga" / "optimized" / "results_opt.json"),
                PW=jl(ROOT / "results" / "fpga" / "optimized" / "power_opt_compare.json"),
                CMP=jl(BT / "comparison_data.json"))


def shared_opt():
    """Optimized design with the shared core. Until it is measured on the board, every system-level
    value comes from the simulation of the complete board design (tb_opt_sequence); as soon as
    board_test/optimized/measurements/opt_shared_b1500000/ holds the three result files, board=True
    and the report uses the measurement."""
    d = OM / SHARED_OPT
    if all((d / (k + ".json")).exists() for k in ("results", "link", "stress")):
        return dict(board=True, run={k: jl(d / (k + ".json")) for k in ("results", "link", "stress")})
    return dict(board=False, **shared_sim())


def shared_sim():
    out = {}
    for arch in ("parallel", "shared"):
        t = (ROOT / "results" / "verification" / "logs" / ("opt_sequence_%s.log" % arch)).read_text()
        assert re.search(r"^# PASS: tb_opt_sequence", t, re.M), "opt_sequence_%s did not pass" % arch
        kv = dict(re.findall(r"(\w+)=([\d./-]+)", "\n".join(re.findall(r"^# RESULT (.*)$", t, re.M))))
        rt = re.search(r"wire_rtt_us min=([\d.]+) mean=([\d.]+) max=([\d.]+)", t)
        out[arch] = dict(test=int(kv["t1"].split("/")[0]), all10=int(kv["t2"].split("/")[0]), valid=int(kv["valid"]),
                         silent=kv["malformed_silent"], rtt_us=float(rt.group(2)),
                         frames=int(kv["burst_frames"]), rate=float(kv["samples_per_s"]))
    b = re.findall(r"RESULT OPT=1 ARCH=(\d): (\d+) cycles",
                   (ROOT / "results" / "verification" / "logs" / "run_opt.log").read_text())
    out["bist_cycles"] = {int(a): int(c) for a, c in b}
    return out


def macro_f1(cm):
    f = []
    for k in range(3):
        tp = cm[k][k]
        p = tp / max(1, sum(cm[i][k] for i in range(3)))
        r = tp / max(1, sum(cm[k]))
        f.append(2 * p * r / (p + r) if p + r else 0)
    return sum(f) / 3


def tally(res):
    """Valid requests of the board test sequence and how many answers differ from the integer model."""
    t1, t2, t3, t4, t5 = res["T1"], res["T2"]["passes"], res["T3"], res["T4"], res["T5"]
    valid = t1["sent"] + sum(p["sent"] for p in t2) + t3["sent"] + len(t4) + t5["frames"]
    bad = (t1["mismatch"] + t1["timeout"] + sum(p["mismatch"] + p["timeout"] for p in t2) + t3["mismatch"]
           + t3["timeout"] + sum(1 for e in t4 if not e["next_ok"]) + (t5["frames"] - t5["answers_correct"]))
    lat_wrong = t1["lat_wrong"] + sum(p["lat_wrong"] for p in t2) + t3["lat_wrong"]
    passes = sorted({p["correct"] for p in t2})
    return dict(valid=valid, bad=bad, lat_wrong=lat_wrong, passes=passes, n_passes=len(t2))


def errors(res):
    """Malformed-input cases of the test sequence: trials, answers given, next valid frame correct."""
    out = {}
    for e in res["T4"]:
        c = out.setdefault(e["case"], dict(trials=0, answered=0, next_ok=0))
        c["trials"] += 1
        c["answered"] += e["answered"]
        c["next_ok"] += 1 if e["next_ok"] else 0
    return out
