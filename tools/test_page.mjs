// Headless check of index.html: serve the game folder, open it at iPad size in Chrome, play a few cards,
// take screenshots. An old saved list (271 songs, a hook, song s109) is put in localStorage first, to check the merge.
// usage: node tools/test_page.mjs <outDir>
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const out = process.argv[2] || '.';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const srv = http.createServer((req, res) => {
  const p = path.join(root, decodeURIComponent(req.url.split('?')[0]));
  fs.readFile(p, (e, b) => { if (e) { res.writeHead(404); res.end(); return; }
    res.writeHead(200, {'Content-Type': p.endsWith('.html') ? 'text/html; charset=utf-8' : 'application/octet-stream'}); res.end(b); });
}).listen(0);
const port = srv.address().port;
const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'gametest-'));
const dbg = 9300 + Math.floor(Math.random() * 500);
const chrome = spawn(CHROME, ['--headless=new', `--remote-debugging-port=${dbg}`, `--user-data-dir=${prof}`,
  '--autoplay-policy=no-user-gesture-required', '--no-first-run', 'about:blank'], {stdio: 'ignore'});
const sleep = ms => new Promise(r => setTimeout(r, ms));
let target;
for (let i = 0; i < 50 && !target; i++) {
  await sleep(200);
  try { target = (await (await fetch(`http://127.0.0.1:${dbg}/json/list`)).json()).find(t => t.type === 'page'); } catch {}
}
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise(r => ws.onopen = r);
let id = 0; const wait = new Map(); const errors = [];
ws.onmessage = m => { const d = JSON.parse(m.data);
  if (d.id && wait.has(d.id)) { wait.get(d.id)(d); wait.delete(d.id); }
  if (d.method === 'Runtime.exceptionThrown') errors.push(d.params.exceptionDetails.exception?.description || d.params.exceptionDetails.text);
  if (d.method === 'Log.entryAdded' && d.params.entry.level === 'error') errors.push(d.params.entry.text + ' ' + (d.params.entry.url || '')); };
const cdp = (method, params = {}) => new Promise(r => { const i = ++id; wait.set(i, r); ws.send(JSON.stringify({id: i, method, params})); });
const ev = async expr => (await cdp('Runtime.evaluate', {expression: expr, awaitPromise: true, returnByValue: true})).result?.result?.value;
const shot = async name => { const r = await cdp('Page.captureScreenshot', {format: 'png'}); fs.writeFileSync(path.join(out, name), Buffer.from(r.result.data, 'base64')); };

await cdp('Runtime.enable'); await cdp('Log.enable'); await cdp('Page.enable');
await cdp('Emulation.setDeviceMetricsOverride', {width: 1180, height: 820, deviceScaleFactor: 1, mobile: false});
const url = `http://127.0.0.1:${port}/index.html`;
await cdp('Page.navigate', {url}); await sleep(1500);
// old saved state: first 271 seed songs without the new fields, s109 present, one user hook
await ev(`(()=>{const m=document.documentElement.outerHTML.match(/\\/\\*SEED\\*\\/([\\s\\S]*?)\\/\\*END\\*\\//);const seed=JSON.parse(m[1]);
  const old=seed.filter(s=>+s.id.slice(1)<271).map(({id,t,a,g})=>({id,t,a,g,h:''}));old.splice(109,0,{id:'s109',t:'พักก่อน',a:'MILLI',g:'th',h:''});
  old[0].h='ฮุกเดิมที่ผู้ใช้พิมพ์';old[0].e=1;old[1].h='ฮุกชุดเก่า';old[1].sh='ฮุกชุดเก่า';old[1].e=1;old[58].h='ฮุกเก่าของเว็บ';old[97].e=1;localStorage.setItem('rongtor-v1',JSON.stringify({songs:old,mode:'th',pool:[],done:[],cur:null,skips:0,hist:[],started:false}));return old.length})()`);
