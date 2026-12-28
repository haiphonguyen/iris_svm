// Loads the DOM-free parts of the site into Node and collects every runnable block of the lessons.
import fs from 'node:fs'; import path from 'node:path'; import vm from 'node:vm'; import { fileURLToPath } from 'node:url'; import { content } from '../tools/build.mjs';
const R = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'); for (const f of ['engine/parser', 'engine/sim', 'engine/rtl']) vm.runInThisContext(fs.readFileSync(path.join(R, 'src', f + '.js'), 'utf8'), { filename: f });
const VL = globalThis.VL; VL.h = VL.s = () => null; VL.at = (rec, t) => { let i = rec.length - 1; while (i > 0 && rec[i][0] > t) i--; return { a: rec[i][1], b: rec[i][2] }; };
for (const f of ['ui/live', 'ui/lab', 'ui/judge', 'figures/project']) vm.runInThisContext(fs.readFileSync(path.join(R, 'src', f + '.js'), 'utf8'), { filename: f });
export { VL, R }; export const C = await content(); VL.PRJ = C.PRJ;
export const split = t => { const P = t.split(/^\/\/== *(\S+) *$/m); if (P.length === 1) return [{ name: 'design.v', text: t }]; const r = []; for (let i = 1; i < P.length; i += 2) r.push({ name: P[i], text: P[i + 1].replace(/^\n/, '') }); return r; };
export const parts = F => ({ src: F.filter(f => /\.v$/.test(f.name)), data: Object.fromEntries(F.filter(f => !/\.v$/.test(f.name)).map(f => [f.name, f.text])) });
export const blocks = [...C.L.flatMap(l => l.blocks.map((b, i) => ({ id: `${l.slug}_${i}`, kind: b.info.split(/\s+/)[0], title: b.info, text: b.text }))), ...C.samples.map((s, i) => ({ id: 'sample_' + i, kind: 'chay', title: s.name, text: s.text }))].filter(b => b.kind === 'chay' || b.kind === 'mach');
