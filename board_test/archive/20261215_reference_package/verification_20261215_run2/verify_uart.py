"""Reproducible real-board UART robustness test. Never uses VirtualLink."""
import argparse, hashlib, json, random, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'pc_demo'))
import iris_fpga_gui as g
p=argparse.ArgumentParser();p.add_argument('--arch',choices=['parallel','shared4'],required=True);p.add_argument('--port',default='COM3');a=p.parse_args()
expected_lat={'parallel':3,'shared4':6}[a.arch]
out=Path(__file__).resolve().parent;out.mkdir(exist_ok=True)
w,b=g.load_rtl_q4_12_model(ROOT/'rtl/generated/coeffs_folded_q4_12.vh')
rows=g.load_csv_dataset(ROOT/'data/iris.csv')
records=[]; summary={'architecture':a.arch,'port':a.port,'mode':'REAL HARDWARE','seed':20261215,'expected_latency_cycles':expected_lat,'protocol_checks':[]}
sof=ROOT/'quartus/output_files'/f'board_de2i_150_gpio_uart_{a.arch}_q4_12.sof'
summary['sof_sha256']=hashlib.sha256(sof.read_bytes()).hexdigest()
link=None
try:
 link=g.SerialLink(a.port,timeout=0.5)
 def exchange(q,tag):
  req=g.encode_request_frame(q);t=time.perf_counter();resp=link.exchange(req);rtt=(time.perf_counter()-t)*1000
  pred,lat=g.decode_response_frame(resp);ref=g.predict_q4_12_ref(q,w,b)
  records.append(dict(tag=tag,x_q=q,request_hex=req.hex(),response_hex=resp.hex(),prediction=pred,reference=ref,latency_cycles=lat,rtt_ms=rtt))
  assert pred==ref,(tag,pred,ref)
  assert lat==expected_lat,(tag,lat,expected_lat)
  return pred
 q=[g.quantize_q4_12(v) for v in rows[0][0]]
 exchange(q,'initial')
 good=g.encode_request_frame(q)
 for name,frame,wait in [('bad_checksum',good[:-1]+bytes([good[-1]^1]),0.08),('partial_frame_timeout',good[:4],0.08),('non_header_noise',bytes([0,255,85,19,66]),0.08)]:
  link.ser.write(frame);link.ser.flush();time.sleep(wait)
  unexpected=link.ser.read_all()
  assert not unexpected,(name,'unexpected response',unexpected.hex())
  exchange(q,name+'_recovery');summary['protocol_checks'].append(name+': PASS (silent reject and valid next frame)')
 for cycle in range(3):
  correct=0
  for i,(features,y) in enumerate(rows):
   pred=exchange([g.quantize_q4_12(v) for v in features],f'dataset_{cycle}_{i}')
   correct+=pred==y
  assert correct==142,correct
  print(f'{a.arch} repeat {cycle+1}: {correct}/150, 0 RTL mismatches',flush=True)
 rng=random.Random(20261215)
 directed=[[0]*4,[-32768]*4,[32767]*4,[-32768,32767,-32768,32767],[0x00aa,0x55,0x0aaa,-1]]
 for i,q in enumerate(directed+[[rng.randrange(-32768,32768) for _ in range(4)] for _ in range(1000)]): exchange(q,f'fixedpoint_{i}')
 for i in range(3):
  link.close();link=g.SerialLink(a.port,timeout=0.5);exchange([0]*4,f'reconnect_{i}')
 summary.update(verdict='PASS',valid_transactions=len(records),rtl_mismatches=0,latency_errors=0,pc_rtt_mean_ms=sum(r['rtt_ms'] for r in records)/len(records),pc_rtt_max_ms=max(r['rtt_ms'] for r in records))
except Exception as e:
 summary.update(verdict='FAIL',error=repr(e));raise
finally:
 if link: link.close()
 (out/f'robustness_{a.arch}.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
 with (out/f'raw_uart_{a.arch}.jsonl').open('w',encoding='utf-8') as f:
  for r in records:f.write(json.dumps(r)+'\n')
 print(json.dumps(summary,indent=2))
