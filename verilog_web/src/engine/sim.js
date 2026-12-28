// Elaboration and event-driven simulation of the AST from parser.js.
// Four-state values are aval/bval BigInt pairs: 0=(0,0) 1=(1,0) z=(0,1) x=(1,1), as in the Verilog VPI.
(function (root) {
'use strict';
const VL = root.VL, VErr = VL.VErr;
const M = [0n]; const mask = w => M[w] !== undefined ? M[w] : (M[w] = (1n << BigInt(w)) - 1n);
const B = BigInt, V = (a, b) => ({ a, b });
const T1 = V(1n, 0n), T0 = V(0n, 0n), TX = V(1n, 1n);
const xs = w => V(mask(w), mask(w)), zs = w => V(0n, mask(w));
VL.mask = mask;

// ---------------------------------------------------------------- formatting
const toSigned = (a, w) => (a >> B(w - 1)) & 1n ? a - (1n << B(w)) : a;
function fmtBits(v, w, k) { // k bits per digit
  let s = ''; const f = mask(k);
  for (let i = 0; i < w; i += k) { const n = Math.min(k, w - i), mm = mask(n), a = (v.a >> B(i)) & mm, b = (v.b >> B(i)) & mm; let c;
    if (!b) c = a.toString(16); else if (b === mm && a === mm) c = 'x'; else if (b === mm && !a) c = 'z'; else c = (a & b) ? 'X' : 'Z'; s = c + s; }
  return s;
}
function fmtDec(v, w, s) { if (v.b) { const m = mask(w); if (v.b === m && v.a === m) return 'x'; if (v.b === m && !v.a) return 'z'; return (v.a & v.b) ? 'X' : 'Z'; } return (s ? toSigned(v.a, w) : v.a).toString(); }
const fmtStr = (v, w) => { let s = ''; for (let i = Math.ceil(w / 8) - 1; i >= 0; i--) { const c = Number((v.a >> B(i * 8)) & 255n); if (c) s += String.fromCharCode(c); } return s; };
VL.fmt = function (v, w, base, signed) { // compact text for waves and tables
  if (base === 'b') return fmtBits(v, w, 1); if (base === 'h') return fmtBits(v, w, 4); if (base === 'o') return fmtBits(v, w, 3); if (base === 's') return fmtStr(v, w); return fmtDec(v, w, signed || base === 'sd');
};

// ---------------------------------------------------------------- $random (IEEE 1364-2005 annex)
const fb = new DataView(new ArrayBuffer(4));
function uniform(st, start, end) { let sd = st.v | 0; if (sd === 0) sd = 259341593; const a = start, b = end; sd = (Math.imul(69069, sd) + 1) | 0; st.v = sd; fb.setUint32(0, (sd >>> 9) | 0x3f800000); let c = fb.getFloat32(0); c = c + c * 0.00000011920928955078125; return (b - a) * (c - 1.0) + a; }
function random(st) { let r = (uniform(st, -2147483648, 2147483647) + 2147483648.0) / 4294967295.0; r = r * 4294967296.0 - 2147483648.0; return (r >= 0 ? Math.trunc(r) : Math.trunc(r - 1)) | 0; }

// ---------------------------------------------------------------- elaborated objects
class Sig {
  constructor(name, type, w, msb, lsb, signed) { this.name = name; this.type = type; this.w = w; this.msb = msb; this.lsb = lsb; this.s = signed; this.a = mask(w); this.b = this.a; this.watch = []; this.net = type !== 'reg' && type !== 'integer' && type !== 'time' && type !== 'real' && type !== 'event'; if (this.net) this.a = 0n; this.drv = null; this.rec = null; this.mem = null; this.dir = ''; this.forced = false; this.real = type === 'real'; this.r = 0; }
}
class Scope {
  constructor(name, parent, mod, kind) { this.name = name; this.parent = parent; this.mod = mod; this.kind = kind; this.syms = new Map(); this.kids = new Map(); this.path = parent && parent.path ? parent.path + '.' + name : name; this.modScope = kind === 'module' ? this : parent && parent.modScope; }
  find(n) { let s = this; while (s) { const v = s.syms.get(n); if (v) return v; if (s.kind === 'module') return null; s = s.parent; } return null; }
}

function dist(a, b) { const d = Array.from({ length: a.length + 1 }, (_, i) => [i]); for (let j = 0; j <= b.length; j++) d[0][j] = j; for (let i = 1; i <= a.length; i++) for (let j = 1; j <= b.length; j++) d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1)); return d[a.length][b.length]; }
function near(n, list) { let best = null, bd = 3; for (const c of list) { const d = c.toLowerCase() === n.toLowerCase() ? 0.5 : dist(n, c); if (d < bd && d < Math.max(2, n.length / 2)) { bd = d; best = c; } } return best; }

class Sim {
  constructor(mods, opt) {
    this.mods = mods; this.opt = Object.assign({ maxTime: 1e12, maxOps: 4e6, maxOut: 4000, wallMs: 8000, trace: false, maxTrace: 4000, files: {}, plus: {}, params: {} }, opt);
    this.warn = []; this.out = []; this.line = ''; this.sigs = []; this.now = 0; this.act = []; this.ina = []; this.nba = []; this.fut = new Map(); this.heap = []; this.ops = 0; this.mon = null; this.strobes = []; this.done = false; this.rnd = { v: 0 }; this.trace = []; this.fds = new Map(); this.nfd = 3; this.wset = new Set(); this.finals = 0; this.defer = []; this.ctx = null; this.cur = null; this.errs = 0;
    this.outFiles = {}; this.tf = null;
  }
  warning(msg, n, code) { const k = msg + (n ? n.file + n.line : ''); if (this.wset.has(k)) return; this.wset.add(k); this.warn.push({ msg, line: n ? n.line : 0, file: n ? n.file : '', code }); }
  err(m, n) { throw new VErr(m, n); }

