// Verilog-2001 lexer, preprocessor and parser. Produces an AST for engine/sim.js.
// Plain script: attaches to globalThis.VL so the page and the Node tests share one file.
(function (root) {
'use strict';
const VL = root.VL = root.VL || {};

class VErr extends Error {
  constructor(msg, tok) { super(msg); this.line = tok ? tok.line : 0; this.file = tok ? tok.file : ''; }
}
VL.VErr = VErr;

const KW = new Set(('module macromodule endmodule input output inout wire tri tri0 tri1 wand wor supply0 supply1 reg integer real realtime time ' +
  'event genvar parameter localparam defparam signed assign always initial begin end fork join if else case casex casez endcase default for while ' +
  'repeat forever wait disable posedge negedge or and nand nor xor xnor not buf bufif0 bufif1 notif0 notif1 function endfunction task endtask ' +
  'automatic generate endgenerate force release deassign primitive endprimitive table endtable specify endspecify edge scalared vectored').split(' '));
const SV = new Set('logic bit byte int always_ff always_comb always_latch typedef enum struct interface package import unique priority endinterface'.split(' '));
const GATES = new Set('and nand or nor xor xnor not buf bufif0 bufif1 notif0 notif1'.split(' '));
VL.KW = KW; VL.GATES = GATES;

const OPS = ['<<<=', '>>>=', '===', '!==', '<<<', '>>>', '**', '==', '!=', '<=', '>=', '&&', '||', '<<', '>>', '->', '~&', '~|', '~^', '^~', '+:', '-:', '=>', '&&&'];
const OPS3 = new Set(OPS.filter(o => o.length === 3)), OPS2 = new Set(OPS.filter(o => o.length === 2));

const DIG = { b: 1, o: 3, h: 4 };
const reId = /[A-Za-z_][A-Za-z0-9_$]*/y, reNum = /[0-9][0-9_]*/y, reReal = /[0-9][0-9_]*(\.[0-9][0-9_]*([eE][+-]?[0-9]+)?|[eE][+-]?[0-9]+)/y;
const reBased = /'([sS]?)([bodhBODH])\s*([0-9a-fA-FxXzZ?_]+)/y;

// Literal digits -> aval/bval pair: 0=(0,0) 1=(1,0) z=(0,1) x=(1,1).
function basedLiteral(w, sgn, base, digits, tok) {
  digits = digits.replace(/_/g, '').toLowerCase(); base = base.toLowerCase();
  let a = 0n, b = 0n, n = 0;
  if (base === 'd') {
    if (/^[xz?]+$/.test(digits)) { const f = (1n << BigInt(w || 32)) - 1n; a = digits[0] === 'x' ? f : 0n; b = f; }
    else if (!/^[0-9]+$/.test(digits)) throw new VErr(`Số thập phân '${digits}' chứa ký tự không hợp lệ. Muốn viết số hex thì dùng 'h.`, tok);
    else a = BigInt(digits);
  } else {
    const k = DIG[base], full = (1n << BigInt(k)) - 1n;
    for (const ch of digits) {
      let da, db = 0n;
      if (ch === 'x') { da = full; db = full; } else if (ch === 'z' || ch === '?') { da = 0n; db = full; }
      else { da = BigInt(parseInt(ch, 16)); if (da > full) throw new VErr(`Chữ số '${ch}' không dùng được trong số cơ số '${base}.`, tok); }
      a = (a << BigInt(k)) | da; b = (b << BigInt(k)) | db; n += k;
    }
    const W = w || 32;
    if (n < W && /^[xz?]/.test(digits)) { const f = ((1n << BigInt(W - n)) - 1n) << BigInt(n); b |= f; if (digits[0] === 'x') a |= f; }
  }
  const W = w || 32, m = (1n << BigInt(W)) - 1n;
  return { t: 'num', w: W, s: !!sgn, a: a & m, b: b & m, sized: !!w, big: a > m };
}

function lex(text, file, st) {
  const out = [], n = text.length;
  let i = 0, line = 1;
  const tk = (t, v) => ({ t, v, line, file });
  const err = m => { throw new VErr(m, { line, file }); };
  const at = (re) => { re.lastIndex = i; const m = re.exec(text); return m; };
  const live = () => st.cond.every(c => c.on);
  const restOfLine = () => { let s = ''; for (;;) { let j = text.indexOf('\n', i); if (j < 0) j = n; let seg = text.slice(i, j).replace(/\r$/, ''); i = j;
    if (seg.endsWith('\\')) { s += seg.slice(0, -1) + ' '; i++; line++; if (i >= n) break; } else { s += seg; break; } } return s.replace(/\/\/.*$/, '').replace(/\/\*.*?\*\//g, ' '); };
  while (i < n) {
    const c = text[i];
    if (c === '\n') { line++; i++; continue; }
    if (c === ' ' || c === '\t' || c === '\r' || c === '\u00a0' || c === '\ufeff') { i++; continue; }
    if (c === '/' && text[i + 1] === '/') { while (i < n && text[i] !== '\n') i++; continue; }
    if (c === '/' && text[i + 1] === '*') { const j = text.indexOf('*/', i + 2); if (j < 0) err('Chú thích /* chưa được đóng bằng */.'); for (; i < j + 2; i++) if (text[i] === '\n') line++; continue; }
    if (c === '`') {
      i++; const m = at(reId); if (!m) err('Sau dấu ` phải là tên chỉ thị hoặc tên macro.');
      const d = m[0]; i += d.length;
      if (d === 'ifdef' || d === 'ifndef') { const r = restOfLine().trim().split(/\s+/)[0]; const has = st.defs.has(r); const on = d === 'ifdef' ? has : !has; st.cond.push({ on, done: on }); continue; }
      if (d === 'elsif') { const k = st.cond[st.cond.length - 1]; if (!k) err('`elsif không có `ifdef đi trước.'); const r = restOfLine().trim().split(/\s+/)[0]; k.on = !k.done && st.defs.has(r); k.done = k.done || k.on; continue; }
      if (d === 'else') { const k = st.cond[st.cond.length - 1]; if (!k) err('`else không có `ifdef đi trước.'); k.on = !k.done; k.done = true; continue; }
      if (d === 'endif') { if (!st.cond.pop()) err('`endif thừa: không có `ifdef đi trước.'); continue; }
      if (!live()) { if (d === 'define') restOfLine(); continue; }
      if (d === 'define') {
        const r = restOfLine(); const m2 = /^\s*([A-Za-z_]\w*)(\(([^)]*)\))?\s*(.*)$/.exec(r); if (!m2) err('`define thiếu tên macro.');
        st.defs.set(m2[1], { args: m2[2] ? m2[3].split(',').map(s => s.trim()) : null, body: m2[4].trim() }); continue;
      }
      if (d === 'undef') { st.defs.delete(restOfLine().trim()); continue; }
      if (d === 'timescale') { const r = restOfLine(); const m2 = /^\s*(1|10|100)\s*(s|ms|us|ns|ps|fs)\s*\/\s*(1|10|100)\s*(s|ms|us|ns|ps|fs)/.exec(r); if (!m2) err('`timescale phải có dạng `timescale 1ns/1ps.');
        const E = { s: 0, ms: -3, us: -6, ns: -9, ps: -12, fs: -15 }, L = { 1: 0, 10: 1, 100: 2 };
        out.push({ t: 'timescale', v: [E[m2[2]] + L[m2[1]], E[m2[4]] + L[m2[3]]], line, file }); continue; }
      if (d === 'default_nettype') { out.push({ t: 'nettype', v: restOfLine().trim(), line, file }); continue; }
      if (d === 'include') { const m2 = /"([^"]+)"|<([^>]+)>/.exec(restOfLine()); const nm = m2 && (m2[1] || m2[2]); const f = st.files[nm]; if (f === undefined) err(`Không tìm thấy file "${nm}" để \`include.`);
        if (++st.depth > 20) err('`include lồng nhau quá sâu.'); out.push(...lex(f, nm, st)); st.depth--; continue; }
      if (['resetall', 'celldefine', 'endcelldefine', 'line', 'pragma', 'nounconnected_drive', 'unconnected_drive'].includes(d)) { restOfLine(); continue; }
      const mac = st.defs.get(d); if (!mac) err(`Macro \`${d} chưa được \`define.`);
      let body = mac.body;
      if (mac.args) {
        while (/\s/.test(text[i] || '')) { if (text[i] === '\n') line++; i++; }
        if (text[i] !== '(') err(`Macro \`${d} cần đối số trong ngoặc.`);
        let dep = 0, cur = '', args = []; i++;
        for (; i < n; i++) { const ch = text[i]; if (ch === '\n') line++; if (ch === '(' || ch === '[' || ch === '{') dep++; if (ch === ')' && dep === 0) { i++; break; } if (ch === ')' || ch === ']' || ch === '}') dep--; if (ch === ',' && dep === 0) { args.push(cur); cur = ''; } else cur += ch; }
        args.push(cur);
        const map = new Map(mac.args.map((a, k) => [a, (args[k] || '').trim()]));
        body = body.replace(/[A-Za-z_]\w*/g, w => map.has(w) ? map.get(w) : w);
      }
      if (++st.depth > 40) err(`Macro \`${d} tự gọi lại chính nó.`);
      for (const t of lex(body, file, st)) { t.line = line; out.push(t); } st.depth--; continue;
    }
    if (!live()) { i++; continue; }
    if (c === '"') {
      let j = i + 1, s = '';
      for (; ; j++) { if (j >= n || text[j] === '\n') err('Chuỗi chưa được đóng bằng dấu ".'); if (text[j] === '"') break;
        if (text[j] === '\\') { j++; const e = text[j]; if (e === 'n') s += '\n'; else if (e === 't') s += '\t'; else if (/[0-7]/.test(e)) { let o = e; while (o.length < 3 && /[0-7]/.test(text[j + 1])) o += text[++j]; s += String.fromCharCode(parseInt(o, 8)); } else s += e; } else s += text[j]; }
      out.push(tk('str', s)); i = j + 1; continue;
    }
    if (c === '\\') { let j = i + 1; while (j < n && !/\s/.test(text[j])) j++; out.push(tk('id', text.slice(i + 1, j))); i = j; continue; }
    if (c === '$') { i++; const m = at(reId); if (!m) err('Sau $ phải là tên system task.'); i += m[0].length; let v = '$' + m[0]; if (v === '$value' || v === '$test') { if (text.startsWith('$plusargs', i)) { v += '$plusargs'; i += 9; } } out.push(tk('sys', v)); continue; }
    if (c >= '0' && c <= '9') {
      let m = at(reReal);
      if (m) { i += m[0].length; out.push({ ...tk('real', parseFloat(m[0].replace(/_/g, ''))) }); continue; }
      m = at(reNum); const save = i; i += m[0].length; const dec = m[0].replace(/_/g, '');
      let j = i; while (text[j] === ' ' || text[j] === '\t') j++;
      if (text[j] === "'") { i = j; const b = at(reBased); if (!b) err("Viết số có độ rộng theo dạng <số bit>'<b|o|d|h><chữ số>, ví dụ 8'hA5."); i += b[0].length;
        const w = Number(dec); if (!w) err('Độ rộng bit của số phải lớn hơn 0.'); const L = basedLiteral(w, b[1], b[2], b[3], { line, file }); out.push({ ...L, line, file, v: text.slice(save, i) }); continue; }
      const v = BigInt(dec); const W = v > 0xffffffffn ? v.toString(2).length + 1 : 32; out.push({ t: 'num', w: W, s: true, a: v & ((1n << BigInt(W)) - 1n), b: 0n, sized: false, line, file, v: dec }); continue;
    }
    if (c === "'") { const b = at(reBased); if (!b) err("Dấu ' chỉ dùng để viết số, ví dụ 4'b1010."); i += b[0].length; out.push({ ...basedLiteral(0, b[1], b[2], b[3], { line, file }), line, file, v: b[0] }); continue; }
    const mi = at(reId);
    if (mi) { i += mi[0].length; const v = mi[0]; out.push({ t: KW.has(v) ? 'kw' : 'id', v, line, file, sv: SV.has(v) }); continue; }
    if (c === '(' && text[i + 1] === '*') { let j = i + 2; while (/\s/.test(text[j] || '')) j++; if (text[j] !== ')') { const e = text.indexOf('*)', i + 2); if (e < 0) err('Thuộc tính (* chưa được đóng bằng *).'); for (; i < e + 2; i++) if (text[i] === '\n') line++; continue; } }
    const s3 = text.substr(i, 3), s2 = text.substr(i, 2);
    if (OPS3.has(s3)) { out.push(tk('op', s3)); i += 3; continue; }
    if (OPS2.has(s2)) { out.push(tk('op', s2)); i += 2; continue; }
    if ('+-*/%&|^~!<>=?:;,.()[]{}@#'.includes(c)) { out.push(tk('op', c)); i++; continue; }
    err(`Ký tự '${c}' không hợp lệ trong Verilog.` + (c.charCodeAt(0) > 127 ? ' Tên tín hiệu không được có dấu tiếng Việt.' : ''));
  }
  return out;
}

const BIN = { '||': 1, '&&': 2, '|': 3, '^': 4, '~^': 4, '^~': 4, '&': 5, '==': 6, '!=': 6, '===': 6, '!==': 6, '<': 7, '<=': 7, '>': 7, '>=': 7, '<<': 8, '>>': 8, '<<<': 8, '>>>': 8, '+': 9, '-': 9, '*': 10, '/': 10, '%': 10, '**': 11 };
const UN = new Set(['+', '-', '!', '~', '&', '~&', '|', '~|', '^', '~^', '^~']);
const NETS = new Set(['wire', 'tri', 'tri0', 'tri1', 'wand', 'wor', 'supply0', 'supply1']);

class Parser {
  constructor(toks) { this.k = toks; this.p = 0; this.ts = null; this.nettype = 'wire'; this.last = toks[0] || { line: 1 }; }
  get c() { return this.k[this.p] || { t: 'eof', v: '<hết file>', line: this.last.line, file: this.last.file }; }
  pk(n = 1) { return this.k[this.p + n] || { t: 'eof', v: '' }; }
  nx() { const t = this.c; this.last = t; this.p++; return t; }
  is(v) { const c = this.c; return (c.t === 'op' || c.t === 'kw') && c.v === v; }
  ac(v) { if (this.is(v)) { this.nx(); return true; } return false; }
  show(t) { return t.t === 'eof' ? 'hết file' : t.t === 'str' ? `"${t.v}"` : `'${t.v}'`; }
  err(m, t) { throw new VErr(m, t || this.c); }
  ex(v, why) {
    if (this.is(v)) return this.nx();
    const c = this.c, prev = this.k[this.p - 1];
    if (v === ';' && prev) throw new VErr(`Thiếu dấu ; ở cuối câu lệnh này (gặp ${this.show(c)} ngay sau đó).`, prev);
    if (c.sv) this.sv(c);
    this.err(`Cần '${v}' nhưng gặp ${this.show(c)}${why ? ' ' + why : ''}.`);
  }
  sv(c) { this.err(`'${c.v}' là từ khóa SystemVerilog. Trang này dùng Verilog-2001: ${/^always_ff/.test(c.v) ? 'viết always @(posedge clk)' : /^always_/.test(c.v) ? 'viết always @*' : 'dùng wire hoặc reg'}.`, c); }
  id(what = 'một tên') { const c = this.c; if (c.t === 'id') { this.nx(); return c; } if (c.t === 'kw') this.err(`'${c.v}' là từ khóa của Verilog nên không dùng làm tên được (ở đây cần ${what}).`); this.err(`Cần ${what} nhưng gặp ${this.show(c)}.`); }

  source() {
    const mods = [];
    while (this.c.t !== 'eof') {
      const c = this.c;
      if (c.t === 'timescale') { this.ts = c.v; this.nx(); continue; }
      if (c.t === 'nettype') { this.nettype = c.v; this.nx(); continue; }
      if (this.is('module') || this.is('macromodule')) { mods.push(this.module()); continue; }
      if (this.is('primitive')) this.err('Trang này chưa hỗ trợ primitive tự định nghĩa (UDP).');
      if (c.sv) this.sv(c);
      if (this.is('endmodule')) this.err("'endmodule' thừa: không có module nào đang mở.");
      this.err(`Ngoài module không viết được ${this.show(c)}. Mọi code Verilog phải nằm giữa module và endmodule.`);
    }
    return mods;
  }
  module() {
    const t = this.nx(), name = this.id('tên module');
    const m = { name: name.v, line: name.line, file: name.file, ports: [], items: [], ts: this.ts, nettype: this.nettype, params: [], endLine: 0 };
    if (this.ac('#')) {
      this.ex('('); let signed = false, range = null;
      if (!this.is(')')) do { if (this.ac('parameter')) { signed = false; range = null; if (this.ac('signed')) signed = true; if (this.ac('integer')) signed = true; if (this.is('[')) range = this.range(); }
        const n = this.id('tên parameter'); this.ex('='); const v = this.expr(); const it = { k: 'param', name: n.v, val: v, signed, range, line: n.line, file: n.file, port: true }; m.items.push(it); m.params.push(n.v); } while (this.ac(','));
      this.ex(')');
    }
    if (this.ac('(')) {
      if (!this.is(')')) {
        if (this.is('input') || this.is('output') || this.is('inout')) {
          let d = null;
          do {
            if (this.is('input') || this.is('output') || this.is('inout')) d = this.portHead();
            const n = this.id('tên cổng'); if (this.is('[')) this.err('Cổng không được là mảng bộ nhớ. Khoảng bit phải viết trước tên, ví dụ input [3:0] a.');
            let init = null; if (this.ac('=')) init = this.expr();
            m.ports.push(n.v); m.items.push({ k: 'decl', dir: d.dir, type: d.type, signed: d.signed, range: d.range, name: n.v, init, line: n.line, file: n.file });
          } while (this.ac(','));
        } else do { const n = this.id('tên cổng'); m.ports.push(n.v); } while (this.ac(','));
      }
      this.ex(')', 'trong danh sách cổng (các cổng cách nhau bằng dấu phẩy)');
    }
    if (!this.is(';')) throw new VErr(`Thiếu dấu ; sau phần khai báo cổng của module '${m.name}'.`, this.last);
    this.nx();
    while (!this.is('endmodule')) {
      if (this.c.t === 'eof' || this.is('module')) throw new VErr(`Module '${m.name}' chưa có endmodule.`, name);
      this.item(m.items, m);
    }
    m.endLine = this.nx().line; return m;
  }
  portHead() {
    const dir = this.nx().v; let type = 'wire', signed = false, range = null;
    if (NETS.has(this.c.v) && this.c.t === 'kw') type = this.nx().v; else if (this.is('reg')) { this.nx(); type = 'reg'; } else if (this.is('integer')) { this.nx(); type = 'integer'; }
    else if (this.c.sv) this.sv(this.c);
    if (this.ac('signed')) signed = true;
    if (this.is('[')) range = this.range();
    return { dir, type, signed, range };
  }
  range() { this.ex('['); const m = this.expr(); this.ex(':', '(khoảng bit viết dạng [msb:lsb])'); const l = this.expr(); this.ex(']'); return [m, l]; }
  item(out, m) {
    const c = this.c, L = { line: c.line, file: c.file };
    if (c.t === 'timescale' || c.t === 'nettype') { this.nx(); return; }
    if (this.ac(';')) return;
    if (c.t === 'id') { if (c.sv) this.sv(c); return this.instance(out); }
    if (c.t !== 'kw') this.err(`Không hiểu ${this.show(c)} ở đây. Trong module chỉ có khai báo, assign, always, initial hoặc instance.`);
    const v = c.v;
    if (v === 'input' || v === 'output' || v === 'inout') { const d = this.portHead(); do { const n = this.id('tên cổng'); let init = null; if (this.ac('=')) init = this.expr(); out.push({ k: 'decl', ...d, name: n.v, init, line: n.line, file: n.file, late: true }); } while (this.ac(',')); this.ex(';'); return; }
    if (NETS.has(v)) {
      this.nx(); let signed = false, range = null, delay = null; if (this.is('(')) this.strength(); this.ac('scalared'); this.ac('vectored'); if (this.ac('signed')) signed = true; if (this.is('[')) range = this.range(); if (this.is('#')) delay = this.delay();
      do { const n = this.id('tên wire'); const dims = this.dims(); let init = null; if (this.ac('=')) init = this.expr(); out.push({ k: 'decl', type: v, signed, range, name: n.v, dims, delay, assign: init, line: n.line, file: n.file }); } while (this.ac(',')); this.ex(';'); return;
    }
    if (['reg', 'integer', 'real', 'realtime', 'time', 'event', 'genvar'].includes(v)) { this.varDecl(out); return; }
    if (v === 'parameter' || v === 'localparam') { this.paramDecl(out); return; }
    if (v === 'defparam') { this.nx(); do { const n = this.primary(); this.ex('='); out.push({ k: 'defparam', path: n, val: this.expr(), ...L }); } while (this.ac(',')); this.ex(';'); return; }
    if (v === 'assign') { this.nx(); if (this.is('(')) this.strength(); const delay = this.is('#') ? this.delay() : null; do { const l0 = this.c; const lhs = this.lvalue(); if (this.is('<=')) this.err("assign dùng dấu =, không dùng <=. Dấu <= chỉ dùng để gán trong always."); this.ex('=', 'trong câu lệnh assign'); out.push({ k: 'assign', lhs, rhs: this.expr(), delay, line: l0.line, file: l0.file }); } while (this.ac(',')); this.ex(';'); return; }
    if (v === 'always') { this.nx(); if (!this.is('@') && !this.is('#') && !this.is('begin') && !this.is('wait')) this.err('Sau always phải là @(...) để nói khi nào khối này chạy.'); out.push({ k: 'always', body: this.stmt(), ...L }); return; }
    if (v === 'initial') { this.nx(); out.push({ k: 'initial', body: this.stmt(), ...L }); return; }
    if (GATES.has(v)) return this.gate(out);
    if (v === 'function') return this.func(out);
    if (v === 'task') return this.task(out);
    if (v === 'generate') { this.nx(); while (!this.is('endgenerate')) { if (this.c.t === 'eof' || this.is('endmodule')) throw new VErr('generate chưa có endgenerate.', c); this.genItem(out, m); } this.nx(); return; }
    if (v === 'for' || v === 'if' || v === 'case') return this.genItem(out, m);
    if (v === 'specify') { while (!this.is('endspecify')) { if (this.c.t === 'eof') this.err('specify chưa có endspecify.'); this.nx(); } this.nx(); return; }
    if (v === 'begin') this.err('begin không đứng một mình trong module được. Câu lệnh phải nằm trong always hoặc initial.');
    if (v === 'end' || v === 'endcase' || v === 'endtask' || v === 'endfunction') this.err(`'${v}' thừa: không khớp với khối nào đang mở. Kiểm tra lại số cặp begin/end phía trên.`);
    this.err(`'${v}' không dùng trực tiếp trong module được.` + (v === 'else' || v === 'while' || v === 'repeat' ? ' Câu lệnh này phải nằm trong always hoặc initial.' : ''));
  }
  strength() { this.ex('('); while (!this.is(')')) this.nx(); this.nx(); }
  dims() { const d = []; while (this.is('[')) d.push(this.range()); return d; }
  delay() {
    this.ex('#'); const one = () => { const e = this.expr(); if (this.ac(':')) { const ty = this.expr(); this.ex(':'); this.expr(); return ty; } return e; };
    if (this.ac('(')) { const r = [one()]; while (this.ac(',')) r.push(one()); this.ex(')'); return r; }
    const c = this.c; if (c.t === 'num' || c.t === 'real') { this.nx(); return [this.lit(c)]; }
    if (c.t === 'id') return [this.primary()];
    this.err('Sau # phải là thời gian trễ, ví dụ #10.');
  }
  varDecl(out) {
    const t = this.nx().v; let signed = t === 'integer', range = null;
    if (t === 'reg' || t === 'time') { if (this.ac('signed')) signed = true; if (this.is('[')) range = this.range(); }
    do { const n = this.id('tên biến'); const dims = this.dims(); let init = null; if (this.ac('=')) init = this.expr(); out.push({ k: t === 'genvar' ? 'genvar' : 'decl', type: t, signed, range, name: n.v, dims, init, line: n.line, file: n.file }); } while (this.ac(',')); this.ex(';');
  }
  paramDecl(out) {
    const local = this.nx().v === 'localparam'; let signed = false, range = null; if (this.ac('signed')) signed = true; if (this.ac('integer') || this.ac('real') || this.ac('time')) signed = true; if (this.is('[')) range = this.range();
    do { const n = this.id('tên parameter'); this.ex('='); out.push({ k: 'param', name: n.v, val: this.expr(), signed, range, local, line: n.line, file: n.file }); } while (this.ac(',')); this.ex(';');
  }
  gate(out) {
    const g = this.nx(); if (this.is('(') && this.pk().t === 'kw' && /^(strong|pull|weak|supply|highz)/.test(this.pk().v)) this.strength(); const delay = this.is('#') ? this.delay() : null;
    do { let nm = null; if (this.c.t === 'id') { nm = this.nx().v; if (this.is('[')) this.range(); } this.ex('('); const a = [this.expr()]; while (this.ac(',')) a.push(this.expr()); this.ex(')'); if (a.length < 2) this.err(`Cổng ${g.v} cần ít nhất một output và một input.`, g); out.push({ k: 'gate', g: g.v, name: nm, args: a, delay, line: g.line, file: g.file }); } while (this.ac(',')); this.ex(';');
  }
  instance(out) {
    const mod = this.nx(); let params = null;
    if (this.is('=') || this.is('<=') || this.is('[') && this.pk(2).v !== ':') this.err(`Phép gán cho '${mod.v}' phải nằm trong assign (với wire) hoặc trong always (với reg).`, mod);
    if (this.ac('#')) { if (this.is('(')) { this.nx(); params = this.conns(); this.ex(')'); } else { params = [{ e: this.primary() }]; } }
    do {
      if (this.c.t !== 'id') { if (this.is('(')) this.err(`Instance của module '${mod.v}' chưa có tên. Viết: ${mod.v} <tên instance> (...);`, mod); this.err(`Không hiểu '${mod.v}' ở đây. Nếu đây là instance thì viết: ${mod.v} <tên> (...);`, mod); }
      const n = this.nx(); let arr = null; if (this.is('[')) arr = this.range();
      this.ex('(', `sau tên instance '${n.v}'`); const conns = this.is(')') ? [] : this.conns(); this.ex(')', 'trong danh sách nối cổng');
      out.push({ k: 'inst', mod: mod.v, name: n.v, params, conns, arr, line: n.line, file: n.file });
    } while (this.ac(',')); this.ex(';');
  }
  conns() {
    const r = [];
    do {
      const c = this.c;
      if (this.ac('.')) { const n = this.id('tên cổng'); this.ex('(', `(nối cổng theo tên viết: .${n.v}(tín_hiệu))`); const e = this.is(')') ? null : this.expr(); this.ex(')'); r.push({ n: n.v, e, line: c.line, file: c.file }); }
      else if (this.is(',') || this.is(')')) r.push({ e: null, line: c.line, file: c.file });
      else r.push({ e: this.expr(), line: c.line, file: c.file });
    } while (this.ac(','));
    return r;
  }
  func(out) {
    const f0 = this.nx(); const auto = this.ac('automatic'); let signed = this.ac('signed'), range = null, type = 'reg'; if (this.is('[')) range = this.range(); else if (this.is('integer') || this.is('real') || this.is('time')) { type = this.nx().v; if (type === 'integer') signed = true; }
    const n = this.id('tên function'); const f = { k: 'func', name: n.v, auto, signed, range, type, decls: [], ins: [], line: n.line, file: n.file };
    if (this.ac('(')) { this.tfPorts(f); this.ex(')'); } this.ex(';'); this.tfBody(f, 'endfunction', f0); out.push(f);
  }
  task(out) { const f0 = this.nx(); const auto = this.ac('automatic'); const n = this.id('tên task'); const f = { k: 'task', name: n.v, auto, decls: [], ins: [], line: n.line, file: n.file }; if (this.ac('(')) { if (!this.is(')')) this.tfPorts(f); this.ex(')'); } this.ex(';'); this.tfBody(f, 'endtask', f0); out.push(f); }
  tfPorts(f) { let d = null; do { if (this.is('input') || this.is('output') || this.is('inout')) d = this.portHead(); if (!d) this.err('Đối số cần khai báo input, output hoặc inout.'); const n = this.id('tên đối số'); f.decls.push({ k: 'decl', ...d, type: d.type === 'integer' ? 'integer' : 'reg', signed: d.signed || d.type === 'integer', name: n.v, line: n.line, file: n.file }); f.ins.push({ dir: d.dir, name: n.v }); } while (this.ac(',')); }
  tfBody(f, end, f0) {
    while (['input', 'output', 'inout', 'reg', 'integer', 'real', 'time', 'event', 'parameter', 'localparam'].some(k => this.is(k))) {
      if (this.is('input') || this.is('output') || this.is('inout')) { const d = this.portHead(); do { const n = this.id('tên đối số'); f.decls.push({ k: 'decl', ...d, type: d.type === 'integer' ? 'integer' : 'reg', signed: d.signed || d.type === 'integer', name: n.v, line: n.line, file: n.file }); f.ins.push({ dir: d.dir, name: n.v }); } while (this.ac(',')); this.ex(';'); }
      else if (this.is('parameter') || this.is('localparam')) this.paramDecl(f.decls); else this.varDecl(f.decls);
    }
    const b = []; while (!this.is(end)) { if (this.c.t === 'eof' || this.is('endmodule')) throw new VErr(`${f0.v} '${f.name}' chưa có ${end}.`, f0); b.push(this.stmt()); } this.nx(); f.body = { k: 'block', body: b, decls: [], line: f.line, file: f.file };
  }
  genBlock(m) { const L = this.c; if (this.ac('begin')) { let name = null; if (this.ac(':')) name = this.id('tên khối').v; const items = []; while (!this.is('end')) { if (this.c.t === 'eof' || this.is('endmodule')) throw new VErr('begin trong generate chưa có end.', L); this.genItem(items, m); } this.nx(); return { name, items }; } const items = []; this.genItem(items, m); return { name: null, items }; }
  genItem(out, m) {
    const c = this.c, L = { line: c.line, file: c.file };
    if (this.ac('for')) { this.ex('('); this.ac('genvar'); const v = this.id('biến genvar').v; this.ex('='); const init = this.expr(); this.ex(';'); const cond = this.expr(); this.ex(';'); const v2 = this.id('biến genvar').v; this.ex('='); const step = this.expr(); this.ex(')'); out.push({ k: 'gfor', v, init, cond, v2, step, blk: this.genBlock(m), ...L }); return; }
    if (this.ac('if')) { this.ex('('); const cond = this.expr(); this.ex(')'); const a = this.genBlock(m); const b = this.ac('else') ? this.genBlock(m) : null; out.push({ k: 'gif', cond, a, b, ...L }); return; }
    if (this.ac('case')) { this.ex('('); const e = this.expr(); this.ex(')'); const arms = []; while (!this.ac('endcase')) { if (this.ac('default')) { this.ac(':'); arms.push({ d: true, blk: this.genBlock(m) }); } else { const es = [this.expr()]; while (this.ac(',')) es.push(this.expr()); this.ex(':'); arms.push({ es, blk: this.genBlock(m) }); } } out.push({ k: 'gcase', e, arms, ...L }); return; }
    if (this.is('begin')) { const b = this.genBlock(m); out.push({ k: 'gblk', blk: b, ...L }); return; }
    this.item(out, m);
  }

  // ---- statements
  stmt() {
    const c = this.c, L = { line: c.line, file: c.file };
    if (this.ac(';')) return { k: 'null', ...L };
    if (c.t === 'sys') { this.nx(); const args = []; if (this.ac('(')) { if (!this.is(')')) do { args.push(this.is(',') || this.is(')') ? null : this.expr()); } while (this.ac(',')); this.ex(')'); } this.ex(';'); return { k: 'sys', name: c.v, args, ...L }; }
    if (c.t === 'op') {
      if (c.v === '#') { const d = this.delay(); const s = this.is(';') ? (this.nx(), null) : this.stmt(); return { k: 'delay', d, body: s, ...L }; }
      if (c.v === '@') { const ev = this.event(); const s = this.is(';') ? (this.nx(), null) : this.stmt(); return { k: 'at', ev, body: s, ...L }; }
      if (c.v === '->') { this.nx(); const n = this.primary(); this.ex(';'); return { k: 'trig', n, ...L }; }
      if (c.v === '{') return this.asg(L);
      this.err(`Câu lệnh không bắt đầu bằng ${this.show(c)} được.`);
    }
    if (c.t === 'id') {
      if (c.sv) this.sv(c);
      const save = this.p; const p = this.primary(true);
      if (this.is('=') || this.is('<=')) { this.p = save; return this.asg(L); }
      if (this.is(';') && p.k === 'id') { this.nx(); return { k: 'call', name: p, args: [], ...L }; }
      if (this.is('(') && p.k === 'id') { this.nx(); const args = []; if (!this.is(')')) do args.push(this.expr()); while (this.ac(',')); this.ex(')'); this.ex(';'); return { k: 'call', name: p, args, ...L }; }
      if ((this.is('+') || this.is('-')) && (this.pk().v === '+' || this.pk().v === '-' || this.pk().v === '=')) this.err(`Verilog-2001 không có ${this.c.v}${this.pk().v}. Viết đầy đủ: ${c.v} = ${c.v} ${this.c.v} 1;`);
      this.err(`Sau '${c.v}' cần = hoặc <= nhưng gặp ${this.show(this.c)}.`);
    }
    if (c.t === 'eof') this.err('Hết file trong khi khối lệnh chưa đóng. Thiếu end hoặc endmodule.');
    switch (c.v) {
      case 'begin': case 'fork': {
        this.nx(); const b = { k: c.v === 'fork' ? 'fork' : 'block', name: null, decls: [], body: [], ...L }; const end = c.v === 'fork' ? 'join' : 'end';
        if (this.ac(':')) b.name = this.id('tên khối').v;
        while (['reg', 'integer', 'real', 'time', 'event', 'parameter', 'localparam'].some(k => this.is(k))) { if (this.is('parameter') || this.is('localparam')) this.paramDecl(b.decls); else this.varDecl(b.decls); }
        while (!this.is(end)) { if (this.c.t === 'eof' || ['endmodule', 'endcase', 'endtask', 'endfunction', 'always', 'initial', 'assign', 'module'].includes(this.c.v) && this.c.t === 'kw' && !(this.c.v === 'assign')) throw new VErr(`'${c.v}' ở dòng này chưa có '${end}' (đọc đến ${this.show(this.c)} ở dòng ${this.c.line} thì hết khối).`, c); b.body.push(this.stmt()); }
        b.endLine = this.nx().line; return b;
      }
      case 'if': { this.nx(); this.ex('(', 'sau if'); const cond = this.expr(); if (this.is('=')) this.err('So sánh bằng dùng ==, không dùng =.'); this.ex(')'); const a = this.stmt(); const b = this.ac('else') ? this.stmt() : null; return { k: 'if', cond, a, b, ...L }; }
      case 'case': case 'casex': case 'casez': {
        this.nx(); this.ex('('); const e = this.expr(); this.ex(')'); const arms = [];
        while (!this.is('endcase')) { if (this.c.t === 'eof' || this.is('endmodule') || this.is('end')) throw new VErr(`'${c.v}' chưa có endcase.`, c); const l = this.c.line;
          if (this.ac('default')) { this.ac(':'); arms.push({ d: true, s: this.stmt(), line: l }); } else { const es = [this.expr()]; while (this.ac(',')) es.push(this.expr()); this.ex(':', 'sau giá trị của nhánh case'); arms.push({ es, s: this.stmt(), line: l }); } }
        this.nx(); if (!arms.length) throw new VErr('case không có nhánh nào.', c); return { k: 'case', mode: c.v, e, arms, ...L };
      }
      case 'for': { this.nx(); this.ex('('); if (this.is('integer') || this.c.sv) this.err('Verilog-2001 không khai báo biến trong for. Khai báo integer i; ở ngoài trước.'); const i = this.asgNo(); this.ex(';'); const cond = this.expr(); this.ex(';'); const s = this.asgNo(); this.ex(')'); return { k: 'for', init: i, cond, step: s, body: this.stmt(), ...L }; }
      case 'while': { this.nx(); this.ex('('); const cond = this.expr(); this.ex(')'); return { k: 'while', cond, body: this.stmt(), ...L }; }
      case 'repeat': { this.nx(); this.ex('('); const n = this.expr(); this.ex(')'); return { k: 'repeat', n, body: this.stmt(), ...L }; }
      case 'forever': this.nx(); return { k: 'forever', body: this.stmt(), ...L };
      case 'wait': { this.nx(); this.ex('('); const cond = this.expr(); this.ex(')'); const s = this.is(';') ? (this.nx(), null) : this.stmt(); return { k: 'wait', cond, body: s, ...L }; }
      case 'disable': { this.nx(); const n = this.primary(); this.ex(';'); return { k: 'disable', n, ...L }; }
      case 'force': { this.nx(); const l = this.lvalue(); this.ex('='); const r = this.expr(); this.ex(';'); return { k: 'force', lhs: l, rhs: r, ...L }; }
      case 'release': { this.nx(); const l = this.lvalue(); this.ex(';'); return { k: 'release', lhs: l, ...L }; }
      case 'assign': this.err('Không viết assign bên trong always hoặc initial. Bỏ chữ assign, chỉ cần tên = giá_trị;');
      case 'always': case 'initial': this.err(`${c.v} không nằm bên trong một khối khác được. Thường là do thiếu end ở phía trên.`);
      case 'else': this.err('else không có if đi trước. Nếu nhánh if có nhiều câu lệnh, chúng phải nằm trong begin ... end.');
      case 'reg': case 'integer': case 'wire': this.err(`Khai báo ${c.v} phải đặt ở đầu module, trước always.`);
      default: this.err(`'${c.v}' không phải một câu lệnh dùng được trong always hoặc initial.`);
    }
  }
  asgNo() { const c = this.c; const l = this.lvalue(); if (this.is('+') || this.is('-')) this.err(`Verilog-2001 không có ++ hoặc --. Viết: i = i ${this.c.v} 1.`); this.ex('='); return { k: 'asg', nb: false, lhs: l, rhs: this.expr(), line: c.line, file: c.file }; }
  asg(L) {
    const lhs = this.lvalue(); const nb = this.is('<='); if (!nb) this.ex('='); else this.nx(); let delay = null, ev = null, rep = null;
    if (this.is('#')) delay = this.delay(); else if (this.is('@')) ev = this.event(); else if (this.is('repeat')) { this.nx(); this.ex('('); rep = this.expr(); this.ex(')'); ev = this.event(); }
    const rhs = this.expr(); this.ex(';'); return { k: 'asg', nb, lhs, rhs, delay, ev, rep, ...L };
  }
  event() {
    const a = this.ex('@'); if (this.ac('*')) return { star: true };
    if (this.c.t === 'id') { const e = this.primary(); return { list: [{ edge: '', e }] }; }
    this.ex('(', 'sau @'); if (this.ac('*')) { this.ex(')'); return { star: true }; }
    const l = []; do { let edge = ''; if (this.is('posedge') || this.is('negedge')) edge = this.nx().v; l.push({ edge, e: this.expr() }); } while (this.ac('or') || this.ac(',')); this.ex(')', 'ở cuối danh sách @(...)'); return { list: l };
  }
  lvalue() { const c = this.c; if (this.is('{')) { this.nx(); const l = [this.lvalue()]; while (this.ac(',')) l.push(this.lvalue()); this.ex('}'); return { k: 'concat', l, line: c.line, file: c.file }; } if (c.t !== 'id') this.err(`Bên trái dấu = phải là tên tín hiệu, không phải ${this.show(c)}.`); return this.primary(true); }

  // ---- expressions
  expr() { const a = this.bin(1); if (this.is('?')) { const q = this.nx(); const b = this.expr(); this.ex(':', 'trong biểu thức điều kiện  a ? b : c'); const c = this.expr(); return { k: 'cond', c: a, a: b, b: c, line: q.line, file: q.file }; } return a; }
  bin(pr) {
    let l = this.un();
    for (;;) { const c = this.c; const q = c.t === 'op' ? BIN[c.v] : 0; if (!q || q < pr) return l; this.nx(); const r = this.bin(q + 1); l = { k: 'bin', op: c.v === '^~' ? '~^' : c.v, l, r, line: c.line, file: c.file }; }
  }
  un() { const c = this.c; if (c.t === 'op' && UN.has(c.v)) { this.nx(); return { k: 'un', op: c.v === '^~' ? '~^' : c.v, e: this.un(), line: c.line, file: c.file }; } return this.primary(); }
  lit(c) { return c.t === 'real' ? { k: 'real', v: c.v, line: c.line, file: c.file } : { k: 'num', w: c.w, s: c.s, a: c.a, b: c.b, sized: c.sized, big: c.big, txt: c.v, line: c.line, file: c.file }; }
  primary(lv) {
    const c = this.c, L = { line: c.line, file: c.file };
    if (c.t === 'num' || c.t === 'real') { this.nx(); return this.lit(c); }
    if (c.t === 'str') { this.nx(); return { k: 'str', v: c.v, ...L }; }
    if (c.t === 'sys') { this.nx(); const args = []; if (this.ac('(')) { if (!this.is(')')) do args.push(this.expr()); while (this.ac(',')); this.ex(')'); } return { k: 'sysf', name: c.v, args, ...L }; }
    if (this.ac('(')) { const e = this.expr(); if (this.ac(':')) { const t = this.expr(); this.ex(':'); this.expr(); this.ex(')'); return t; } this.ex(')', '(thiếu ngoặc đóng)'); return { k: 'par', e, ...L }; }
    if (this.ac('{')) {
      const e = this.expr();
      if (this.is('{')) { this.nx(); const l = [this.expr()]; while (this.ac(',')) l.push(this.expr()); this.ex('}'); this.ex('}'); return { k: 'repl', n: e, e: { k: 'concat', l, ...L }, ...L }; }
      const l = [e]; while (this.ac(',')) l.push(this.expr()); this.ex('}', '(thiếu ngoặc nhọn đóng)'); return this.sel({ k: 'concat', l, ...L });
    }
    if (c.t === 'id') {
      this.nx(); const id = { k: 'id', path: [{ n: c.v }], ...L };
      while (true) {
        if (this.is('.') && this.pk().t === 'id') { this.nx(); id.path.push({ n: this.nx().v }); continue; }
        if (this.is('[')) { const s = this.p; let d = 0, q = this.p; for (; q < this.k.length; q++) { const v = this.k[q]; if (v.t === 'op') { if (v.v === '[') d++; else if (v.v === ']' && --d === 0) break; else if (v.v === ';') break; } } const nx = this.k[q + 1]; if (nx && nx.t === 'op' && nx.v === '.' && this.k[q + 2] && this.k[q + 2].t === 'id') { this.nx(); id.path[id.path.length - 1].i = this.expr(); this.ex(']'); continue; } this.p = s; }
        break;
      }
      if (!lv && this.is('(')) { this.nx(); const args = []; if (!this.is(')')) do args.push(this.expr()); while (this.ac(',')); this.ex(')'); return { k: 'call', name: id, args, ...L }; }
      return this.sel(id);
    }
    if (c.sv) this.sv(c);
    if (c.t === 'kw') this.err(`Từ khóa '${c.v}' không dùng trong biểu thức được.`);
    this.err(`Thiếu một giá trị hoặc tên tín hiệu trước ${this.show(c)}.`);
  }
  sel(e) {
    while (this.is('[')) { const c = this.nx(); const L = { line: c.line, file: c.file }; const i = this.expr();
      if (this.ac(':')) { const l = this.expr(); this.ex(']'); e = { k: 'part', e, m: i, l, mode: ':', ...L }; } else if (this.ac('+:')) { const w = this.expr(); this.ex(']'); e = { k: 'part', e, m: i, l: w, mode: '+:', ...L }; } else if (this.ac('-:')) { const w = this.expr(); this.ex(']'); e = { k: 'part', e, m: i, l: w, mode: '-:', ...L }; } else { this.ex(']', '(thiếu ngoặc vuông đóng)'); e = { k: 'sel', e, i, ...L }; } }
    return e;
  }
}

// files: [{name, text}], include: {name: text}
VL.parse = function (files, include, defines) {
  const st = { defs: new Map(), cond: [], files: include || {}, depth: 0 };
  for (const k in (defines || {})) st.defs.set(k, { args: null, body: String(defines[k]) });
  const mods = new Map(); let ts = null;
  for (const f of files) {
    const toks = lex(f.text, f.name, st);
    if (st.cond.length) throw new VErr('`ifdef chưa có `endif.', { line: 1, file: f.name });
    const p = new Parser(toks); p.ts = ts;
    for (const m of p.source()) { if (mods.has(m.name)) throw new VErr(`Module '${m.name}' được định nghĩa hai lần.`, m); mods.set(m.name, m); }
    ts = p.ts;
  }
  return mods;
};
VL.lex = lex;
})(globalThis);
