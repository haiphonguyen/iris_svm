"""Zero-dependency English Tkinter GUI for PC <-> Terasic DE2i-150 / DE2-115 Iris SVM UART Demo.

Automatically measures and exports 6 publication-ready figures after every dataset run:
  1. fig1_confusion_matrix     (3x3 heatmap + Accuracy + Macro-F1 + RTL mismatches)
  2. fig2_latency_breakdown    (log-scale FPGA core vs PC CPU vs UART wire vs PC RTT)
  3. fig3_petal_classification (Petal Length vs Petal Width scatter with error markers)
  4. fig4_rtt_distribution     (per-sample PC<->FPGA RTT trace + p50/p95/mean stats)
  5. fig5_resource_utilization (Quartus 25.1std EP4CGX150DF31C7 hierarchy & sweep)
  6. fig6_power_and_efficiency (Quartus Power Analyzer mW + Energy/sample pJ + Fmax)
Exports 300-DPI PNG + SVG when matplotlib is available, and crisp standalone SVG
automatically using pure Python when running on a fresh Python 3 installation.
"""

from __future__ import annotations

import csv                       # Parse Iris CSV datasets
from datetime import datetime    # Timestamp output folders
import json                      # Load split/Quartus metrics and export JSON results
import math                      # Round-half-up quantization & log10 scaling
import os                        # Open output folder in Windows Explorer
from pathlib import Path         # Cross-platform relative path handling
import re                        # Parse Q4.12 weights/biases from Verilog header
import struct                    # Pack/unpack big-endian int16 UART payloads
import sys                       # Configure vendored pyserial import path
import threading                 # Keep Tkinter UI responsive during UART runs
import time                      # Measure PC round-trip latency & CPU baseline
import tkinter as tk             # Built-in GUI toolkit
from tkinter import filedialog, messagebox, scrolledtext, ttk

ROOT = Path(__file__).resolve().parent.parent            # Project root folder
BOARD_NAME = (
    (ROOT / "BOARD_NAME.txt").read_text(encoding="utf-8").strip()
    if (ROOT / "BOARD_NAME.txt").exists() else "DE2-115"
)                                                        # Active Terasic board name
VENDOR_DIR = Path(__file__).resolve().parent / "vendor"  # Vendored pure-Python pyserial
if VENDOR_DIR.exists() and str(VENDOR_DIR) not in sys.path:
    sys.path.insert(0, str(VENDOR_DIR))                  # Enable import serial without pip

CLASS_NAMES = ["Setosa", "Versicolor", "Virginica"]      # Fixed Iris class order
CLASS_COLORS = ["#2563EB", "#16A34A", "#9333EA"]         # Distinct accessible palette
DATA_W = 16                                              # Q4.12 signed feature/weight width
FRAC_W = 12                                              # Q4.12 fractional bit count
ACC_W = 36                                               # Q4.12 accumulator bit width


def saturate_signed(val: int, bits: int) -> int:
    """Clamp integer value to signed two's-complement bit width."""
    lo = -(1 << (bits - 1))                              # Signed minimum value
    hi = (1 << (bits - 1)) - 1                           # Signed maximum value
    if val < lo:
        return lo                                        # Clamp negative underflow
    if val > hi:
        return hi                                        # Clamp positive overflow
    return val                                           # Value within valid range


def quantize_q4_12(val: float) -> int:
    """Quantize real float feature to signed 16-bit Q4.12 (round-half-up)."""
    scaled = math.floor(float(val) * (1 << FRAC_W) + 0.5)  # Scale and round-half-up
    return saturate_signed(int(scaled), DATA_W)            # Clamp to 16-bit signed


def parse_twos_hex(hex_str: str, bits: int) -> int:
    """Convert unsigned Verilog hex literal string into signed Python integer."""
    raw = int(hex_str, 16)                               # Parse hexadecimal magnitude
    if raw >= (1 << (bits - 1)):                         # Check MSB sign bit
        raw -= 1 << bits                                 # Convert two's-complement negative
    return raw


def load_rtl_q4_12_model(vh_path: Path) -> tuple[list[list[int]], list[int]]:
    """Parse exact folded Q4.12 weights W{k}_{i} and biases B{k} from Verilog .vh."""
    text = vh_path.read_text(encoding="utf-8")           # Read generated Verilog header
    w_q = [[0] * 4 for _ in range(3)]                    # 3 classes x 4 features matrix
    b_q = [0] * 3                                        # 3 class biases
    w_pat = re.compile(r"W(\d)_(\d)\s*=\s*16'sh([0-9a-fA-F]+);")  # Weight regex
    b_pat = re.compile(r"B(\d)\s*=\s*36'sh([0-9a-fA-F]+);")       # Bias regex
    for m in w_pat.finditer(text):
        k, i, hx = int(m.group(1)), int(m.group(2)), m.group(3)
        w_q[k][i] = parse_twos_hex(hx, DATA_W)           # Store signed 16-bit weight
    for m in b_pat.finditer(text):
        k, hx = int(m.group(1)), m.group(2)
        b_q[k] = parse_twos_hex(hx, ACC_W)               # Store signed 36-bit bias
    return w_q, b_q


def load_quartus_metrics() -> dict | None:
    """Load verified EP4CGX150DF31C7 Quartus 25.1std resource & power metrics if bundled."""
    for cand in (ROOT / "data" / "de2i_150_quartus_metrics.json", ROOT / "reports" / "de2i_150_full_metrics.json"):
        if cand.exists():
            try:
                return json.loads(cand.read_text(encoding="utf-8"))
            except Exception:
                return None
    return None


def predict_q4_12_ref(x_q: list[int], w_q: list[list[int]], b_q: list[int]) -> int:
    """Bit-accurate Q4.12 integer inference matching iris_svm_parallel/shared4 RTL."""
    scores: list[int] = []                               # Accumulator scores per class
    for k in range(3):
        acc = b_q[k]                                     # Initialize accumulator with bias
        for i in range(4):
            acc += x_q[i] * w_q[k][i]                    # Accumulate exact integer product
        scores.append(saturate_signed(acc, ACC_W))       # Clamp to 36-bit accumulator
    if scores[0] >= scores[1] and scores[0] >= scores[2]:
        return 0                                         # Class 0 wins (ties pick lowest)
    if scores[1] >= scores[2]:
        return 1                                         # Class 1 wins (1-vs-2 tie picks 1)
    return 2                                             # Otherwise class 2 wins


def benchmark_pc_python_cpu(w_q: list[list[int]], b_q: list[int], sample: list[float]) -> float:
    """Benchmark single-sample folded float64 SVM inference in Python on this PC (us)."""
    wf = [[v / float(1 << FRAC_W) for v in row] for row in w_q]       # Float weights
    bf = [v / float(1 << (2 * FRAC_W)) for v in b_q]                  # Float biases
    x0, x1, x2, x3 = sample[0], sample[1], sample[2], sample[3]
    n_iter = 3000                                        # Fast deterministic benchmark
    t0 = time.perf_counter()
    for _ in range(n_iter):
        s0 = bf[0] + wf[0][0]*x0 + wf[0][1]*x1 + wf[0][2]*x2 + wf[0][3]*x3
        s1 = bf[1] + wf[1][0]*x0 + wf[1][1]*x1 + wf[1][2]*x2 + wf[1][3]*x3
        s2 = bf[2] + wf[2][0]*x0 + wf[2][1]*x1 + wf[2][2]*x2 + wf[2][3]*x3
        _ = 0 if (s0 >= s1 and s0 >= s2) else (1 if s1 >= s2 else 2)
    t1 = time.perf_counter()
    return (t1 - t0) / n_iter * 1e6                      # Microseconds per single sample


def compute_classification_metrics(cm: list[list[int]]) -> dict:
    """Compute per-class Precision, Recall, F1-score, and Macro-F1 from 3x3 confusion matrix."""
    per_class: list[dict] = []
    for k, name in enumerate(CLASS_NAMES):
        tp = cm[k][k]                                    # True positives
        fp = sum(cm[r][k] for r in range(3) if r != k)   # False positives
        fn = sum(cm[k][c] for c in range(3) if c != k)   # False negatives
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2.0 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        per_class.append({
            "class_name": name,
            "support": tp + fn,
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1": round(f1, 4),
        })
    macro_f1 = sum(c["f1"] for c in per_class) / 3.0     # Unweighted macro-average F1
    return {"per_class": per_class, "macro_f1": round(macro_f1, 4)}


