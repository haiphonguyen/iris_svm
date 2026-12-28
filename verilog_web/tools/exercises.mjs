// Exercise files are plain text. "=== id" starts an exercise, then "key: value" lines, then "--- section" blocks.
export function parseExercises(t, file) {
  const out = []; for (const part of t.replace(/\r\n/g, '\n').split(/^=== */m).slice(1)) {
    const nl = part.indexOf('\n'), x = { id: part.slice(0, nl).trim(), kind: 'design', must: [], no: [], hints: [], bugs: [], lessons: [] }; const secs = part.slice(nl + 1).split(/^--- */m);
    for (const l of secs[0].split('\n')) { if (!l.trim()) continue; const i = l.indexOf(':'), k = l.slice(0, i).trim(), v = l.slice(i + 1).trim(); if (k === 'must' || k === 'no') { const j = v.lastIndexOf(' ## '); x[k].push([v.slice(0, j).trim(), v.slice(j + 4).trim()]); } else if (k === 'lessons') x.lessons = v.split(/[ ,]+/); else if (k === 'level' || k === 'cycles') x[k] = +v; else if (k === 'stim') (x.stim = x.stim || []).push(v); else if (k === 'midrst') x.midrst = v !== 'no'; else x[k] = v; }
    for (const s of secs.slice(1)) { const n = s.indexOf('\n'), h = s.slice(0, n).trim(), b = s.slice(n + 1).replace(/\s*$/, '\n'); if (h === 'hint') x.hints.push(b.trim()); else if (h.startsWith('bug')) x.bugs.push({ what: h.slice(4).trim(), code: b }); else x[h] = b; }
    if (x.show === 'sol') x.show = x.sol; for (const k of ['title', 'group', 'brief', 'level', 'desc', 'start', 'sol']) if (!x[k]) throw new Error(`${file}: ${x.id}: missing ${k}`); if (x.kind === 'design' && !x.top) throw new Error(`${file}: ${x.id}: missing top`); out.push(x); } return out;
}
