// Exercise judge. Kinds: 'design' (compare with a reference on generated stimuli) and 'tb' (the learner's
// testbench must accept the correct design and reject every broken one). No DOM here, so Node can test it.
(function (root) {
'use strict';
const VL = root.VL;
VL.judgeFiles = function (x, user) { // files of one 'design' run
  const refTop = 'mau_' + x.top; const sol = VL.renameMods(x.ref || x.sol, 'mau_'); const ports = VL.portsOf([{ name: 'ref', text: x.sol }], x.top); const tb = x.tb || VL.makeTb(x.top, ports, { ref: refTop, cycles: x.cycles, stim: x.stim, drive: x.drive, midrst: x.midrst });
  return [...user.map(f => ({ name: f.name, text: f.text })), { name: 'mau.v', text: sol }, { name: 'testbench.v', text: tb }];
};
VL.judge = function (x, user) {
  const code = user.map(f => f.text).join('\n').replace(/\/\/.*$/gm, '').replace(/\/\*[\s\S]*?\*\//g, ''); const rules = []; for (const [re, msg] of x.must || []) if (!new RegExp(re).test(code)) rules.push(msg); for (const [re, msg] of x.no || []) if (new RegExp(re).test(code)) rules.push(msg);
  if (x.kind === 'tb') return judgeTb(x, user, rules);
  const r = VL.simulate(judgeSafe(x, user), { top: 'tb', maxTime: 1e8, maxOps: 3e6 }); const own = new Set(user.map(f => f.name)); r.warnings = r.warnings.filter(w => own.has(w.file) || !w.file);
  if (r.error && !own.has(r.error.file)) { if (/Không có module nào tên/.test(r.error.msg)) r.error = { msg: `Không tìm thấy module '${x.top}'. Giữ nguyên tên module như trong đề.`, line: 0, file: '' }; else if (/không có cổng/.test(r.error.msg)) r.error.msg += ' Giữ nguyên tên và số cổng như trong đề.'; }
  const res = { r, pass: false, head: '', lines: [] }; if (r.error) { res.head = 'Code chưa compile hoặc chưa chạy được. Sửa lỗi bên dưới rồi chạy lại.'; return res; }
  const k = r.out.map(l => /^KET QUA: (\d+)\/(\d+)/.exec(l.text)).filter(Boolean).pop(); r.out = r.out.filter(l => !/^KET QUA/.test(l.text)); if (!k) { res.head = 'Testbench chưa chạy đến cuối.'; return res; }
  const ok = +k[1], n = +k[2]; const hw = r.warnings.filter(w => w.code === 'latch' || w.code === 'multi'); res.pass = ok === n && !rules.length && !hw.length; res.lines = rules;
  res.head = ok < n ? `Đúng ${ok}/${n} lần kiểm tra. Các dòng SAI bên dưới cho biết input nào cho kết quả sai; tab Dạng sóng tô đỏ những chỗ lệch.` : rules.length ? `Kết quả đúng cả ${n} lần kiểm tra, nhưng chưa làm theo yêu cầu của đề.` : hw.length ? 'Mô phỏng ra kết quả đúng nhưng phần cứng sẽ có lỗi, xem cảnh báo bên dưới.' : `Cả ${n} lần kiểm tra đều khớp với đáp án.`;
  if (ok < n) { r.marks = {}; const top = r.sim.tops[0]; for (const s of top.syms.values()) { if (!(s instanceof VL.Sig)) continue; const g = top.syms.get(s.name + '_dung'); if (!g) continue; const ts = [...new Set([...s.rec, ...g.rec].map(q => q[0]))].sort((a, b) => a - b); const m = []; ts.forEach((t, i) => { const a = VL.at(s.rec, t), b = VL.at(g.rec, t), e = ts[i + 1] === undefined ? r.time : ts[i + 1]; if (e > t && (((a.a ^ b.a) | (a.b ^ b.b)) & ~b.b)) m.push([t, e]); }); if (m.length) r.marks[s.name] = m; } res.marks = r.marks; } return res;
};
const judgeSafe = (x, u) => VL.judgeFiles(x, u);
function judgeTb(x, user, rules) {
  const go = d => VL.simulate([...user.map(f => ({ name: f.name, text: f.text })), { name: 'design.v', text: d }], { maxTime: 1e8, maxOps: 2e6 }); const say = r => { const t = r.out.map(l => l.text).join('\n'); return { pass: /\bPASS\b/.test(t), fail: /\bFAIL\b/.test(t) }; };
  const good = go(x.sol), res = { r: good, pass: false, head: '', lines: [] }; if (good.error) { res.head = 'Testbench chưa compile hoặc chưa chạy được.'; return res; } const g = say(good); if (!good.finished) { res.head = 'Testbench chưa gọi $finish để kết thúc mô phỏng.'; return res; } if (!g.pass || g.fail) { res.head = 'Với thiết kế đúng, testbench phải in ra chữ PASS và không in FAIL.'; return res; }
  let caught = 0; x.bugs.forEach(b => { const r = go(b.code); const s = say(r); const c = s.fail && !s.pass; if (c) caught++; res.lines.push(`${c ? '✔ Bắt được' : '✘ Bỏ sót'} lỗi: ${b.what}`); }); res.pass = caught === x.bugs.length && !rules.length; res.lines.push(...rules); res.head = `Testbench chấp nhận thiết kế đúng và bắt được ${caught}/${x.bugs.length} thiết kế sai.`; return res;
}
})(globalThis);
