// Turns one elaborated module into a drawable circuit: gates, muxes, flip-flops, instances.
// A teaching view, close to an RTL viewer. It never changes the simulation.
(function (root) {
'use strict';
const VL = root.VL; const MAXN = 90;
class Skip extends Error {}

function build(sim, sc) {
  const mod = sc.mod, nodes = [], drv = new Map(), notes = []; let uid = 0; const cse = new Map();
  const node = (t, o, key) => { if (key) { const h = cse.get(key); if (h) return h; } if (uid > 600) throw new Skip('Mạch quá lớn để vẽ.'); const n = Object.assign({ id: uid++, t, ins: [], outs: [''] }, o); nodes.push(n); if (key) cse.set(key, n); return n; };
  const ref = (n, w) => ({ net: n, w }); const K = v => v && (v.net !== undefined ? 'N' + v.net : 'n' + v.n.id + '.' + (v.p || 0)); const out = (n, w, p) => ({ n, w, p: p || 0 });
  const konst = (txt, w) => out(node('const', { label: txt }), w);
  const op = (t, label, ins, w, extra) => out(node(t, { label, ins: ins.map((v, i) => ({ v, name: extra && extra.names ? extra.names[i] : '' })), w, ...(extra || {}) }, t + label + '|' + ins.map(K).join() + '|' + w + '|' + (extra && extra.names || '')), w);
  const width = (e, s) => sim.type(e, s).w; const isK = (e, s) => { try { return sim.konst(e, s); } catch (x) { return null; } };
  const kTxt = v => v.b ? v.w + "'b" + VL.fmt(v, v.w, 'b') : v.w > 1 && v.w !== 32 ? v.w + "'d" + v.a : String(v.s && v.w === 32 ? BigInt.asIntN(32, v.a) : v.a);
  const pathName = (e, s) => { const q = sim.look(e, s); return q; };

  // env: Map name -> value | {parts,base}; in seq blocks a read sees the old value (the net) unless the name was assigned with = before
  const rdNet = (s) => ref(s.path, s.w);
  function ex(e, s, env) { e = sim.nd(e, s);
    if (e.k === 'par') return ex(e.e, s, env); const k = e.k === 'id' || e.k === 'sysf' ? null : isK(e, s); if (k) return konst(kTxt(k), k.w);
    switch (e.k) {
      case 'num': return konst(kTxt(e), e.w);
      case 'id': { const q = pathName(e, s); if (q.kind === 'param') return konst(q.local || true ? kTxt(q.v) : e.path[0].n, q.v.w); return cur(q, env); }
      case 'sel': { const m = sim.memOf(e.e, s); if (m) return op('mem', 'đọc ' + m.name, [ex(e.i, s, env)], m.w, { names: ['địa chỉ'], sig: m.path }); const b = ex(e.e, s, env), i = isK(e.i, s); if (i) { const bp = sim.base(e.e, s).pos(Number(i.s ? BigInt.asIntN(i.w, i.a) : i.a)); return op('slice', `[${i.s ? BigInt.asIntN(i.w, i.a) : i.a}]`, [b], 1, { lo: bp }); } return op('box', 'chọn bit', [b, ex(e.i, s, env)], 1, { names: ['', 'vị trí'] }); }
      case 'part': { const b = ex(e.e, s, env); if (e.mode === ':') { const hi = sim.kint(e.m, s), lo = sim.kint(e.l, s); if (e.e.k === 'id' && Math.abs(hi - lo) + 1 === sim.look(e.e, s).w) return b; return op('slice', `[${hi}:${lo}]`, [b], Math.abs(hi - lo) + 1, { lo: sim.partPos(e, sim.base(e.e, s), s).lo }); } const w = sim.kint(e.l, s); return op('box', `chọn ${w} bit`, [b, ex(e.m, s, env)], w, { names: ['', 'vị trí'] }); }
      case 'concat': return op('concat', '{ }', e.l.filter(x => !sim.zrep(x, s)).map(x => ex(x, s, env)), width(e, s));
      case 'repl': return op('concat', `{${sim.kint(e.n, s)}{ }}`, [ex(e.e, s, env)], width(e, s));
      case 'un': { const a = ex(e.e, s, env), w = width(e, s); if (e.op === '+') return a; if (e.op === '-') return op('arith', '−', [a], w); if (e.op === '~' || e.op === '!') return op('gate', width(e.e, s) > 1 && e.op === '!' ? 'NOR' : 'NOT', [a], w); return op('gate', { '&': 'AND', '|': 'OR', '^': 'XOR', '~&': 'NAND', '~|': 'NOR', '~^': 'XNOR' }[e.op], [a], 1, { reduce: width(e.e, s) }); }
      case 'bin': { const l = ex(e.l, s, env), r = ex(e.r, s, env), w = width(e, s); const G = { '&': 'AND', '|': 'OR', '^': 'XOR', '~^': 'XNOR', '&&': 'AND', '||': 'OR' }[e.op]; if (G) { const nn = flat(G, e.op, l).concat(flat(G, e.op, r)); return op('gate', G, nn.length <= 6 ? nn : [l, r], w); } if (['==', '!=', '<', '<=', '>', '>=', '===', '!=='].includes(e.op)) return op('cmp', { '==': '=', '===': '=', '!=': '≠', '!==': '≠', '<=': '≤', '>=': '≥' }[e.op] || e.op, [l, r], 1); return op('arith', { '*': '×', '-': '−' }[e.op] || e.op, [l, r], w); }
      case 'cond': return mux(ex(e.c, s, env), ex(e.a, s, env), ex(e.b, s, env), width(e, s));
      case 'call': { const f = sim.look(e.name, s); return op('box', f.def.name + '( )', e.args.map(a => ex(a, s, env)), width(e, s)); }
      case 'sysf': if (/signed$/.test(e.name)) return ex(e.args[0], s, env); throw new Skip(`${e.name} chỉ dùng trong mô phỏng, không thành mạch được.`);
      case 'str': return konst('"' + e.v + '"', 8);
    }
    throw new Skip('Có biểu thức chưa vẽ được.');
  }
  const flat = (G, o, v) => v.n && v.n.t === 'gate' && v.n.label === G && !v.n.reduce && v.n.gop === undefined && (G === 'AND' || G === 'OR' || G === 'XOR') && !v.n.keep ? [v] : [v];
  const mux = (c, a, b, w) => K(a) === K(b) ? a : c.n && c.n.t === 'gate' && c.n.label === 'NOT' && !c.n.reduce && c.w === 1 ? mux(c.n.ins[0].v, b, a, w) : op('mux', 'MUX', [a, b, c], w, { names: ['1', '0', ''], sel: 2 });
  const cur = (q, env) => { const v = env && env.m.get(q.path); if (!v || (env.seq && !env.blk.has(q.path))) return rdNet(q); return whole(v, q); };
  const whole = (v, q) => { if (!v.parts) return v; const ps = v.parts.slice().sort((x, y) => y.lo - x.lo); const l = []; let p = q.w; for (const x of ps) { if (x.lo + x.w < p) l.push(op('slice', `[${p - 1}:${x.lo + x.w}]`, [v.base], p - x.lo - x.w)); l.push(x.v); p = x.lo; } if (p > 0) l.push(op('slice', `[${p - 1}:0]`, [v.base], p)); return l.length === 1 ? l[0] : op('concat', '{ }', l, q.w); };
  function put(e, val, s, env, w) { e = sim.nd(e, s);
    if (e.k === 'concat') { let p = e.l.reduce((n, x) => n + width(x, s), 0); const tot = p; for (const x of e.l) { const k = width(x, s); p -= k; put(x, tot === k ? val : op('slice', k === 1 ? `[${p}]` : `[${p + k - 1}:${p}]`, [val], k, { lo: p }), s, env, k); } return; }
    if (e.k === 'id') { env.m.set(sim.look(e, s).path, val); env.sig.set(sim.look(e, s).path, sim.look(e, s)); return; }
    if (e.k === 'sel' && sim.memOf(e.e, s)) { const m = sim.memOf(e.e, s); env.sig.set(m.path, m); (env.mem = env.mem || []).push({ m, a: ex(e.i, s, env), d: val, en: env.guard.slice() }); return; }
    const q = sim.look(e.e, s); env.sig.set(q.path, q); let lo, k; const b = sim.base(e.e, s);
    if (e.k === 'sel') { const i = isK(e.i, s); if (!i) { const old = env.m.has(q.path) ? whole(env.m.get(q.path), q) : rdNet(q); env.m.set(q.path, op('box', 'ghi 1 bit', [old, val, ex(e.i, s, env)], q.w, { names: ['', 'bit', 'vị trí'] })); return; } lo = b.pos(Number(i.a)); k = 1; }
    else { const P = sim.partPos(e, b, s); if (P.lo === undefined) { const i = isK(e.m, s); if (!i) throw new Skip('Có phép gán vào đoạn bit có vị trí thay đổi.'); const n = Number(i.a); lo = Math.min(b.pos(e.mode === '+:' ? n : n - P.w + 1), b.pos(e.mode === '+:' ? n + P.w - 1 : n)); } else lo = P.lo; k = P.w; }
    let o = env.m.get(q.path); if (!o || !o.parts) o = { parts: [], base: o || rdNet(q) }; const parts = o.parts.filter(x => !(x.lo >= lo && x.lo + x.w <= lo + k)); if (parts.some(x => x.lo < lo + k && lo < x.lo + x.w)) throw new Skip('Có các đoạn bit gán chồng lên nhau.'); parts.push({ lo, w: k, v: val }); env.m.set(q.path, { parts, base: o.base });
  }
  const sub = (env, g) => ({ m: new Map(env.m), sig: env.sig, seq: env.seq, blk: env.blk, mem: env.mem = env.mem || [], guard: g ? env.guard.concat([g]) : env.guard });
  const merge = (env, c, A, C) => { for (const n of new Set([...A.m.keys(), ...C.m.keys()])) { const a = A.m.get(n), b = C.m.get(n), o = env.m.get(n), q = env.sig.get(n); if (a === b) { env.m.set(n, a); continue; } const d = o ? whole(o, q) : rdNet(q); env.m.set(n, mux(c, a ? whole(a, q) : d, b ? whole(b, q) : d, q.w)); } };
  function st(x, s, env) {
    if (!x) return;
    switch (x.k) {
      case 'null': return;
      case 'block': { const c = (x.scope && x.scope.get(s)) || s; for (const y of x.body) st(y, c, env); return; }
      case 'asg': if (x.delay && !env.seq) throw new Skip('Có #delay: đây là code mô phỏng, không thành mạch được.'); put(x.lhs, ex(x.rhs, s, env), s, env); if (!x.nb) { const mk = l => l.k === 'concat' ? l.l.forEach(mk) : l.k === 'id' ? env.blk.add(sim.look(l, s).path) : sim.memOf(l.e, s) || env.blk.add(sim.look(l.e, s).path); mk(x.lhs); } return;
      case 'if': { const c = ex(x.cond, s, env), A = sub(env, c), C = sub(env, c && op('gate', 'NOT', [c], 1)); st(x.a, s, A); st(x.b, s, C); if (!env.mem.length) { /* drop unused inverters later */ } merge(env, c, A, C); return; }
      case 'case': {
        const sel = ex(x.e, s, env), arms = x.arms.filter(a => !a.d), def = x.arms.find(a => a.d); const lab = arms.map(a => a.es.map(e => { const k = isK(e, s); const nm = e.k === 'id' ? e.path[0].n : null; return nm || (k ? (k.b ? VL.fmt(k, k.w, 'b').replace(/[xz]/g, '?') : String(k.a)) : '?'); }).join(',')); if (def) lab.push('default');
        if (isK(x.e, s) || arms.some(a => a.es.some(e => !isK(e, s)))) { let i = arms.length - 1; const rec = (k, en) => { if (k >= arms.length) { st(def && def.s, s, en); return; } const c = arms[k].es.map(e => ex(e, s, env)).reduce((p, q) => op('gate', 'OR', [p, q], 1)); const A = sub(en, c), C = sub(en); st(arms[k].s, s, A); rec(k + 1, C); merge(en, c, A, C); }; void i; rec(0, env); return; }
        const es = [...arms, ...(def ? [def] : [])].map((a, i) => { const E = sub(env, op('cmp', '= ' + lab[i], [sel], 1)); st(a.s, s, E); return E; }); const names = new Set(es.flatMap(E => [...E.m.keys()])); let full = !!def; if (!def) { const w = width(x.e, s), S = new Set(); for (const a of arms) for (const e of a.es) { const k = isK(e, s); if (k && !k.b) S.add(k.a); } full = w < 12 && S.size === 1 << w; }
        for (const n of names) { const q = env.sig.get(n), o = env.m.get(n), d = o ? whole(o, q) : rdNet(q); const vs = es.map(E => E.m.has(n) ? whole(E.m.get(n), q) : d), L = lab.slice(); if (!full) { vs.push(d); L.push('còn lại'); } if (vs.every(v => K(v) === K(vs[0]))) { env.m.set(n, vs[0]); continue; } env.m.set(n, op('mux', 'MUX', [...vs, sel], q.w, { names: [...L, ''], sel: vs.length })); } return;
      }
      case 'for': { const v = x.init.lhs.path[0].n; let i = sim.kint(x.init.rhs, s), n = 0; for (;;) { const c = new VL.Scope('', s, s.mod, 'gen'); c.syms.set(v, { kind: 'param', v: { w: 32, s: true, ...sim.i32(i) } }); if (!sim.kint(x.cond, c)) break; if (++n > 64) throw new Skip('Vòng for quá dài để vẽ.'); st(x.body, c, env); i = sim.kint(x.step.rhs, c); } return; }
      case 'call': throw new Skip('Có lời gọi task: phần này chưa vẽ được.');
      case 'sys': return;
      default: throw new Skip('Có câu lệnh chỉ dùng trong mô phỏng (#, wait, forever...), không thành mạch được.');
    }
  }
  const setDrv = (path, v, sig, line) => { const o = drv.get(path); if (o) (o.more = o.more || []).push(v); else drv.set(path, { v, sig, line }); };
  const envNew = seq => ({ m: new Map(), sig: new Map(), seq, blk: new Set(), mem: [], guard: [] });
  const finish = (env, line, wrap) => { for (const [n, v] of env.m) { const q = env.sig.get(n); if (q.type === 'integer') continue; if (v.parts) { // independent bits driven from different places
        const ps = v.parts; const tot = ps.reduce((a, x) => a + x.w, 0); if (tot < q.w && !wrap) { const e = drv.get(n) || { v: null, sig: q, parts: [] }; e.parts = (e.parts || []).concat(ps); drv.set(n, e); continue; } }
      const val = whole(v, q); setDrv(n, wrap ? wrap(q, val) : val, q, line); } };

  const selfHold = (v, path) => v && v.n && v.n.t === 'mux' && v.n.sel === 2 && v.n.ins[1].v.net === path;
  function always(it, s) {
    const ev = it.body.ev, body = it.body.body; if (it.body.k !== 'at' || !body) throw new Skip('Có always dùng #delay: đây là code testbench, không thành mạch được.');
    const edges = (ev.list || []).filter(x => x.edge); if (!edges.length) { const env = envNew(false); st(body, s, env); if (env.mem.length) throw new Skip('Bộ nhớ ghi bằng mạch tổ hợp chưa vẽ được.'); finish(env, it.line, null); return; }
    let b = body; while (b.k === 'block' && b.body.length === 1) b = b.body[0]; let clk = edges[0], rst = null, rbody = null, rest = body;
    if (edges.length > 1) { if (b.k !== 'if') throw new Skip('always có nhiều cạnh nhưng không theo mẫu reset bất đồng bộ.'); const names = e => e.k === 'id' ? [e.path[0].n] : ['e', 'l', 'r'].flatMap(k => e[k] && e[k].k ? names(e[k]) : []); const rn = names(b.cond); rst = edges.find(e => e.e.k === 'id' && rn.includes(e.e.path[0].n)); clk = edges.find(e => e !== rst); if (!rst || !clk) throw new Skip('Không nhận ra tín hiệu reset trong danh sách cạnh.'); rbody = b.a; rest = b.b; }
    const env = envNew(true); st(rest, s, env); const R = envNew(true); if (rbody) st(rbody, s, R); for (const [n, q] of R.sig) { env.sig.set(n, q); if (!env.m.has(n) && R.m.has(n)) env.m.set(n, rdNet(q)); }
    const ck = ex(clk.e, s), rs = rst && ex(rst.e, s);
    finish(env, it.line, (q, D) => { let en = null, sr = null, srv = null; if (!rst && D.n && D.n.t === 'mux' && D.n.sel === 2 && D.n.ins[0].v.n && D.n.ins[0].v.n.t === 'const' && !(D.n.ins[1].v.n && D.n.ins[1].v.n.t === 'const')) { sr = D.n.ins[2].v; srv = D.n.ins[0].v.n.label; D = D.n.ins[1].v; } if (selfHold(D, q.path)) { en = D.n.ins[2].v; D = D.n.ins[0].v; } const ins = [{ v: D, name: 'D' }]; if (en) ins.push({ v: en, name: 'EN' }); if (sr) ins.push({ v: sr, name: 'SR' }); if (rs) ins.push({ v: rs, name: rst.edge === 'negedge' ? 'RST̅' : 'RST' }); ins.push({ v: ck, name: clk.edge === 'negedge' ? '▷̅' : '▷' }); let rv = srv; if (rst) { const r = R.m.get(q.path); const w = r && whole(r, q); rv = w && w.n && w.n.t === 'const' ? w.n.label : w ? '?' : null; } return out(node('ff', { label: q.name, ins, w: q.w, rv, outs: ['Q'], sig: q.path }), q.w); });
    for (const w of env.mem) { const e = w.en.filter(Boolean); const g = e.length ? e.reduce((p, c) => op('gate', 'AND', [p, c], 1)) : null; const n = node('ram', { label: 'ghi ' + w.m.name, sig: w.m.path, outs: [], ins: [{ v: w.d, name: 'dữ liệu ghi' }, { v: w.a, name: 'địa chỉ ghi' }, ...(g ? [{ v: g, name: 'cho phép' }] : []), { v: ck, name: '▷' }] }); void n; }
  }
  function items(list, s) {
    for (const it of list) switch (it.k) {
      case 'assign': { const env = envNew(false); put(it.lhs, ex(it.rhs, s, null), s, env); finish(env, it.line, null); break; }
      case 'decl': if (it.assign) { const q = s.syms.get(it.name); setDrv(q.path, ex(it.assign, s, null), q, it.line); } break;
      case 'gate': { const g = it.g, a = it.args; const env = envNew(false); if (g === 'not' || g === 'buf') { const i = ex(a[a.length - 1], s, null); for (let j = 0; j < a.length - 1; j++) put(a[j], op('gate', g.toUpperCase(), [i], 1), s, env); } else if (/if/.test(g)) put(a[0], op('gate', 'TRI', [ex(a[1], s, null), ex(a[2], s, null)], 1, { names: ['', g.endsWith('1') ? 'mở khi 1' : 'mở khi 0'] }), s, env); else put(a[0], op('gate', g.toUpperCase(), a.slice(1).map(x => ex(x, s, null)), 1), s, env); finish(env, it.line, null); break; }
      case 'always': always(it, s); break;
      case 'initial': notes.push('Khối initial không có trong sơ đồ: nó chỉ có tác dụng khi mô phỏng hoặc đặt giá trị ban đầu.'); break;
      case 'inst': { const ch = s.kids.get(it.name), ins = [], outs = [], back = []; it.conns.forEach((c, i) => { const pn = c.n || ch.pnames[i], p = ch.syms.get(pn); if (!p) return; if (p.dir === 'input') ins.push({ v: c.e ? ex(c.e, s, null) : konst('hở', 1), name: pn }); else { outs.push(pn); if (c.e) back.push([c.e, outs.length - 1, p.w]); } }); const n = node('inst', { label: it.mod, sub: it.name, ins, outs, scope: ch }); for (const [e, p, w] of back) { const env = envNew(false); put(e, out(n, w, p), s, env); finish(env, it.line, null); } break; }
      case 'gfor': case 'gblk': case 'gif': case 'gcase': for (const g of s.kids.values()) if (g.kind === 'gen' && !g.seen) { g.seen = true; const def = it.k === 'gfor' || it.k === 'gblk' ? it.blk : null; const own = def ? def : it.k === 'gif' ? [it.a, it.b].find(b => b && (b.name || '') === (g.name.startsWith('genblk') ? '' : g.name)) || null : (it.arms.find(a => (a.blk.name || '') === g.name) || {}).blk; if (it.k === 'gfor' && it.blk.name && !g.name.startsWith(it.blk.name + '[')) { g.seen = false; continue; } if (own) items(own.items, g); else throw new Skip('Khối generate này chưa vẽ được.'); } break;
    }
  }
  const clean = s => { for (const k of s.kids.values()) if (k.kind === 'gen') { k.seen = false; clean(k); } }; clean(sc);
  items(mod.items, sc);

  for (const e of drv.values()) if (e.parts) { e.v = whole({ parts: e.parts, base: konst('z', 1) }, e.sig); }
  // Resolve net references to driver pins, keep only what the outputs, FFs, RAMs and instances need.
  for (const p of sc.pnames) { const s = sc.syms.get(p); if (s.dir === 'input' || s.dir === 'inout') drv.set(s.path, { v: out(node('in', { label: p, w: s.w, sig: s.path }), s.w), sig: s }); }
  const outNodes = sc.pnames.map(p => sc.syms.get(p)).filter(s => s.dir === 'output').map(s => { const n = node('out', { label: s.name, w: s.w, outs: [], sig: s.path, ins: [{ v: ref(s.path, s.w), name: '' }] }); return n; });
  const deref = (v, seen) => { let names = []; seen = seen || new Set(); while (v && v.net !== undefined) { if (seen.has(v.net)) return null; seen.add(v.net); names.push(v.net); const d = drv.get(v.net); if (!d) return { und: true, net: v.net }; v = d.v; } if (v && v.n && v.n.t === 'slice' && v.n.lo !== undefined && !v.n.busy) { v.n.busy = true; const u = deref(v.n.ins[0].v); v.n.busy = false; if (u && u.n && u.n.t === 'concat' && u.n.label === '{ }') { let p = 0; for (let i = u.n.ins.length - 1; i >= 0; i--) { const x = u.n.ins[i].v, xw = x.w || (x.n && x.n.w) || 1; if (p === v.n.lo && xw === v.n.w) { const q = deref(x); if (q) return q; } p += xw; } } }
    return v && { n: v.n, p: v.p, net: names[0] || null }; };
  const keep = new Set(), edges = []; const und = new Map();
  const visit = n => { if (keep.has(n)) return; keep.add(n); n.ins.forEach((i, k) => { let d = deref(i.v); if (!d) return; if (d.und) { let u = und.get(d.net); if (!u) { u = node('const', { label: d.net.split('.').pop() + ' (chưa nối)', bad: true }); und.set(d.net, u); keep.add(u); } d = { n: u, p: 0, net: d.net }; } edges.push({ from: d.n, fp: d.p, to: n, tp: k, net: d.net, w: i.v.w || 1 }); visit(d.n); }); };
  for (const n of nodes.slice()) if (['out', 'ram', 'inst'].includes(n.t)) visit(n); if (!outNodes.length) for (const n of nodes.slice()) if (n.t === 'ff') visit(n);
  for (const n of nodes) if (n.t === 'in') keep.add(n);
  const names = new Map(); for (const [path, d] of drv) { const v = deref({ net: path }); if (v && v.n) { const k = v.n.id + '.' + (v.p || 0); if (!names.has(k) || path.split('.').length < names.get(k).split('.').length) names.set(k, path); } } for (const e of edges) { const k = e.from.id + '.' + e.fp; e.net = names.get(k) || e.net; }
  // constants are cheap: give each use its own so wires do not cross the whole drawing
  const list = [...keep]; const extra = []; for (const e of edges) if (e.from.t === 'const') { const c = { ...e.from, id: uid++ }; extra.push(c); e.from = c; } const fin = list.filter(n => n.t !== 'const').concat(extra);
  if (fin.length > MAXN) throw new Skip(`Mạch có ${fin.length} phần tử, nhiều quá để vẽ rõ (tối đa ${MAXN}). Hãy tách thành module con.`);
  return { nodes: fin, edges, notes: [...new Set(notes)], name: mod.name };
}

// ---- layered layout with orthogonal wires
function size(n) {
  const np = Math.max(n.ins.length - (n.sel !== undefined ? 1 : 0), n.outs.length, 1); const L = (n.label || '').length;
  switch (n.t) {
    case 'in': case 'out': return [Math.max(44, L * 7.6 + 22), 26]; case 'const': return [Math.max(20, L * 7.2 + 8), 18]; case 'slice': return [Math.max(30, L * 7 + 10), 20];
    case 'gate': return [n.label === 'NOT' || n.label === 'BUF' || n.label === 'TRI' ? 40 : 48, Math.max(34, np * 16 + 6)]; case 'mux': { const m = Math.max(...n.ins.map(i => (i.name || '').length)); return [Math.max(34, m * 6.6 + 22), Math.max(46, np * 18 + 14)]; }
    case 'arith': case 'cmp': return [Math.max(38, L * 9 + 20), 38]; case 'concat': return [Math.max(30, L * 7 + 8), Math.max(26, np * 14 + 8)];
    case 'ff': return [Math.max(66, L * 7.6 + 30), Math.max(52, n.ins.length * 18 + 22)];
    default: { const a = Math.max(0, ...n.ins.map(i => (i.name || '').length)), b = Math.max(0, ...n.outs.map(o => o.length)); return [Math.max(80, (a + b) * 7 + 34, L * 8 + 20, (n.sub || '').length * 7 + 20), Math.max(44, np * 18 + (n.sub ? 38 : 26))]; }
  }
}
function pinY(n, k, isOut) {
  if (isOut) { if (n.t === 'ff') return 30; const c = n.outs.length; if (n.t === 'inst') return 40 + k * 18; return n.h * (k + 1) / (c + 1); }
  if (n.t === 'ff') return 30 + k * 18; if (n.t === 'inst') return 40 + k * 18; if (n.t === 'box' || n.t === 'mem' || n.t === 'ram') return 30 + k * 18; const c = n.ins.length - (n.sel !== undefined ? 1 : 0); if (n.sel === k) return n.h; return n.h * (k + 0.5) / c;
}
function layout(g) {
  g.dots = []; const N = g.nodes; for (const n of N) { [n.wd, n.h] = size(n); n.rank = 0; n.o = []; n.i = []; } for (const e of g.edges) { e.from.o.push(e); e.to.i.push(e); e.back = false; }
  const state = new Map(); const dfs = n => { state.set(n, 1); for (const e of n.o) { const s = state.get(e.to); if (s === 1) e.back = true; else if (!s) dfs(e.to); } state.set(n, 2); }; N.filter(n => n.t === 'in').forEach(n => state.get(n) || dfs(n)); N.filter(n => n.t === 'ff').forEach(n => state.get(n) || dfs(n)); N.forEach(n => state.get(n) || dfs(n));
  let ch = true, it = 0; while (ch && it++ < 400) { ch = false; for (const e of g.edges) if (!e.back && e.to.rank < e.from.rank + 1) { e.to.rank = e.from.rank + 1; ch = true; } }
  let R = Math.max(0, ...N.map(n => n.rank)); for (const n of N) if (n.t === 'out') n.rank = Math.max(1, R); for (const n of N) if (n.t === 'const' || (n.t === 'slice')) { const t = n.o.filter(e => !e.back).map(e => e.to.rank); if (t.length) n.rank = Math.max(n.rank, Math.min(...t) - 1); } R = Math.max(...N.map(n => n.rank), 1);
  const lay = Array.from({ length: R + 1 }, () => []); for (const n of N) lay[n.rank].push(n);
  // dummies for long edges
  for (const e of g.edges) { e.pts = []; let a = e.from.rank, b = e.to.rank; if (e.back) continue; for (let r = a + 1; r < b; r++) { const key = e.from.id + '.' + e.fp; let d = lay[r].find(x => x.dkey === key); if (!d) { d = { t: 'dummy', dkey: key, wd: 0, h: 10, rank: r, o: [], i: [], ins: [], outs: [''] }; lay[r].push(d); const prev = r === a + 1 ? e.from : lay[r - 1].find(x => x.dkey === key); d.i.push({ from: prev, fp: r === a + 1 ? e.fp : 0, to: d, tp: 0 }); prev.o.push({ from: prev, to: d, fp: 0, tp: 0 }); } e.pts.push(d); } const l = e.pts[e.pts.length - 1]; if (l) { l.o.push({ from: l, fp: 0, to: e.to, tp: e.tp }); } }
  const pos = l => l.forEach((n, i) => { n.ord = i; }); lay.forEach(pos); const src = (n) => n.i.filter(e => !e.back && e.from.rank < n.rank), dst = n => n.o.filter(e => !e.back && e.to.rank > n.rank);
  const by = (n, es, f) => { const v = es.map(f); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : n.ord; };
  for (let k = 0; k < 12; k++) { for (let r = 1; r <= R; r++) { lay[r].forEach(n => { n.key = by(n, src(n), e => e.from.ord + (e.fp || 0) * 0.1); }); lay[r].sort((a, b) => a.key - b.key); pos(lay[r]); } for (let r = R - 1; r >= 0; r--) { lay[r].forEach(n => { n.key = by(n, dst(n), e => e.to.ord + (e.tp || 0) * 0.12); }); lay[r].sort((a, b) => a.key - b.key); pos(lay[r]); } }
  const GAP = 16; for (const l of lay) { let y = 0; for (const n of l) { n.y = y; y += n.h + GAP; } }
  for (let k = 0; k < 24; k++) { const up = k % 2 === 0; for (let q = 0; q <= R; q++) { const l = lay[up ? q : R - q]; const want = l.map(n => { const s = src(n), d = dst(n); const u = []; const ys = up ? s : d; for (const e of (ys.length ? ys : up ? d : s)) { if (e.to === n) u.push(e.from.y + pinY2(e.from, e.fp, true) - pinY2(n, e.tp, false)); else u.push(e.to.y + pinY2(e.to, e.tp, false) - pinY2(n, e.fp, true)); } return u.length ? u.reduce((a, b) => a + b, 0) / u.length : n.y; }); place(l, want, GAP); } }
  let min = Infinity; for (const l of lay) for (const n of l) min = Math.min(min, n.y); for (const l of lay) for (const n of l) n.y = Math.round(n.y - min + 24);
  // routing channels
  let x = 14; const chan = []; const wires = []; for (const e of g.edges) { if (e.back) { wires.push({ e, seg: null }); continue; } const c = [e.from, ...e.pts, e.to]; for (let i = 0; i + 1 < c.length; i++) wires.push({ e, a: c[i], b: c[i + 1], fp: i ? 0 : e.fp, tp: i + 2 === c.length ? e.tp : 0, r: c[i].rank }); }
  for (let r = 0; r <= R; r++) { const w = Math.max(10, ...lay[r].map(n => n.wd)); for (const n of lay[r]) { n.x = n.t === 'in' ? x : n.t === 'out' ? x : x + (r === 0 || n.t === 'const' || n.t === 'slice' ? w - n.wd : (w - n.wd) / 2); if (n.t === 'dummy') n.x = x + w / 2; } const vs = new Map(); for (const q of wires) if (q.r === r && q.a) { const k = q.a.t === 'dummy' ? q.a.dkey : q.a.id + '.' + q.fp; if (!vs.has(k)) vs.set(k, []); vs.get(k).push(q); }
    const backs = g.edges.filter(e => e.back && (e.from.rank === r)); const tr = []; for (const [k, qs] of vs) { const y0 = qs[0].a.y + pinY2(qs[0].a, qs[0].fp, true), ys = qs.map(q => q.b.y + pinY2(q.b, q.tp, false)); const lo = Math.min(y0, ...ys), hi = Math.max(y0, ...ys); if (hi - lo < 1) { qs.forEach(q => { q.tk = -1; }); continue; } tr.push({ qs, lo, hi, down: ys.reduce((a, b) => a + b, 0) / ys.length > y0 }); } tr.sort((a, b) => a.down === b.down ? (a.down ? b.lo - a.lo : a.lo - b.lo) : a.down ? 1 : -1); const used = []; for (const t of tr) { let i = 0; while (used[i] && used[i].some(u => u.lo < t.hi + 5 && t.lo < u.hi + 5)) i++; (used[i] = used[i] || []).push(t); t.qs.forEach(q => { q.tk = i; }); const X = x + w + 14 + i * 9, y0 = t.qs[0].a.y + pinY2(t.qs[0].a, t.qs[0].fp, true), ys = [...new Set(t.qs.map(q => Math.round(q.b.y + pinY2(q.b, q.tp, false))))]; if (ys.length > 1) { const all = [Math.round(y0), ...ys], lo = Math.min(...all), hi = Math.max(...all); for (const y of ys) if (y !== lo && y !== hi) g.dots.push([X, y]); if (Math.round(y0) > lo && Math.round(y0) < hi || ys.some(y => Math.abs(y - y0) < 1)) g.dots.push([X, Math.round(y0)]); } }
    const cw = 26 + used.length * 9 + backs.length * 4; for (const q of wires) if (q.r === r && q.a) q.x = x + w + 14 + Math.max(0, q.tk) * 9; chan[r] = { x0: x + w, x1: x + w + cw, nb: 0, na: 0 }; x += w + cw; }
  const W = x + 6; let H = 0; for (const l of lay) for (const n of l) H = Math.max(H, n.y + n.h); let bt = 0; const bkey = new Map();
  for (const e of g.edges) if (e.back) { const k = e.from.id + '.' + e.fp; if (!bkey.has(k)) bkey.set(k, bt++); const lane = H + 14 + bkey.get(k) * 9; const y0 = e.from.y + pinY(e.from, e.fp, true), y1 = e.to.y + pinY(e.to, e.tp, false); const c0 = chan[e.from.rank], c1 = chan[e.to.rank - 1]; const xa = c0.x1 - 5 - (bkey.get(k) % 5) * 4, xb = c1 ? c1.x1 - 7 - ((c1.nb++) % 6) * 4 : 6 + bkey.get(k) * 3; const x0 = e.from.x + e.from.wd, xe = e.to.sel === e.tp ? e.to.x + e.to.wd / 2 : e.to.x; if (e.to.sel === e.tp) e.d = `M${x0} ${y0}H${xa}V${lane}H${xe}V${y1 - 4}`; else e.d = `M${x0} ${y0}H${xa}V${lane}H${xb}V${y1}H${xe}`; e.lab = [x0 + 3, y0 - 4]; }
  H += 20 + bt * 9;
  for (const e of g.edges) if (!e.back) { const ws = wires.filter(q => q.e === e && q.a); let d = '', px = 0, py = 0; ws.forEach((q, i) => { const xa = q.a.x + q.a.wd, ya = q.a.y + pinY2(q.a, q.fp, true); let xb = q.b.x, yb = q.b.y + pinY2(q.b, q.tp, false); if (!i) { d = `M${xa} ${ya}`; e.lab = [xa + 3, ya - 4]; } const sel = q.b.sel === q.tp && q.b.t === 'mux'; if (sel) { yb = q.b.y + q.b.h + 9; xb = q.b.x + q.b.wd / 2; } if (q.tk >= 0 || Math.abs(ya - yb) > 0.5) d += `H${q.x}V${yb}`; d += `H${xb}`; if (sel) d += `V${q.b.y + q.b.h - 5}`; px = xb; py = yb; }); e.d = d; e.end = [px, py]; }
  g.W = Math.ceil(W); g.H = Math.ceil(H); return g;
}
const pinY2 = (n, k, o) => n.t === 'dummy' ? 5 : (!o && n.sel === k) ? n.h + 9 : pinY(n, k, o);
function place(l, want, gap) { // keep order, stay as close as possible to the wanted positions
  const n = l.length; const bl = []; for (let i = 0; i < n; i++) { let b = { s: i, e: i, sum: want[i], c: 1, len: l[i].h + gap, y: want[i], off: 0 }; bl.push(b); while (bl.length > 1) { const p = bl[bl.length - 2], q = bl[bl.length - 1]; if (p.y + p.len <= q.y) break; bl.pop(); bl.pop(); const m = { s: p.s, e: q.e, sum: p.sum + q.sum - q.c * p.len, c: p.c + q.c, len: p.len + q.len }; m.y = m.sum / m.c; bl.push(m); } }
  for (const b of bl) { let y = b.y; for (let i = b.s; i <= b.e; i++) { l[i].y = y; y += l[i].h + gap; } }
}

const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
function svg(g) {
  const o = [`<svg class="rtl-svg" viewBox="0 0 ${g.W} ${g.H}" width="${g.W}" height="${g.H}" style="width:${g.W}px;max-width:100%;min-width:${Math.round(g.W * 0.7)}px" role="img" aria-label="Sơ đồ mạch của module ${esc(g.name)}">`]; const seen = new Set();
  for (const e of g.edges) o.push(`<path class="rw${e.w > 1 ? ' bus' : ''}" d="${e.d}" data-net="${esc(e.net || '')}" data-w="${e.w}"><title>${esc(e.net ? e.net.split('.').slice(1).join('.') : 'dây trong mạch')} (${e.w} bit)</title></path>`);
  for (const d of g.dots) o.push(`<circle class="rd" cx="${d[0]}" cy="${d[1]}" r="2.6"/>`); const srcs = new Map(); for (const e of g.edges) { const k = e.from.id + '.' + e.fp; srcs.set(k, (srcs.get(k) || 0) + 1); }
  for (const e of g.edges) { const k = e.from.id + '.' + e.fp; if (seen.has(k)) continue; seen.add(k); if (e.from.t === 'const') continue; const nm = e.net && !['in'].includes(e.from.t) && e.net.split('.').length <= 3 ? e.net.split('.').pop() : ''; const dup = e.from.t === 'ff' && nm === e.from.label; o.push(`<text class="rn" x="${e.lab[0]}" y="${e.lab[1]}">${esc(dup ? '' : nm)}${e.w > 1 ? `<tspan class="rb">${nm && !dup ? ' ' : ''}/${e.w}</tspan>` : ''}</text>`); if (e.net) o.push(`<text class="rv" data-net="${esc(e.net)}" x="${e.lab[0]}" y="${e.lab[1] + 14}"></text>`); }
  for (const n of g.nodes) o.push(shape(n)); o.push('</svg>'); return o.join('');
}
function shape(n) {
  const { x, y, wd: w, h, t } = n, cx = x + w / 2, cy = y + h / 2; const T = (s, X, Y, c, a) => `<text class="${c}" x="${X}" y="${Y}"${a ? ` text-anchor="${a}"` : ''}>${esc(s)}</text>`; let s = `<g class="rg r-${t}">`;
  const pins = () => n.ins.map((i, k) => T(i.name, x + 5, y + pinY(n, k, false) + 4, 'rp')).join('') + n.outs.map((p, k) => T(p, x + w - 5, y + pinY(n, k, true) + 4, 'rp', 'end')).join('');
  if (t === 'in' || t === 'out') { const a = 8; s += `<path d="M${x} ${y}H${x + w - a}L${x + w} ${cy}L${x + w - a} ${y + h}H${x}Z"/>` + T(n.label, x + (w - a) / 2 + 2, cy + 4.5, 'rl', 'middle'); }
  else if (t === 'const') s += T(n.label, x + w - 3, cy + 4, 'rc' + (n.bad ? ' bad' : ''), 'end');
  else if (t === 'gate') { const L = n.label, inv = /^(N|XN)/.test(L) && L !== 'NOT' ? 1 : 0, r = inv ? 7 : 0, W = w - r; const b = L.replace(/^N(AND|OR)$/, '$1').replace('XNOR', 'XOR');
    if (b === 'AND') s += `<path d="M${x} ${y}H${x + W / 2}A${W / 2} ${h / 2} 0 0 1 ${x + W / 2} ${y + h}H${x}Z"/>`; else if (b === 'OR' || b === 'XOR') { s += `<path d="M${x} ${y}Q${x + W * .7} ${y} ${x + W} ${cy}Q${x + W * .7} ${y + h} ${x} ${y + h}Q${x + 11} ${cy} ${x} ${y}Z"/>`; if (b === 'XOR') s += `<path class="nf" d="M${x - 5} ${y}Q${x + 6} ${cy} ${x - 5} ${y + h}"/>`; } else { const q = L === 'NOT' ? 7 : 0; s += `<path d="M${x} ${y}L${x + w - q} ${cy}L${x} ${y + h}Z"/>`; if (q) s += `<circle cx="${x + w - 3.5}" cy="${cy}" r="3.5"/>`; }
    if (inv) s += `<circle cx="${x + w - 3.5}" cy="${cy}" r="3.5"/>`; s += T(L === 'NOT' || L === 'BUF' || L === 'TRI' ? '' : L, x + W / 2 + (b === 'AND' ? -1 : 2), cy + 3.5, 'rgl', 'middle') + (n.reduce ? T(`${n.reduce} bit`, cx - 4, y + h + 11, 'rn', 'middle') : ''); }
  else if (t === 'mux') { s += `<path d="M${x} ${y}L${x + w} ${y + 9}V${y + h - 9}L${x} ${y + h}Z"/>`; n.ins.forEach((i, k) => { if (k !== n.sel) s += T(i.name, x + 4, y + pinY(n, k, false) + 4, 'rp'); }); }
  else if (t === 'arith' || t === 'cmp') { s += t === 'arith' && n.label.length === 1 ? `<circle cx="${cx}" cy="${cy}" r="${Math.min(w, h) / 2}"/><path class="nf rwl" d="M${x} ${cy - h / 4}H${cx - 14}M${x} ${cy + h / 4}H${cx - 14}M${cx + 19} ${cy}H${x + w}"/>` : `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="6"/>`; s += T(n.label, cx, cy + 6, 'rop', 'middle'); }
  else if (t === 'slice' || t === 'concat') s += `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="3"/>` + T(n.label, cx, cy + 4, 'rp', 'middle');
  else if (t === 'ff') { s += `<rect x="${x}" y="${y}" width="${w}" height="${h}"/>` + T(n.label, cx, y + 15, 'rl', 'middle') + pins(); if (n.rv !== null && n.rv !== undefined) s += T(`reset = ${n.rv.replace(/^\d+'d/, '')}`, cx, y + h + 11, 'rn', 'middle'); }
  else { s += `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="4"/>` + T(n.label, cx, y + 16, 'rl', 'middle') + (n.sub ? T(n.sub, cx, y + 29, 'rn', 'middle') : '') + pins(); }
  return s + '</g>';
}

// sim: an elaborated Sim. path: 'tb.dut' or a module name. Returns {svg, notes} or {error}.
VL.schematic = function (sim, sc) { try { const g = layout(build(sim, sc)); if (!g.nodes.length || !g.edges.length) return { error: 'Module này không có mạch nào để vẽ.' }; return { svg: svg(g), notes: g.notes, W: g.W, H: g.H, g }; } catch (e) { if (e instanceof Skip || e instanceof VL.VErr) return { error: e.message }; return { error: 'Chưa vẽ được sơ đồ của module này.', internal: e.stack }; } };
VL.scopes = function (sim) { const r = []; const go = s => { if (s.kind === 'module') r.push(s); for (const k of s.kids.values()) if (k.kind !== 'block') go(k); }; sim.tops.forEach(go); return r; };
})(globalThis);