await cdp('Page.reload'); await sleep(2000);
console.log('songs after merge', await ev(`JSON.parse(localStorage.getItem('rongtor-v1')||'null')?.songs?.length ?? document.querySelectorAll('.seg button').length`));
console.log('start buttons', await ev(`[...document.querySelectorAll('.seg button')].map(b=>b.textContent).join(' / ')`));
await shot('t1_start.png');
await ev(`document.getElementById('bGo').click()`); await sleep(2500);
const card = async () => ev(`({hook:document.querySelector('.hook:not(.empty)')?.innerText,t:document.querySelector('.ttl')?.textContent,a:document.querySelector('.artist')?.textContent,img:document.querySelector('.cover img.ov')?.complete&&document.querySelector('.cover img.ov')?.naturalWidth,play:!!document.getElementById('bPlay'),left:document.getElementById('sLeft').textContent})`);
console.log('card1', JSON.stringify(await card()));
await shot('t2_card.png');
await ev(`document.getElementById('bPlay')?.click()`); await sleep(2500);
console.log('audio playing', await ev(`(()=>{const b=document.getElementById('bPlay');return b?b.textContent:'no button'})()`));
await ev(`document.getElementById('bYes').click()`); await sleep(300);
await ev(`document.getElementById('bSkip').click()`); await sleep(1500);
console.log('card3', JSON.stringify(await card()));
console.log('mode after merge', await ev(`JSON.parse(localStorage.getItem('rongtor-v1')).mode`));
console.log('hooks s0 kept / s1 updated / s58 updated / s97 filled', await ev(`(()=>{const L=JSON.parse(localStorage.getItem('rongtor-v1')).songs,g=i=>L.find(s=>s.id===i).h.split('\\n')[0];return [g('s0'),g('s1'),g('s58'),g('s97')].join(' | ')})()`));
console.log('s109 gone', await ev(`!JSON.parse(localStorage.getItem('rongtor-v1')).songs.some(s=>s.id==='s109')`));
await ev(`document.getElementById('bList').click()`); await sleep(2000);
await shot('t3_list.png');
console.log('list note', await ev(`document.getElementById('lnote').textContent`));
await cdp('Emulation.setDeviceMetricsOverride', {width: 820, height: 1180, deviceScaleFactor: 1, mobile: true});
await ev(`document.querySelector('[data-close]').click();document.getElementById('bSkip').click()`); await sleep(2000);
await shot('t4_portrait.png');
await cdp('Emulation.setDeviceMetricsOverride', {width: 1180, height: 820, deviceScaleFactor: 1, mobile: false});
// the game's state lives inside a block, so put a song on the card through localStorage + reload
const showCard = async sid => { await ev(`(()=>{const S=JSON.parse(localStorage.getItem('rongtor-v1'));S.cur='${sid}';if(!S.pool.includes('${sid}'))S.pool.push('${sid}');localStorage.setItem('rongtor-v1',JSON.stringify(S))})()`);
  await cdp('Page.reload'); await sleep(1500); };
await showCard('s112');
console.log('s112', await ev(`document.querySelector('.ttl').textContent+' preview button '+(!!document.getElementById('bPlay')&&!document.getElementById('bYt'))`));
await showCard('s21');
console.log('s21', await ev(`document.querySelector('.ttl').textContent+' clip button '+!!document.getElementById('bYt')`));
await ev(`document.getElementById('bYt').click()`); await sleep(4000);
console.log('youtube dialog', await ev(`document.getElementById('dYt').open+' '+document.getElementById('ytF').src`));
await shot('t5_youtube.png');
await ev(`document.querySelector('#dYt [data-close]').click()`); await sleep(300);
console.log('after close', await ev(`document.getElementById('dYt').open+' '+document.getElementById('ytF').src`));
console.log('errors', JSON.stringify(errors));
ws.close(); chrome.kill(); srv.close();
setTimeout(() => process.exit(0), 300);
