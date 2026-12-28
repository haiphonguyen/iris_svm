// Code editor: a transparent textarea over highlighted text. Native undo, selection and screen readers keep working.
(function (root) {
'use strict';
const VL = root.VL, h = VL.h; const esc = s => s.replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
const RE = /(\/\/[^\n]*|\/\*[\s\S]*?(?:\*\/|$))|("(?:\\.|[^"\\\n])*"?)|(`\w+)|(\$\w+)|((?:\d[\d_]*)?\s*'[sS]?[bodhBODH]\s*[0-9a-fA-FxXzZ?_]+|\b\d[\d_]*(?:\.\d+)?\b)|([A-Za-z_]\w*)/g;
VL.highlight = src => { let o = '', p = 0, m; RE.lastIndex = 0; while ((m = RE.exec(src))) { o += esc(src.slice(p, m.index)); p = RE.lastIndex; const c = m[1] ? 'com' : m[2] ? 'str' : m[3] ? 'dir' : m[4] ? 'sys' : m[5] ? 'num' : VL.KW.has(m[6]) ? (/^(input|output|inout|wire|reg|integer|parameter|localparam|signed|real|genvar|time|event)$/.test(m[6]) ? 'typ' : 'kw') : null; o += c ? `<span class="t-${c}">${esc(m[0])}</span>` : esc(m[0]); } return o + esc(src.slice(p)); };
VL.Editor = function (value, opt) {
  opt = opt || {}; const ta = h('textarea', { class: 'ed-ta', spellcheck: 'false', autocapitalize: 'off', autocomplete: 'off', autocorrect: 'off', wrap: 'off', 'aria-label': opt.label || 'Code Verilog' }), hl = h('pre', { class: 'ed-hl', 'aria-hidden': 'true' }), ln = h('div', { class: 'ed-ln', 'aria-hidden': 'true' }), body = h('div', { class: 'ed-body' }, hl, ta), el = h('div', { class: 'ed' }, ln, body);
  let marks = new Map(), cur = 0, n = 0;
  const draw = () => { const v = ta.value, L = v.split('\n'); hl.innerHTML = VL.highlight(v) + '\n'; n = L.length; ln.replaceChildren(...L.map((_, i) => { const m = marks.get(i + 1); return h('div', { class: (m ? 'm-' + m.kind : '') + (cur === i + 1 ? ' cur' : ''), title: m ? m.msg : null, text: String(i + 1) }); })); const band = [...marks].map(([l, m]) => [l, 'b-' + m.kind]); if (cur) band.push([cur, 'b-cur']); body.querySelectorAll('.ed-band').forEach(b => b.remove()); for (const [l, c] of band) body.prepend(h('div', { class: 'ed-band ' + c, style: `top:calc(${l - 1} * var(--ed-lh) + 10px)` })); const rows = Math.min(opt.max || 26, Math.max(opt.min || 4, n)); el.style.setProperty('--rows', rows); const w = Math.max(...L.map(x => x.length)); ta.style.width = hl.style.width = `max(100%, ${w + 3}ch)`; ta.style.height = `calc(${n} * var(--ed-lh) + 20px)`; };
  const ins = (t, a, b) => { ta.focus(); if (a !== undefined) ta.setSelectionRange(a, b); if (!document.execCommand('insertText', false, t)) { const s = ta.selectionStart; ta.setRangeText(t, s, ta.selectionEnd, 'end'); } changed(); };
  const changed = () => { marks = new Map(); cur = 0; draw(); if (opt.onchange) opt.onchange(ta.value); };
  ta.addEventListener('input', changed); let esc1 = false;
  ta.addEventListener('keydown', e => {
    const v = ta.value, a = ta.selectionStart, b = ta.selectionEnd, ls = v.lastIndexOf('\n', a - 1) + 1;
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); if (opt.onrun) opt.onrun(); return; }
    if (e.key === 'Escape') { esc1 = true; return; }  // Esc then Tab leaves the editor (keyboard users)
    if (e.key === 'Tab' && !esc1) { e.preventDefault(); if (a !== b || e.shiftKey) { const le = v.indexOf('\n', Math.max(b - 1, a)); const end = le < 0 ? v.length : le; const t = v.slice(ls, end).split('\n').map(x => e.shiftKey ? x.replace(/^ {1,2}/, '') : '  ' + x).join('\n'); ins(t, ls, end); ta.setSelectionRange(a === b ? Math.max(ls, a - 2) : ls, a === b ? Math.max(ls, a - 2) : ls + t.length); } else ins('  '); }
    else if (e.key === 'Enter' && !e.ctrlKey) { e.preventDefault(); const line = v.slice(ls, a), ind = /^\s*/.exec(line)[0]; const open = /(\bbegin\b(\s*:\s*\w+)?|\bcase[xz]?\s*\(.*\)|\bmodule\b.*;|^\s*(always|initial).*\)|\belse|\($)\s*(\/\/.*)?$/.test(line); ins('\n' + ind + (open ? '  ' : '')); }
    else if ((e.ctrlKey || e.metaKey) && e.key === '/') { e.preventDefault(); const le = v.indexOf('\n', b); const end = le < 0 ? v.length : le, L = v.slice(ls, end).split('\n'); const off = L.every(x => /^\s*\/\//.test(x) || !x.trim()); const t = L.map(x => off ? x.replace(/^(\s*)\/\/ ?/, '$1') : x.trim() ? '// ' + x : x).join('\n'); ins(t, ls, end); ta.setSelectionRange(ls, ls + t.length); }
    else if (e.key === 'd' && !e.ctrlKey && /\ben$/.test(v.slice(ls, a)) && /^\s+en$/.test(v.slice(ls, a)) && !/\S/.test(v.slice(a).split('\n')[0])) { const ind = v.slice(ls, a - 2); e.preventDefault(); ins((ind.length >= 2 ? ind.slice(2) : '') + 'end', ls, a); }
    esc1 = false;
  });
  ta.value = value; draw();
  return { el, ta, get value() { return ta.value; }, set value(v) { ta.value = v; marks = new Map(); cur = 0; draw(); }, mark(list) { marks = new Map(); for (const m of list) if (m.line && (!marks.has(m.line) || m.kind === 'err')) marks.set(m.line, m); draw(); }, line(l) { cur = l; draw(); if (l) { const lh = parseFloat(getComputedStyle(el).getPropertyValue('--ed-lh')) || 20, y = (l - 1) * lh; if (y < el.scrollTop + 10 || y > el.scrollTop + el.clientHeight - 40) el.scrollTop = Math.max(0, y - el.clientHeight / 2); } } };
};
})(globalThis);
