// Screenshot of the gem store for App Store review of the in-app purchases.
// Run from the repo root: node tools/iap_shot.mjs <out.png>
import { chromium } from 'playwright';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';

const OUT = process.argv[2] || 'iap-review.png';
fs.mkdirSync(path.dirname(path.resolve(OUT)), { recursive: true });

const server = http.createServer((req, res) => {
  const f = path.join(process.cwd(), decodeURIComponent(req.url.split('?')[0]).replace(/^\/+/, '') || 'index.html');
  if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); res.end(); return; }
  const t = { '.html': 'text/html; charset=utf-8', '.png': 'image/png', '.js': 'text/javascript' }[path.extname(f)] || 'application/octet-stream';
  res.writeHead(200, { 'content-type': t });
  fs.createReadStream(f).pipe(res);
}).listen(8766);

const d = new Date(), dk = d.getFullYear() + '-' + (d.getMonth() + 1) + '-' + d.getDate();
const browser = await chromium.launch();
// iPhone 6.7" portrait: 430x932 @3x = 1290x2796
const ctx = await browser.newContext({ viewport: { width: 430, height: 932 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true });
const pg = await ctx.newPage();
await pg.goto('http://localhost:8766/index.html');
await pg.evaluate((dk) => {
  localStorage.clear();
  localStorage.setItem('kaanLang', JSON.stringify('en'));
  localStorage.setItem('kaanHelped', '1');
  localStorage.setItem('kaanCoins', '12450');
  localStorage.setItem('kaanGems', '85');
  localStorage.setItem('kaanSet', JSON.stringify({ sfx: false, mus: false, vib: false, shake: false }));
  localStorage.setItem('kaanLogin', JSON.stringify({ last: dk, streak: 1 }));
}, dk);
await pg.reload();
await pg.evaluate(() => document.fonts && document.fonts.ready);
await new Promise(r => setTimeout(r, 1500));
await pg.click('#toStore');
await new Promise(r => setTimeout(r, 800));
// the website build marks prices as examples; the store app shows real App Store prices instead
await pg.addStyleTag({ content: '#gemPacks small,#storeEl .note{display:none!important}' });
await new Promise(r => setTimeout(r, 300));
await pg.screenshot({ path: OUT });
await browser.close();
server.close();
console.log('saved', OUT);
