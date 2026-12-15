// Builds the designed A4 manual from manual-book.md.
//   bun install   (once)
//   node build-pdf.mjs            -> manual.html + Manual-Book-Soalnya.pdf
// Requires Google Chrome or Microsoft Edge (used headless through playwright-core).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { marked } from 'marked';
import { chromium } from 'playwright-core';
import http from 'node:http';

const DIR = path.dirname(fileURLToPath(import.meta.url));
const read = (p) => fs.readFileSync(path.join(DIR, p), 'utf8');
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

// ---- Markdown -> HTML ----
function prepareMarkdown(md) {
  md = md.replace(/\r\n/g, '\n').replace(/^<!--[\s\S]*?-->\s*/, '');
  // ":::name" ... ":::" blocks become <div class="name"> wrappers (outside fenced code).
  let inFence = false;
  return md.split('\n').map((line) => {
    if (line.startsWith('```')) inFence = !inFence;
    if (inFence) return line;
    const open = line.match(/^:::(\w+)\s*$/);
    if (open) return `<div class="${open[1]}">\n`;
    if (line.trim() === ':::') return '\n</div>';
    return line;
  }).join('\n');
}

marked.use({
  renderer: {
    image(href, _title, text) {
      if (href.endsWith('.svg')) {
        const svg = read(href).replace(/<\?xml[^>]*>/, '');
        return `<span class="inline-svg" data-src="${esc(href)}" data-alt="${esc(text)}">${svg}</span>`;
      }
      if (!fs.existsSync(path.join(DIR, href))) {
        return `<span class="inline-svg missing" data-alt="${esc(text)}">Tempat gambar: ${esc(href)}</span>`;
      }
      return `<img src="${esc(href)}" alt="${esc(text)}">`;
    },
  },
});

const body = marked.parse(prepareMarkdown(read('manual-book.md')));
const cover = JSON.parse(read('design/cover.json'));
const markers = JSON.parse(read('design/markers.json'));
const logo = read('img/logo-soalnya.svg');
// Individual circles (not an SVG <pattern> or a CSS background): those come out as 72 dpi rasters in Chrome's PDF.
const dots = () => {
  let c = '';
  for (let y = 3.5; y < 285; y += 7) for (let x = 3.5; x < 210; x += 7) c += `<circle cx="${x}" cy="${y}" r=".5"/>`;
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 210 285"><g fill="#fff" fill-opacity=".12">${c}</g></svg>`;
  // As an <img>: inline, Paged.js tries to fragment the 1,200 circles and splits the cover over two pages.
  return `<img class="dots" alt="" src="data:image/svg+xml;base64,${Buffer.from(svg).toString('base64')}">`;
};
const logoImg = (src, alt) => (fs.existsSync(path.join(DIR, src)) ? `<img src="${esc(src)}" alt="${alt}">` : '');

const html = `<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<title>Panduan Pengguna Soalnya</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="design/style.css">
</head>
<body>
<div id="book">
  <section class="cover">
    ${dots('dots-front')}
    <div class="brand">
      <div class="logo">${logo}</div>
      <div><div class="name">Soalnya</div><div class="tag">Soal otomatis dari buku</div></div>
    </div>
    <div class="logos">${logoImg(cover.logoUniversitas, 'Logo Universitas Tarumanagara')}<i></i>${logoImg(cover.logoFakultas, 'Logo Fakultas Teknologi Informasi')}</div>
    <div class="kicker">MANUAL BOOK · EDISI ${esc(cover.tahun)}</div>
    <h1>Panduan Pengguna <em>Soalnya</em></h1>
    <div class="chips"><span>Level Bloom C1–C4</span><i></i><span>Divalidasi otomatis</span><i></i><span>Siap diekspor</span></div>
    <div class="shot"><img src="img/04-10-chat-result.png" alt=""></div>
    <div class="panel">
      <div><div class="lbl">Disusun oleh</div><div class="val">${esc(cover.nama)}<small>NIM ${esc(cover.nim)}</small></div></div>
      <div><div class="lbl">Dosen pembimbing</div><div class="val">${esc(cover.pembimbing)}</div></div>
      <div><div class="lbl">Program studi</div><div class="val">${esc(cover.prodi)}<small>${esc(cover.fakultas)}<br>${esc(cover.universitas)}</small></div></div>
    </div>
  </section>

  <section class="front blank"></section>

  <section class="front toc" id="daftar-isi">
    <div class="toc-title">Daftar Isi</div>
    <p class="toc-sub">Bab 1–6 untuk pengguna: baru pertama kali memakai Soalnya? Mulai dari Bab 1. Bab 7–8 untuk developer yang ingin memasang Soalnya di komputer sendiri.</p>
    <ol id="toc-list"></ol>
  </section>
</div>
<main id="content">
${body}
</main>
<div id="tail">
  <section class="front blank"></section>
  <section class="cover back">
    ${dots('dots-back')}
    <div class="brand">
      <div class="logo">${logo}</div>
      <div class="name">Soalnya</div>
    </div>
    <div class="panel">
      <div class="logos">${logoImg(cover.logoUniversitas, 'Logo Universitas Tarumanagara')}<i></i>${logoImg(cover.logoFakultas, 'Logo Fakultas Teknologi Informasi')}</div>
      <div class="uni">Program Studi ${esc(cover.prodi)} · ${esc(cover.fakultas)}<br>${esc(cover.universitas)} · ${esc(cover.tahun)}</div>
    </div>
  </section>
</div>
<script>window.MARKERS = ${JSON.stringify(markers)};</script>
<script src="design/transform.js"></script>
<script src="node_modules/pagedjs/dist/paged.polyfill.js"></script>
</body>
</html>`;