  // ---- hierarchy
  elaborate(top) {
    const ms = [...this.mods.values()]; if (!ms.length) throw new VErr('Chưa có module nào trong code.', null);
    const used = new Set(); const scan = items => { for (const i of items) { if (i.k === 'inst') used.add(i.mod); if (i.k === 'gfor' || i.k === 'gblk') scan(i.blk.items); if (i.k === 'gif') { scan(i.a.items); if (i.b) scan(i.b.items); } if (i.k === 'gcase') i.arms.forEach(a => scan(a.blk.items)); } };
    ms.forEach(m => scan(m.items));
    let tops = top ? [this.mods.get(top)] : ms.filter(m => !used.has(m.name)); if (top && !tops[0]) throw new VErr(`Không tìm thấy module '${top}'.`, null);
    if (!tops.length) throw new VErr('Không xác định được module trên cùng: các module gọi vòng lẫn nhau.', ms[0]);
    let prec = -9; for (const m of ms) if (m.ts) prec = Math.min(prec, m.ts[1]); this.prec = prec;
    this.tops = []; this.root = new Scope('', null, null, 'root');
    for (const m of tops) { const s = this.inst(m, m.name, null, this.opt.params, null, 0); this.tops.push(s); this.root.kids.set(m.name, s); }
    for (const f of this.defer) f();   // behaviour is compiled after every name exists
    this.defer = null; return this;
  }
  inst(m, name, parent, pov, at, depth) {
    if (depth > 60) this.err(`Module '${m.name}' tự chứa chính nó.`, at);
    const sc = new Scope(name, parent, m, 'module'); sc.ts = m.ts || [-9, -9]; sc.depth = depth; sc.over = pov || {}; sc.defp = {}; sc.portMap = new Map(); sc.pnames = [];
    for (const k in sc.over) if (!m.items.some(i => i.k === 'param' && i.name === k && !i.local)) this.err(`Module '${m.name}' không có parameter tên '${k}'.`, at);
    // non-ANSI port headers: 'input a;' plus 'reg a;' describe one signal
    this.items(m.items, sc);
    for (const p of m.ports) { const s = sc.syms.get(p); if (!s || !s.dir) this.err(`Cổng '${p}' của module '${m.name}' chưa khai báo input hay output.`, m); sc.pnames.push(p); }
    return sc;
  }
  items(items, sc) {
    for (const it of items) if (it.k === 'defparam') { const p = it.path.path; if (!p || p.length !== 2) this.err('defparam chỉ hỗ trợ dạng tên_instance.PARAM.', it); (sc.defp[p[0].n] = sc.defp[p[0].n] || {})[p[1].n] = this.konst(it.val, sc); }
    for (const it of items) if (it.k === 'func' || it.k === 'task') { if (sc.syms.has(it.name)) this.err(`'${it.name}' đã được khai báo.`, it); sc.syms.set(it.name, { kind: it.k, def: it, scope: sc }); }
    for (const it of items) this.item(it, sc);
  }
  item(it, sc) {
    switch (it.k) {
      case 'param': { const o = sc.over && !it.local && sc.over[it.name]; let v; if (o !== undefined && o !== false && sc.kind === 'module') v = o; else v = this.konst(it.val, sc);
        if (it.range && !v.real) { const [ms, ls] = this.rng(it.range, sc); const w = Math.abs(ms - ls) + 1; v = { w, s: it.signed, ...this.ext(v, v.w, w, v.s) }; } else if (it.signed && !v.real) v = { ...v, s: true };
        if (sc.syms.has(it.name)) this.err(`'${it.name}' đã được khai báo ở trên.`, it); sc.syms.set(it.name, { kind: 'param', v, local: it.local, line: it.line }); break; }
      case 'genvar': break;
      case 'decl': this.decl(it, sc); break;
      case 'assign': this.defer.push(() => this.contAssign(it, sc)); break;
      case 'gate': this.gate(it, sc); break;
      case 'always': case 'initial': this.defer.push(() => this.proc(it, sc)); break;
      case 'inst': this.instance(it, sc); break;
      case 'gfor': { const nm = it.blk.name || this.autogen(sc); let v = this.kint(it.init, sc), n = 0; for (;;) { const t = new Scope('', sc, sc.mod, 'gen'); t.syms.set(it.v, { kind: 'param', v: { w: 32, s: true, ...this.i32(v) } }); if (!this.kint(it.cond, t)) break; if (++n > 4096) this.err('generate for lặp quá 4096 lần. Kiểm tra điều kiện dừng.', it);
        const g = new Scope(`${nm}[${v}]`, sc, sc.mod, 'gen'); g.syms.set(it.v, t.syms.get(it.v)); g.defp = {}; sc.kids.set(g.name, g); this.items(it.blk.items, g); v = this.kint(it.step, t); } break; }
      case 'gif': { const c = this.kint(it.cond, sc), b = c ? it.a : it.b; const nm = this.autogen(sc); if (b) this.genblk(b, sc, nm); break; }
      case 'gcase': { const v = this.konst(it.e, sc); let hit = null; for (const a of it.arms) if (!a.d && a.es.some(e => this.konst(e, sc).a === v.a)) { hit = a; break; } hit = hit || it.arms.find(a => a.d); const nm = this.autogen(sc); if (hit) this.genblk(hit.blk, sc, nm); break; }
      case 'gblk': this.genblk(it.blk, sc, this.autogen(sc)); break;
    }
  }
  autogen(sc) { sc.ngen = (sc.ngen || 0) + 1; return 'genblk' + sc.ngen; }
  genblk(b, sc, nm) { if (!b.name && b.items.length === 1 && (b.items[0].k === 'gif' || b.items[0].k === 'gcase')) return this.item(b.items[0], sc); const g = new Scope(b.name || nm, sc, sc.mod, 'gen'); g.defp = {}; sc.kids.set(g.name, g); this.items(b.items, g); }
  rng(r, sc) { const a = this.kint(r[0], sc), b = this.kint(r[1], sc); return [a, b]; }
  decl(it, sc) {
    let msb = 0, lsb = 0, w = 1, signed = !!it.signed, type = it.type; if (it.range) { [msb, lsb] = this.rng(it.range, sc); w = Math.abs(msb - lsb) + 1; if (w > 65536) this.err(`'${it.name}' rộng ${w} bit, quá lớn.`, it); } else if (type === 'integer') { msb = 31; w = 32; signed = true; } else if (type === 'time') { msb = 63; w = 64; } if (type === 'realtime') type = 'real'; if (type === 'time') type = 'reg';
    const old = sc.syms.get(it.name); let s;
    if (old) { if (old instanceof Sig && !!old.dir !== !!it.dir && !old.merged) { s = old; s.merged = true; if (it.range && s.w !== w && (it.range && (s.hasR || !it.dir))) { if (s.hasR) this.err(`'${it.name}' được khai báo hai lần với độ rộng khác nhau (${s.w} bit và ${w} bit).`, it); } if (it.range) { s.w = w; s.msb = msb; s.lsb = lsb; } if (it.dir) s.dir = it.dir; if (signed) s.s = true; if (['reg', 'integer'].includes(type)) { s.type = type; s.net = false; } s.a = s.net ? 0n : mask(s.w); s.b = mask(s.w); if (s.dir === 'input' && !s.net) this.err(`Cổng input '${it.name}' không được là reg: giá trị của nó do bên ngoài đưa vào.`, it); }
      else this.err(`'${it.name}' đã được khai báo ở dòng ${old.line || '?'}.`, it); }
    else { s = new Sig(it.name, type, w, msb, lsb, signed); s.line = it.line; s.file = it.file; s.hasR = !!it.range; s.dir = it.dir || ''; if (s.dir === 'input' && !s.net) this.err(`Cổng input '${it.name}' không được là reg: giá trị của nó do bên ngoài đưa vào.`, it); if (s.dir === 'inout' && !s.net) this.err(`Cổng inout '${it.name}' phải là wire.`, it); s.path = sc.path + '.' + it.name; s.scope = sc; sc.syms.set(it.name, s); if (type !== 'event') this.sigs.push(s); if (type === 'supply1') { s.a = mask(w); s.b = 0n; s.konst = true; } if (type === 'supply0') { s.a = 0n; s.b = 0n; s.konst = true; } }
    if (it.dims && it.dims.length) { if (it.dims.length > 1) s.dims = it.dims.map(d => { const [a, b] = this.rng(d, sc); return [Math.min(a, b), Math.max(a, b)]; }); /* several dimensions are stored as one long array, see nd() */ const [lo, hi] = s.dims ? [0, s.dims.reduce((p, [a, b]) => p * (b - a + 1), 1) - 1] : this.rng(it.dims[0], sc); s.lo = Math.min(lo, hi); s.hi = Math.max(lo, hi); s.desc = lo > hi; const n = s.hi - s.lo + 1; if (n > 1 << 20) this.err(`Mảng '${it.name}' có ${n} ô, quá lớn.`, it); s.mem = Array.from({ length: n }, () => s.net ? zs(s.w) : xs(s.w)); }
    if (it.assign) this.defer.push(() => this.contAssign({ lhs: { k: 'id', path: [{ n: it.name }], line: it.line, file: it.file }, rhs: it.assign, delay: it.delay, line: it.line, file: it.file }, sc));
    else if (it.init) { if (s.net) this.err(`'${it.name}' là wire nên không có giá trị khởi tạo kiểu này.`, it); this.defer.push(() => { const e = this.cx(it.init, sc, s.w, true); const st = this.setter(s); this.act.push(() => { if (s.real) s.r = this.cr(it.init, sc)(); else { const v = e.ev(); st(v.a, v.b); if (!s.real) s.init0 = [s.a, s.b]; } }); }); }
  }
  gate(it, sc) {
    const id = it.args, L = { line: it.line, file: it.file }; const mk = (lhs, rhs) => this.defer.push(() => this.contAssign({ lhs: this.asLv(lhs), rhs, delay: it.delay, gate: it.g, ...L }, sc)); const g = it.g;
    if (g === 'not' || g === 'buf') { const inp = id[id.length - 1]; for (let i = 0; i < id.length - 1; i++) mk(id[i], g === 'not' ? { k: 'un', op: '~', e: inp, ...L } : { k: 'bin', op: '|', l: inp, r: { k: 'num', w: 1, s: false, a: 0n, b: 0n, ...L }, ...L }); return; }
    if (/if/.test(g)) { if (id.length !== 3) this.err(`Cổng ${g} cần đúng 3 chân: (output, input, control).`, it); const z = { k: 'num', w: 1, s: false, a: 0n, b: 1n, ...L }; const d = g.startsWith('not') ? { k: 'un', op: '~', e: id[1], ...L } : id[1]; const on = g.endsWith('1'); mk(id[0], { k: 'cond', c: id[2], a: on ? d : z, b: on ? z : d, ...L }); return; }
    if (id.length < 3) this.err(`Cổng ${g} cần ít nhất 2 input.`, it);
    const op = { and: '&', nand: '&', or: '|', nor: '|', xor: '^', xnor: '^' }[g]; let e = id[1]; for (let i = 2; i < id.length; i++) e = { k: 'bin', op, l: e, r: id[i], ...L }; if (/^(nand|nor|xnor)$/.test(g)) e = { k: 'un', op: '~', e, ...L }; mk(id[0], e);
  }
  asLv(e) { if (!['id', 'sel', 'part', 'concat'].includes(e.k)) this.err('Chân output của cổng phải nối với một tên tín hiệu.', e); return e; }
  instance(it, sc) {
    const m = this.mods.get(it.mod); if (!m) { const g = near(it.mod, [...this.mods.keys()]); this.err(`Không có module nào tên '${it.mod}'.` + (g ? ` Ý bạn là '${g}'?` : ''), it); }
    if (it.arr) this.err('Trang này chưa hỗ trợ mảng instance. Dùng generate for.', it);
    if (sc.syms.has(it.name) || sc.kids.has(it.name)) this.err(`Tên '${it.name}' đã được dùng.`, it);
    const pov = {}, pn = m.items.filter(i => i.k === 'param' && !i.local).map(i => i.name); const names = m.params.length ? m.params : pn;
    if (it.params) it.params.forEach((p, i) => { if (!p.e) return; const n = p.n || names[i]; if (!n) this.err(`Module '${it.mod}' chỉ có ${names.length} parameter.`, it); pov[n] = this.konst(p.e, sc); });
    Object.assign(pov, (sc.defp || {})[it.name] || {});
    const child = this.inst(m, it.name, sc, pov, it, sc.modScope.depth + 1); sc.kids.set(it.name, child); child.isInst = true;
    const byName = it.conns.some(c => c.n); if (byName && it.conns.some(c => !c.n)) this.err('Không trộn hai cách nối cổng (theo tên và theo thứ tự) trong một instance.', it);
    if (!byName && it.conns.length > child.pnames.length) this.err(`Module '${it.mod}' có ${child.pnames.length} cổng nhưng instance '${it.name}' nối ${it.conns.length} tín hiệu.`, it);
    const seen = new Set();
    it.conns.forEach((c, i) => { const pn = c.n || child.pnames[i]; if (!child.pnames.includes(pn)) { const g = near(pn, child.pnames); this.err(`Module '${it.mod}' không có cổng '${pn}'.` + (g ? ` Ý bạn là '${g}'?` : ''), c); } if (seen.has(pn)) this.err(`Cổng '${pn}' được nối hai lần.`, c); seen.add(pn); if (c.e) this.port(child, pn, c.e, sc, c, it); });
    for (const p of child.pnames) if (!seen.has(p) && child.syms.get(p).dir === 'input') this.warning(`Cổng input '${p}' của instance '${it.name}' không được nối nên có giá trị z.`, it, 'port');
  }
  port(child, pn, e, sc, c, it) {
    const p = child.syms.get(pn); const L = { line: c.line, file: c.file }; const pid = { k: 'id', path: [{ n: pn }], ...L };
    this.implicit(e, sc);
    if (p.dir === 'inout') { const s = e.k === 'id' && e.path.length === 1 && sc.find(e.path[0].n); if (!(s instanceof Sig) || s.w !== p.w || !s.net) this.err(`Cổng inout '${pn}' phải nối với một wire cùng độ rộng.`, c); child.syms.set(pn, s); (s.alias = s.alias || []).push(p); this.sigs.splice(this.sigs.indexOf(p), 1); return; }
    this.defer.push(() => {
      const w = this.type(e, sc); if (w.w !== p.w && !(e.k === 'num' && !e.sized)) this.warning(`Cổng '${pn}' của '${it.name}' rộng ${p.w} bit nhưng nối với tín hiệu ${w.w} bit.`, c, 'width');
      if (p.dir === 'input') this.contAssign({ lhs: pid, rhs: e, ...L, port: true }, child, sc); else { if (!['id', 'sel', 'part', 'concat'].includes(e.k)) this.err(`Cổng output '${pn}' phải nối với một wire.`, c); this.contAssign({ lhs: e, rhs: pid, ...L, port: true, out: pn, inst: it.name }, sc, child); }
    });
  }
  implicit(e, sc) { if (e.k === 'id' && e.path.length === 1 && !sc.find(e.path[0].n)) { const n = e.path[0].n; if (sc.mod.nettype === 'none') this.err(`'${n}' chưa được khai báo.`, e); this.defer.push(() => 0); const later = sc.mod.items.some(i => i.k === 'decl' && i.name === n) ; if (later) this.err(`'${n}' được dùng trước khi khai báo. Chuyển dòng khai báo lên trên.`, e); this.decl({ name: n, type: 'wire', line: e.line, file: e.file }, sc); this.warning(`'${n}' chưa được khai báo nên Verilog tự tạo một wire 1 bit. Nếu tín hiệu rộng hơn, hãy khai báo wire.`, e, 'implicit'); } else if (e.k === 'concat') e.l.forEach(x => this.implicit(x, sc)); }

  // ---- name lookup
  look(e, sc) {
    const p = e.path; let s = sc.find(p[0].n);
    if (p.length === 1) { if (s) return s; const all = []; for (let q = sc; q && q.kind !== 'root'; q = q.parent) { all.push(...q.syms.keys()); if (q.kind === 'module') break; } const g = near(p[0].n, all); if (this.scopeUp(p[0], sc)) this.err(`'${p[0].n}' là tên của một khối hoặc instance, không phải tín hiệu.`, e); this.err(`Tín hiệu '${p[0].n}' chưa được khai báo.` + (g ? ` Ý bạn là '${g}'?` : ''), e); }
    let q = this.scopeUp(p[0], sc); if (!q) this.err(`Không tìm thấy instance hoặc khối '${p[0].n}'.`, e);
    for (let i = 1; i < p.length - 1; i++) { const k = this.seg(p[i], sc); const n = q.kids.get(k); if (!n) this.err(`Không tìm thấy '${k}' trong '${q.path}'.`, e); q = n; }
    s = q.syms.get(p[p.length - 1].n); if (!s) { const g = near(p[p.length - 1].n, [...q.syms.keys()]); this.err(`Trong '${q.path}' không có '${p[p.length - 1].n}'.` + (g ? ` Ý bạn là '${g}'?` : ''), e); } return s;
  }
  seg(x, sc) { return x.i ? `${x.n}[${this.kint(x.i, sc)}]` : x.n; }
  scopeUp(x, sc) { const k = this.seg(x, sc); for (let s = sc; s; s = s.parent) { if (s.kids.has(k)) return s.kids.get(k); if (s.name === k && s.kind === 'module') return s; if (!s.parent) break; } return this.root.kids.get(k) || null; }

  // ---- constants
  i32(v) { return V(B(v) & 0xffffffffn, 0n); }
  konst(e, sc) { const t = this.type(e, sc); if (t.real) return { real: true, r: this.cr(e, sc)(), w: 64, s: true, a: 0n, b: 0n }; const c = this.cx(e, sc); for (const d of c.deps) if (d instanceof Sig) this.err(`Ở đây cần một hằng số nhưng '${d.name}' là tín hiệu, giá trị thay đổi khi mạch chạy.`, e); const v = c.ev(); return { w: c.w, s: c.s, a: v.a, b: v.b }; }
  kint(e, sc) { const v = this.konst(e, sc); if (v.real) return Math.round(v.r); if (v.b) this.err('Hằng số này có giá trị x hoặc z.', e); return Number(v.s ? toSigned(v.a, v.w) : v.a); }

