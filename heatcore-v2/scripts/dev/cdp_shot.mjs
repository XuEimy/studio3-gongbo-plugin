// 用 Chrome DevTools 协议截图：等 3D 载入完成（加载层隐藏）后再截，并收集控制台错误。
// 用法：node - <url> <输出png> [额外等待毫秒] [宽] [高] [执行的 JS]
import { spawn } from 'node:child_process';
import { writeFileSync } from 'node:fs';

const [url, out, extra = '6000', W = '1440', H = '900', js = ''] = process.argv.slice(2);
const port = 9333 + Math.floor(Math.random() * 300);
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', [
  '--headless=new', `--remote-debugging-port=${port}`, '--use-angle=metal', '--enable-unsafe-swiftshader',
  '--hide-scrollbars', `--window-size=${W},${H}`, '--no-first-run', `--user-data-dir=${process.cwd()}/.cdp-profile`, 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
let ver;
for (let i = 0; i < 50 && !ver; i++) { try { ver = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); } catch { await sleep(200); } }
const page = ver.find(t => t.type === 'page');
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise(r => ws.addEventListener('open', r));
let id = 0; const pending = new Map(); const logs = [];
ws.addEventListener('message', (ev) => {
  const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m.result || m.error); pending.delete(m.id); }
  if (m.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(m.params.type)) logs.push(m.params.type + ': ' + m.params.args.map(a => a.value ?? a.description).join(' '));
  if (m.method === 'Runtime.exceptionThrown') logs.push('exception: ' + (m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text));
});
const send = (method, params = {}) => new Promise(r => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
await send('Runtime.enable'); await send('Page.enable');
await send('Emulation.setDeviceMetricsOverride', { width: +W, height: +H, deviceScaleFactor: 1, mobile: false });
await send('Page.navigate', { url });
const t0 = Date.now(); let state = 'timeout';
while (Date.now() - t0 < 60000) {
  const r = await send('Runtime.evaluate', { expression: `(() => { const l = document.querySelector('#scene-loading'); const f = document.querySelector('#scene-fallback'); return l && l.hidden ? (f && !f.hidden ? 'fallback' : 'ready') : 'loading'; })()`, returnByValue: true });
  if (r.result?.value === 'ready' || r.result?.value === 'fallback') { state = r.result.value; break; }
  await sleep(500);
}
await sleep(+extra);
if (js) { await send('Runtime.evaluate', { expression: js, awaitPromise: true }); await sleep(2500); }
const shot = await send('Page.captureScreenshot', { format: 'png' });
writeFileSync(out, Buffer.from(shot.data, 'base64'));
console.log(JSON.stringify({ state, loadMs: Date.now() - t0, logs: logs.slice(0, 12) }));
ws.close(); chrome.kill();
process.exit(0);
