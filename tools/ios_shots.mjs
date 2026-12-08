// App Store screenshots, iPhone 6.7" portrait (430x932 @3x = 1290x2796), one folder per language.
// Run from the repo root: node tools/ios_shots.mjs <outDir>
import { chromium } from 'playwright';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';

const OUT = process.argv[2] || 'ios-shots';
fs.mkdirSync(OUT, { recursive: true });

// test copy of the game with hooks for staging scenes
let src = fs.readFileSync('index.html', 'utf8');
const HOOK = "let DL=1;window.__t={setLv:v=>{level=v;startLevel();updateHud();},boss:()=>spawnBoss(),power:n=>{player.power=n;updateHud();},heal:()=>{player.hp=player.max;updateHud();},waves:n=>{for(let i=0;i<n;i++)spawnWave();},noBanner:()=>{banner=null;},win:()=>{eceHold=true;eceShow('smile',L('r_win',{n:2,op:thName(3)}),L('e_next'),()=>{eceHold=false;});}};";
if (!src.includes('let DL=1;')) throw new Error('hook point missing');
fs.writeFileSync('_ishot.html', src.replace('let DL=1;', HOOK));

const types = { '.html': 'text/html; charset=utf-8', '.png': 'image/png', '.webmanifest': 'application/manifest+json', '.js': 'text/javascript' };
const server = http.createServer((req, res) => {
  const f = path.join(process.cwd(), decodeURIComponent(req.url.split('?')[0]).replace(/^\/+/, '') || '_ishot.html');
  if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' });
  fs.createReadStream(f).pipe(res);
}).listen(8767);
const URL = 'http://localhost:8767/_ishot.html';
const d = new Date(), dk = d.getFullYear() + '-' + (d.getMonth() + 1) + '-' + d.getDate();
const wait = ms => new Promise(r => setTimeout(r, ms));
const browser = await chromium.launch();

for (const lang of ['tr', 'en', 'ru', 'de', 'fr', 'es', 'zh']) {
  const dir = path.join(OUT, lang); fs.mkdirSync(dir, { recursive: true });
  const ctx = await browser.newContext({ viewport: { width: 430, height: 932 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true });
  const pg = await ctx.newPage();
  const prep = async (helped) => {
    await pg.goto(URL);
    await pg.evaluate(([lang, dk, helped]) => {
      localStorage.clear();
      localStorage.setItem('kaanLang', JSON.stringify(lang));
      if (helped) localStorage.setItem('kaanHelped', '1');
      localStorage.setItem('kaanCoins', '12450');
      localStorage.setItem('kaanGems', '85');
      localStorage.setItem('kaanSet', JSON.stringify({ sfx: false, mus: false, vib: false, shake: false }));
      localStorage.setItem('kaanLogin', JSON.stringify({ last: dk, streak: 1 }));
    }, [lang, dk, helped]);
    await pg.reload(); await pg.evaluate(() => document.fonts && document.fonts.ready); await wait(1500);
  };
  const shot = n => pg.screenshot({ path: path.join(dir, n + '.png') });

  // 1 Captain Ece briefing
  await prep(false);
  await pg.click('#play'); await wait(7000);
  await pg.click('#eceTxt'); await wait(300);
  await shot('1-ece');
  // 2 gameplay
  await pg.click('#eceBtn'); await wait(800);
  await pg.evaluate(() => { __t.setLv(3); __t.power(4); __t.noBanner(); });
  await pg.mouse.move(215, 760);
  for (let i = 0; i < 6; i++) { await pg.evaluate(() => { __t.heal(); __t.waves(1); }); await wait(900); }
  await pg.evaluate(() => __t.noBanner());
  await shot('2-oyun');
  // 3 boss
  await pg.evaluate(() => { __t.setLv(5); __t.heal(); __t.noBanner(); __t.boss(); });
  for (let i = 0; i < 5; i++) { await pg.evaluate(() => __t.heal()); await wait(900); }
  await shot('3-boss');
  // 4 level complete
  await pg.evaluate(() => __t.win()); await wait(4000);
  await pg.click('#eceTxt'); await wait(300);
  await shot('4-tebrik');
  // 5 hangar
  await prep(true);
  await pg.click('#toHangar1'); await wait(2500);
  await shot('5-hangar');
  // 6 workshop
  await prep(true);
  await pg.click('#toShop'); await wait(800);
  await shot('6-atolye');
  await ctx.close();
  console.log('done', lang);
}
await browser.close();
server.close();
fs.unlinkSync('_ishot.html');