  // ---- expression types
  type(e, sc) { e = this.nd(e, sc);
    switch (e.k) {
      case 'num': return { w: e.w, s: e.s }; case 'real': return { w: 64, s: true, real: true }; case 'str': return { w: Math.max(8, e.v.length * 8), s: false }; case 'par': return this.type(e.e, sc);
      case 'id': { const s = this.look(e, sc); if (s.kind === 'param') return { w: s.v.w, s: s.v.s, real: s.v.real }; if (!(s instanceof Sig)) this.err(`'${e.path[0].n}' là ${s.kind === 'func' ? 'function: phải gọi kèm đối số trong ngoặc' : 'task, không có giá trị'}.`, e); if (s.mem) this.err(`'${s.name}' là mảng bộ nhớ: phải chỉ rõ ô nào, ví dụ ${s.name}[i].`, e); if (s.type === 'event') this.err(`'${s.name}' là event, không có giá trị.`, e); return { w: s.w, s: s.s, real: s.real }; }
      case 'sel': { const m = this.memOf(e.e, sc); if (m) return { w: m.w, s: m.s }; const t = this.type(e.e, sc); if (t.real) this.err('Không lấy bit của số thực được.', e); return { w: 1, s: false }; }
      case 'part': { if (e.mode === ':') { const a = this.kint(e.m, sc), b = this.kint(e.l, sc); return { w: Math.abs(a - b) + 1, s: false }; } const w = this.kint(e.l, sc); if (w < 1) this.err('Số bit của đoạn phải lớn hơn 0.', e); return { w, s: false }; }
      case 'concat': { let w = 0; for (const x of e.l) { if (x.k === 'num' && !x.sized) this.err(`Trong phép ghép { }, số ${x.txt} phải có độ rộng rõ ràng, ví dụ 1'b0.`, x); if (this.zrep(x, sc)) continue; w += this.type(x, sc).w; } if (!w) this.err('Phép ghép { } này rộng 0 bit.', e); return { w, s: false }; }
      case 'repl': { const n = this.kint(e.n, sc); if (n < 1) this.err('Số lần lặp trong {n{...}} phải lớn hơn 0.', e); return { w: n * this.type(e.e, sc).w, s: false }; }
      case 'un': { if (['+', '-', '~'].includes(e.op)) return this.type(e.e, sc); return { w: 1, s: false }; }
      case 'bin': { const o = e.op; if (['==', '!=', '===', '!==', '<', '<=', '>', '>=', '&&', '||'].includes(o)) return { w: 1, s: false }; const l = this.type(e.l, sc); if (['<<', '>>', '<<<', '>>>'].includes(o)) return l; const r = this.type(e.r, sc); if (o === '**') return l.real || r.real ? { w: 64, s: true, real: true } : l; return { w: Math.max(l.w, r.w), s: l.s && r.s, real: l.real || r.real }; }
      case 'cond': { const a = this.type(e.a, sc), b = this.type(e.b, sc); return { w: Math.max(a.w, b.w), s: a.s && b.s, real: a.real || b.real }; }
      case 'call': { const f = this.look(e.name, sc); if (f.kind !== 'func') this.err(`'${e.name.path[0].n}' không phải function.`, e); const F = this.fn(f); return { w: F.ret.w, s: F.ret.s, real: F.ret.real }; }
      case 'sysf': switch (e.name) { case '$signed': case '$unsigned': { if (e.args.length !== 1) this.err(`${e.name} cần đúng một đối số.`, e); return { w: this.type(e.args[0], sc).w, s: e.name === '$signed' }; } case '$time': return { w: 64, s: false }; case '$realtime': case '$itor': case '$bitstoreal': return { w: 64, s: true, real: true }; case '$stime': case '$urandom': case '$urandom_range': return { w: 32, s: false }; case '$random': case '$clog2': case '$rtoi': case '$fopen': case '$feof': case '$fgetc': case '$fgets': case '$fscanf': case '$sscanf': case '$value$plusargs': case '$test$plusargs': case '$bits': return { w: 32, s: true }; } this.err(`Trang này chưa hỗ trợ ${e.name}.`, e);
    }
    this.err('Biểu thức không hợp lệ.', e);
  }
  // mem[i][j] of a multi-dimensional array -> mem[i * N + j]; an index outside its own range becomes an address outside the array.
  nd(e, sc) {
    if (e.k !== 'sel' && e.k !== 'part') return e; const ix = []; let r = e; while (r.k === 'sel' || r.k === 'part') { ix.unshift(r); r = r.e; } if (r.k !== 'id') return e; const s = this.look(r, sc); if (!(s instanceof Sig) || !s.dims) return e; const D = s.dims, n = D.length, L = { line: e.line, file: e.file };
    if (e.flat) return e; if (ix.length === 2 && ix[0].flat) return e; if (ix.length < n || ix.slice(0, n).some(x => x.k !== 'sel')) this.err(`'${s.name}' là mảng ${n} chiều: phải ghi đủ ${n} chỉ số, ví dụ ${s.name}${'[i]'.repeat(n)}.`, e); if (ix.length > n + 1) this.err('Quá nhiều chỉ số.', e);
    const num = v => ({ k: 'num', w: 32, s: true, a: B(v), b: 0n, sized: false, txt: String(v), ...L }), bin = (op, l, q) => ({ k: 'bin', op, l, r: q, ...L }); let at = null, ok = null; D.forEach(([lo, hi], d) => { const i = ix[d].i, z = lo ? bin('-', i, num(lo)) : i, c = bin('&&', bin('>=', i, num(lo)), bin('<=', i, num(hi))); at = at ? bin('+', bin('*', at, num(hi - lo + 1)), z) : z; ok = ok ? bin('&&', ok, c) : c; });
    const f = { k: 'sel', flat: true, e: r, i: { k: 'cond', c: ok, a: at, b: num(s.hi + 1), ...L }, ...L }; return ix.length === n ? f : { ...e, e: f };
  }
  memOf(e, sc) { if (e.k !== 'id') return null; const s = this.look(e, sc); return s instanceof Sig && s.mem ? s : null; }
  ext(v, from, to, s) { if (to <= from) return to === from ? v : V(v.a & mask(to), v.b & mask(to)); if (!s) return v; const top = B(from - 1), f = mask(to) ^ mask(from); const a = (v.a >> top) & 1n, b = (v.b >> top) & 1n; return a || b ? V(a ? v.a | f : v.a, b ? v.b | f : v.b) : v; }

