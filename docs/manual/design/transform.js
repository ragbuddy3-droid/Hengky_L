// Turns the HTML rendered from manual-book.md into the magazine layout
// (chapter openers, figures, side-by-side blocks, callouts, table of
// contents), then lets Paged.js paginate it.
(function () {
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const el = (tag, cls, html) => {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (html != null) n.innerHTML = html;
    return n;
  };

  const content = $('#content');
  const book = $('#book');

  // ---- 1. One section per h1 ----
  const chapters = [];
  let current = null;
  for (const node of Array.from(content.childNodes)) {
    if (node.nodeType === 1 && node.tagName === 'H1') {
      current = { title: node.textContent.trim(), nodes: [] };
      chapters.push(current);
    } else if (current) {
      current.nodes.push(node);
    }
  }
  let num = 0;
  chapters.forEach((ch, i) => {
    const isApx = /^lampiran$/i.test(ch.title);
    ch.num = isApx ? '+' : String(++num).padStart(2, '0');
    ch.label = isApx ? 'Ekstra' : 'Bab ' + num;
    ch.id = 'bab-' + (i + 1);
    const section = el('section', 'chapter' + (i === 0 ? ' first' : ''));
    section.id = ch.id;
    const head = el('header', 'chap-head');
    head.append(el('div', 'chap-big', ch.num));
    head.append(el('span', 'chap-label', ch.label));
    head.append(el('h1', null, ch.title));
    section.append(head);
    ch.nodes.forEach((n) => section.append(n));
    const lead = $('.lead', section);
    ch.lead = lead ? lead.textContent.trim() : '';
    if (lead) head.append(lead);
    book.append(section);
  });
  content.remove();

  // Back matter: a blank page, then the back cover.
  const tail = $('#tail');
  book.append(...tail.children);
  tail.remove();

  // ---- 2. Figures ----
  const isMedia = (n) => n.nodeType === 1 && (n.tagName === 'IMG' || n.classList.contains('inline-svg'));
  $$('#book p').forEach((p) => {
    const kids = Array.from(p.childNodes).filter((n) => !(n.nodeType === 3 && !n.textContent.trim()) && n.tagName !== 'BR');
    if (!kids.length || !kids.every(isMedia)) return;
    const fig = el('figure');
    const items = kids.map((k) => {
      const alt = (k.tagName === 'IMG' ? k.getAttribute('alt') : k.dataset.alt) || '';
      const base = (k.getAttribute('src') || k.dataset.src || '').split('/').pop();
      const wrap = el('div', 'shot');
      wrap.append(k);
      (window.MARKERS[base] || []).forEach(([n, x, y]) => {
        const mk = el('span', 'mark', String(n));
        mk.style.left = x + '%';
        mk.style.top = y + '%';
        wrap.append(mk);
      });
      if (k.classList.contains('inline-svg') && !k.classList.contains('missing')) fig.classList.add('diagram');
      if (/mobile/.test(base)) fig.classList.add('phone');
      if (/03-02|03-04/.test(base)) fig.classList.add('terminal');
      if (/07-0/.test(base)) fig.classList.add('errors');
      if (/settings/.test(base)) fig.classList.add('dialogs');
      if (/alur-penggunaan/.test(base)) fig.classList.add('wide');
      return { alt, wrap };
    });
    if (items.length > 1) {
      fig.classList.add('grid', 'n' + items.length);
      items.forEach((it) => {
        const cell = el('div', 'cell');
        cell.append(it.wrap);
        if (it.alt) cell.append(el('figcaption', null, it.alt));
        fig.append(cell);
      });
    } else {
      fig.append(items[0].wrap);
      if (items[0].alt) fig.append(el('figcaption', null, items[0].alt));
    }
    p.replaceWith(fig);
  });

  // Side-by-side blocks: figure on the left, everything else in one text column.
  $$('#book .split').forEach((sp) => {
    const fig = sp.querySelector(':scope > figure');
    const text = el('div', 'split-text');
    Array.from(sp.children).forEach((c) => { if (c !== fig) text.append(c); });
    sp.append(text);
  });

  // Numbered steps: number them here (Paged.js mangles CSS list counters).
  $$('#book ol').forEach((ol) => {
    const start = parseInt(ol.getAttribute('start') || '1', 10);
    Array.from(ol.children).forEach((li, i) => { li.dataset.n = start + i; });
  });
  $$('#book .cards li').forEach((li, i) => { li.dataset.n = String(i + 1).padStart(2, '0'); });

  // ---- 3. Notes & legends ----
  const WARN_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.5 1.6 20.5h20.8L12 2.5z" fill="#c2410c"/>' +
    '<rect x="11" y="9" width="2" height="6" rx="1" fill="#fff"/><circle cx="12" cy="17.4" r="1.15" fill="#fff"/></svg>';
  $$('#book .warn').forEach((note) => {
    const first = note.querySelector('p');
    if (first) first.prepend(el('strong', 'warn-lead', 'Perhatian. '));
    note.prepend(el('span', 'warn-icon', WARN_ICON));
  });
  // A legend belongs to the figure right above it.
  $$('#book .legend').forEach((lg) => {
    const fig = lg.previousElementSibling;
    if (fig && fig.tagName === 'FIGURE') fig.append(lg);
  });

  // ---- 4. Keep headings with the figure / short table that follows ----
  const isHeading = (n) => n && n.tagName === 'H2';
  const isShortP = (n) => n && n.tagName === 'P' && n.textContent.length < 340;
  const keep = (start, end) => {
    const box = el('div', 'keep');
    start.before(box);
    let n = start;
    while (n) {
      const next = n.nextElementSibling;
      box.append(n);
      if (n === end) break;
      n = next;
    }
  };
  $$('#book figure, #book .split').forEach((blk) => {
    if (blk.tagName === 'FIGURE' && blk.closest('.split')) return;
    let start = blk;
    let prev = blk.previousElementSibling;
    if (isShortP(prev)) { start = prev; prev = prev.previousElementSibling; }
    if (isHeading(prev)) start = prev;
    if (start !== blk) keep(start, blk);
  });
  // A short table stays with the heading, intro paragraph or side-by-side block that introduces it.
  $$('#book table').forEach((t) => {
    const rows = t.querySelectorAll('tbody tr').length;
    if (rows > 13) { t.classList.add('split'); return; }
    let start = t;
    let prev = t.previousElementSibling;
    if (isShortP(prev) || (prev && prev.matches('.split, .keep:has(> .split)'))) { start = prev; prev = prev.previousElementSibling; }
    if (isHeading(prev)) start = prev;
    if (start !== t) keep(start, t);
    else t.classList.add('keep');
  });
  $$('#book pre').forEach((p) => { if (p.textContent.split('\n').length > 24) p.classList.add('long'); });

  // ---- 5. Table of contents (chapters only) ----
  const toc = $('#toc-list');
  chapters.forEach((ch) => {
    const lead = ch.lead.length > 150 ? ch.lead.slice(0, ch.lead.lastIndexOf(' ', 147)) + '…' : ch.lead;
    toc.append(el('li', null,
      `<a href="#${ch.id}"><span class="n">${ch.num}</span>` +
      `<span class="t"><strong>${ch.title}</strong><em>${lead}</em></span></a>`));
  });

  // ---- 6. Paginate ----
  window.PagedConfig = {
    before: () => document.fonts.ready,
    after: () => {
      $$('.pagedjs_page').forEach((pg) => {
        if (pg.querySelector('.chap-head')) pg.classList.add('is-opener');
        if (pg.querySelector('.blank, .cover')) pg.classList.add('is-plain');
      });
      window.__pagedDone = true;
    },
  };
})();
