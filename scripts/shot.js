const { spawn } = require('child_process');
const fs = require('fs');

const [, , url, out, wArg, hArg, evalArg] = process.argv;
const evalJs = evalArg && evalArg.startsWith('@') ? fs.readFileSync(evalArg.slice(1), 'utf8') : evalArg;
const width = Number(wArg) || 1440;
const height = Number(hArg) || 900;
const port = 9400 + Math.floor(Math.random() * 200);
const chrome = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const profile = process.env.SHOT_PROFILE || `C:\\Users\\ZHANG\\AppData\\Local\\Temp\\chrome-cdp-${port}`;

const proc = spawn(chrome, [
  '--headless=new',
  '--no-sandbox',
  '--disable-gpu',
  '--hide-scrollbars',
  '--allow-file-access-from-files',
  '--force-device-scale-factor=1',
  `--remote-debugging-port=${port}`,
  `--user-data-dir=${profile}`,
  'about:blank',
], { stdio: 'ignore' });

const sleep = ms => new Promise(r => setTimeout(r, ms));

async function waitVersion() {
  for (let i = 0; i < 100; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${port}/json/version`);
      if (r.ok) return;
    } catch (e) {}
    await sleep(100);
  }
  throw new Error('chrome did not start');
}

(async () => {
  await waitVersion();
  const r = await fetch(`http://127.0.0.1:${port}/json/new?${encodeURIComponent(url)}`, { method: 'PUT' });
  const target = await r.json();
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => { ws.onopen = resolve; ws.onerror = reject; });

  let seq = 0;
  const pending = new Map();
  const events = [];
  ws.onmessage = ev => {
    const msg = JSON.parse(ev.data);
    if (msg.id && pending.has(msg.id)) {
      const { resolve, reject } = pending.get(msg.id);
      pending.delete(msg.id);
      if (msg.error) reject(new Error(JSON.stringify(msg.error)));
      else resolve(msg.result);
    } else if (msg.method) {
      events.push(msg.method);
    }
  };
  const send = (method, params = {}) => new Promise((resolve, reject) => {
    const id = ++seq;
    pending.set(id, { resolve, reject });
    ws.send(JSON.stringify({ id, method, params }));
  });

  await send('Page.enable');
  await send('Runtime.enable');
  await send('Emulation.setDeviceMetricsOverride', {
    width, height, deviceScaleFactor: 1, mobile: false,
  });
  await send('Page.navigate', { url });
  for (let i = 0; i < 60 && !events.includes('Page.loadEventFired'); i++) await sleep(100);
  await sleep(700);

  if (evalJs) {
    const result = await send('Runtime.evaluate', { expression: evalJs, awaitPromise: true, returnByValue: true });
    if (result.exceptionDetails) console.error('EVAL ERROR', JSON.stringify(result.exceptionDetails));
    if (result.result && result.result.value !== undefined) console.log('EVAL_RESULT', JSON.stringify(result.result.value));
    await sleep(700);
  }

  const shot = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
  fs.writeFileSync(out, Buffer.from(shot.data, 'base64'));
  ws.close();
  proc.kill();
  console.log(out, fs.statSync(out).size);
  process.exit(0);
})().catch(err => {
  console.error(err);
  try { proc.kill(); } catch (e) {}
  process.exit(1);
});
