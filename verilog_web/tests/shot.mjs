// node tests/shot.mjs <page, no leading slash> <out.png> [width] [js to run before the shot]
import { open } from './browser.mjs'; const [, , hash, out, w, js] = process.argv; const b = await open(+w || 1366, 900);
try { await b.go('/' + hash); if (js) { try { await b.ev(js); } catch (e) { console.log(e.message); } await b.sleep(700); } await b.shot(out, 0.7); console.log(b.errors.join('\n') || 'no errors', '| overflow', await b.ev('document.documentElement.scrollWidth-innerWidth')); } finally { await b.close(); }
