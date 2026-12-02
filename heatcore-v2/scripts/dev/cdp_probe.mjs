// 交互流程截图：依次执行步骤，每步后截图到 _shots/<n>.png，并打印面板标题。
import { spawn } from 'node:child_process';
import { writeFileSync, mkdirSync } from 'node:fs';
const [url, W = '1440', H = '900'] = process.argv.slice(2);
const STEPS = JSON.parse((await import('node:fs')).readFileSync('_steps.json','utf8'));
const port = 9333 + Math.floor(Math.random() * 300);
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless=new', `--remote-debugging-port=${port}`, '--use-angle=metal', '--enable-unsafe-swiftshader', '--hide-scrollbars', `--window-size=${W},${H}`, '--no-first-run', `--user-data-dir=${process.cwd()}/.cdp-profile`, 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
let ver; for (let i = 0; i < 50 && !ver; i++) { try { ver = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); } catch { await sleep(200); } }
const ws = new WebSocket(ver.find(t => t.type === 'page').webSocketDebuggerUrl); await new Promise(r => ws.addEventListener('open', r));
let id = 0; const pending = new Map(); const logs = [];
ws.addEventListener('message', (ev) => { const m = JSON.parse(ev.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m.result || m.error); pending.delete(m.id); }
  if (m.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(m.params.type)) logs.push(m.params.args.map(a => a.value ?? a.description).join(' '));
  if (m.method === 'Runtime.exceptionThrown') logs.push('exception: ' + (m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text)); });
const send = (method, params = {}) => new Promise(r => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (expression) => (await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })).result?.value;
await send('Runtime.enable'); await send('Page.enable');
await send('Emulation.setDeviceMetricsOverride', { width: +W, height: +H, deviceScaleFactor: 1, mobile: +W < 700 });
await send('Page.navigate', { url });
for (let t = 0; t < 120; t++) { if (await ev(`document.querySelector('#scene-loading')?.hidden`)) break; await sleep(500); }
await sleep(+(process.env.SETTLE ?? 4500));
mkdirSync('_shots', { recursive: true });
let n = 0;
for (const st of STEPS) {
  if (st.click) { const pt = await ev(`(() => { const r = document.querySelector('#scene canvas').getBoundingClientRect(); return [r.left + r.width * ${st.click[0]}, r.top + r.height * ${st.click[1]}]; })()`);
    for (const type of ['mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, x: pt[0], y: pt[1], button: 'left', clickCount: 1 }); }
  else await ev(st.js);
  await sleep(st.wait || 2400);
  const title = await ev(`[document.querySelector('#panel-body h3')?.textContent, document.querySelector('#panel-body .tag')?.textContent, document.querySelector('.station-tag.on')?.textContent].join(' | ')`);
  if (st.shot !== false) { const s = await send('Page.captureScreenshot', { format: 'png' }); writeFileSync(`_shots/${++n}.png`, Buffer.from(s.data, 'base64')); }
  console.log(n, st.name, '→', title, st.probe ? await ev(st.probe) : '');
}
console.log('logs', JSON.stringify(logs.slice(0, 10)));
ws.close(); chrome.kill(); process.exit(0);
