"""Long error-rate test of one board image: B bursts of 150 frames written at once, every answer
checked against the integer model; reports frames, wrong/missing answers and an upper bound on
the frame error rate (95 %, rule of three when there are no errors).
Usage: python board/board_stress.py --port COM8 --proto opt --baud 1500000 --bursts 200 --out <json>
"""
import argparse, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import board_proto as BP
import serial

ap = argparse.ArgumentParser()
ap.add_argument("--port", required=True); ap.add_argument("--proto", default="opt")
ap.add_argument("--baud", type=int, required=True); ap.add_argument("--lat", type=int, default=3)
ap.add_argument("--bursts", type=int, default=200); ap.add_argument("--out", required=True)
a = ap.parse_args()
P = BP.get(a.proto)
rows = BP.pc.load_csv_dataset(BP.REF / "data" / "iris.csv")
xs = [P.quant(r[0]) for r in rows]
blob = b"".join(P.frame(x) for x in xs)
refs = [P.ref(x) for x in xs]
s = serial.Serial(a.port, a.baud, timeout=0.5); s.reset_input_buffer()
frames = wrong = missing = 0
t0 = time.perf_counter()
for b in range(a.bursts):
    s.write(blob)
    data = b""
    while len(data) < 600:
        chunk = s.read(600 - len(data))
        if not chunk:
            break
        data += chunk
    for k in range(150):
        r = data[4 * k:4 * k + 4]
        if len(r) < 4:
            missing += 1
        elif not (r[0] == 0x55 and r[1] == refs[k] and r[2] == a.lat and r[3] == r[1] ^ r[2]):
            wrong += 1
    frames += 150
    if len(data) != 600:
        time.sleep(0.05); s.reset_input_buffer()
el = time.perf_counter() - t0
s.close()
err = wrong + missing
res = dict(proto=a.proto, baud=a.baud, frames=frames, wrong=wrong, missing=missing, seconds=el,
           samples_per_s=frames / el, bytes_on_wire=frames * (P.req_bytes + 4),
           fer_upper95=(3.0 / frames) if err == 0 else None, fer=err / frames)
Path(a.out).write_text(json.dumps(res, indent=1))
print(json.dumps(res))