def compute_rtt_stats(rtts_ms: list[float]) -> dict:
    """Compute min, mean, median (p50), p95, p99, max RTT (ms) and effective throughput."""
    if not rtts_ms:
        return {"min_ms": 0.0, "mean_ms": 0.0, "p50_ms": 0.0, "p95_ms": 0.0, "p99_ms": 0.0, "max_ms": 0.0, "eff_sps": 0.0}
    s = sorted(rtts_ms)
    n = len(s)

    def pct(p: float) -> float:
        idx = min(n - 1, max(0, int(math.ceil(p / 100.0 * n)) - 1))
        return s[idx]

    mean_v = sum(s) / n
    return {
        "min_ms": round(s[0], 4),
        "mean_ms": round(mean_v, 4),
        "p50_ms": round(pct(50.0), 4),
        "p95_ms": round(pct(95.0), 4),
        "p99_ms": round(pct(99.0), 4),
        "max_ms": round(s[-1], 4),
        "eff_sps": round(1000.0 / mean_v, 1) if mean_v > 0 else 0.0,
    }


def encode_request_frame(x_q: list[int]) -> bytes:
    """Encode 4 Q4.12 features into 10-byte UART request [0xAA, 8B, XOR]."""
    payload = struct.pack(">hhhh", *[int(v) for v in x_q])
    chk = 0
    for b in payload:
        chk ^= b
    return bytes([0xAA]) + payload + bytes([chk])


def decode_response_frame(frame: bytes) -> tuple[int, int]:
    """Decode 4-byte FPGA response [0x55, class, latency_cycles, XOR]."""
    if len(frame) != 4:
        raise ValueError(f"Expected 4 bytes, received {len(frame)}")
    hdr, pred, lat, chk = frame[0], frame[1], frame[2], frame[3]
    if hdr != 0x55:
        raise ValueError(f"Invalid header 0x{hdr:02X} (expected 0x55)")
    if (pred ^ lat) != chk:
        raise ValueError(f"Response checksum mismatch 0x{chk:02X}")
    if pred not in (0, 1, 2):
        raise ValueError(f"Invalid predicted class {pred}")
    return pred, lat


def load_csv_dataset(csv_path: Path) -> list[tuple[list[float], int | None]]:
    """Load Iris features (4 floats) and optional integer label (0/1/2) from CSV."""
    rows: list[tuple[list[float], int | None]] = []
    name_to_id = {
        "setosa": 0, "iris-setosa": 0,
        "versicolor": 1, "iris-versicolor": 1,
        "virginica": 2, "iris-virginica": 2,
    }
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        sample_text = f.read(1024)
        f.seek(0)
        has_header = any(ch.isalpha() for ch in sample_text.splitlines()[0]) if sample_text else False
        reader = csv.reader(f)
        header = next(reader) if has_header else []
        col_map = {h.strip().lower(): idx for idx, h in enumerate(header)}
        for line in reader:
            if not line or len(line) < 4:
                continue
            if {"sepal_length", "sepal_width", "petal_length", "petal_width"}.issubset(col_map):
                feats = [
                    float(line[col_map["sepal_length"]]),
                    float(line[col_map["sepal_width"]]),
                    float(line[col_map["petal_length"]]),
                    float(line[col_map["petal_width"]]),
                ]
                lbl_raw = line[col_map["label"]].strip() if "label" in col_map else ""
            else:
                feats = [float(line[0]), float(line[1]), float(line[2]), float(line[3])]
                lbl_raw = line[4].strip() if len(line) >= 5 else ""
            label: int | None = None
            if lbl_raw:
                label = name_to_id[lbl_raw.lower()] if lbl_raw.lower() in name_to_id else int(lbl_raw)
            rows.append((feats, label))
    if not rows:
        raise ValueError("CSV file contains no valid 4-feature Iris rows.")
    return rows