  // Compile an expression. Result: {w, s, ev, deps}. W/S are pushed down to context-determined operands.
  cx(e, sc, ctx, keep) { const save = this.ctx; const deps = this.ctx = new Set(); try { const t = this.type(e, sc); const w = Math.max(ctx || 0, t.w); if (t.real) { const f = this.cr(e, sc); return { w: ctx || 32, s: true, real: true, deps, ev: () => { const r = f(); return V(B(Math.round(r)) & mask(ctx || 32), 0n); } }; } return { w, s: t.s, ev: this.g(e, w, t.s, sc), deps }; } finally { this.ctx = save; if (save) for (const d of deps) save.add(d); } }
  zrep(x, sc) { return x.k === 'repl' && this.kint(x.n, sc) === 0; } // {0{a}} is allowed inside { } and adds nothing
  self(e, sc) { const t = this.type(e, sc); return { w: t.w, s: t.s, ev: this.g(e, t.w, t.s, sc) }; }
  truth(e, sc) { const t = this.type(e, sc); if (t.real) { const f = this.cr(e, sc); return () => f() !== 0 ? 1 : 0; } const f = this.g(e, t.w, t.s, sc); return () => { const v = f(); return v.b ? ((v.a & ~v.b) ? 1 : 2) : v.a ? 1 : 0; }; }  // 0 false, 1 true, 2 unknown
  cr(e, sc) { // real-valued
    const t = this.type(e, sc); if (!t.real) { const c = this.self(e, sc); return () => { const v = c.ev(); return v.b ? 0 : Number(c.s ? toSigned(v.a, c.w) : v.a); }; }
    switch (e.k) {
      case 'real': return () => e.v; case 'par': return this.cr(e.e, sc);
      case 'id': { const s = this.look(e, sc); if (s.kind === 'param') return () => s.v.r; this.ctx && this.ctx.add(s); return () => s.r; }
      case 'un': { const f = this.cr(e.e, sc); return e.op === '-' ? () => -f() : f; }
      case 'bin': { const l = this.cr(e.l, sc), r = this.cr(e.r, sc); switch (e.op) { case '+': return () => l() + r(); case '-': return () => l() - r(); case '*': return () => l() * r(); case '/': return () => l() / r(); case '**': return () => Math.pow(l(), r()); } this.err(`Toán tử ${e.op} không dùng được với số thực.`, e); }
      case 'cond': { const c = this.truth(e.c, sc), a = this.cr(e.a, sc), b = this.cr(e.b, sc); return () => c() === 1 ? a() : b(); }
      case 'call': { const f = this.g(e, 64, true, sc); const F = this.fn(this.look(e.name, sc)); return () => { f(); return F.lastR; }; }
      case 'sysf': if (e.name === '$realtime') { const u = this.unit(sc); return () => this.now / u; } if (e.name === '$itor') return this.cr(e.args[0], sc);
    }
    this.err('Biểu thức số thực này chưa được hỗ trợ.', e);
  }
  unit(sc) { return Math.pow(10, sc.modScope.ts[0] - this.prec); }
  g(e, W, S, sc) { e = this.nd(e, sc);
    const m = mask(W);
    switch (e.k) {
      case 'par': return this.g(e.e, W, S, sc);
      case 'num': { let v = this.ext(V(e.a, e.b), e.w, W, S && e.s); if (!e.sized && e.b && W > e.w) { const top = B(e.w - 1); if ((e.b >> top) & 1n) { const f = m ^ mask(e.w); v = V((e.a >> top) & 1n ? e.a | f : e.a, e.b | f); } } return () => v; }
      case 'str': { let a = 0n; for (const c of e.v) a = (a << 8n) | B(c.charCodeAt(0) & 255); const v = V(a & m, 0n); return () => v; }
      case 'id': { const s = this.look(e, sc); if (s.kind === 'param') { if (s.v.real) { const f = this.cr(e, sc); return () => V(B(Math.round(f())) & m, 0n); } const v = this.ext(s.v, s.v.w, W, S && s.v.s); return () => v; } if (this.ctx) this.ctx.add(s); if (W === s.w || !(S && s.s)) return W >= s.w ? () => s : () => V(s.a & m, s.b & m); const w = s.w; return () => this.ext(s, w, W, true); }
      case 'sel': {
        const mem = this.memOf(e.e, sc); const i = this.self(e.i, sc);
        if (mem) { if (this.ctx) this.ctx.add(mem); const x = xs(mem.w), lo = mem.lo, sg = S && mem.s; const rd = () => { const k = i.ev(); if (k.b) return x; const n = Number(i.s ? toSigned(k.a, i.w) : k.a) - lo; return mem.mem[n] || x; }; return W === mem.w ? rd : () => this.ext(rd(), mem.w, W, sg); }
        const b = this.base(e.e, sc); this.chkIdx(e.i, b, sc, e); return () => { const k = i.ev(); if (k.b) return TX; const n = b.pos(Number(i.s ? toSigned(k.a, i.w) : k.a)); if (n < 0 || n >= b.w) return TX; const v = b.ev(); const q = B(n); return V((v.a >> q) & 1n, (v.b >> q) & 1n); };
      }
      case 'part': { const b = this.base(e.e, sc), P = this.partPos(e, b, sc), pm = mask(P.w); if (P.lo !== undefined) { const lo = P.lo; if (lo < 0 || lo + P.w > b.w) { this.warning(`Đoạn bit này vượt ra ngoài tín hiệu rộng ${b.w} bit; các bit ngoài khoảng có giá trị x.`, e, 'range'); return () => { const v = b.ev(); return this.slice(v, lo, P.w, b.w); }; } const q = B(lo); return () => { const v = b.ev(); return V((v.a >> q) & pm, (v.b >> q) & pm); }; } return () => { const lo = P.f(); if (lo === null) return xs(P.w); return this.slice(b.ev(), lo, P.w, b.w); }; }
      case 'concat': { const l = e.l.filter(x => !this.zrep(x, sc)).map(x => this.self(x, sc)); const sh = l.map(x => B(x.w)); return () => { let a = 0n, b = 0n; for (let i = 0; i < l.length; i++) { const v = l[i].ev(); a = (a << sh[i]) | v.a; b = (b << sh[i]) | v.b; } return V(a & m, b & m); }; }
      case 'repl': { const n = this.kint(e.n, sc), x = this.self(e.e, sc), q = B(x.w); return () => { const v = x.ev(); let a = 0n, b = 0n; for (let i = 0; i < n; i++) { a = (a << q) | v.a; b = (b << q) | v.b; } return V(a & m, b & m); }; }
      case 'un': return this.gu(e, W, S, sc, m);
      case 'bin': return this.gb(e, W, S, sc, m);
      case 'cond': { const c = this.truth(e.c, sc), a = this.g(e.a, W, S, sc), b = this.g(e.b, W, S, sc); return () => { const t = c(); if (t === 1) return a(); if (t === 0) return b(); const p = a(), pa = p.a, pb = p.b, q = b(); const d = (pa ^ q.a) | (pb ^ q.b) | pb | q.b; return V((pa & ~d) | d, d); }; }
      case 'call': return this.gcall(e, W, S, sc);
      case 'sysf': return this.gsys(e, W, S, sc, m);
    }
    this.err('Biểu thức không hợp lệ.', e);
  }
  slice(v, lo, w, bw) { let a = 0n, b = 0n; for (let i = w - 1; i >= 0; i--) { const p = lo + i; a <<= 1n; b <<= 1n; if (p < 0 || p >= bw) { a |= 1n; b |= 1n; } else { a |= (v.a >> B(p)) & 1n; b |= (v.b >> B(p)) & 1n; } } return V(a, b); }
  base(e, sc) { // something that can be bit-selected
    if (e.k === 'id') { const s = this.look(e, sc); if (s.kind === 'param') { const v = s.v; return { w: v.w, ev: () => v, pos: i => i, up: false, name: e.path[0].n }; } this.type(e, sc); if (this.ctx) this.ctx.add(s); return { w: s.w, ev: () => s, pos: s.msb >= s.lsb ? i => i - s.lsb : i => s.lsb - i, up: s.msb < s.lsb, name: s.name, sig: s }; }
    if (e.k === 'sel' && this.memOf(e.e, sc)) { const c = this.self(e, sc), s = this.memOf(e.e, sc); return { w: s.w, ev: c.ev, pos: s.msb >= s.lsb ? i => i - s.lsb : i => s.lsb - i, up: s.msb < s.lsb, name: s.name }; }
    if (e.k === 'concat') { const c = this.self(e, sc); return { w: c.w, ev: c.ev, pos: i => i, up: false, name: '{...}' }; }
    this.err('Chỉ lấy bit của một tín hiệu, không lấy bit của một biểu thức. Gán biểu thức vào wire trước.', e);
  }
  chkIdx(i, b, sc, e) { if (i.k !== 'num') return; const p = b.pos(Number(i.a)); if (p < 0 || p >= b.w) this.warning(`Bit [${i.a}] không tồn tại: '${b.name}' chỉ có ${b.w} bit.`, e, 'range'); }
  partPos(e, b, sc) {
    if (e.mode === ':') { const x = this.kint(e.m, sc), y = this.kint(e.l, sc); if (b.up ? x > y : x < y) this.err(`Đoạn [${x}:${y}] ngược chiều với khai báo của '${b.name}'.`, e); const p = b.pos(y), q = b.pos(x); return { lo: Math.min(p, q), w: Math.abs(x - y) + 1 }; }
    const w = this.kint(e.l, sc), i = this.self(e.m, sc), plus = e.mode === '+:'; return { w, f: () => { const k = i.ev(); if (k.b) return null; const n = Number(i.s ? toSigned(k.a, i.w) : k.a); const lo = plus ? n : n - w + 1, hi = lo + w - 1; return Math.min(b.pos(lo), b.pos(hi)); } };
  }
  gu(e, W, S, sc, m) {
    const o = e.op;
    if (o === '+') return this.g(e.e, W, S, sc);
    if (o === '-') { const f = this.g(e.e, W, S, sc); return () => { const v = f(); return v.b ? xs(W) : V((-v.a) & m, 0n); }; }
    if (o === '~') { const f = this.g(e.e, W, S, sc); return () => { const v = f(); return V((~v.a & m) | v.b, v.b); }; }
    if (o === '!') { const t = this.truth(e.e, sc); return () => { const k = t(); return k === 2 ? TX : k ? T0 : T1; }; }
    const c = this.self(e.e, sc), cm = mask(c.w), inv = o[0] === '~', r = inv ? o.slice(1) : o; const no = inv ? [T1, T0] : [T0, T1];
    if (r === '&') return () => { const v = c.ev(); if (~v.a & ~v.b & cm) return no[0]; return v.b ? TX : no[1]; };
    if (r === '|') return () => { const v = c.ev(); if (v.a & ~v.b) return no[1]; return v.b ? TX : no[0]; };
    return () => { const v = c.ev(); if (v.b) return TX; let n = 0, a = v.a; while (a) { n ^= Number(a & 1n); a >>= 1n; } return no[n]; };
  }
  gb(e, W, S, sc, m) {
    const o = e.op;
    if (o === '&&' || o === '||') { const l = this.truth(e.l, sc), r = this.truth(e.r, sc); return o === '&&' ? () => { const a = l(); if (a === 0) return T0; const b = r(); return b === 0 ? T0 : a === 1 && b === 1 ? T1 : TX; } : () => { const a = l(); if (a === 1) return T1; const b = r(); return b === 1 ? T1 : a === 0 && b === 0 ? T0 : TX; }; }
    if (['==', '!=', '===', '!==', '<', '<=', '>', '>='].includes(o)) {
      const tl = this.type(e.l, sc), tr = this.type(e.r, sc);
      if (tl.real || tr.real) { const l = this.cr(e.l, sc), r = this.cr(e.r, sc); const f = { '==': (a, b) => a === b, '!=': (a, b) => a !== b, '<': (a, b) => a < b, '<=': (a, b) => a <= b, '>': (a, b) => a > b, '>=': (a, b) => a >= b }[o]; if (!f) this.err(`${o} không dùng được với số thực.`, e); return () => f(l(), r()) ? T1 : T0; }
      const w = Math.max(tl.w, tr.w), s = tl.s && tr.s, l = this.g(e.l, w, s, sc), r = this.g(e.r, w, s, sc);
      if ((tl.s || tr.s) && !s && /[<>]/.test(o)) { const un = tl.s ? e.r : e.l, sg = tl.s ? e.l : e.r, c = un.k === 'par' ? un.e : un; const loose = x => x.k === 'id' && ((q => q.kind === 'param' || q.type === 'integer')(this.look(x, sc))); if (loose(c) || loose(sg) || sg.k === 'num' || c.k === 'sel' || this.hasUnsized(sg, sc)) { /* integers against vectors: fine in practice */ } else if (!(c.k === 'num')) this.warning('So sánh một số signed với một số unsigned: Verilog coi cả hai là unsigned nên số âm thành số rất lớn. Khai báo signed cho cả hai hoặc dùng $signed().', e, 'sign'); else if (c.sized) this.warning(`So sánh tín hiệu signed với hằng ${c.txt} (unsigned): Verilog coi cả hai là unsigned. Viết hằng dạng 'sd hoặc số thập phân thường.`, e, 'sign'); }
      if (o === '===' || o === '!==') { const n = o === '!=='; return () => { const p = l(), pa = p.a, pb = p.b, q = r(); return (pa === q.a && pb === q.b) !== n ? T1 : T0; }; }
      if (o === '==' || o === '!=') { const n = o === '!='; const t = n ? T0 : T1, f = n ? T1 : T0; return () => { const p = l(), pa = p.a, pb = p.b, q = r(); if (!pb && !q.b) return pa === q.a ? t : f; return ((pa ^ q.a) & ~(pb | q.b)) ? f : TX; }; }
      const cmp = { '<': (a, b) => a < b, '<=': (a, b) => a <= b, '>': (a, b) => a > b, '>=': (a, b) => a >= b }[o];
      return s ? () => { const p = l(), pa = p.a, pb = p.b, q = r(); return pb || q.b ? TX : cmp(toSigned(pa, w), toSigned(q.a, w)) ? T1 : T0; } : () => { const p = l(), pa = p.a, pb = p.b, q = r(); return pb || q.b ? TX : cmp(pa, q.a) ? T1 : T0; };
    }
    if (['<<', '>>', '<<<', '>>>'].includes(o)) { const l = this.g(e.l, W, S, sc), r = this.self(e.r, sc); const ar = o === '>>>' && S; return () => { const p = l(), pa = p.a, pb = p.b, k = r.ev(); if (k.b) return xs(W); const n = k.a > B(W) ? B(W) : k.a; if (o[0] === '<') return V((pa << n) & m, (pb << n) & m); if (!ar) return V(pa >> n, pb >> n); const top = B(W - 1), f = (m >> n) ^ m; return V((pa >> n) | ((pa >> top) & 1n ? f : 0n), (pb >> n) | ((pb >> top) & 1n ? f : 0n)); }; }
    if (o === '**') { const l = this.g(e.l, W, S, sc), r = this.self(e.r, sc); return () => { const p = l(), pa = p.a, pb = p.b, k = r.ev(); if (pb || k.b) return xs(W); const n = r.s ? toSigned(k.a, r.w) : k.a; if (n < 0n) return pa === 1n ? T1 : T0; let x = 1n, b = pa, q = n; while (q) { if (q & 1n) x = (x * b) & m; b = (b * b) & m; q >>= 1n; } return V(x, 0n); }; }
    const l = this.g(e.l, W, S, sc), r = this.g(e.r, W, S, sc);
    switch (o) {
      case '&': return () => { const p = l(), pa = p.a, pb = p.b, q = r(); if (!pb && !q.b) return V(pa & q.a, 0n); const o1 = pa & ~pb & q.a & ~q.b, z = (~pa & ~pb) | (~q.a & ~q.b), x = m & ~(o1 | z); return V(o1 | x, x); };
      case '|': return () => { const p = l(), pa = p.a, pb = p.b, q = r(); if (!pb && !q.b) return V(pa | q.a, 0n); const o1 = (pa & ~pb) | (q.a & ~q.b), z = ~pa & ~pb & ~q.a & ~q.b, x = m & ~(o1 | z); return V(o1 | x, x); };
      case '^': return () => { const p = l(), pa = p.a, pb = p.b, q = r(); const x = pb | q.b; return V((pa ^ q.a) | x, x); };
      case '~^': return () => { const p = l(), pa = p.a, pb = p.b, q = r(); const x = pb | q.b; return V((~(pa ^ q.a) & m) | x, x); };
    }
    const f = { '+': (a, b) => a + b, '-': (a, b) => a - b, '*': (a, b) => a * b }[o];
    if (f) return () => { const p = l(), pa = p.a, pb = p.b, q = r(); return pb || q.b ? xs(W) : V(f(pa, q.a) & m, 0n); };
    return () => { const p = l(), pa = p.a, pb = p.b, q = r(); if (pb || q.b || !q.a) return xs(W); let a = pa, b = q.a; if (S) { a = toSigned(a, W); b = toSigned(b, W); } return V((o === '/' ? a / b : a % b) & m, 0n); };
  }
  gsys(e, W, S, sc, m) {
    const a = e.args, n = e.name, num = f => () => V(B(f()) & m, 0n);
    switch (n) {
      case '$signed': case '$unsigned': { const c = this.self(a[0], sc), sg = n === '$signed'; return W === c.w ? c.ev : () => this.ext(c.ev(), c.w, W, S && sg); }
      case '$time': { const u = this.unit(sc); return num(() => Math.round(this.now / u)); } case '$stime': { const u = this.unit(sc); return num(() => Math.round(this.now / u) % 4294967296); }
      case '$random': { if (a[0]) { const s = this.look(a[0], sc), st = this.setter(s); return num(() => { const sd = { v: Number(BigInt.asIntN(32, s.b ? 0n : s.a)) }; const r = random(sd); st(B(sd.v) & mask(s.w), 0n); return r; }); } return num(() => random(this.rnd)); }
      case '$urandom': return num(() => random(this.rnd) >>> 0);
      case '$urandom_range': { const h = this.self(a[0], sc), l = a[1] ? this.self(a[1], sc) : null; return num(() => { let x = Number(h.ev().a), y = l ? Number(l.ev().a) : 0; if (x < y) [x, y] = [y, x]; return y + (random(this.rnd) >>> 0) % (x - y + 1); }); }
      case '$clog2': { const c = this.self(a[0], sc); return () => { const v = c.ev(); return v.b ? xs(W) : V(v.a <= 1n ? 0n : B((v.a - 1n).toString(2).length), 0n); }; }
      case '$bits': { const t = this.type(a[0], sc); return num(() => t.w); }
      case '$rtoi': { const f = this.cr(a[0], sc); return num(() => Math.trunc(f())); }
      case '$test$plusargs': { const s = this.strOf(a[0], sc); return num(() => Object.keys(this.opt.plus).some(k => k.startsWith(s())) ? 1 : 0); }
      case '$value$plusargs': { const s = this.strOf(a[0], sc), lv = this.lv(a[1], sc); return num(() => { const mt = /^(.*?)=?%0?([a-z])$/i.exec(s()); if (!mt) return 0; const v = this.opt.plus[mt[1]]; if (v === undefined) return 0; this.scanSet(lv, mt[2], String(v)); return 1; }); }
      case '$fopen': { const s = this.strOf(a[0], sc), md = a[1] ? this.strOf(a[1], sc) : () => 'w'; return num(() => { const f = s(), k = md(); if (k[0] === 'r') { const t = this.opt.files[f]; if (t === undefined) return 0; this.fds.set(this.nfd, { t, p: 0, eof: false }); } else { this.outFiles[f] = k[0] === 'a' ? this.outFiles[f] || '' : ''; this.fds.set(this.nfd, { w: f }); } return this.nfd++; }); }
      case '$feof': { const c = this.self(a[0], sc); return num(() => { const f = this.fds.get(Number(c.ev().a)); return !f || f.eof || f.t === undefined ? 1 : 0; }); }
      case '$fgetc': { const c = this.self(a[0], sc); return num(() => { const f = this.fds.get(Number(c.ev().a)); if (!f || f.p >= f.t.length) { if (f) f.eof = true; return -1; } return f.t.charCodeAt(f.p++); }); }
      case '$fgets': { const lv = this.lv(a[0], sc), c = this.self(a[1], sc); return num(() => { const f = this.fds.get(Number(c.ev().a)); if (!f || f.p >= f.t.length) { if (f) f.eof = true; return 0; } let j = f.t.indexOf('\n', f.p); j = j < 0 ? f.t.length : j + 1; const s = f.t.slice(f.p, j); f.p = j; this.scanSet(lv, 's', s); return s.length; }); }
      case '$fscanf': case '$sscanf': { const src = n === '$fscanf' ? this.self(a[0], sc) : this.strOf(a[0], sc); const fm = this.strOf(a[1], sc), lvs = a.slice(2).map(x => this.lv(x, sc)); return num(() => { const f = n === '$fscanf' ? this.fds.get(Number(src.ev().a)) : { t: src(), p: 0 }; if (!f || f.t === undefined) return -1; return this.scanf(f, fm(), lvs); }); }
    }
    this.err(`Trang này chưa hỗ trợ ${n} trong biểu thức.`, e);
  }
  strOf(e, sc) { if (e.k === 'str') return () => e.v; const c = this.self(e, sc); return () => fmtStr(c.ev(), c.w); }
  scanSet(lv, k, s) { k = k.toLowerCase(); if (lv.sig && lv.sig.real) { lv.sig.r = parseFloat(s); return; } let v; if (k === 's') { let a = 0n; for (const c of s) a = (a << 8n) | B(c.charCodeAt(0) & 255); v = V(a, 0n); } else { const neg = s[0] === '-', d = s.replace(/^[-+]/, ''); const t = VL.lex(`'${k === 'x' ? 'h' : k === 'd' ? 'd' : k}${d}`, '', { defs: new Map(), cond: [], files: {}, depth: 0 }); void t; const base = { b: 1, o: 3, h: 4, x: 4 }[k]; if (!base) { let a = B(d.replace(/_/g, '')); v = V(neg ? -a : a, 0n); } else { let a = 0n, b = 0n; const f = mask(base); for (const c of d.replace(/_/g, '').toLowerCase()) { a <<= B(base); b <<= B(base); if (c === 'x') { a |= f; b |= f; } else if (c === 'z') b |= f; else a |= B(parseInt(c, 16)); } v = V(a, b); } } lv.put(V(v.a & mask(lv.w), v.b & mask(lv.w))); }
  scanf(f, fm, lvs) {
    let n = 0; const t = f.t, ws = () => { while (f.p < t.length && /\s/.test(t[f.p])) f.p++; };
    for (let i = 0; i < fm.length; i++) { const c = fm[i]; if (/\s/.test(c)) { ws(); continue; } if (c !== '%') { ws(); if (t[f.p] !== c) return n; f.p++; continue; } i++; while (/[0-9*]/.test(fm[i])) i++; const k = fm[i].toLowerCase(); if (k === 'c') { if (f.p >= t.length) { f.eof = true; return n || -1; } this.scanSet(lvs[n++], 's', t[f.p++]); continue; } ws(); if (f.p >= t.length) { f.eof = true; return n || -1; } const re = { d: /[-+]?[0-9_]+|[xz]/iy, h: /[0-9a-fxz_]+/iy, x: /[0-9a-fxz_]+/iy, b: /[01xz_]+/iy, o: /[0-7xz_]+/iy, s: /\S+/y, f: /[-+0-9.e]+/iy, g: /[-+0-9.e]+/iy }[k]; if (!re) return n; re.lastIndex = f.p; const r = re.exec(t); if (!r) return n; f.p += r[0].length; this.scanSet(lvs[n++], k, r[0]); }
    if (f.p >= t.length) f.eof = true; return n;
  }

