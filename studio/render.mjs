// usage: node render.mjs shots.json outdir [onlyShot] [stillTimes]
import http from 'http'; import fs from 'fs'; import path from 'path';
import puppeteer from 'puppeteer-core';
const root = path.dirname(new URL(import.meta.url).pathname);
const [,, shotsFile, outDir, only, stills] = process.argv;
const shots = JSON.parse(fs.readFileSync(shotsFile, 'utf8'));
const srv = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0]));
  if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, {'Content-Type': f.endsWith('.js') ? 'text/javascript' : 'text/html'}); fs.createReadStream(f).pipe(r); });
await new Promise(r => srv.listen(8765, r));
const browser = await puppeteer.launch({executablePath: '/usr/bin/google-chrome', headless: 'new',
  args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--window-size=720,1280']});
const page = await browser.newPage(); await page.setViewport({width: 720, height: 1280});
page.on('console', m => console.log('page:', m.text())); page.on('pageerror', e => console.log('ERR', e.message));
await page.goto('http://localhost:8765/scene.html'); await page.waitForFunction('window.ready === true', {timeout: 60000});
const fps = 24;
for (const s of shots) {
  if (only && only !== '-' && s.name !== only) continue;
  const dir = path.join(outDir, s.name); fs.mkdirSync(dir, {recursive: true});
  const times = stills ? stills.split(',').map(Number) : [...Array(Math.round(s.dur * fps)).keys()].map(i => i / fps);
  let i = 0; const t0 = Date.now();
  for (const t of times) {
    const url = await page.evaluate((spec, t) => window.renderFrame(spec, t), s, t);
    fs.writeFileSync(path.join(dir, `f${String(i++).padStart(4, '0')}.jpg`), Buffer.from(url.split(',')[1], 'base64'));
  }
  console.log(s.name, i, 'frames', ((Date.now() - t0) / 1000).toFixed(1) + 's');
}
await browser.close(); srv.close();