# ----------------------------------------------------------------------------
# Publication-Quality Figure Exporters (Pure-Python SVG + 300-DPI PNG)
# ----------------------------------------------------------------------------
def _esc(text: str) -> str:
    """Escape XML special characters for SVG text elements."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _write_confusion_matrix_svg(out_path: Path, cm: list[list[int]], title: str, acc_str: str, pred_axis_label: str) -> None:
    """Render a 3x3 confusion matrix heatmap as a standalone vector SVG."""
    w, h, cell, x0, y0 = 600, 465, 92, 180, 118
    max_v = max(1, max(v for row in cm for v in row))
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" fill="#FFFFFF"/>',
        f'<text x="{w//2}" y="34" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="15.5" font-weight="700" fill="#0F172A">{_esc(title)}</text>',
        f'<text x="{w//2}" y="58" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="12.5" fill="#475569">{_esc(acc_str)}</text>',
        f'<text x="{x0 + 1.5*cell}" y="{y0 - 24}" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="12.5" font-weight="600" fill="#1E293B">{_esc(pred_axis_label)}</text>',
        f'<text x="42" y="{y0 + 1.5*cell}" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="12.5" font-weight="600" fill="#1E293B" transform="rotate(-90 42 {y0 + 1.5*cell})">True Class</text>',
    ]
    for idx, name in enumerate(CLASS_NAMES):
        cx = x0 + idx * cell + cell / 2
        cy = y0 + idx * cell + cell / 2 + 5
        parts.append(f'<text x="{cx}" y="{y0 - 8}" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="12" fill="#334155">{name}</text>')
        parts.append(f'<text x="{x0 - 12}" y="{cy}" text-anchor="end" font-family="Segoe UI, Arial, sans-serif" font-size="12" fill="#334155">{name}</text>')
    for r in range(3):
        for c in range(3):
            v = cm[r][c]
            ratio = v / max_v
            fill = f"rgb({int(241 - ratio * 204)},{int(245 - ratio * 146)},{int(249 - ratio * 14)})"
            txt_col = "#FFFFFF" if ratio > 0.55 else "#0F172A"
            rx, ry = x0 + c * cell, y0 + r * cell
            parts.append(f'<rect x="{rx}" y="{ry}" width="{cell}" height="{cell}" fill="{fill}" stroke="#CBD5E1" stroke-width="1.5"/>')
            parts.append(f'<text x="{rx + cell/2}" y="{ry + cell/2 + 8}" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="24" font-weight="700" fill="{txt_col}">{v}</text>')
    parts.append("</svg>")
    out_path.write_text("\n".join(parts), encoding="utf-8")


def _write_latency_svg(out_path: Path, core_us: float, cpu_us: float, wire_us: float, rtt_us: float, mode_desc: str, core_cyc: float, is_offline: bool) -> None:
    """Render log-scale bar chart comparing FPGA core, PC CPU, UART wire, and PC RTT."""
    w, h, x_left, x_right = 780, 410, 245, 655
    bar_w_max = x_right - x_left
    core_lbl = f"FPGA Core (Sim {core_cyc:.1f} cyc)" if is_offline else f"FPGA On-Chip ({core_cyc:.1f} cyc)"
    rtt_lbl = "In-Memory Call (Offline)" if is_offline else "Measured PC Round-Trip"
    items = [
        (core_lbl, max(core_us, 1e-3), f"{core_us*1000:.1f} ns", "#16A34A"),
        ("PC Python CPU (Folded)", max(cpu_us, 1e-3), f"{cpu_us:.2f} us", "#F59E0B"),
        ("UART 14B Wire (115200 bps)", max(wire_us, 1e-3), f"{wire_us/1000:.3f} ms", "#2563EB"),
        (rtt_lbl, max(rtt_us, 1e-3), f"{rtt_us/1000:.3f} ms", "#EA580C"),
    ]
    lo_exp, hi_exp = -2.0, max(4.0, math.ceil(math.log10(max(it[1] for it in items)) + 0.5))
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" fill="#FFFFFF"/>',
        f'<text x="{w//2}" y="32" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="17" font-weight="700" fill="#0F172A">Compute vs. UART Communication Latency (Log Scale)</text>',
        f'<text x="{w//2}" y="54" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="12" fill="#475569">Mode: {_esc(mode_desc)}</text>',
    ]
    for exp in range(int(lo_exp), int(hi_exp) + 1):
        gx = x_left + ((exp - lo_exp) / (hi_exp - lo_exp)) * bar_w_max
        lbl = f"{10**exp:g} us" if exp < 3 else f"{10**(exp-3):g} ms"
        parts.append(f'<line x1="{gx:.1f}" y1="76" x2="{gx:.1f}" y2="342" stroke="#E2E8F0" stroke-width="1"/>')
        parts.append(f'<text x="{gx:.1f}" y="362" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="11" fill="#64748B">{lbl}</text>')
    parts.append(f'<line x1="{x_left}" y1="76" x2="{x_left}" y2="342" stroke="#94A3B8" stroke-width="1.5"/>')
    parts.append(f'<line x1="{x_left}" y1="342" x2="{x_right}" y2="342" stroke="#94A3B8" stroke-width="1.5"/>')
    for i, (label, val_us, val_txt, color) in enumerate(items):
        by = 92 + i * 62
        exp_v = max(lo_exp, math.log10(val_us))
        bw = max(6.0, ((exp_v - lo_exp) / (hi_exp - lo_exp)) * bar_w_max)
        parts.append(f'<text x="{x_left - 12}" y="{by + 21}" text-anchor="end" font-family="Segoe UI, Arial, sans-serif" font-size="12" font-weight="600" fill="#1E293B">{_esc(label)}</text>')
        parts.append(f'<rect x="{x_left}" y="{by}" width="{bw:.1f}" height="32" rx="4" fill="{color}"/>')
        parts.append(f'<text x="{x_left + bw + 10:.1f}" y="{by + 21}" font-family="Segoe UI, Arial, sans-serif" font-size="12" font-weight="700" fill="#0F172A">{_esc(val_txt)}</text>')
    parts.append(f'<text x="{w//2}" y="392" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="12" fill="#475569">Time (logarithmic scale)</text>')
    parts.append("</svg>")
    out_path.write_text("\n".join(parts), encoding="utf-8")


def _write_scatter_svg(out_path: Path, records: list[dict], title: str) -> None:
    """Render Petal Length vs Petal Width scatter plot highlighting predictions."""
    w, h, x_l, x_r, y_t, y_b = 720, 480, 80, 680, 75, 395
    pls = [r["features"][2] for r in records]
    pws = [r["features"][3] for r in records]
    x_min, x_max = min(0.5, min(pls) - 0.3), max(7.2, max(pls) + 0.3)
    y_min, y_max = min(0.0, min(pws) - 0.2), max(2.7, max(pws) + 0.2)

    def sx(val: float) -> float:
        return x_l + ((val - x_min) / (x_max - x_min)) * (x_r - x_l)

    def sy(val: float) -> float:
        return y_b - ((val - y_min) / (y_max - y_min)) * (y_b - y_t)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" fill="#FFFFFF"/>',
        f'<text x="{w//2}" y="34" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="16" font-weight="700" fill="#0F172A">{_esc(title)}</text>',
        f'<text x="{w//2}" y="55" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="12" fill="#475569">Color = Predicted Class | Red X = Misclassified vs Ground Truth</text>',
        f'<rect x="{x_l}" y="{y_t}" width="{x_r - x_l}" height="{y_b - y_t}" fill="#F8FAFC" stroke="#94A3B8" stroke-width="1.2"/>',
    ]
    for tick in [1, 2, 3, 4, 5, 6, 7]:
        if x_min <= tick <= x_max:
            gx = sx(float(tick))
            parts.append(f'<line x1="{gx:.1f}" y1="{y_t}" x2="{gx:.1f}" y2="{y_b}" stroke="#E2E8F0" stroke-width="1"/>')
            parts.append(f'<text x="{gx:.1f}" y="{y_b + 20}" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="11" fill="#475569">{tick}.0</text>')
    for tick in [0.0, 0.5, 1.0, 1.5, 2.0, 2.5]:
        if y_min <= tick <= y_max:
            gy = sy(tick)
            parts.append(f'<line x1="{x_l}" y1="{gy:.1f}" x2="{x_r}" y2="{gy:.1f}" stroke="#E2E8F0" stroke-width="1"/>')
            parts.append(f'<text x="{x_l - 10}" y="{gy + 4:.1f}" text-anchor="end" font-family="Segoe UI, Arial, sans-serif" font-size="11" fill="#475569">{tick:.1f}</text>')
    for r in records:
        px, py = sx(r["features"][2]), sy(r["features"][3])
        pred, y_true = r["fpga_pred"], r["true_label"]
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5.5" fill="{CLASS_COLORS[pred]}" fill-opacity="0.82" stroke="#FFFFFF" stroke-width="1"/>')
        if y_true is not None and y_true != pred:
            parts.append(f'<line x1="{px-6:.1f}" y1="{py-6:.1f}" x2="{px+6:.1f}" y2="{py+6:.1f}" stroke="#DC2626" stroke-width="2.2"/>')
            parts.append(f'<line x1="{px-6:.1f}" y1="{py+6:.1f}" x2="{px+6:.1f}" y2="{py-6:.1f}" stroke="#DC2626" stroke-width="2.2"/>')
    parts.append(f'<text x="{(x_l+x_r)//2}" y="{y_b + 44}" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="13" font-weight="600" fill="#1E293B">Petal Length (cm)</text>')
    parts.append(f'<text x="26" y="{(y_t+y_b)//2}" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="13" font-weight="600" fill="#1E293B" transform="rotate(-90 26 {(y_t+y_b)//2})">Petal Width (cm)</text>')
    lx = 130
    for i, name in enumerate(CLASS_NAMES):
        parts.append(f'<circle cx="{lx}" cy="462" r="5.5" fill="{CLASS_COLORS[i]}"/>')
        parts.append(f'<text x="{lx + 12}" y="466" font-family="Segoe UI, Arial, sans-serif" font-size="12" fill="#1E293B">{name} ({i})</text>')
        lx += 135
    parts.append(f'<line x1="{lx-5}" y1="457" x2="{lx+5}" y2="467" stroke="#DC2626" stroke-width="2.2"/>')
    parts.append(f'<line x1="{lx-5}" y1="467" x2="{lx+5}" y2="457" stroke="#DC2626" stroke-width="2.2"/>')
    parts.append(f'<text x="{lx + 12}" y="466" font-family="Segoe UI, Arial, sans-serif" font-size="12" fill="#DC2626">Misclassified</text>')
    parts.append("</svg>")
    out_path.write_text("\n".join(parts), encoding="utf-8")


def _write_rtt_trace_svg(out_path: Path, rtts_ms: list[float], stats: dict, title: str) -> None:
    """Render per-sample PC<->FPGA RTT trace with mean and p95 markers as SVG."""
    w, h, x_l, x_r, y_t, y_b = 760, 380, 75, 725, 70, 315
    ymax = max(0.01, max(rtts_ms) * 1.15)
    n = max(1, len(rtts_ms))
    pts = []
    for i, v in enumerate(rtts_ms):
        px = x_l + (i / max(1, n - 1)) * (x_r - x_l)
        py = y_b - (v / ymax) * (y_b - y_t)
        pts.append(f"{px:.1f},{py:.1f}")
    y_mean = y_b - (stats["mean_ms"] / ymax) * (y_b - y_t)
    y_p95 = y_b - (stats["p95_ms"] / ymax) * (y_b - y_t)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" fill="#FFFFFF"/>',
        f'<text x="{w//2}" y="30" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="16" font-weight="700" fill="#0F172A">{_esc(title)}</text>',
        f'<text x="{w//2}" y="50" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="11.5" fill="#475569">Min={stats["min_ms"]:.3f} ms | Median(p50)={stats["p50_ms"]:.3f} ms | Mean={stats["mean_ms"]:.3f} ms | p95={stats["p95_ms"]:.3f} ms | Max={stats["max_ms"]:.3f} ms</text>',
        f'<rect x="{x_l}" y="{y_t}" width="{x_r - x_l}" height="{y_b - y_t}" fill="#F8FAFC" stroke="#94A3B8" stroke-width="1.2"/>',
        f'<polyline fill="none" stroke="#2563EB" stroke-width="1.8" points="{" ".join(pts)}"/>',
        f'<line x1="{x_l}" y1="{y_mean:.1f}" x2="{x_r}" y2="{y_mean:.1f}" stroke="#16A34A" stroke-width="1.5" stroke-dasharray="6,4"/>',
        f'<line x1="{x_l}" y1="{y_p95:.1f}" x2="{x_r}" y2="{y_p95:.1f}" stroke="#DC2626" stroke-width="1.5" stroke-dasharray="4,4"/>',
        f'<text x="{(x_l+x_r)//2}" y="352" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="12" font-weight="600" fill="#1E293B">Transaction Index (1..{n})</text>',
        f'<text x="22" y="{(y_t+y_b)//2}" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="12" font-weight="600" fill="#1E293B" transform="rotate(-90 22 {(y_t+y_b)//2})">PC Round-Trip Time (ms)</text>',
        '</svg>',
    ]
    out_path.write_text("\n".join(parts), encoding="utf-8")


def export_figures(out_dir: Path, payload: dict, qmetrics: dict | None) -> list[Path]:
    """Export up to 6 evaluation, resource, and power figures (SVG + 300-DPI PNG)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []
    cm = payload["confusion_matrix"]
    labeled = payload["labeled_total"]
    is_offline = payload["mode_desc"].startswith("Offline")
    src_tag = "Offline Q4.12 Simulation" if is_offline else f"{BOARD_NAME} Hardware"
    pred_axis_lbl = "Simulated Predicted Class (Offline Q4.12)" if is_offline else f"{BOARD_NAME} FPGA Predicted Class"
    macro_f1 = payload["classification_metrics"]["macro_f1"]
    acc_str = (
        f"Accuracy: {payload['accuracy_pct']:.2f}% ({payload['labeled_correct']}/{labeled}) | "
        f"Macro-F1: {macro_f1:.4f} | RTL Mismatches: {payload['rtl_mismatches']}"
        if labeled > 0 else f"Unlabeled dataset ({payload['total_samples']} samples) | RTL Mismatches: {payload['rtl_mismatches']}"
    )

    # Always write pure-Python SVG figures 1..4
    if labeled > 0:
        p1 = out_dir / "fig1_confusion_matrix.svg"
        _write_confusion_matrix_svg(p1, cm, f"{src_tag} — Confusion Matrix ({payload['dataset_label']})", acc_str, pred_axis_lbl)
        created.append(p1)
    p2 = out_dir / "fig2_latency_breakdown.svg"
    _write_latency_svg(
        p2,
        core_us=payload["mean_core_latency_ns"] / 1000.0,
        cpu_us=payload["pc_python_cpu_single_us"],
        wire_us=payload["uart_wire_time_ms"] * 1000.0,
        rtt_us=payload["rtt_stats"]["mean_ms"] * 1000.0,
        mode_desc=payload["mode_desc"],
        core_cyc=payload["mean_core_latency_cycles"],
        is_offline=is_offline,
    )
    created.append(p2)
    p3 = out_dir / "fig3_petal_classification.svg"
    _write_scatter_svg(p3, payload["samples"], f"{src_tag} — Iris Classification ({payload['dataset_label']})")
    created.append(p3)
    p4 = out_dir / "fig4_rtt_distribution.svg"
    _write_rtt_trace_svg(p4, [r["rtt_ms"] for r in payload["samples"]], payload["rtt_stats"], f"{src_tag} — Per-Sample Round-Trip Time ({payload['dataset_label']})")
    created.append(p4)

    # Render high-resolution 300-DPI PNG (+ SVG for figs 5-6) when matplotlib is available
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        # Fig 1: Confusion Matrix PNG
        if labeled > 0:
            fig, ax = plt.subplots(figsize=(6.0, 4.9))
            ax.imshow(cm, cmap="Blues")
            ax.set_xticks(range(3), CLASS_NAMES)
            ax.set_yticks(range(3), CLASS_NAMES)
            ax.set_xlabel(pred_axis_lbl, fontweight="bold")
            ax.set_ylabel("True Class", fontweight="bold")
            ax.set_title(f"{src_tag} Confusion Matrix — {payload['dataset_label']}\n{acc_str}", fontsize=9.8, fontweight="bold", pad=10)
            vmax = max(1, max(v for row in cm for v in row))
            for r in range(3):
                for c in range(3):
                    ax.text(c, r, str(cm[r][c]), ha="center", va="center", fontsize=14, fontweight="bold",
                            color="white" if cm[r][c] > vmax * 0.55 else "#0F172A")
            fig.tight_layout()
            png1 = out_dir / "fig1_confusion_matrix.png"
            fig.savefig(png1, dpi=300, bbox_inches="tight", pad_inches=0.18)
            plt.close(fig)
            created.append(png1)

        # Fig 2: Compute vs Communication Latency Breakdown PNG
        fig, ax = plt.subplots(figsize=(7.8, 4.3))
        core_bar_lbl = (
            f"FPGA Core (Simulated)\n({payload['mean_core_latency_cycles']:.1f} cyc @ 50 MHz)"
            if is_offline else
            f"FPGA On-Chip Core\n({payload['mean_core_latency_cycles']:.1f} cyc @ 50 MHz)"
        )
        rtt_bar_lbl = "In-Memory Call\n(Offline — No Cable)" if is_offline else "Measured PC\nRound-Trip (UART)"
        labels = [core_bar_lbl, "PC Python CPU\n(Folded Float64)", "UART 14B Wire\n(115200 bps, Theory)", rtt_bar_lbl]
        vals = [
            max(payload["mean_core_latency_ns"] / 1000.0, 1e-3),
            max(payload["pc_python_cpu_single_us"], 1e-3),
            max(payload["uart_wire_time_ms"] * 1000.0, 1e-3),
            max(payload["rtt_stats"]["mean_ms"] * 1000.0, 1e-3),
        ]
        bars = ax.barh(labels, vals, color=["#16A34A", "#F59E0B", "#2563EB", "#EA580C"])
        ax.set_xscale("log")
        ax.invert_yaxis()
        ax.set_xlabel("Time (microseconds, log scale)", fontweight="bold")
        ax.set_title(f"FPGA Compute vs. CPU & UART Latency\nMode: {payload['mode_desc']}", fontsize=11, fontweight="bold", pad=10)
        ax.grid(axis="x", which="both", alpha=0.3)
        txts = [
            f"{payload['mean_core_latency_ns']:.1f} ns",
            f"{payload['pc_python_cpu_single_us']:.2f} us ({payload['cpu_speedup_vs_python']:.0f}x slower)",
            f"{payload['uart_wire_time_ms']:.3f} ms",
            f"{payload['rtt_stats']['mean_ms']:.3f} ms",
        ]
        for bar, txt in zip(bars, txts):
            ax.text(bar.get_width() * 1.18, bar.get_y() + bar.get_height() / 2, txt, va="center", fontweight="bold", fontsize=9)
        ax.set_xlim(right=max(vals) * 14.0)
        fig.tight_layout()
        png2 = out_dir / "fig2_latency_breakdown.png"
        fig.savefig(png2, dpi=300, bbox_inches="tight", pad_inches=0.18)
        plt.close(fig)
        created.append(png2)

        # Fig 3: Petal Space Classification PNG
        fig, ax = plt.subplots(figsize=(7.0, 4.8))
        for k, name in enumerate(CLASS_NAMES):
            pts = [r["features"] for r in payload["samples"] if r["fpga_pred"] == k]
            if pts:
                ax.scatter([p[2] for p in pts], [p[3] for p in pts], c=CLASS_COLORS[k], label=f"{name} ({k})", s=55, alpha=0.85, edgecolors="white")
        errs = [r["features"] for r in payload["samples"] if r["true_label"] is not None and r["true_label"] != r["fpga_pred"]]
        if errs:
            ax.scatter([p[2] for p in errs], [p[3] for p in errs], c="#DC2626", marker="x", s=95, linewidths=2.2, label="Misclassified")
        ax.set_xlabel("Petal Length (cm)", fontweight="bold")
        ax.set_ylabel("Petal Width (cm)", fontweight="bold")
        ax.set_title(f"{src_tag} — Iris Classification (Petal Feature Space)\n{payload['dataset_label']} ({payload['mode_desc']})", fontsize=10.2, fontweight="bold", pad=10)
        ax.grid(True, alpha=0.3)
        ax.legend(frameon=True)
        fig.tight_layout()
        png3 = out_dir / "fig3_petal_classification.png"
        fig.savefig(png3, dpi=300, bbox_inches="tight", pad_inches=0.18)
        plt.close(fig)
        created.append(png3)

        # Fig 4: Per-Sample RTT Trace & Distribution PNG
        rtts = [r["rtt_ms"] for r in payload["samples"]]
        st = payload["rtt_stats"]
        fig, ax = plt.subplots(figsize=(7.6, 3.8))
        ax.plot(range(1, len(rtts) + 1), rtts, color="#2563EB", linewidth=1.4, marker="o", markersize=2.5, label="Per-sample RTT")
        ax.axhline(st["mean_ms"], color="#16A34A", linestyle="--", linewidth=1.4, label=f"Mean = {st['mean_ms']:.3f} ms")
        ax.axhline(st["p95_ms"], color="#DC2626", linestyle=":", linewidth=1.5, label=f"p95 = {st['p95_ms']:.3f} ms")
        ax.set_xlabel("Sample Transaction Index", fontweight="bold")
        ax.set_ylabel("PC Round-Trip Time (ms)", fontweight="bold")
        ax.set_title(
            f"{src_tag} — UART Round-Trip Time Trace ({payload['dataset_label']})\n"
            f"Min={st['min_ms']:.3f} ms | p50={st['p50_ms']:.3f} ms | Max={st['max_ms']:.3f} ms | Effective={st['eff_sps']:.1f} samples/s",
            fontsize=9.8, fontweight="bold", pad=10,
        )
        ax.grid(True, alpha=0.3)
        ax.legend(loc="upper right", fontsize=8.5)
        fig.tight_layout()
        png4 = out_dir / "fig4_rtt_distribution.png"
        fig.savefig(png4, dpi=300, bbox_inches="tight", pad_inches=0.18)
        plt.close(fig)
        created.append(png4)

        # Figs 5 & 6: Verified EP4CGX150DF31C7 Quartus 25.1std Resource, Hierarchy & Power Figures
        if qmetrics and "board_builds" in qmetrics and "core_sweep" in qmetrics:
            bp = qmetrics["board_builds"]["board_de2i_150_gpio_uart_parallel_q4_12"]
            bs = qmetrics["board_builds"]["board_de2i_150_gpio_uart_shared4_q4_12"]
            active_arch = payload.get("detected_arch", "parallel")

            # Fig 5: Hierarchical LE Breakdown + Core Word-Length Sweep
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.3))
            cats = [
                ("svm_core", "SVM Core", "#2563EB"),
                ("top_control_glue", "Top + BIST FSM", "#64748B"),
                ("uart_rx_tx", "UART RX/TX", "#16A34A"),
                ("hex7seg", "7-Seg (HEX3..0)", "#F59E0B"),
            ]
            y_pos = [0, 1]
            albls = [
                f"{'[*] ' if active_arch == 'parallel' else ''}Parallel 12-MAC\n({bp['fit']['total_les']} LEs, 0 DSP, 2 M9K)",
                f"{'[*] ' if active_arch == 'shared4' else ''}Shared 4-MAC\n({bs['fit']['total_les']} LEs, 8 DSP, 2 M9K)",
            ]
            lefts = [0.0, 0.0]
            for key, lbl, col in cats:
                vals_h = [bp["hierarchy"][key]["les"], bs["hierarchy"][key]["les"]]
                ax1.barh(y_pos, vals_h, left=lefts, height=0.45, label=lbl, color=col)
                for i, v in enumerate(vals_h):
                    if v >= 95:
                        ax1.text(lefts[i] + v / 2, y_pos[i], f"{int(v)}", ha="center", va="center", color="white", fontweight="bold", fontsize=8.5)
                lefts = [lefts[i] + vals_h[i] for i in range(2)]
            ax1.set_yticks(y_pos, albls)
            ax1.invert_yaxis()
            ax1.set_xlabel("Logic Elements (LEs)", fontweight="bold")
            ax1.set_title("DE2i-150 Full-Board Hierarchy\n([*] = Active Core Detected via FPGA)", fontweight="bold", fontsize=10)
            ax1.grid(axis="x", alpha=0.3)
            ax1.legend(loc="lower right", fontsize=8)

            cs = qmetrics["core_sweep"]
            c_keys = ["core_parallel_q4_4", "core_parallel_q4_8", "core_parallel_q4_12",
                      "core_shared4_q4_4", "core_shared4_q4_8", "core_shared4_q4_12", "core_unfolded_q4_12"]
            c_lbls = ["Par\n8b", "Par\n12b", "Par\n16b", "Sh4\n8b", "Sh4\n12b", "Sh4\n16b", "Unf\n16b"]
            c_les = [cs[k]["fit"]["total_les"] for k in c_keys]
            c_dsp = [cs[k]["fit"]["embedded_mult_9bit"] for k in c_keys]
            xs = list(range(len(c_keys)))
            ax2_r = ax2.twinx()
            b_le = ax2.bar([i - 0.18 for i in xs], c_les, 0.36, color="#2563EB", label="Core LEs")
            ax2_r.bar([i + 0.18 for i in xs], c_dsp, 0.36, color="#EA580C", label="9-bit Multipliers")
            ax2.set_xticks(xs, c_lbls)
            ax2.set_ylabel("Logic Elements (LEs)", fontweight="bold", color="#2563EB")
            ax2_r.set_ylabel("9-bit Multipliers (DSP)", fontweight="bold", color="#EA580C")
            ax2_r.set_ylim(0, max(10, max(c_dsp) * 1.35))
            ax2.set_title("Core-Only Quantization Sweep\n(EP4CGX150DF31C7, Quartus 25.1std)", fontweight="bold", fontsize=10)
            ax2.grid(axis="y", alpha=0.3)
            for bar in b_le:
                ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 25, f"{int(bar.get_height())}", ha="center", va="bottom", fontsize=7.5)
            h1, l1 = ax2.get_legend_handles_labels()
            h2, l2 = ax2_r.get_legend_handles_labels()
            ax2.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=8)
            fig.tight_layout()
            for ext in ("png", "svg"):
                p5 = out_dir / f"fig5_resource_utilization.{ext}"
                fig.savefig(p5, dpi=300, bbox_inches="tight", pad_inches=0.18)
                created.append(p5)
            plt.close(fig)

            # Fig 6: Quartus Power Analyzer Breakdown + Energy per Sample + Multi-Corner Fmax
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.8, 4.2))
            x2 = [0, 1]
            al2 = ["Parallel 12-MAC\n(3 cyc, II=1)", "Shared 4-MAC\n(6 cyc, II=6)"]
            stat = [bp["power"]["core_static_mw"], bs["power"]["core_static_mw"]]
            io_p = [bp["power"]["io_thermal_mw"], bs["power"]["io_thermal_mw"]]
            dyn = [bp["power"]["core_dynamic_mw"], bs["power"]["core_dynamic_mw"]]
            ax1.bar(x2, stat, 0.45, color="#94A3B8", label="Core Static (mW)")
            ax1.bar(x2, io_p, 0.45, bottom=stat, color="#F59E0B", label="I/O Thermal (mW)")
            ax1.bar(x2, dyn, 0.45, bottom=[stat[i] + io_p[i] for i in range(2)], color="#2563EB", label="Core Dynamic (mW)")
            for i, b in enumerate((bp, bs)):
                tot = b["power"]["total_thermal_mw"]
                ax1.text(i, tot + 3, f"Total: {tot:.2f} mW\n(Dyn: {dyn[i]:.2f} mW)", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
            ax1.set_xticks(x2, al2)
            ax1.set_ylabel("Thermal Power (mW)", fontweight="bold")
            ax1.set_ylim(0, max(bp["power"]["total_thermal_mw"], bs["power"]["total_thermal_mw"]) * 1.25)
            ax1.set_title("Quartus Power Analyzer Breakdown\n(EP4CGX150DF31C7 @ 50 MHz)", fontweight="bold", fontsize=10)
            ax1.grid(axis="y", alpha=0.3)
            ax1.legend(loc="lower right", fontsize=8)

            e_pj = [bp["efficiency"]["dynamic_energy_per_sample_pj"], bs["efficiency"]["dynamic_energy_per_sample_pj"]]
            f85_b = [bp["timing"]["slow_85c_fmax_mhz"], bs["timing"]["slow_85c_fmax_mhz"]]
            f0_b = [bp["timing"]["slow_0c_fmax_mhz"], bs["timing"]["slow_0c_fmax_mhz"]]
            ax2_r = ax2.twinx()
            be = ax2.bar([i - 0.18 for i in x2], e_pj, 0.34, color="#16A34A", label="Dyn Energy / Sample (pJ)")
            bf = ax2_r.bar([i + 0.18 for i in x2], f85_b, 0.34, color="#0EA5E9", label="Fmax Slow 85C (MHz)")
            ax2_r.axhline(50.0, color="#DC2626", linestyle="--", linewidth=1.3, label="50 MHz Target")
            ax2.set_xticks(x2, al2)
            ax2.set_ylabel("Dynamic Energy / Sample (pJ)", fontweight="bold", color="#16A34A")
            ax2_r.set_ylabel("Fmax (MHz)", fontweight="bold", color="#0284C7")
            ax2.set_ylim(0, max(e_pj) * 1.32)
            ax2_r.set_ylim(0, max(f0_b) * 1.32)
            for bar, v in zip(be, e_pj):
                ax2.text(bar.get_x() + bar.get_width() / 2, v + max(e_pj) * 0.03, f"{v:.0f} pJ", ha="center", va="bottom", fontweight="bold", fontsize=8.5)
            for bar, v in zip(bf, f85_b):
                ax2_r.text(bar.get_x() + bar.get_width() / 2, v + 1.5, f"{v:.1f}\nMHz", ha="center", va="bottom", fontweight="bold", fontsize=8, color="#0369A1")
            ax2.set_title("Energy per Inference & Timing Closure\n(EP4CGX150DF31C7)", fontweight="bold", fontsize=10)
            ax2.grid(axis="y", alpha=0.3)
            h1, l1 = ax2.get_legend_handles_labels()
            h2, l2 = ax2_r.get_legend_handles_labels()
            ax2.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=7.8)
            fig.tight_layout()
            for ext in ("png", "svg"):
                p6 = out_dir / f"fig6_power_and_efficiency.{ext}"
                fig.savefig(p6, dpi=300, bbox_inches="tight", pad_inches=0.18)
                created.append(p6)
            plt.close(fig)
    except Exception:
        pass

    return created