  // ---- signal updates
  setter(s) { const m = mask(s.w); return (a, b) => { a &= m; b &= m; if (s.forced || (a === s.a && b === s.b)) return; s.a = a; s.b = b; this.changed(s); }; }
  changed(s) { if (s.rec) { const r = s.rec, l = r[r.length - 1]; if (l && l[0] === this.now) { l[1] = s.a; l[2] = s.b; } else r.push([this.now, s.a, s.b]); if (this.opt.trace && this.trace.length < this.opt.maxTrace && this.curLine) this.trace.push({ t: this.now, k: 'w', sig: s, a: s.a, b: s.b, nb: this.inNba, line: this.curLine, file: this.curFile }); } const w = s.watch; for (let i = 0; i < w.length; i++) w[i](); }

  // Lvalue: put(v) writes now; later(v) returns a commit function with indexes already evaluated.
  lv(e, sc, net) { e = this.nd(e, sc);
    if (e.k === 'concat') { const l = e.l.map(x => this.lv(x, sc, net)); let w = 0; for (const x of l) w += x.w; const parts = v => { let p = w; return l.map(x => { p -= x.w; return V((v.a >> B(p)) & mask(x.w), (v.b >> B(p)) & mask(x.w)); }); }; return { w, list: l, sigs: l.flatMap(x => x.sigs), put: v => { const q = parts(v); l.forEach((x, i) => x.put(q[i])); }, later: v => { const q = parts(v), c = l.map((x, i) => x.later(q[i])); return () => c.forEach(f => f()); } }; }
    if (!['id', 'sel', 'part'].includes(e.k)) this.err('Bên trái dấu = phải là tên tín hiệu, một bit, một đoạn bit hoặc phép ghép { }.', e);
    let r = e; while (r.k !== 'id') { if (!['sel', 'part'].includes(r.k)) this.err('Bên trái dấu = không hợp lệ.', e); r = r.e; } const s = this.look(r, sc);
    if (s.kind === 'param') this.err(`'${r.path[0].n}' là parameter, không gán được khi mạch chạy.`, e); if (!(s instanceof Sig)) this.err(`Không gán được cho '${r.path[0].n}'.`, e); if (s.type === 'event') this.err(`'${s.name}' là event: kích hoạt bằng -> ${s.name};`, e);
    if (!net && s.net) this.err(`'${s.name}' là ${s.dir === 'input' ? 'cổng input' : s.type}, không gán được trong always hoặc initial.` + (s.dir === 'input' ? '' : ` Khai báo '${s.dir ? s.dir + ' ' : ''}reg' hoặc dùng assign.`), e);
    if (net && !s.net) this.err(`'${s.name}' là reg nên không gán bằng ${net === 'port' ? 'output của instance' : 'assign'} được. Khai báo '${s.name}' là wire.`, e); if (net && s.dir === 'input' && net !== 'in') this.err(`'${s.name}' là cổng input của module này, không gán giá trị cho nó được.`, e);
    if (s.real) return { w: 64, sig: s, sigs: [s], put: v => { s.r = Number(toSigned(v.a, 64)); }, later: v => () => { s.r = Number(v.a); }, real: true };
    const set = this.setter(s), w = s.w, sigs = [s];
    if (e.k === 'id') { if (s.mem) this.err(`'${s.name}' là mảng bộ nhớ: phải gán từng ô, ví dụ ${s.name}[i] <= ...`, e); return { w, sig: s, sigs, full: true, lo: 0, put: v => set(v.a, v.b), later: v => { const a = v.a, b = v.b; return () => set(a, b); } }; }
    const putBits = (lo, pw) => { if (lo >= 0 && lo + pw <= w) { const q = B(lo), pm = mask(pw) << q; return v => set((s.a & ~pm) | (v.a << q), (s.b & ~pm) | (v.b << q)); } return v => { let a = s.a, b = s.b; for (let i = 0; i < pw; i++) { const p = lo + i; if (p < 0 || p >= w) continue; const q = B(p); a = (a & ~(1n << q)) | (((v.a >> B(i)) & 1n) << q); b = (b & ~(1n << q)) | (((v.b >> B(i)) & 1n) << q); } set(a, b); }; };
    if (e.k === 'sel' && s.mem && e.e.k === 'id') { const i = this.cx(e.i, sc); const at = () => { const k = i.ev(); if (k.b) return -1; return Number(i.s ? toSigned(k.a, i.w) : k.a) - s.lo; }; const wr = (n, a, b) => { const c = s.mem[n]; if (!c || (c.a === a && c.b === b)) return; s.mem[n] = V(a, b); if (s.mrec) s.mrec.push([this.now, n, a, b]); this.memTrace(s, n, a, b); for (const f of s.watch) f(); }; return { w: s.w, sigs, sig: s, isMem: true, put: v => wr(at(), v.a, v.b), later: v => { const n = at(), a = v.a, b = v.b; return () => wr(n, a, b); } }; }
    if (s.mem) { if (e.e.k !== 'sel') this.err('Ghi vào ô nhớ: viết mem[địa_chỉ] hoặc mem[địa_chỉ][bit].', e); const i = this.cx(e.e.i, sc), b = this.base(e.e, sc); const pos = e.k === 'sel' ? (() => { const j = this.cx(e.i, sc); return { w: 1, f: () => { const k = j.ev(); return k.b ? null : b.pos(Number(k.a)); } }; })() : (() => { const P = this.partPos(e, b, sc); return { w: P.w, f: P.f || (() => P.lo) }; })(); const go = v => { const k = i.ev(), lo = pos.f(); if (k.b || lo === null) return () => 0; const n = Number(k.a) - s.lo; const va = v.a, vb = v.b; return () => { const c = s.mem[n]; if (!c) return; const q = B(lo), pm = mask(pos.w) << q; s.mem[n] = V(((c.a & ~pm) | (va << q)) & mask(s.w), ((c.b & ~pm) | (vb << q)) & mask(s.w)); this.memTrace(s, n, s.mem[n].a, s.mem[n].b); for (const f of s.watch) f(); }; }; return { w: pos.w, sigs, sig: s, put: v => go(v)(), later: go }; }
    const b = this.base(e.e, sc);
    if (e.k === 'sel') { this.chkIdx(e.i, b, sc, e); const i = this.cx(e.i, sc); const cst = !i.deps.size; const f = () => { const k = i.ev(); return k.b ? null : b.pos(Number(i.s ? toSigned(k.a, i.w) : k.a)); }; const lo0 = cst ? f() : undefined; const go = v => { const p = f(); return p === null ? () => 0 : putBits(p, 1).bind(null, V(v.a, v.b)); }; return { w: 1, sigs, sig: s, lo: lo0 === null ? undefined : lo0, put: v => go(v)(), later: go, deps: i.deps }; }
    const P = this.partPos(e, b, sc); if (P.lo !== undefined) { if (P.lo < 0 || P.lo + P.w > w) this.warning(`Đoạn bit này vượt ra ngoài '${s.name}' (${w} bit).`, e, 'range'); const pb = putBits(P.lo, P.w); return { w: P.w, sigs, sig: s, lo: P.lo, put: pb, later: v => pb.bind(null, V(v.a, v.b)) }; }
    const go = v => { const lo = P.f(); return lo === null ? () => 0 : putBits(lo, P.w).bind(null, V(v.a, v.b)); }; return { w: P.w, sigs, sig: s, put: v => go(v)(), later: go };
  }
  memTrace(s, n, a, b) { if (this.opt.trace && this.trace.length < this.opt.maxTrace && this.curLine) this.trace.push({ t: this.now, k: 'w', sig: s, idx: n + s.lo, a, b, nb: this.inNba, line: this.curLine, file: this.curFile }); }

  // ---- continuous assignment: one driver per assign, resolved on the net
  contAssign(it, sc, rsc) {
    if (!it.port) { this.implicit(it.lhs, sc); } const lv = this.lv(it.lhs, sc, it.port ? (it.out ? 'port' : 'in') : 'assign'); const list = lv.list ? this.flat(lv) : [lv];
    const c = this.cx(it.rhs, rsc || sc, lv.w); const rt = this.type(it.rhs, rsc || sc);
    if (!it.port && !it.gate) this.widthCheck(it, lv, rt, sc);
    let p = 0; const parts = list.slice().reverse().map(x => { if (x.lo === undefined) this.err('Bên trái assign phải có chỉ số bit cố định.', it); const s = x.sig; if (s.mem) this.err('Trang này chưa hỗ trợ assign vào mảng wire.', it); const d = { a: 0n, b: mask(s.w), m: mask(x.w) << B(x.lo), line: it.line, file: it.file }; (s.drv = s.drv || []).push(d); const r = { s, d, lo: B(x.lo), sh: B(p), w: x.w }; p += x.w; return r; });
    const apply = (a, b) => { for (const q of parts) { const pm = mask(q.w); const na = ((a >> q.sh) & pm) << q.lo, nb = (((b >> q.sh) & pm) << q.lo) | (mask(q.s.w) & ~q.d.m); if (na === q.d.a && nb === q.d.b && q.d.init) continue; q.d.a = na; q.d.b = nb; q.d.init = true; this.resolve(q.s); } };
    let queued = false, pend = null; const wm = mask(lv.w);
    const dl = it.delay ? it.delay.map(d => this.dly(d, sc)) : null;
    const run = () => { queued = false; if (++this.ops > this.opt.maxOps) this.runaway(it); const sl = this.curLine, sf = this.curFile; if (this.opt.trace) { this.curLine = it.port ? 0 : it.line; this.curFile = it.file; } const v = c.ev(), a = v.a & wm, b = v.b & wm; if (!dl) { apply(a, b); } else { if (pend) pend.dead = true; let d; if (dl.length === 1) d = dl[0](); else { const r = dl[0](), f = dl[1](), z = dl[2] ? dl[2]() : Math.min(r, f); d = b ? (a & b ? Math.min(r, f, z) : z) : a ? r : f; } const ev = pend = { dead: false }; this.at(this.now + d, () => { if (!ev.dead) { pend = null; const s0 = this.curLine; if (this.opt.trace) this.curLine = it.line; apply(a, b); this.curLine = s0; } }); } this.curLine = sl; this.curFile = sf; };
    const kick = () => { if (!queued) { queued = true; this.act.push(run); } };
    for (const s of c.deps) if (s instanceof Sig) s.watch.push(kick); kick();
  }
  flat(l) { return l.list ? l.list.flatMap(x => this.flat(x)) : [l]; }
  resolve(s) { if (s.forced || s.konst) return; const d = s.drv; let a, b; if (d.length === 1) { a = d[0].a; b = d[0].b; } else { a = 0n; b = mask(s.w); for (const q of d) { const z1 = b & ~a, z2 = q.b & ~q.a; const k = ~z1 & ~z2; const diff = k & ((a ^ q.a) | (b ^ q.b)); const na = (z1 & q.a) | (~z1 & a) | diff, nb = (z1 & q.b) | (~z1 & b) | diff; a = na; b = nb; } } if (s.type === 'tri0' || s.type === 'tri1') { const z = b & ~a; b &= ~z; if (s.type === 'tri1') a |= z; } const m = mask(s.w); a &= m; b &= m; if (a !== s.a || b !== s.b) { s.a = a; s.b = b; this.changed(s); } }
  widthCheck(it, lv, rt, sc) { const e = it.rhs; if (rt.real) return; if (rt.w > lv.w) { let x = e; while (x.k === 'par') x = x.e; if (x.k === 'num') { if (!x.b && (x.big || (x.a >> B(lv.w)) !== 0n) && !(x.s && !x.sized && false)) this.warning(`Hằng số ${x.txt} cần nhiều hơn ${lv.w} bit nên bị cắt bớt bit cao.`, it, 'width'); return; } if (this.hasUnsized(x, sc)) return; this.warning(`Vế phải rộng ${rt.w} bit nhưng vế trái chỉ có ${lv.w} bit: ${rt.w - lv.w} bit cao bị cắt mất.`, it, 'width'); } }
  hasUnsized(e, sc) { // integers, parameters and plain decimals are 32 bits by default: not a real width mistake
    if (!e || typeof e !== 'object') return false; if (e.k === 'num') return !e.sized; if (e.k === 'id') { const s = this.look(e, sc); return s.kind === 'param' || s.type === 'integer'; } if (e.k === 'sysf' || e.k === 'call') return true;
    if (e.k === 'sel') { const s = this.memOf(e.e, sc); return !!s && s.type === 'integer'; } if (e.k === 'part' || e.k === 'concat' || e.k === 'repl') return false; return ['e', 'l', 'r', 'a', 'b'].some(k => e[k] && e[k].k && this.hasUnsized(e[k], sc)); }
  dly(d, sc) { const u = this.unit(sc), pu = Math.pow(10, sc.modScope.ts[1] - this.prec); const t = this.type(d, sc); if (t.real) { const f = this.cr(d, sc); return () => Math.round(f() * u / pu) * pu; } const c = this.self(d, sc); return () => { const v = c.ev(); return v.b ? 0 : Number(c.s ? toSigned(v.a, c.w) : v.a) * u; }; }
  at(t, f) { if (t <= this.now) { this.ina.push(f); return; } let l = this.fut.get(t); if (!l) { this.fut.set(t, l = []); const h = this.heap; h.push(t); let i = h.length - 1; while (i) { const p = (i - 1) >> 1; if (h[p] <= h[i]) break; [h[p], h[i]] = [h[i], h[p]]; i = p; } } l.push(f); }
  popT() { const h = this.heap, r = h[0], x = h.pop(); if (h.length) { h[0] = x; let i = 0; for (;;) { let c = 2 * i + 1; if (c >= h.length) break; if (c + 1 < h.length && h[c + 1] < h[c]) c++; if (h[i] <= h[c]) break; [h[i], h[c]] = [h[c], h[i]]; i = c; } } return r; }
  runaway(n) { throw new VErr('Mô phỏng chạy quá lâu mà không kết thúc. Thường là do vòng lặp không có #delay, mạch tổ hợp nối vòng về chính nó, hoặc testbench thiếu $finish.', n); }

