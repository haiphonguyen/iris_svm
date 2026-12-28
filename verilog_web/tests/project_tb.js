// Stress test: the course project's own testbenches, run by the page's simulator.
// usage: node tests/project_tb.js [filter]
require('../src/engine/parser.js'); require('../src/engine/sim.js');
const fs = require('fs'), path = require('path'); const R = path.resolve(__dirname, '../..');
const rd = f => fs.readFileSync(path.join(R, f), 'utf8'); const ls = d => fs.readdirSync(path.join(R, d)).filter(f => f.endsWith('.v')).map(f => d + '/' + f);
const files = {}; for (const d of ['tb/vectors/standard', 'tb/vectors/optimized', 'tb/vectors']) if (fs.existsSync(path.join(R, d))) for (const f of fs.readdirSync(path.join(R, d))) if (/\.(mem|hex|txt)$/.test(f)) files[d + '/' + f] = rd(d + '/' + f);
for (const d of ['tb/common','tb/standard','tb']) for (const f of fs.readdirSync(path.join(R, d))) if (/\.vh$/.test(f)) files[f] = rd(d + '/' + f);
const gen = 'rtl/generated/standard'; for (const d of [gen + '/rom', gen + '/q4_12']) if (fs.existsSync(path.join(R, d))) for (const f of fs.readdirSync(path.join(R, d))) if (/\.(vh|v)$/.test(f)) files[f] = rd(d + '/' + f);
const rtl = [...ls('rtl/common'), ...ls('rtl/standard')].map(f => ({ name: f, text: rd(f) }));
const only = process.argv[2]; let bad = 0;
for (const f of [...ls('tb/common'), ...ls('tb/standard')]) { const top = path.basename(f, '.v'); if (/lockstep|pc_link/.test(top) || (only && !top.includes(only))) continue; if (!only && /de2i150_top/.test(top)) continue;
  const t = Date.now(); const r = VL.simulate([...rtl, { name: f, text: rd(f) }], { top, files, maxOps: 3e8, wallMs: 55000 }); const last = r.out.filter(l => /PASS|FAIL|ERROR/.test(l.text)).slice(-1)[0]; const ok = !r.error && last && /PASS/.test(last.text); if (!ok) bad++;
  if (process.env.W) r.warnings.forEach(w => console.log("   W", w.file, w.line, w.code, w.msg));
  console.log(ok ? 'ok  ' : 'BAD ', top.padEnd(20), String(Date.now() - t).padStart(6) + ' ms', r.error ? `${r.error.file}:${r.error.line} ${r.error.msg} ${r.error.stack || ''}` : last ? last.text : r.out.slice(-3).map(x => x.text).join(' | '), r.warnings.length ? `(${r.warnings.length} warnings)` : ''); if (only) { r.warnings.forEach(w => console.log('  W', w.file, w.line, w.msg)); } }
process.exit(bad ? 1 : 0);