const htmlPath = path.join(DIR, 'manual.html');
fs.writeFileSync(htmlPath, html);
console.log('wrote manual.html');

// ---- Paginate & print ----
// Paged.js fetches stylesheets, which Chromium blocks on file://, so serve the folder over HTTP.
const TYPES = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.png': 'image/png', '.svg': 'image/svg+xml', '.json': 'application/json' };
const server = http.createServer((req, res) => {
  const file = path.join(DIR, decodeURIComponent(new URL(req.url, 'http://x').pathname));
  if (!file.startsWith(DIR) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(file)] || 'application/octet-stream' });
  fs.createReadStream(file).pipe(res);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const base = `http://127.0.0.1:${server.address().port}`;
// Current Chromium dropped the old headless mode that playwright-core 1.47 asks for, so request the new one
// directly. Chrome first; Edge 155 exits silently in headless mode on some machines.
async function launchBrowser() {
  for (const channel of ['chrome', 'msedge']) {
    try {
      return await chromium.launch({ channel, headless: false, args: ['--headless=new'] });
    } catch (e) {
      console.error(`could not launch ${channel}: ${e.message.split('\n')[0]}`);
    }
  }
  throw new Error('Install Google Chrome or Microsoft Edge to build the PDF.');
}
const browser = await launchBrowser();
const page = await browser.newPage();
page.on('pageerror', (e) => console.error('page error:', e.message));
page.on('console', (m) => { if (m.type() === 'error') console.error('console:', m.text()); });
async function paginate() {
  await page.goto(`${base}/manual.html`, { waitUntil: 'networkidle' });
  await page.waitForFunction(() => window.__pagedDone === true, null, { timeout: 180000 });
  return page.evaluate(() => document.querySelectorAll('.pagedjs_page').length);
}
// A printed book is folded sheets of 4 pages.
const pages = await paginate();
if (pages % 4) throw new Error(`page count ${pages} is not a multiple of 4`);
// Chromium scopes the page-counter reset of the first chapter to that one page; turn it
// into an equivalent increment so the following pages continue 1, 2, 3...
await page.evaluate(() => {
  document.querySelectorAll('.pagedjs_page').forEach((pg, i) => {
    if (/page/.test(getComputedStyle(pg).counterReset)) {
      pg.style.counterReset = 'none';
      pg.style.counterIncrement = `page ${1 - i}`;
    }
  });
});
if (process.env.DEBUG_PAGES) {
  console.log(await page.evaluate(() => [...document.querySelectorAll('.pagedjs_page')].slice(5, 9)
    .map((p) => `${p.id} | ${p.getAttribute('style')} | ${getComputedStyle(p).counterIncrement} | ${getComputedStyle(p).counterReset}`).join('\n')));
}
const out = path.join(DIR, 'Manual-Book-Soalnya.pdf');
await page.pdf({ path: out, printBackground: true, preferCSSPageSize: true });
await browser.close();
server.close();
console.log(`wrote Manual-Book-Soalnya.pdf (${pages} halaman)`);