  // ---- processes
  events(ev, sc) { // -> list of {test()} plus signals to watch
    return ev.list.map(({ edge, e }) => { if (e.k === 'id') { const s = this.look(e, sc); if (s instanceof Sig && s.type === 'event') return { sigs: [s], test: () => true, arm: () => 0 }; } const c = this.cx(e, sc); const sigs = [...c.deps].filter(d => d instanceof Sig); if (!sigs.length) this.warning('Danh sách @(...) chỉ có hằng số nên khối này không bao giờ chạy.', e, 'sens'); let la = 0n, lb = 0n; return { sigs, arm: () => { const v = c.ev(); la = v.a; lb = v.b; }, test: () => { const v = c.ev(), a = v.a, b = v.b, oa = la, ob = lb; if (a === oa && b === ob) return false; la = a; lb = b; if (!edge) return true; const o = (ob & 1n) ? 2 : Number(oa & 1n), n = (b & 1n) ? 2 : Number(a & 1n); if (o === n) return false; return edge === 'posedge' ? o === 0 || n === 1 : o === 1 || n === 0; } }; });
  }
  reads(st, sc) { // signals read by a statement, for @*
    const save = this.ctx, deps = this.ctx = new Set(), skip = new Set(); const ex = (e, c) => { if (e) this.cxq(e, c); };
    const walk = (s, c) => { if (!s) return; switch (s.k) { case 'block': case 'fork': { const q = s.scope && s.scope.get(c) || c; s.body.forEach(x => walk(x, q)); break; } case 'asg': ex(s.rhs, c); lh(s.lhs, c); break; case 'if': ex(s.cond, c); walk(s.a, c); walk(s.b, c); break; case 'case': ex(s.e, c); s.arms.forEach(a => { (a.es || []).forEach(e => ex(e, c)); walk(a.s, c); }); break; case 'for': ex(s.init.rhs, c); ex(s.cond, c); ex(s.step.rhs, c); s.init.lhs.k === 'id' && skip.add(this.look(s.init.lhs, c)); walk(s.body, c); break; case 'while': ex(s.cond, c); walk(s.body, c); break; case 'repeat': ex(s.n, c); walk(s.body, c); break; case 'forever': walk(s.body, c); break; case 'call': s.args.forEach(a => ex(a, c)); break; case 'sys': s.args.forEach(a => a && a.k !== 'str' && ex(a, c)); break; } };
    const lh = (e, c) => { if (e.k === 'concat') e.l.forEach(x => lh(x, c)); else while (e.k !== 'id') { if (e.k === 'sel') ex(e.i, c); else if (e.mode !== ':') ex(e.m, c); e = e.e; } };
    try { walk(st, sc); } finally { this.ctx = save; } skip.forEach(s => deps.delete(s)); return [...deps].filter(d => d instanceof Sig);
  }
  cxq(e, sc) { if (e.k === 'id' && this.look(e, sc).mem) return; const t = this.type(e, sc); if (t.real) this.cr(e, sc); else this.g(e, t.w, t.s, sc); }
  proc(it, sc) {
    const b = it.body, always = it.k === 'always';
    if (always && b.k === 'at' && b.body) {
      const st = this.cs(b.body, sc); const star = b.ev.star; if (always) this.lint(it, sc);
      if (st.sync) { // the common case: a block that runs to completion each time it is triggered
        let armed = true; const line = it.line;
        const run = () => { armed = false; if (++this.ops > this.opt.maxOps) this.runaway(it); if (items) for (const i of items) i.arm(); st.run(); armed = true; }; let items = null, queued = false; const go = () => { queued = false; run(); };
        if (star) { const rd = this.reads(b.body, sc); if (!rd.length) this.warning('always @* này không đọc tín hiệu nào nên không bao giờ chạy lại.', it, 'sens'); let first = true; for (const s of rd) s.watch.push(() => { if (armed && !queued) { queued = true; this.act.push(go); } }); void first; }
        else { items = this.events(b.ev, sc); items.forEach(i => i.arm()); for (const i of items) for (const s of new Set(i.sigs)) s.watch.push(() => { if (!armed) return; if (i.test() && !queued) { queued = true; this.act.push(go); } }); }
        void line; return;
      }
      const w = this.cs(b, sc); this.spawn(function* () { for (;;) yield* w.run(); }, sc); return;
    }
    const st = this.cs(b, sc); if (always && st.sync) this.err('always này không có @ hoặc # nên sẽ lặp mãi mà thời gian không trôi.', it);
    if (always) this.spawn(function* () { for (;;) yield* st.run(); }, sc); else if (st.sync) this.act.push(() => { this.ops++; st.run(); }); else this.spawn(st.run, sc);
  }
  spawn(gf, sc, onEnd) { const p = { it: gf(), dead: false, onEnd }; p.resume = () => { if (p.dead) return; const s = this.cur; this.cur = p; if (++this.ops > this.opt.maxOps) this.runaway(null); try { const r = p.it.next(); if (r.done) { p.dead = true; if (p.onEnd) p.onEnd(); } } finally { this.cur = s; } }; this.act.push(p.resume); return p; }

  // Compile a statement. sync: plain function; otherwise a generator that yields when it waits.
  cs(s, sc) {
    if (!s) return { sync: true, run: () => undefined }; const r = this.cs1(s, sc); const tr = this.opt.trace && !['block', 'fork', 'null'].includes(s.k), L = s.line, F = s.file; let q = r.run; const self = this;
    if (!tr) return r;
    const mark = () => { self.curLine = L; self.curFile = F; if (self.trace.length < self.opt.maxTrace) self.trace.push({ t: self.now, k: 's', line: L, file: F, path: sc.path }); };
    if (r.sync) return { sync: true, run: () => { mark(); return q(); } }; return { sync: false, run: function* () { mark(); return yield* q(); } };
  }
  cs1(s, sc) {
    const self = this, tick = n => { if (++self.ops > self.opt.maxOps || ((self.ops & 8191) === 0 && self.wall && Date.now() > self.wall)) self.runaway(n); };
    switch (s.k) {
      case 'null': return { sync: true, run: () => undefined };
      case 'block': case 'fork': {
        let c = sc; if (s.name || s.decls.length) { c = new Scope(s.name || `blk${s.line}`, sc, sc.mod, 'block'); sc.kids.set(c.name, c); s.decls.forEach(d => { const df = this.defer; this.defer = []; this.item(d, c); this.defer.forEach(f => f()); this.defer = df; }); } (s.scope = s.scope || new Map()).set(sc, c);
        const l = s.body.map(x => this.cs(x, c)); const catchB = r => r && r.scope === c ? undefined : r;
        if (s.k === 'fork') return { sync: false, run: function* () { const me = self.cur; let n = l.length; if (!n) return; const kids = l.map(x => self.spawn(x.sync ? function* () { x.run(); } : x.run, c, () => { if (--n === 0) { c.fork = null; self.act.push(me.resume); } })); c.fork = () => { if (n <= 0) return; n = 0; kids.forEach(k => { k.dead = true; }); c.fork = null; self.act.push(me.resume); }; yield; } };
        if (l.every(x => x.sync)) { if (l.length === 1) { const f = l[0].run; return { sync: true, run: () => { const r = f(); if (r) return catchB(r); } }; } return { sync: true, run: () => { for (let i = 0; i < l.length; i++) { const r = l[i].run(); if (r) return catchB(r); } } }; }
        return { sync: false, run: function* () { for (let i = 0; i < l.length; i++) { const r = l[i].sync ? l[i].run() : yield* l[i].run(); if (r) return catchB(r); } } };
      }
      case 'asg': return this.assign(s, sc);
      case 'if': { const c = this.truth(s.cond, sc), a = this.cs(s.a, sc), b = this.cs(s.b, sc); if (a.sync && b.sync) return { sync: true, run: () => c() === 1 ? a.run() : b.run() }; return { sync: false, run: function* () { const k = c() === 1 ? a : b; return k.sync ? k.run() : yield* k.run(); } }; }
      case 'case': {
        const all = [s.e, ...s.arms.flatMap(a => a.es || [])].map(e => this.type(e, sc)); const w = Math.max(...all.map(t => t.w)), sg = all.every(t => t.s); const e = this.g(s.e, w, sg, sc); const def = s.arms.find(a => a.d); const D = def ? this.cs(def.s, sc) : null; const arms = s.arms.filter(a => !a.d).map(a => ({ es: a.es.map(x => this.g(x, w, sg, sc)), st: this.cs(a.s, sc) })); const md = s.mode, m = mask(w);
        const pick = () => { const v = e(), va = v.a, vb = v.b; for (const a of arms) for (const f of a.es) { const q = f(); let dc = 0n; if (md === 'casez') dc = (vb & ~va) | (q.b & ~q.a); else if (md === 'casex') dc = vb | q.b; if (!(((va ^ q.a) | (vb ^ q.b)) & ~dc & m)) return a.st; } return D; };
        if (arms.every(a => a.st.sync) && (!D || D.sync)) return { sync: true, run: () => { const k = pick(); return k ? k.run() : undefined; } }; return { sync: false, run: function* () { const k = pick(); if (k) return k.sync ? k.run() : yield* k.run(); } };
      }
      case 'for': { const i = this.assign(s.init, sc), c = this.truth(s.cond, sc), p = this.assign(s.step, sc), b = this.cs(s.body, sc); if (b.sync) return { sync: true, run: () => { for (i.run(); c() === 1; p.run()) { tick(s); const r = b.run(); if (r) return r; } } }; return { sync: false, run: function* () { for (i.run(); c() === 1; p.run()) { tick(s); const r = yield* b.run(); if (r) return r; } } }; }
      case 'while': { const c = this.truth(s.cond, sc), b = this.cs(s.body, sc); if (b.sync) return { sync: true, run: () => { while (c() === 1) { tick(s); const r = b.run(); if (r) return r; } } }; return { sync: false, run: function* () { while (c() === 1) { tick(s); const r = yield* b.run(); if (r) return r; } } }; }
      case 'repeat': { const n = this.self(s.n, sc), b = this.cs(s.body, sc); const cnt = () => { const v = n.ev(); if (v.b) return 0; const k = Number(n.s ? toSigned(v.a, n.w) : v.a); return k; }; if (b.sync) return { sync: true, run: () => { for (let k = cnt(); k > 0; k--) { tick(s); const r = b.run(); if (r) return r; } } }; return { sync: false, run: function* () { for (let k = cnt(); k > 0; k--) { tick(s); const r = yield* b.run(); if (r) return r; } } }; }
      case 'forever': { const b = this.cs(s.body, sc); if (b.sync) this.err('forever này không có #delay hoặc @ bên trong nên thời gian không trôi và mô phỏng bị treo.', s); return { sync: false, run: function* () { for (;;) { tick(s); const r = yield* b.run(); if (r) return r; } } }; }
      case 'delay': { const d = this.dly(s.d[0], sc), b = this.cs(s.body, sc); return { sync: false, run: function* () { self.at(self.now + d(), self.cur.resume); yield; return b.sync ? b.run() : yield* b.run(); } }; }
      case 'at': { const b = this.cs(s.body, sc); if (s.ev.star) { const rd = this.reads(s.body, sc); s.ev = { list: rd.map(x => ({ edge: '', sig: x })), stars: rd }; const w = this.waiter(() => rd.map(x => ({ sigs: [x], arm: () => 0, test: () => true }))); return { sync: false, run: function* () { w(self.cur); yield; return b.sync ? b.run() : yield* b.run(); } }; } const w = this.waiter(() => this.events(s.ev, sc)); w.pre(); return { sync: false, run: function* () { w(self.cur); yield; return b.sync ? b.run() : yield* b.run(); } }; }
      case 'wait': { const c = this.truth(s.cond, sc), b = this.cs(s.body, sc); const cc = this.cx(s.cond, sc); const w = this.waiter(() => [{ sigs: [...cc.deps].filter(d => d instanceof Sig), arm: () => 0, test: () => true }]); return { sync: false, run: function* () { while (c() !== 1) { w(self.cur); yield; } return b.sync ? b.run() : yield* b.run(); } }; }
      case 'trig': { const e = this.look(s.n, sc); if (!(e instanceof Sig) || e.type !== 'event') this.err('-> chỉ dùng với tín hiệu kiểu event.', s); return { sync: true, run: () => { for (const f of e.watch.slice()) f(); } }; }
      case 'disable': { const nm = s.n.path; let t = null; for (let q = sc; q; q = q.parent) { if (q.name === nm[0].n) { t = q; break; } if (q.kids.has(nm[0].n)) { t = q.kids.get(nm[0].n); break; } } if (!t) { const f = sc.find(nm[0].n); if (f && f.kind === 'task') { t = this.tk(f).scope; } } if (!t) this.err(`Không tìm thấy khối tên '${nm[0].n}' để disable.`, s); let inside = false; for (let q = sc; q; q = q.parent) if (q === t) inside = true; if (inside) return { sync: true, run: () => { if (t.fork) { t.fork(); return undefined; } return { scope: t }; } }; return { sync: true, run: () => { if (t.fork) t.fork(); else self.warning(`disable '${t.name}' từ khối khác chưa được hỗ trợ (trừ fork).`, s); } }; }
      case 'force': { const l = this.lv(s.lhs, sc, this.isNet(s.lhs, sc) ? 'in' : false), r = this.cx(s.rhs, sc, l.w); return { sync: true, run: () => { const v = r.ev(); const g = l.sig; g.forced = false; const a = v.a & mask(g.w), b = v.b & mask(g.w); if (g.a !== a || g.b !== b) { g.a = a; g.b = b; this.changed(g); } g.forced = true; } }; }
      case 'release': { const l = this.lv(s.lhs, sc, this.isNet(s.lhs, sc) ? 'in' : false); return { sync: true, run: () => { l.sig.forced = false; if (l.sig.net && l.sig.drv) this.resolve(l.sig); } }; }
      case 'call': return this.taskCall(s, sc);
      case 'sys': return this.sys(s, sc);
    }
    this.err('Câu lệnh chưa được hỗ trợ.', s);
  }
  isNet(e, sc) { while (e.k !== 'id') { if (e.k === 'concat') return false; e = e.e; } return !!this.look(e, sc).net; }
  waiter(mk) { const per = new Map(); let pre = null; const build = () => { const items = pre || mk(); pre = null; const st = { on: false, res: null, items }; const fire = i => () => { if (st.on && i.test()) { st.on = false; this.act.push(st.res); } }; for (const i of items) for (const s of new Set(i.sigs)) s.watch.push(fire(i)); return st; }; const w = p => { let st = per.get(p); if (!st) per.set(p, st = build()); st.items.forEach(i => i.arm()); st.res = p.resume; st.on = true; }; w.pre = () => { pre = mk(); }; return w; }
  assign(s, sc) {
    const l = this.lv(s.lhs, sc, false), self = this;
    if (l.real) { const f = this.cr(s.rhs, sc), g = l.sig; return { sync: true, run: () => { g.r = f(); for (const w of g.watch) w(); } }; }
    const c = this.cx(s.rhs, sc, l.w), wm = mask(l.w), narrow = c.w > l.w; this.widthCheck(s, l, this.type(s.rhs, sc), sc); const val = narrow ? () => { const v = c.ev(); return V(v.a & wm, v.b & wm); } : c.ev; const d = s.delay ? this.dly(s.delay[0], sc) : null; const put = l.put, later = l.later;
    const tr = this.opt.trace, L = s.line, F = s.file; const nb = f => { if (tr && self.trace.length < self.opt.maxTrace) { self.trace.push({ t: self.now, k: 'q', line: L, file: F, sigs: l.sigs, v: self.lastV, w: l.w }); } return tr ? () => { const a = self.curLine, b = self.curFile; self.curLine = L; self.curFile = F; f(); self.curLine = a; self.curFile = b; } : f; };
    if (s.ev) { const w = this.waiter(() => this.events(s.ev, sc)), n = s.rep ? this.self(s.rep, sc) : null; return { sync: false, run: function* () { const v = val(), f = later(V(v.a, v.b)); if (s.nb) { self.spawn(function* () { for (let k = n ? Number(n.ev().a) : 1; k > 0; k--) { w(self.cur); yield; } self.nba.push(f); }, sc); return; } for (let k = n ? Number(n.ev().a) : 1; k > 0; k--) { w(self.cur); yield; } f(); } }; }
    if (s.nb) { if (!d) return { sync: true, run: () => { const v = val(); if (tr) this.lastV = V(v.a, v.b); this.nba.push(nb(later(v))); } }; return { sync: true, run: () => { const v = val(); if (tr) this.lastV = V(v.a, v.b); const f = nb(later(v)); const t = d(); if (t === 0) this.nba.push(f); else this.at(this.now + t, () => this.nba.push(f)); } }; }
    if (d) return { sync: false, run: function* () { const v = val(), f = later(V(v.a, v.b)); self.at(self.now + d(), self.cur.resume); yield; self.curLine = L; f(); } };
    return { sync: true, run: () => { put(val()); } };
  }