class VirtualLink:
    """Offline in-memory virtual UART link for testing the GUI without hardware."""

    def __init__(self, w_q: list[list[int]], b_q: list[int], arch: str) -> None:
        self.w_q = w_q
        self.b_q = b_q
        self.lat = 3 if arch == "parallel" else 6

    def exchange(self, req: bytes) -> bytes:
        x_q = list(struct.unpack(">hhhh", req[1:9]))
        pred = predict_q4_12_ref(x_q, self.w_q, self.b_q)
        return bytes([0x55, pred, self.lat, pred ^ self.lat])

    def close(self) -> None:
        pass


class SerialLink:
    """Real UART serial link to Terasic DE2i-150 / DE2-115 at 115200 8N1."""

    def __init__(self, port: str, baud: int = 115200, timeout: float = 1.0) -> None:
        import serial

        self.ser = serial.Serial(port=port, baudrate=baud, bytesize=8, parity="N", stopbits=1, timeout=timeout)
        self.ser.reset_input_buffer()
        self.ser.reset_output_buffer()

    def exchange(self, req: bytes) -> bytes:
        self.ser.write(req)
        self.ser.flush()
        resp = self.ser.read(4)
        if len(resp) != 4:
            raise TimeoutError(
                f"Timeout: received {len(resp)}/4 bytes from {BOARD_NAME}. "
                "Verify SW[4]=0, SW[0]=0 (UART mode), .sof is programmed, and TX/RX/GND wiring is correct."
            )
        return resp

    def close(self) -> None:
        self.ser.close()


