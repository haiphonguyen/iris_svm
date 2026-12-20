"""Find the FPGA pin a board switch is really wired to (board diagnostic).

Builds rtl/board_tools/pin_finder.v with every user I/O pin left free by the SVM image as an input
(weak pull-up, nothing driven), plus the switch pins of the project for reference, loads it
over JTAG (.sof only) and prints every pin whose level changes while you flip the switch.

Usage:  python board/diagnostics/pin_finder.py --build                 (create + compile, about 3 min)
        python board/diagnostics/pin_finder.py --port COM8 --seconds 40 (load, then watch for changes)
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "quartus" / "scripts"))
import run_quartus as RQ

ROOT = Path(__file__).resolve().parents[2]   # project root (this file is in board/diagnostics/)
PRJ = RQ.QDIR / "pin_finder"
PINFILE = RQ.QDIR / "iris_parallel" / "output_files" / "iris_parallel.pin"
REFS = {"V28": "SW[0]", "U30": "SW[1]", "V21": "SW[2]", "C2": "SW[3]", "AB30": "SW[4]", "U21": "SW[5]"}   # SW[3]: manual says W15, board wiring is C2
PGM = "C:/altera_lite/25.1std/qprogrammer/bin64/quartus_pgm.exe"


def candidates():
    rows = [[c.strip() for c in l.split(":")] for l in open(PINFILE) if l.count(":") >= 6]
    free = [(r[1], r[5]) for r in rows if r[0] == "RESERVED_INPUT_WITH_WEAK_PULLUP"]
    banks = {r[1]: r[5] for r in rows}
    return [(loc, REFS.get(loc, "free"), bank) for loc, bank in free] + \
           [(loc, name, banks.get(loc, "?")) for loc, name in REFS.items()]


def build():
    pins = candidates()
    PRJ.mkdir(parents=True, exist_ok=True)
    std = lambda bank: "3.3-V LVTTL" if bank in ("4", "7") else "2.5 V"
    q = ['set_global_assignment -name FAMILY "Cyclone IV GX"', "set_global_assignment -name DEVICE EP4CGX150DF31C7",
         "set_global_assignment -name TOP_LEVEL_ENTITY pin_finder", "set_global_assignment -name PROJECT_OUTPUT_DIRECTORY output_files",
         'set_global_assignment -name RESERVE_ALL_UNUSED_PINS_WEAK_PULLUP "AS INPUT TRI-STATED WITH WEAK PULL-UP"',
         'set_global_assignment -name CYCLONEII_RESERVE_NCEO_AFTER_CONFIGURATION "USE AS REGULAR IO"',
         "set_global_assignment -name SDC_FILE pin_finder.sdc",
         "set_parameter -name N %d" % len(pins)]
    q += ["set_global_assignment -name VERILOG_FILE ../../../%s" % f for f in
          ("rtl/common/sync_2ff.v", "rtl/common/reset_sync.v", "rtl/common/uart_tx.v", "rtl/board_tools/pin_finder.v")]
    q += ["set_location_assignment PIN_AJ16 -to CLOCK_50", 'set_instance_assignment -name IO_STANDARD "3.3-V LVTTL" -to CLOCK_50',
          "set_location_assignment PIN_AA26 -to KEY", 'set_instance_assignment -name IO_STANDARD "2.5 V" -to KEY',
          "set_location_assignment PIN_F17 -to UART_TXD", 'set_instance_assignment -name IO_STANDARD "3.3-V LVTTL" -to UART_TXD']
    for i, (loc, name, bank) in enumerate(pins):
        q += ["set_location_assignment PIN_%s -to P[%d]" % (loc, i),
              'set_instance_assignment -name IO_STANDARD "%s" -to P[%d]' % (std(bank), i),
              ] + ([] if loc == "W15" else ["set_instance_assignment -name WEAK_PULL_UP_RESISTOR ON -to P[%d]" % i])
        # W15 is a dedicated pin of bank 3A without a weak pull-up option
    (PRJ / "pin_finder.qsf").write_text("\n".join(q) + "\n")
    (PRJ / "pin_finder.qpf").write_text('QUARTUS_VERSION = "20.1"\nPROJECT_REVISION = "pin_finder"\n')
    (PRJ / "pin_finder.sdc").write_text("create_clock -name CLOCK_50 -period 20.000 [get_ports {CLOCK_50}]\n"
                                        "derive_clock_uncertainty\nset_false_path -from [get_ports {KEY P[*]}]\n"
                                        "set_false_path -to [get_ports {UART_TXD}]\n")
    (PRJ / "pins.txt").write_text("\n".join("%d %s %s bank %s" % (i, *p) for i, p in enumerate(pins)) + "\n")
    r = subprocess.run([str(RQ.QBIN / "quartus_sh"), "--flow", "compile", "pin_finder"], cwd=PRJ,
                       capture_output=True, text=True)
    (PRJ / "compile.log").write_text(r.stdout + r.stderr)
    print("compile exit", r.returncode, "| pins:", len(pins))
    if r.returncode:
        print("\n".join(l for l in (r.stdout + r.stderr).splitlines() if "Error" in l)[:3000])


def watch(port, seconds):
    pins = [l.split(" ", 2) for l in (PRJ / "pins.txt").read_text().splitlines()]
    n = len(pins)
    nb = (n + 7) // 8
    r = subprocess.run([PGM, "-c", "USB-Blaster [USB-0]", "-m", "JTAG", "-o",
                        "p;%s@1" % (PRJ / "output_files" / "pin_finder.sof")], capture_output=True, text=True)
    print([l for l in r.stdout.splitlines() if "checksum" in l or "Configuration succeeded" in l])
    sys.path.insert(0, str(ROOT / "reference" / "iris_svm_de2i_150_last_run" / "pc_demo" / "vendor"))
    import serial
    s = serial.Serial(port, 115200, timeout=0.3)
    s.reset_input_buffer()
    print(">>> flip the switch up and down now (several times, one second each) for %d s" % seconds, flush=True)
    buf, prev, changes, t0, frames = b"", None, {}, time.time(), 0
    while time.time() - t0 < seconds:
        buf += s.read(256)
        while True:
            i = buf.find(b"\xA5")
            if i < 0 or len(buf) - i < nb + 1:
                break
            v = int.from_bytes(buf[i + 1:i + 1 + nb], "little")
            buf = buf[i + 1 + nb:]
            frames += 1
            if prev is not None and v != prev:
                for k in range(n):
                    if (v ^ prev) >> k & 1:
                        changes.setdefault(k, []).append((round(time.time() - t0, 1), v >> k & 1))
            prev = v
    s.close()
    print("frames:", frames)
    if not changes:
        print("no pin changed")
    for k, ev in sorted(changes.items(), key=lambda x: -len(x[1])):
        print("P[%d] pin %s (%s): %d changes  %s" % (k, pins[k][1], pins[k][2], len(ev), ev[:12]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--port")
    ap.add_argument("--seconds", type=int, default=40)
    a = ap.parse_args()
    if a.build:
        build()
    if a.port:
        watch(a.port, a.seconds)


if __name__ == "__main__":
    main()