  // ---- functions and tasks
  tfScope(f, kind) { const d = f.def, c = new Scope(d.name, f.scope, f.scope.mod, kind); const df = this.defer; this.defer = []; const n0 = this.sigs.length; d.decls.forEach(x => { if (x.k === 'decl' && c.syms.has(x.name)) return; this.item(x.k === 'decl' ? { ...x, dir: '' } : x, c); }); this.sigs.length = n0; this.defer.forEach(q => q()); this.defer = df; for (const s of c.syms.values()) if (s instanceof Sig) { s.dir = ''; s.net = false; if (s.type === 'wire') s.type = 'reg'; } return c; }
  fn(f) { if (f.F) return f.F; const d = f.def; const c = this.tfScope(f, 'func'); let w = 1, ms = 0, ls = 0, s = d.signed; if (d.range) { [ms, ls] = this.rng(d.range, f.scope); w = Math.abs(ms - ls) + 1; } else if (d.type === 'integer') { w = 32; ms = 31; s = true; } else if (d.type === 'time') { w = 64; ms = 63; } const ret = new Sig(d.name, d.type === 'real' ? 'real' : 'reg', w, ms, ls, s); ret.path = c.path; c.syms.set(d.name, ret); f.F = { ret, scope: c, ins: d.ins.map(i => c.syms.get(i.name)), body: null, lastR: 0 }; if (!d.ins.length) this.err(`function '${d.name}' cần ít nhất một input.`, d); const sv = this.ctx; this.ctx = new Set(); const b = this.cs(d.body, c); f.F.reads = this.ctx; this.ctx = sv; if (!b.sync) this.err(`function '${d.name}' không được chứa #, @ hoặc wait. Dùng task nếu cần chờ.`, d); f.F.body = b.run; f.F.vars = [...c.syms.values()].filter(v => v instanceof Sig); return f.F; }
  gcall(e, W, S, sc) {
    const f = this.look(e.name, sc), F = this.fn(f), auto = f.def.auto; if (e.args.length !== F.ins.length) this.err(`function '${f.def.name}' cần ${F.ins.length} đối số nhưng được gọi với ${e.args.length}.`, e);
    const as = e.args.map((a, i) => F.ins[i].real ? { r: this.cr(a, sc) } : this.cx(a, sc, F.ins[i].w)); const r = F.ret, m = mask(r.w); let depth = 0;
    return () => { if (++depth > 2000) this.err(`function '${f.def.name}' gọi đệ quy quá sâu.`, e); const vals = as.map(a => { if (a.r) return a.r(); const v = a.ev(); return V(v.a, v.b); }); const save = auto ? F.vars.map(v => [v.a, v.b, v.r]) : null; F.ins.forEach((p, i) => { if (as[i].r) p.r = vals[i]; else { p.a = vals[i].a & mask(p.w); p.b = vals[i].b & mask(p.w); } }); if (auto) { r.a = m; r.b = m; } F.body(); const v = V(r.a, r.b); F.lastR = r.r; if (auto) F.vars.forEach((x, i) => { [x.a, x.b, x.r] = save[i]; }); depth--; return W === r.w ? v : this.ext(v, r.w, W, S && r.s); };
  }
  tk(f) { if (f.F) return f.F; const c = this.tfScope(f, 'task'); f.F = { scope: c, ins: f.def.ins.map(i => ({ dir: i.dir, s: c.syms.get(i.name) })) }; f.F.body = null; f.F.body = this.cs(f.def.body, c); return f.F; }
  taskCall(s, sc) {
    const n = s.name.path[s.name.path.length - 1].n; const f = s.name.path.length > 1 ? this.look(s.name, sc) : sc.find(n); if (!f) this.err(`Không có task nào tên '${n}'.`, s); if (f.kind !== 'task') this.err(f.kind === 'func' ? `'${n}' là function: phải dùng giá trị trả về, ví dụ y = ${n}(...);` : `'${n}' không phải task.`, s); const F = this.tk(f); if (F.ins.length !== s.args.length) this.err(`task '${n}' cần ${F.ins.length} đối số nhưng được gọi với ${s.args.length}.`, s);
    const ins = F.ins.map((p, i) => p.dir !== 'output' ? { p: p.s, r: p.s.real ? this.cr(s.args[i], sc) : null, c: p.s.real ? null : this.cx(s.args[i], sc, p.s.w), set: this.setter(p.s) } : null); const outs = F.ins.map((p, i) => p.dir !== 'input' ? { p: p.s, l: this.lv(s.args[i], sc, false) } : null); const self = this;
    const pre = () => { const v = ins.map(x => { if (!x) return null; if (x.r) return x.r(); const q = x.c.ev(); return V(q.a, q.b); }); ins.forEach((x, i) => { if (!x) return; if (x.r) x.p.r = v[i]; else x.set(v[i].a, v[i].b); }); }; const post = () => { for (const o of outs) if (o) { const m = mask(o.l.w); const v = this.ext(o.p, o.p.w, Math.max(o.p.w, o.l.w), o.p.s); o.l.put(V(v.a & m, v.b & m)); } };
    if (!F.body) return { sync: false, run: function* () { pre(); const b = F.body; const r = b.sync ? b.run() : yield* b.run(); post(); if (r && r.scope !== F.scope) return r; } };
    if (F.body.sync) return { sync: true, run: () => { pre(); const r = F.body.run(); post(); if (r && r.scope !== F.scope) return r; } }; return { sync: false, run: function* () { pre(); const r = yield* F.body.run(); post(); void self; if (r && r.scope !== F.scope) return r; } };
  }