def list_com_ports() -> list[str]:
    """Enumerate available serial COM ports using vendored pyserial."""
    try:
        from serial.tools import list_ports

        return [f"{p.device} - {p.description}" for p in list_ports.comports()]
    except Exception:
        return []


class IrisFpgaGuiApp:
    """Main English Tkinter GUI application for DE2i-150 / DE2-115 Iris SVM UART Demo."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(f"Terasic {BOARD_NAME} Iris SVM — PC <-> FPGA UART Demo & Telemetry (115200 8N1)")
        self.root.geometry("980x760")
        self.root.minsize(880, 660)

        self.w_q, self.b_q = load_rtl_q4_12_model(ROOT / "rtl" / "generated" / "coeffs_folded_q4_12.vh")
        self.qmetrics = load_quartus_metrics()           # Verified Quartus 25.1std resource & power metrics
        self.default_csv = ROOT / "data" / "iris.csv"
        self.split_json = ROOT / "data" / "split_indices.json"
        self.test_indices: list[int] = json.loads(self.split_json.read_text(encoding="utf-8"))["test_indices"]
        self.active_csv: Path = self.default_csv
        self.last_output_dir: Path | None = None
        self.running = False

        self._build_ui()
        self._refresh_ports()

    def _build_ui(self) -> None:
        pad = {"padx": 8, "pady": 5}

        # --- Section 1: Hardware / Offline Link ---
        conn_lf = ttk.LabelFrame(self.root, text=f"1. {BOARD_NAME} Connection (UART 115200 8N1 — Set Board SW[4] = 0, SW[0] = 0)")
        conn_lf.pack(fill="x", **pad)

        self.mode_var = tk.StringVar(value="serial")
        row1 = ttk.Frame(conn_lf)
        row1.pack(fill="x", padx=6, pady=4)
        ttk.Radiobutton(row1, text=f"Real {BOARD_NAME} Board (COM Port):", variable=self.mode_var, value="serial").pack(side="left")
        self.port_var = tk.StringVar()
        self.port_combo = ttk.Combobox(row1, textvariable=self.port_var, width=44, state="readonly")
        self.port_combo.pack(side="left", padx=6)
        ttk.Button(row1, text="Refresh COM Ports", command=self._refresh_ports).pack(side="left", padx=4)

        row2 = ttk.Frame(conn_lf)
        row2.pack(fill="x", padx=6, pady=4)
        ttk.Radiobutton(row2, text=f"Offline Simulation (Virtual {BOARD_NAME}, No Cable Required):", variable=self.mode_var, value="offline").pack(side="left")
        self.arch_var = tk.StringVar(value="parallel")
        ttk.Combobox(row2, textvariable=self.arch_var, values=["parallel", "shared4"], width=12, state="readonly").pack(side="left", padx=6)

        # --- Section 2: Dataset Evaluation & Auto Figure Export ---
        ds_lf = ttk.LabelFrame(self.root, text="2. Automated Dataset Evaluation, Resource/Power Telemetry & 6-Figure Export")
        ds_lf.pack(fill="x", **pad)

        ds_info = ttk.Frame(ds_lf)
        ds_info.pack(fill="x", padx=6, pady=3)
        self.csv_label = ttk.Label(ds_info, text=f"Loaded Dataset: {self.default_csv.name} (150 UCI Iris samples, 30 held-out test samples)")
        self.csv_label.pack(side="left")

        btn_row = ttk.Frame(ds_lf)
        btn_row.pack(fill="x", padx=6, pady=5)
        self.btn_test30 = ttk.Button(btn_row, text="Run Held-Out Test Set (30 Samples)", command=lambda: self._start_dataset_run("test"))
        self.btn_test30.pack(side="left", padx=4)
        self.btn_all150 = ttk.Button(btn_row, text="Run Full Iris Dataset (150 Samples)", command=lambda: self._start_dataset_run("all"))
        self.btn_all150.pack(side="left", padx=4)
        self.btn_custom = ttk.Button(btn_row, text="Import Custom CSV...", command=self._choose_custom_csv)
        self.btn_custom.pack(side="left", padx=4)
        self.btn_open_out = ttk.Button(btn_row, text="Open Exported Figures Folder", command=self._open_output_dir, state="disabled")
        self.btn_open_out.pack(side="right", padx=4)

        prog_row = ttk.Frame(ds_lf)
        prog_row.pack(fill="x", padx=6, pady=4)
        self.progress = ttk.Progressbar(prog_row, mode="determinate")
        self.progress.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.status_var = tk.StringVar(value="Ready. Exports 6 figures + full telemetry after each run.")
        ttk.Label(prog_row, textvariable=self.status_var, width=52).pack(side="right")

        # --- Section 3: Evaluation Summary & Per-Sample Log ---
        res_lf = ttk.LabelFrame(self.root, text="3. Evaluation Summary, Precision/Recall/F1, RTT Stats, FPGA Resource/Power & Sample Log")
        res_lf.pack(fill="both", expand=True, **pad)
        self.log_box = scrolledtext.ScrolledText(res_lf, font=("Consolas", 9.5), wrap="none")
        self.log_box.pack(fill="both", expand=True, padx=6, pady=6)

        # --- Section 4: Optional Single-Sample Inference ---
        sgl_lf = ttk.LabelFrame(self.root, text="4. Quick Single-Sample Inference (Optional — For Live Q&A)")
        sgl_lf.pack(fill="x", **pad)
        sgl_row = ttk.Frame(sgl_lf)
        sgl_row.pack(fill="x", padx=6, pady=5)
        defaults = [("Sepal L:", "5.1"), ("Sepal W:", "3.5"), ("Petal L:", "1.4"), ("Petal W:", "0.2")]
        self.single_vars: list[tk.StringVar] = []
        for lbl, val in defaults:
            ttk.Label(sgl_row, text=lbl).pack(side="left", padx=(6, 2))
            v = tk.StringVar(value=val)
            self.single_vars.append(v)
            ttk.Entry(sgl_row, textvariable=v, width=7).pack(side="left", padx=(0, 6))
        self.btn_single = ttk.Button(sgl_row, text="Send 1 Sample", command=self._run_single_sample)
        self.btn_single.pack(side="left", padx=8)

    def _refresh_ports(self) -> None:
        ports = list_com_ports()
        self.port_combo["values"] = ports
        if ports:
            self.port_var.set(ports[0])
            self.mode_var.set("serial")
        else:
            self.port_var.set("(No COM ports detected)")
            self.mode_var.set("offline")

    def _open_link(self) -> tuple[VirtualLink | SerialLink, str]:
        if self.mode_var.get() == "offline":
            arch = self.arch_var.get()
            return VirtualLink(self.w_q, self.b_q, arch), f"Offline Virtual ({arch})"
        sel = self.port_var.get().strip()
        if not sel or sel.startswith("("):
            raise RuntimeError("No COM port selected. Connect the USB-to-UART module and click 'Refresh COM Ports', or select Offline mode.")
        port_name = sel.split(" - ")[0].strip()
        return SerialLink(port_name), f"{BOARD_NAME} Hardware ({port_name}, 115200 8N1)"

    def _set_busy(self, busy: bool) -> None:
        self.running = busy
        state = "disabled" if busy else "normal"
        for b in (self.btn_test30, self.btn_all150, self.btn_custom, self.btn_single):
            b.configure(state=state)

    def _choose_custom_csv(self) -> None:
        picked = filedialog.askopenfilename(
            title="Select Iris Dataset (.csv)",
            initialdir=str(ROOT / "data"),
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
        )
        if not picked:
            return
        self.active_csv = Path(picked)
        self.csv_label.configure(text=f"Selected Custom CSV: {self.active_csv.name}")
        self._start_dataset_run("custom")

    def _start_dataset_run(self, scope: str) -> None:
        if self.running:
            return
        self._set_busy(True)
        self.log_box.delete("1.0", "end")
        self.progress["value"] = 0
        threading.Thread(target=self._worker_dataset, args=(scope,), daemon=True).start()

    def _worker_dataset(self, scope: str) -> None:
        link: VirtualLink | SerialLink | None = None
        try:
            if scope in ("test", "all"):
                all_rows = load_csv_dataset(self.default_csv)
                if scope == "test":
                    samples = [(i, all_rows[i][0], all_rows[i][1]) for i in self.test_indices]
                    ds_label = "Held-Out Test Set (30 Samples)"
                    tag = "test30"
                else:
                    samples = [(i, r[0], r[1]) for i, r in enumerate(all_rows)]
                    ds_label = "Full UCI Iris Dataset (150 Samples)"
                    tag = "all150"
            else:
                custom_rows = load_csv_dataset(self.active_csv)
                samples = [(i, r[0], r[1]) for i, r in enumerate(custom_rows)]
                ds_label = f"Custom CSV ({self.active_csv.name}, {len(samples)} Samples)"
                tag = re.sub(r"[^A-Za-z0-9_-]+", "_", self.active_csv.stem)

            link, mode_desc = self._open_link()
            total = len(samples)
            cm = [[0, 0, 0] for _ in range(3)]
            labeled_total = 0
            labeled_correct = 0
            rtl_mismatches = 0
            core_lats: list[int] = []
            rtts_ms: list[float] = []
            detail_lines: list[str] = []
            sample_records: list[dict] = []

            for step, (idx, feats, y_true) in enumerate(samples, start=1):
                x_q = [quantize_q4_12(v) for v in feats]
                ref_pred = predict_q4_12_ref(x_q, self.w_q, self.b_q)
                req = encode_request_frame(x_q)
                t0 = time.perf_counter()
                resp = link.exchange(req)
                t1 = time.perf_counter()
                pred, lat_cyc = decode_response_frame(resp)

                rtt_ms = (t1 - t0) * 1000.0
                core_lats.append(lat_cyc)
                rtts_ms.append(rtt_ms)
                if pred != ref_pred:
                    rtl_mismatches += 1
                if y_true is not None and y_true in (0, 1, 2):
                    labeled_total += 1
                    cm[y_true][pred] += 1
                    if pred == y_true:
                        labeled_correct += 1
                    status = "CORRECT" if pred == y_true else "MISCLF"
                    true_str = str(y_true)
                else:
                    status = "UNLABELED"
                    true_str = "-"
                ref_tag = "RTL_MATCH" if pred == ref_pred else "RTL_DIFF!"
                sample_records.append({
                    "sample_idx": idx,
                    "features": feats,
                    "true_label": y_true,
                    "fpga_pred": pred,
                    "ref_pred": ref_pred,
                    "latency_cycles": lat_cyc,
                    "rtt_ms": round(rtt_ms, 4),
                })
                detail_lines.append(
                    f"#{idx:03d} | x=[{feats[0]:4.1f}, {feats[1]:4.1f}, {feats[2]:4.1f}, {feats[3]:4.1f}] "
                    f"| True={true_str} | FPGA={pred} ({CLASS_NAMES[pred]:10s}) "
                    f"| Lat={lat_cyc} cyc | RTT={rtt_ms:6.3f} ms | {status:9s} | {ref_tag}"
                )
                self.root.after(0, self._update_progress, (step / total) * 100.0, f"Running sample {step}/{total}...")

            mean_lat = sum(core_lats) / len(core_lats)
            lat_ns = mean_lat * 20.0
            detected_arch = "parallel" if round(mean_lat) <= 4 else "shared4"
            rtt_stats = compute_rtt_stats(rtts_ms)
            clf_metrics = compute_classification_metrics(cm)
            cpu_py_us = benchmark_pc_python_cpu(self.w_q, self.b_q, samples[0][1])
            cpu_speedup = (cpu_py_us * 1000.0) / lat_ns if lat_ns > 0 else 0.0
            wire_ms = (14.0 * 10.0 / 115200.0) * 1000.0
            acc_pct = (labeled_correct / labeled_total * 100.0) if labeled_total > 0 else 0.0

            # Lookup matching Quartus 25.1std board build metrics for the active core
            hw_spec = None
            if self.qmetrics and "board_builds" in self.qmetrics:
                bkey = f"board_de2i_150_gpio_uart_{detected_arch}_q4_12"
                hw_spec = self.qmetrics["board_builds"].get(bkey)

            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            out_dir = ROOT / "pc_demo_outputs" / f"{stamp}_{tag}"
            payload = {
                "timestamp": stamp,
                "mode_desc": mode_desc,
                "detected_arch": detected_arch,
                "dataset_label": ds_label,
                "total_samples": total,
                "labeled_total": labeled_total,
                "labeled_correct": labeled_correct,
                "accuracy_pct": round(acc_pct, 4),
                "confusion_matrix": cm,
                "classification_metrics": clf_metrics,
                "rtl_mismatches": rtl_mismatches,
                "mean_core_latency_cycles": round(mean_lat, 3),
                "mean_core_latency_ns": round(lat_ns, 2),
                "uart_wire_time_ms": round(wire_ms, 4),
                "mean_pc_rtt_ms": rtt_stats["mean_ms"],
                "rtt_stats": rtt_stats,
                "pc_python_cpu_single_us": round(cpu_py_us, 3),
                "cpu_speedup_vs_python": round(cpu_speedup, 1),
                "quartus_hw_metrics_active_core": hw_spec,
                "samples": sample_records,
            }
            fig_paths = export_figures(out_dir, payload, self.qmetrics)
            (out_dir / "results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

            summary = [
                "================================================================================",
                f" TERASIC {BOARD_NAME} IRIS SVM — PC <-> FPGA UART EVALUATION & TELEMETRY REPORT",
                "================================================================================",
                f" Link Mode               : {mode_desc}",
                f" Detected FPGA Core      : {detected_arch.upper()} ({mean_lat:.1f} cycles = {lat_ns:.1f} ns @ 50 MHz)",
                f" Dataset                 : {ds_label} ({total} samples)",
            ]
            if labeled_total > 0:
                summary.append(f" Classification Accuracy : {acc_pct:.2f}% ({labeled_correct}/{labeled_total}) | Macro-F1: {clf_metrics['macro_f1']:.4f}")
                summary.append(f" Confusion Matrix (3x3)  : {cm}")
                for c in clf_metrics["per_class"]:
                    summary.append(f"   - {c['class_name']:10s} (n={c['support']:2d}) : Precision={c['precision']:.4f} | Recall={c['recall']:.4f} | F1={c['f1']:.4f}")
            else:
                summary.append(" Classification Accuracy : N/A (CSV has no ground-truth label column)")
            summary.extend([
                f" Mismatches vs Q4.12 RTL : {rtl_mismatches} (expected = 0)",
                "--------------------------------------------------------------------------------",
                " TIMING & THROUGHPUT TELEMETRY:",
                f"   FPGA On-Chip Latency  : {mean_lat:.1f} cycles ({lat_ns:.1f} ns @ 50 MHz)",
                f"   PC Python CPU Single  : {cpu_py_us:.3f} us (FPGA Core Speedup: {cpu_speedup:.1f}x)",
                f"   UART 14-Byte Wire     : {wire_ms:.3f} ms (theoretical minimum @ 115200 bps)",
                f"   Measured PC RTT (ms)  : min={rtt_stats['min_ms']:.3f} | p50={rtt_stats['p50_ms']:.3f} | mean={rtt_stats['mean_ms']:.3f} | p95={rtt_stats['p95_ms']:.3f} | p99={rtt_stats['p99_ms']:.3f} | max={rtt_stats['max_ms']:.3f}",
                f"   Effective Link Rate   : {rtt_stats['eff_sps']:.1f} samples/s",
            ])
            if hw_spec:
                f_ = hw_spec["fit"]
                u_ = hw_spec["utilization_pct"]
                t_ = hw_spec["timing"]
                p_ = hw_spec["power"]
                e_ = hw_spec["efficiency"]
                h_ = hw_spec["hierarchy"]
                summary.extend([
                    "--------------------------------------------------------------------------------",
                    f" VERIFIED EP4CGX150DF31C7 QUARTUS 25.1std RESOURCE, TIMING & POWER ({detected_arch.upper()}):",
                    f"   Total Board LEs       : {f_['total_les']} / 149,760 ({u_['les_pct']:.3f}%) | Regs: {f_['dedicated_registers']}",
                    f"   Hierarchy Breakdown   : SVM Core={h_['svm_core']['les']} LEs | Top+BIST={h_['top_control_glue']['les']} | UART={h_['uart_rx_tx']['les']} | 7-Seg={h_['hex7seg']['les']}",
                    f"   DSP / Memory / Pins   : 9-bit Mult={f_['embedded_mult_9bit']}/720 ({u_['mult9_pct']:.2f}%) | M9K={f_['m9k_blocks']}/720 ({f_['total_memory_bits']} bits) | Pins={f_['total_pins']}/475",
                    f"   Multi-Corner Fmax     : Slow 85C = {t_['slow_85c_fmax_mhz']} MHz (setup +{t_['slow_85c_setup_ns']} ns) | Slow 0C = {t_['slow_0c_fmax_mhz']} MHz | Hold +{t_['worst_hold_slack_ns']} ns",
                    f"   Quartus Power (@50MHz): Total={p_['total_thermal_mw']} mW (Core Dyn={p_['core_dynamic_mw']} mW, Static={p_['core_static_mw']} mW, I/O={p_['io_thermal_mw']} mW)",
                    f"   Core Efficiency       : {e_['throughput_50mhz_msps']} MSamples/s @ 50 MHz | {e_['dynamic_energy_per_sample_pj']} pJ/sample | ADP={e_['area_delay_product_le_ns']} LE*ns",
                ])
            summary.extend([
                "--------------------------------------------------------------------------------",
                f" Exported Output Folder  : {out_dir}",
                " Exported Figures        : " + ", ".join(p.name for p in fig_paths),
                "================================================================================",
                "",
                "PER-SAMPLE PREDICTIONS:",
            ])
            full_text = "\n".join(summary + detail_lines)
            (out_dir / "summary_report.txt").write_text(full_text + "\n", encoding="utf-8")
            self.last_output_dir = out_dir
            self.root.after(0, self._show_result, full_text, f"Done ({total}/{total}). Exported {len(fig_paths)} figure files.")
        except Exception as exc:
            self.root.after(0, self._show_error, str(exc))
        finally:
            if link is not None:
                link.close()
            self.root.after(0, self._set_busy, False)

    def _run_single_sample(self) -> None:
        if self.running:
            return
        link: VirtualLink | SerialLink | None = None
        try:
            feats = [float(v.get().strip()) for v in self.single_vars]
            link, mode_desc = self._open_link()
            x_q = [quantize_q4_12(v) for v in feats]
            ref_pred = predict_q4_12_ref(x_q, self.w_q, self.b_q)
            t0 = time.perf_counter()
            resp = link.exchange(encode_request_frame(x_q))
            rtt_ms = (time.perf_counter() - t0) * 1000.0
            pred, lat_cyc = decode_response_frame(resp)
            msg = (
                f"Mode        : {mode_desc}\n"
                f"Input (cm)  : {feats} -> Q4.12 = {x_q}\n"
                f"Prediction  : Class {pred} ({CLASS_NAMES[pred]}) | Q4.12 Ref = {ref_pred}\n"
                f"FPGA Latency: {lat_cyc} cycles ({lat_cyc * 20} ns @ 50 MHz) | PC RTT = {rtt_ms:.3f} ms\n"
            )
            self.log_box.insert("end", "\n--- SINGLE-SAMPLE INFERENCE ---\n" + msg)
            self.log_box.see("end")
            self.status_var.set(f"Predicted: Class {pred} ({CLASS_NAMES[pred]})")
        except Exception as exc:
            self._show_error(str(exc))
        finally:
            if link is not None:
                link.close()

    def _update_progress(self, pct: float, status: str) -> None:
        self.progress["value"] = pct
        self.status_var.set(status)

    def _show_result(self, text: str, status: str) -> None:
        self.log_box.delete("1.0", "end")
        self.log_box.insert("1.0", text)
        self.status_var.set(status)
        if self.last_output_dir is not None:
            self.btn_open_out.configure(state="normal")

    def _show_error(self, err: str) -> None:
        self.status_var.set("Error during execution.")
        messagebox.showerror(f"{BOARD_NAME} UART Demo Error", err)

    def _open_output_dir(self) -> None:
        if self.last_output_dir and self.last_output_dir.exists():
            os.startfile(str(self.last_output_dir))


def main() -> None:
    root = tk.Tk()
    IrisFpgaGuiApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
