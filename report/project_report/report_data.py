"""Numbers for the report, read from the files produced by real runs (no typed-in values).

  results/verification/results.txt, results/verification/mutation_results.txt, results/verification/cosim_pc_demo.txt, results/model/standard/reference_ml_audit.txt
  results/fpga/standard/results_summary.md, quartus/<project>/output_files/*.fit.rpt, critical_paths.txt
  board_test/archive/20261215_reference_package/...   (board run of 2026-12-15)
  reference/iris_svm_de2i_150_last_run/data/de2i_150_quartus_metrics.json (board-run package)
"""
import json
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]   # project root (this file is in report/project_report/)
RES = ROOT / "board_test" / "archive" / "20261215_reference_package"
LAST = ROOT / "reference" / "iris_svm_de2i_150_last_run"


def sim_results():
    rows = []
    for line in (ROOT / "results" / "verification" / "results.txt").read_text().splitlines():
        m = re.match(r"(\S+)\s+(PASS|FAIL): (\S+) (\d+) checks, (\d+) errors(?:\s+\[(.*)\])?", line)
        if m:
            rows.append(dict(name=m.group(1), verdict=m.group(2), tb=m.group(3), checks=int(m.group(4)),
                             errors=int(m.group(5)), info=m.group(6) or ""))
    summary = (ROOT / "results" / "verification" / "results.txt").read_text().strip().splitlines()[-1]
    return rows, summary


def mutation_results():
    rows = []
    for line in (ROOT / "results" / "verification" / "mutation_results.txt").read_text().splitlines():
        m = re.match(r"(\S+)\s+(CAUGHT|MISSED)\s+(\S+)\s+(.*?) \| (.*)$", line)
        if m:
            rows.append(dict(name=m.group(1), status=m.group(2), test=m.group(3), meaning=m.group(4),
                             verdict=m.group(5)))
    summary = (ROOT / "results" / "verification" / "mutation_results.txt").read_text().strip().splitlines()[-1]
    return rows, summary


def quartus_rows():
    rows = {}
    files = [ROOT / "results" / "fpga" / "standard" / "results_summary.md", ROOT / "results" / "fpga" / "standard" / "results_partial.md"]
    text = "\n".join(f.read_text() for f in files if f.exists())
    for line in text.splitlines():
        if line.startswith("| ") and not line.startswith("| Project") and not line.startswith("|---"):
            c = [x.strip() for x in line.strip("|").split("|")]
            rows[c[0]] = dict(le=c[1], regs=c[2], mult=c[3], mem=c[4], pins=c[5], fmax=c[6],
                              setup=c[7], hold=c[8], power=c[9], dyn=c[10])
    return rows


PROJ_DIR = {"iris_parallel": "iris_parallel", "iris_shared": "iris_shared",
            "ref_parallel": "ref_last_run/parallel", "ref_shared4": "ref_last_run/shared4",
            "ref_parallel_pkgsdc": "ref_last_run/parallel_pkgsdc"}


def hierarchy(project):
    """First-level entities of the board top: name -> (LE, registers, 9-bit mult, memory bits)."""
    rpt = (ROOT / "build" / "quartus" / PROJ_DIR[project] / "output_files" / (project + ".fit.rpt")).read_text(errors="ignore")
    sec = rpt[rpt.rindex("; Fitter Resource Utilization by Entity"):]
    sec = sec[:sec.index("Note:")]
    out = {}
    depth_top = None
    for line in sec.splitlines():
        m = re.match(r"^;( +)\|([^|;]+)\|?\s*;\s*(\d+) \((\d+)\)\s*;\s*(\d+) \((\d+)\)\s*;[^;]*;\s*(\d+)\s*;\s*(\d+)\s*;\s*(\d+)", line)
        if not m:
            continue
        depth = len(m.group(1))
        name = m.group(2).split(":")[-1].strip()
        ent = m.group(2).split(":")[0].strip()
        if depth_top is None:
            depth_top = depth
            out["__top__"] = dict(le=int(m.group(3)), own=int(m.group(4)), regs=int(m.group(5)))
            continue
        out.setdefault("__children__", []).append(dict(depth=(depth - depth_top) // 3, name=name, entity=ent,
                                                       le=int(m.group(3)), own=int(m.group(4)),
                                                       regs=int(m.group(5)), mem=int(m.group(7)),
                                                       mult=int(m.group(9))))
    return out


def critical_path(project):
    f = ROOT / "build" / "quartus" / PROJ_DIR.get(project, project) / "output_files" / "critical_paths.txt"
    if not f.exists():
        return None
    t = f.read_text(errors="ignore")
    m = re.search(r"Worst setup paths.*?\n; ([\d.]+)\s*; (\S+)\s*; (\S+)\s*;.*?; ([\d.-]+)\s*; ([\d.]+)\s*;", t, re.S)
    if not m:
        return None
    return dict(slack=m.group(1), frm=m.group(2), to=m.group(3), skew=m.group(4), delay=m.group(5))


def board_runs():
    runs = {}
    for d in sorted((RES / "pc_demo_outputs").iterdir()):
        j = json.loads((d / "results.json").read_text())
        j["folder"] = d.name
        runs[j["detected_arch"]] = j
    return runs


def raw_uart(arch):
    recs = [json.loads(l) for l in (RES / "verification_20261215_run2" / ("raw_uart_%s.jsonl" % arch)).read_text().splitlines()]
    groups = {}
    for r in recs:
        g = re.sub(r"_\d+", "", r["tag"])
        groups[g] = groups.get(g, 0) + 1
    rtt = sorted(r["rtt_ms"] for r in recs)
    return dict(n=len(recs), groups=groups,
                mismatch=sum(r["prediction"] != r["reference"] for r in recs),
                lat=sorted(set(r["latency_cycles"] for r in recs)),
                rtt_min=rtt[0], rtt_med=statistics.median(rtt), rtt_mean=statistics.mean(rtt),
                rtt_p95=rtt[int(0.95 * len(rtt))], rtt_max=rtt[-1],
                over5=sum(v > 5 for v in rtt))


def robustness(arch):
    return json.loads((RES / "verification_20261215_run2" / ("robustness_%s.json" % arch)).read_text())


def programmer_log(arch):
    t = (RES / "verification_20261215_run2" / ("program_%s.log" % arch)).read_text(errors="ignore")
    return dict(version=re.search(r"Version (.*)", t).group(1).strip(),
                jtag=re.search(r"JTAG ID code (0x[0-9A-Fa-f]+)", t).group(1),
                device=re.search(r"for device (\S+)", t).group(1),
                sof=re.search(r"Using programming file (\S+)", t).group(1),
                ok="Configuration succeeded" in t)


def board_package_metrics():
    j = json.loads((LAST / "data" / "de2i_150_quartus_metrics.json").read_text())
    return j["board_builds"]


def lockstep_info():
    rows, _ = sim_results()
    return {r["name"]: r for r in rows if r["name"].startswith("lockstep")}


def cosim_text():
    return (ROOT / "results" / "verification" / "cosim_pc_demo.txt").read_text()


def ml_data():
    """Written by model/standard/ml_report_data.py (re-training with scikit-learn, quantization analysis)."""
    return json.loads((ROOT / "results" / "model" / "standard" / "ml_report_data.json").read_text())