  // ---- system tasks
  fmtArgs(args, sc, base) { // returns () => text
    const items = args.map(a => { if (!a) return { sp: true }; if (a.k === 'str') return { str: a.v }; const t = this.type(a, sc); if (t.real) return { real: this.cr(a, sc) }; const c = this.self(a, sc); return { c, w: c.w, s: c.s, e: a }; });
    const u = this.unit(sc), def = it => { if (it.sp) return ' '; if (it.real) return String(+it.real().toPrecision(6)); const v = it.c.ev(); if (base === 'd') { const s = fmtDec(v, it.w, it.s); return s.padStart(this.dw(it.w, it.s)); } return fmtBits(v, it.w, { b: 1, h: 4, o: 3 }[base]); };
    return () => { let out = ''; for (let i = 0; i < items.length; i++) { const it = items[i]; if (it.str === undefined) { out += def(it); continue; } const f = it.str; for (let j = 0; j < f.length; j++) { if (f[j] !== '%') { out += f[j]; continue; } j++; if (f[j] === '%') { out += '%'; continue; } let wd = ''; let neg = false; if (f[j] === '-') { neg = true; j++; } while (/[0-9.]/.test(f[j] || '')) wd += f[j++]; const k = (f[j] || '').toLowerCase(); if (k === 'm') { out += sc.path; continue; } const a = items[++i]; if (!a) { out += '%' + wd + k; this.warning('Chuỗi định dạng có nhiều ký hiệu % hơn số đối số.', args[0], 'fmt'); continue; } let s; if (a.str !== undefined) s = a.str; else if (a.real) { const r = a.real(); if (k === 'f') { const p = wd.split('.')[1]; s = r.toFixed(p === undefined ? 6 : +p); wd = wd.split('.')[0]; } else if (k === 'e') s = r.toExponential(6).replace(/e([+-])(\d)$/, 'e$10$2'); else if (k === 't') s = this.tfmt(r * u, wd); else if (k === 'g') s = String(+r.toPrecision(6)); else s = String(Math.round(r)); } else { const v = a.c.ev(); switch (k) { case 'd': s = fmtDec(v, a.w, a.s); if (wd === '') s = s.padStart(this.dw(a.w, a.s)); break; case 'b': s = fmtBits(v, a.w, 1); if (wd !== '') s = s.replace(/^0+(?=.)/, ''); break; case 'h': case 'x': s = fmtBits(v, a.w, 4); if (wd !== '') s = s.replace(/^0+(?=.)/, ''); break; case 'o': s = fmtBits(v, a.w, 3); if (wd !== '') s = s.replace(/^0+(?=.)/, ''); break; case 's': s = fmtStr(v, a.w); if (wd === '') s = s.padStart(Math.ceil(a.w / 8)); break; case 'c': s = String.fromCharCode(Number(v.a & 255n)); break; case 't': s = this.tfmt(Number(a.s ? toSigned(v.a, a.w) : v.a) * u, wd); break; case 'v': s = 'St' + fmtBits(v, a.w, 1); break; case 'f': case 'e': case 'g': s = v.b ? 'x' : Number(a.s ? toSigned(v.a, a.w) : v.a).toFixed(k === 'f' ? 6 : 0); break; default: this.err(`Ký hiệu định dạng %${k} không hợp lệ.`, args[0]); } } const W = parseInt(wd, 10) || 0; if (W && k !== 't') { const lead = wd[0] === '0' && k !== 's' ? '0' : k === 'd' || k === 's' || k === 'f' ? ' ' : '0'; s = neg ? s.padEnd(W) : s.padStart(W, lead); } out += s; } } return out; };
  }
  dw(w, s) { return (s && w > 1 ? (1n << B(w - 1)) : mask(w)).toString().length + (s ? 1 : 0); }
  tfmt(ticks, wd) { const F = this.tf; let s; if (F) { s = (ticks * Math.pow(10, this.prec - F.u)).toFixed(F.p) + F.suf; if (wd === '') s = s.padStart(F.w); } else { s = String(Math.round(ticks)); if (wd === '') s = s.padStart(20); } const W = parseInt(wd, 10) || 0; return W ? s.padStart(W) : s; }
  print(t) { this.line += t; let i; while ((i = this.line.indexOf('\n')) >= 0) { this.pushLine(this.line.slice(0, i)); this.line = this.line.slice(i + 1); } }
  pushLine(t) { if (this.out.length >= this.opt.maxOut) { if (!this.cutOut) { this.cutOut = true; this.out.push({ t: this.now, text: `... (dừng in sau ${this.opt.maxOut} dòng)` }); } return; } this.out.push({ t: this.now, text: t, line: this.curLine }); }
  sys(s, sc) {
    const n = s.name, a = s.args, S = run => ({ sync: true, run }); let mt;
    if ((mt = /^\$(display|write|strobe|monitor)([bho]?)$/.exec(n))) { const f = this.fmtArgs(a, sc, mt[2] || 'd'), nl = mt[1] === 'write' ? '' : '\n'; if (mt[1] === 'strobe') return S(() => { this.strobes.push(() => this.print(f() + nl)); }); if (mt[1] === 'monitor') { const wv = a.filter(x => x && x.k !== 'str' && !(x.k === 'sysf' && /time$/.test(x.name))).map(x => this.self(x, sc)); return S(() => { this.mon = { f: () => this.print(f() + nl), key: () => wv.map(c => { const v = c.ev(); return v.a + '/' + v.b; }).join(), last: null }; }); } return S(() => { this.print(f() + nl); }); }
    if ((mt = /^\$f(display|write|strobe|monitor)([bho]?)$/.exec(n))) { const c = this.self(a[0], sc), f = this.fmtArgs(a.slice(1), sc, mt[2] || 'd'), nl = mt[1] === 'write' ? '' : '\n'; return S(() => { const id = Number(c.ev().a), h = this.fds.get(id); if (id === 1 || id === 2) this.print(f() + nl); else if (h && h.w) this.outFiles[h.w] += f() + nl; }); }
    switch (n) {
      case '$finish': case '$stop': return S(() => { this.done = true; this.doneBy = n; throw FIN; });
      case '$fatal': return S(() => { this.errs++; this.done = true; throw FIN; });
      case '$error': case '$warning': case '$info': { const f = this.fmtArgs(a, sc, 'd'); return S(() => { if (n === '$error') this.errs++; this.print(`${n.slice(1)}: ${f()}\n`); }); }
      case '$monitoron': case '$monitoroff': return S(() => { if (this.mon) this.mon.off = n === '$monitoroff'; });
      case '$dumpfile': case '$dumpvars': case '$dumpon': case '$dumpoff': case '$dumpall': case '$dumpflush': case '$fflush': return S(() => undefined);
      case '$timeformat': { const c = a.map(x => x.k === 'str' ? x.v : this.kint(x, sc)); return S(() => { this.tf = { u: c[0], p: c[1] || 0, suf: c[2] || '', w: c[3] === undefined ? 20 : c[3] }; }); }
      case '$fclose': { const c = this.self(a[0], sc); return S(() => { this.fds.delete(Number(c.ev().a)); }); }
      case '$random': case '$urandom': case '$fscanf': case '$sscanf': case '$fgets': case '$value$plusargs': { const f = this.g({ k: 'sysf', name: n, args: a, line: s.line, file: s.file }, 32, true, sc); return S(() => { f(); }); }
      case '$readmemh': case '$readmemb': { const f = this.strOf(a[0], sc), m = a[1] && this.look(a[1], sc); if (!m || !m.mem) this.err(`${n} cần tên một mảng bộ nhớ ở đối số thứ hai.`, s); const st = a[2] ? this.self(a[2], sc) : null, en = a[3] ? this.self(a[3], sc) : null; return S(() => { const t = this.opt.files[f()]; if (t === undefined) { this.warning(`Không mở được file "${f()}": bộ nhớ '${m.name}' giữ nguyên giá trị x.`, s, 'file'); this.print(`** Warning: ${n}: khong mo duoc file "${f()}"\n`); return; } let p = st ? Number(st.ev().a) : m.lo; const e = en ? Number(en.ev().a) : m.hi, bits = n === '$readmemh' ? 4 : 1; for (const w of t.replace(/\/\/.*$/gm, ' ').replace(/\/\*[\s\S]*?\*\//g, ' ').split(/\s+/)) { if (!w) continue; if (w[0] === '@') { p = parseInt(w.slice(1), 16); continue; } if (p > e || p < m.lo || p > m.hi) { this.warning(`File "${f()}" có nhiều dòng hơn số ô của '${m.name}'.`, s, 'file'); break; } let x = 0n, y = 0n; const fl = mask(bits); for (const c of w.replace(/_/g, '').toLowerCase()) { x <<= B(bits); y <<= B(bits); if (c === 'x') { x |= fl; y |= fl; } else if (c === 'z') y |= fl; else { const d = parseInt(c, 16); if (isNaN(d) || B(d) > fl) this.err(`File "${f()}": '${w}' không phải số ${bits === 4 ? 'hex' : 'nhị phân'}.`, s); x |= B(d); } } m.mem[p - m.lo] = V(x & mask(m.w), y & mask(m.w)); p++; } for (const g of m.watch) g(); }); }
    }
    this.err(`Trang này chưa hỗ trợ ${n}.`, s);
  }

  // ---- lint: the mistakes that simulate fine and fail in hardware
  lint(it, sc) {
    const ev = it.body.ev, body = it.body.body; const edge = !ev.star && ev.list.some(x => x.edge); const W = new Map(); const bn = e => { while (e.k !== 'id') { if (e.k === 'concat') return null; e = e.e; } return e.path.length === 1 ? e.path[0].n : null; };
    const names = l => l.k === 'concat' ? l.l.flatMap(names) : [bn(l)].filter(Boolean); const loopVars = new Set();
    const visit = (s) => { if (!s) return new Set(); switch (s.k) {
      case 'asg': { for (const n of names(s.lhs)) { const q = W.get(n) || { nb: 0, bl: 0, line: s.line, file: s.file }; if (s.nb) q.nb = q.nb || s.line; else q.bl = q.bl || s.line; W.set(n, q); } return new Set(names(s.lhs)); }
      case 'block': { const r = new Set(); s.decls.forEach(d => loopVars.add(d.name)); s.body.forEach(x => visit(x).forEach(n => r.add(n))); return r; }
      case 'if': { const a = visit(s.a), b = visit(s.b); return new Set([...a].filter(n => b.has(n))); }
      case 'case': { const l = s.arms.map(a => visit(a.s)); let full = s.arms.some(a => a.d); if (!full) { try { const w = this.type(s.e, sc).w; const set = new Set(); if (w <= 10) { for (const a of s.arms) for (const e of a.es) { const v = this.konst(e, sc); const free = s.mode === 'case' ? 0n : v.b; if (s.mode === 'case' && v.b) continue; for (let k = 0n; k < (1n << B(w)); k++) if (!((k ^ v.a) & ~free & mask(w))) set.add(k); } full = set.size === 1 << w; } } catch (e) { full = false; } } if (!full) return new Set(); return new Set([...l[0]].filter(n => l.every(q => q.has(n)))); }
      case 'for': { const v = bn(s.init.lhs); if (v) loopVars.add(v); return visit(s.body); }
      case 'while': case 'repeat': case 'forever': return visit(s.body);
      default: return new Set(); } };
    const all = visit(body);
    for (const [n, q] of W) { const s = sc.find(n); if (!(s instanceof Sig) || loopVars.has(n) || s.type === 'integer') continue; if (!edge && !all.has(n) && !(it.body.ev.list || []).some(x => x.edge)) this.warning(`'${n}' không được gán ở mọi nhánh, nên mạch phải nhớ giá trị cũ: phần cứng sẽ sinh ra latch. Gán giá trị mặc định ở đầu always, hoặc thêm else / default.`, q, 'latch');
      if (q.nb && q.bl) this.warning(`'${n}' vừa được gán bằng = vừa được gán bằng <=. Mỗi tín hiệu chỉ nên dùng một kiểu.`, q, 'mix'); else if (edge && q.bl && sc.mod.ports.length) this.warning(`Dùng = trong always có posedge/negedge: '${n}' có thể được khối khác đọc sai thứ tự. Mạch tuần tự nên dùng <=.`, q, 'blk'); else if (!edge && q.nb) this.warning(`Dùng <= trong always tổ hợp cho '${n}'. Mạch tổ hợp nên dùng =.`, q, 'nb');
      const o = (s.procs = s.procs || new Set()); o.add(it); if (o.size > 1) this.warning(`'${n}' được gán trong nhiều khối always. Phần cứng không nối hai mạch vào cùng một dây được: gộp chúng vào một always.`, q, 'multi'); }
    if (!edge && !ev.star) { const have = new Set(ev.list.map(x => x.e.k === 'id' ? x.e.path[0].n : bn(x.e) || '')); const miss = this.reads(body, sc).filter(s => !have.has(s.name) && !W.has(s.name) && s.scope === sc && !loopVars.has(s.name)); if (miss.length) this.warning(`Danh sách @(...) thiếu ${miss.map(s => `'${s.name}'`).join(', ')}: mô phỏng sẽ khác phần cứng. Dùng always @*.`, it, 'sens'); }
  }

  // ---- run
  run() {
    this.wall = Date.now() + this.opt.wallMs; for (const s of this.sigs) if (!s.mem) s.rec = [[0, s.a, s.b]]; else if (this.opt.trace) s.mrec = []; for (const s of this.sigs) if (s.drv && s.net && s.drv.length > 1) { let seen = 0n; for (const d of s.drv) { if ((seen & d.m) && !this.isTri(s)) { this.multi = this.multi || []; this.multi.push(s); break; } seen |= d.m; } }
    let hitTime = false;
    try {
      for (;;) {
        this.slot(); if (this.heap.length === 0) break; const t = this.popT(); if (t > this.opt.maxTime) { hitTime = true; break; } this.now = t; const l = this.fut.get(t); this.fut.delete(t); for (const f of l) this.act.push(f); if (Date.now() > this.wall) this.runaway(null);
      }
    } catch (e) { if (e !== FIN) { this.flush(); throw e; } try { this.endSlot(); } catch (e2) { if (e2 !== FIN) throw e2; } }
    this.flush(); this.hitTime = hitTime; if (this.multi) for (const s of this.multi) { if (s.rec.some(r => r[1] & r[2] & s.drv.reduce((m, d, i) => m, mask(s.w)))) this.warning(`'${s.name}' được gán từ ${s.drv.length} nơi khác nhau. Khi hai nơi đưa ra giá trị khác nhau, kết quả là x.`, s, 'multi'); }
    return this;
  }
  isTri() { return false; }
  flush() { if (this.line) { this.pushLine(this.line); this.line = ''; } }
  slot() { for (;;) { let q = this.act; if (q.length) { for (let i = 0; i < q.length; i++) q[i](); if (this.act === q) q.length = 0; continue; } if (this.ina.length) { this.act = this.ina; this.ina = []; continue; } if (this.nba.length) { const n = this.nba; this.nba = []; this.inNba = true; if (this.opt.trace && this.trace.length < this.opt.maxTrace) this.trace.push({ t: this.now, k: 'n' }); for (let i = 0; i < n.length; i++) n[i](); this.inNba = false; continue; } break; } this.endSlot(); }
  endSlot() { const s = this.strobes; this.strobes = []; for (const f of s) f(); if (this.mon && !this.mon.off) { const k = this.mon.key(); if (k !== this.mon.last) { this.mon.last = k; this.mon.f(); } } }
}
const FIN = { fin: true };

// One call for the page: source text in, everything the UI needs out. Never throws on user errors.
// ops counts process activations and loop turns, not nanoseconds.
VL.Sim = Sim; VL.Sig = Sig; VL.Scope = Scope;
VL.compile = function (files, opt) { const mods = VL.parse(files, opt && opt.files, opt && opt.defines); const s = new Sim(mods, opt); s.elaborate(opt && opt.top); return s; };
VL.simulate = function (files, opt) {
  const r = { ok: false, error: null, warnings: [], out: [], sim: null }; let s = null;
  try { const mods = VL.parse(files, opt && opt.files, opt && opt.defines); r.mods = mods; s = new Sim(mods, opt); r.sim = s; s.elaborate(opt && opt.top); s.run(); r.ok = true; }
  catch (e) { if (!(e instanceof VErr)) { if (e instanceof RangeError) r.error = { msg: 'Mô phỏng bị tràn bộ nhớ gọi: có thể code gọi đệ quy hoặc mạch tổ hợp nối vòng.', line: 0, file: '' }; else { r.error = { msg: 'Lỗi trong bộ mô phỏng của trang: ' + e.message, line: 0, file: '', internal: true, stack: e.stack }; } } else r.error = { msg: e.message, line: e.line, file: e.file }; }
  if (s) { r.warnings = s.warn; r.out = s.out; r.time = s.now; r.prec = s.prec; r.finished = s.done; r.hitTime = s.hitTime; r.errs = s.errs; }
  return r;
};
})(globalThis);
