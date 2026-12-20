const { spawn } = require('child_process');
const fs = require('fs');
const url = process.argv[2];
const evalJsArg = process.argv[3] || '';
const evalJs = evalJsArg.startsWith('@') ? fs.readFileSync(evalJsArg.slice(1), 'utf8') : evalJsArg;
const port = 9300 + Math.floor(Math.random() * 300);
const chrome = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const profile = `C:\\Users\\ZHANG\\AppData\\Local\\Temp\\chrome-cdp-ai-${port}`;
const proc = spawn(chrome, ['--headless=new','--no-sandbox','--disable-gpu','--hide-scrollbars','--force-device-scale-factor=1',`--remote-debugging-port=${port}`,`--user-data-dir=${profile}`,'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function waitVersion(){ for(let i=0;i<100;i++){try{const r=await fetch(`http://127.0.0.1:${port}/json/version`);if(r.ok)return;}catch(e){} await sleep(100);} throw new Error('chrome did not start'); }
(async()=>{
  await waitVersion();
  const r=await fetch(`http://127.0.0.1:${port}/json/new?${encodeURIComponent(url)}`,{method:'PUT'});
  const target=await r.json();
  const ws=new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((res,rej)=>{ws.onopen=res;ws.onerror=rej;});
  let seq=0; const pending=new Map(); const events=[];
  ws.onmessage=ev=>{const msg=JSON.parse(ev.data); if(msg.id&&pending.has(msg.id)){const {resolve,reject}=pending.get(msg.id);pending.delete(msg.id);if(msg.error)reject(new Error(JSON.stringify(msg.error)));else resolve(msg.result);} else if(msg.method){events.push(msg.method);if(msg.method==='Runtime.exceptionThrown')console.log('EXCEPTION',JSON.stringify(msg.params.exceptionDetails));if(msg.method==='Runtime.consoleAPICalled')console.log('CONSOLE',JSON.stringify(msg.params.args.map(a=>a.value||a.description)));}};
  const send=(method,params={})=>new Promise((resolve,reject)=>{const id=++seq;pending.set(id,{resolve,reject});ws.send(JSON.stringify({id,method,params}));});
  await send('Page.enable'); await send('Runtime.enable');
  await send('Page.navigate',{url});
  for(let i=0;i<80&&!events.includes('Page.loadEventFired');i++) await sleep(100);
  await sleep(700);
  if(evalJs){ const result=await send('Runtime.evaluate',{expression:evalJs,awaitPromise:true,returnByValue:true}); if(result.exceptionDetails) console.error('EVAL ERROR',JSON.stringify(result.exceptionDetails)); if(result.result&&result.result.value!==undefined) console.log('EVAL_RESULT',JSON.stringify(result.result.value)); }
  ws.close(); proc.kill(); process.exit(0);
})().catch(err=>{console.error(err);try{proc.kill();}catch(e){}process.exit(1);});
