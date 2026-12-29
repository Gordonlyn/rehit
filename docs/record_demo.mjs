// 录一分钟演示：打开 frontend/index.html，按脚本操作，字幕烧进画面。
// 用法：npm i puppeteer-core，再运行 node docs/record_demo.mjs（需要本机 Chrome 和 ffmpeg，要联网加载 Three.js）
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { createRequire } from 'node:module';
const here = path.dirname(fileURLToPath(import.meta.url));
const pp = createRequire(process.env.PPTR_FROM || import.meta.url)('puppeteer-core');
const puppeteer = pp.default || pp;
const W = 1280, H = 720, FPS = 25, sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const out = process.argv[2] || path.join(here, 'rehit_demo_1min.mp4');
const browser = await puppeteer.launch({ executablePath: process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  headless: true, defaultViewport: { width: W, height: H }, args: ['--hide-scrollbars', '--no-proxy-server', '--use-angle=metal'] });
const page = await browser.newPage(); const errors = [];
page.on('pageerror', (e) => errors.push(e.message));
await page.goto(pathToFileURL(path.join(here, '../frontend/index.html')).href, { waitUntil: 'networkidle2' });
await sleep(1500);
const say = (t) => page.evaluate((t) => {
  let e = document.getElementById('__cap');
  if (!e) { e = document.createElement('div'); e.id = '__cap'; document.body.append(e);
    e.style.cssText = 'pointer-events:none;position:fixed;left:588px;top:70px;transform:translateX(-50%);width:max-content;max-width:690px;z-index:99999;background:rgba(17,24,20,.9);color:#fff;font:500 23px/1.45 "PingFang SC",sans-serif;padding:11px 20px;border-radius:10px;text-align:center'; }
  e.textContent = t; }, t);
const click = (sel) => page.evaluate((s) => document.querySelector(s).click(), sel);
const cam = (name) => page.evaluate((n) => [...document.querySelectorAll('#cams button')].find((b) => b.innerText.trim() === n).click(), name);
const slide = async (id, to, ms = 1500) => { const from = await page.$eval('#' + id, (e) => +e.value); const n = Math.round(ms / 50);
  for (let i = 1; i <= n; i++) { await page.$eval('#' + id, (e, v) => { e.value = v; e.dispatchEvent(new Event('input', { bubbles: true })); }, from + (to - from) * i / n); await sleep(40); } };
const rate = (v) => page.evaluate((v) => { const r = document.querySelector('#rate'); const o = [...r.options].find((o) => o.text.trim() === v); r.value = o.value; r.dispatchEvent(new Event('change', { bubbles: true })); }, v);
const play = async () => { await click('#zero'); await sleep(200); await click('#play'); };
const figure = (src) => page.evaluate((src) => { const d = document.createElement('div'); d.id = '__fig';
  d.style.cssText = 'position:fixed;inset:0;background:#fff;z-index:9999;display:flex;align-items:center;justify-content:center;padding:130px 60px 30px;box-sizing:border-box'; const i = new Image(); i.src = src; i.style.cssText = 'max-width:100%;max-height:100%'; d.append(i); document.body.append(d); }, src);
const png = 'data:image/png;base64,' + fs.readFileSync(path.join(here, '../physics/figures/往前推演.png')).toString('base64');

const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '23', '-movflags', '+faststart', out]);
const cdp = await page.createCDPSession(); let last = null, frames = 0;
cdp.on('Page.screencastFrame', (f) => { last = Buffer.from(f.data, 'base64'); cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {}); });
await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 88, maxWidth: W, maxHeight: H });
await say('ReHit：给模型球这一刻的状态，它一步步推出后面怎么飞'); await sleep(500);
const t0 = Date.now(), tick = setInterval(() => { if (!last) return; const due = (Date.now() - t0) / 1000 * FPS; while (frames < due) { ff.stdin.write(last); frames++; } }, 20);
await rate('0.5×'); await play(); await sleep(5600);
await say('每一刻的速度、转速、受力都能看，点进去有公式和代码'); await cam('Side'); await play(); await sleep(5500);
await say('关掉空气阻力：球飞得更远，速度几乎不掉'); await click('#drag'); await sleep(600); await play(); await sleep(5200);
await say('关掉旋转带来的力：上旋不再把球往下压'); await click('#drag'); await click('#lift'); await sleep(600); await play(); await sleep(5200);
await click('#lift'); await say('动作变一点，结果跟着变：出球角度 8 度变 14 度，落点远了约 6 米'); await click('#edit'); await sleep(900); await slide('elev', 14, 2200); await sleep(2600);
await say('上旋从每分钟 1700 转加到 3000 转，落点收回约 1.6 米'); await slide('spin', 3000, 2200); await sleep(1200); await cam('Perspective'); await play(); await sleep(4200);
await say('准不准？拿 37 个真实网球考：只看前 0.2 秒，往后推'); await figure(png); await sleep(6000);
await say('往前 0.2 秒，误差中位数 5.5 像素，约 6 厘米（不含远近方向）'); await sleep(5500);
await say('顺着画面外推要差 92 像素，差了十几倍'); await sleep(4500);
await say('还没做到：手机机位、真人挥拍。下一步接上动作和视频'); await sleep(4500);
clearInterval(tick); await cdp.send('Page.stopScreencast'); ff.stdin.end(); await new Promise((r) => ff.on('close', r)); await browser.close();
console.log('录好', out, (frames / FPS).toFixed(1) + ' 秒', '页面报错', errors.length);
