// Small DOM helpers shared by every widget. All user text goes through textContent.
(function (root) {
'use strict';
const VL = root.VL = root.VL || {}; const NS = 'http://www.w3.org/2000/svg';
const add = (n, kids) => { for (const k of kids.flat(3)) if (k !== null && k !== undefined && k !== false) n.append(k); return n; };
VL.h = (tag, attrs, ...kids) => { const n = document.createElement(tag); for (const k in attrs || {}) { const v = attrs[k]; if (v === null || v === undefined || v === false) continue; if (k === 'class') n.className = v; else if (k.startsWith('on')) n.addEventListener(k.slice(2), v); else if (k === 'text') n.textContent = v; else if (k === 'html') n.innerHTML = v; else if (k === 'value') n.value = v; else n.setAttribute(k, v === true ? '' : v); } return add(n, kids); };
VL.s = (tag, attrs, ...kids) => { const n = document.createElementNS(NS, tag); for (const k in attrs || {}) { const v = attrs[k]; if (v === null || v === undefined || v === false) continue; if (k.startsWith('on')) n.addEventListener(k.slice(2), v); else if (k === 'text') n.textContent = v; else n.setAttribute(k, v); } return add(n, kids); };
VL.clear = n => { while (n.firstChild) n.firstChild.remove(); return n; };
VL.store = { get(k, d) { try { const v = localStorage.getItem('verilog_web.' + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } }, set(k, v) { try { localStorage.setItem('verilog_web.' + k, JSON.stringify(v)); } catch (e) { /* private mode: progress is not kept */ } } };
VL.toast = t => { const n = document.getElementById('toast'); n.textContent = t; n.hidden = false; clearTimeout(VL.toast.t); VL.toast.t = setTimeout(() => { n.hidden = true; }, 2600); };
VL.calm = () => root.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
// Frame used by every figure: title, controls, stage, note
VL.fig = (title, sub) => { const ctl = VL.h('div', { class: 'dc-controls' }), stage = VL.h('div', { class: 'dc-stage' }), note = VL.h('div', { class: 'dc-note', 'aria-live': 'polite' }); const el = VL.h('div', { class: 'dc-fig' }, VL.h('div', { class: 'dc-head' }, VL.h('strong', { class: 'dc-title', text: title }), sub ? VL.h('span', { class: 'dc-source-badge', text: sub }) : null), ctl, stage, note); return { el, ctl, stage, note }; };
VL.btn = (text, on, cls) => VL.h('button', { type: 'button', class: 'dc-btn ' + (cls || ''), onclick: on, text });
VL.group = (opts, val, on, label) => { const g = VL.h('div', { class: 'dc-btn-group', role: 'group', 'aria-label': label || '' }); const bs = opts.map(([v, t]) => { const b = VL.btn(t, () => { set(v); on(v); }); g.append(b); return [v, b]; }); const set = v => bs.forEach(([k, b]) => { b.classList.toggle('dc-btn-active', k === v); b.setAttribute('aria-pressed', k === v); }); set(val); g.set = set; return g; };
VL.slider = (label, min, max, step, val, fmt, on) => { const o = VL.h('span', { class: 'dc-control-val', text: fmt(val) }); const i = VL.h('input', { type: 'range', class: 'dc-range', min, max, step, value: val, 'aria-label': label, oninput: () => { o.textContent = fmt(+i.value); on(+i.value); } }); const n = VL.h('label', { class: 'dc-control' }, VL.h('span', { class: 'dc-control-top' }, label, o), i); n.input = i; n.setVal = v => { i.value = v; o.textContent = fmt(v); }; return n; };
VL.figures = {};
})(globalThis);
