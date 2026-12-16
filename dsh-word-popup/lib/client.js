window.__ModuleLoader__.load({id:`dsh-word-popup`,factory:require=>{var module={exports:{}};var exports=module.exports;Object.defineProperty(exports,Symbol.toStringTag,{value:`Module`});

/**
 * Hover-translation plugin, browser half.
 *
 * Finds the English word under the pointer with the caret API (no DOM rewrite,
 * so React never notices) and shows a translation popup. Lookups go to the local
 * dictionary server first — instant, offline, no tokens; anything it does not
 * know falls back to a public MT API and is cached forever in localStorage.
 */

const LOCAL_SERVER = 'http://127.0.0.1:8791';
const LOCAL_TIMEOUT = 400;
const SKIP_TAGS = new Set(['SCRIPT','STYLE','NOSCRIPT','TEXTAREA','INPUT','CODE','PRE','SVG','KBD','BUTTON','SELECT','TITLE']);
const SKIP_SELECTOR = '[contenteditable],[role=textbox],[data-word-popup]';
const WORD_RE = /[A-Za-z]+(?:['’][A-Za-z]+)*/g;
const WORD_CHAR = /[A-Za-z'’]/;
const HOVER_DELAY = 100;
const HIDE_DELAY = 220;

// Function words must never reach the online fallback: machine translation of
// "the" or "of" returns nonsense. The local dictionary has them curated.
const STOPWORDS = new Set(['the','a','an','of','to','in','on','at','by','for','with','from','and','or','but',
  'if','is','are','was','were','be','been','it','this','that','i','you','we','they','he','she','not','no',
  'do','does','did','have','has','had','will','would','can','could','should','may','might','must']);

const mem = new Map();
let timer = null;
let hideTimer = null;
let pop = null;
let parts = null;
let current = null;   // word shown right now
let pinned = false;

function cacheKey(w){ return 'dshw5:' + w; }   // v5: records carry ru_def + ru_src
const RU_LABEL = { mt: 'перевод одного значения: ', gloss: 'перевод определения: ' };
function ruLine(text, src){ if (!text) return ''; const p = RU_LABEL[src]; return p ? p + text : text; }

function fromDisk(word){
  try { return JSON.parse(localStorage.getItem(cacheKey(word)) || 'null'); } catch { return null; }
}

function toDisk(word, data){
  try { localStorage.setItem(cacheKey(word), JSON.stringify(data)); } catch {}
}

function stems(w){
  const out = [w];
  if (w.endsWith('ies')) out.push(w.slice(0,-3) + 'y');
  if (w.endsWith('es')) out.push(w.slice(0,-2));
  if (w.endsWith('s')) out.push(w.slice(0,-1));
  if (w.endsWith('ed')) out.push(w.slice(0,-2), w.slice(0,-1));
  if (w.endsWith('ing')) out.push(w.slice(0,-3), w.slice(0,-3) + 'e');
  return [...new Set(out)].filter(s => s.length > 1);
}

async function withTimeout(promise, ms){
  return Promise.race([promise, new Promise((_, rej) => setTimeout(() => rej(new Error('timeout')), ms))]);
}

/** Local dictionary server: one batch request for a whole message. */
async function localBatch(words){
  const res = await withTimeout(fetch(LOCAL_SERVER + '/batch?ws=' + encodeURIComponent(words.join(',')), { cache: 'no-store' }), LOCAL_TIMEOUT * 4);
  if (!res.ok) throw new Error('http ' + res.status);
  return await res.json();
}

/** Public fallback: word translation plus an English definition. */
async function remoteLookup(word){
  const out = { ru: '', ipa: '', def: '', ex: '' };
  await Promise.allSettled([
    fetch('https://api.mymemory.translated.net/get?q=' + encodeURIComponent(word) + '&langpair=en|ru')
      .then(r => r.json())
      .then(j => { if (j && j.responseData && j.responseData.translatedText) out.ru = j.responseData.translatedText; }),
    (async () => {
      for (const s of stems(word)){
        const r = await fetch('https://api.dictionaryapi.dev/api/v2/entries/en/' + encodeURIComponent(s));
        if (!r.ok) continue;
        const j = await r.json();
        const e = Array.isArray(j) ? j[0] : null;
        if (!e) continue;
        out.ipa = e.phonetic || (e.phonetics && e.phonetics.find(p => p.text) ? e.phonetics.find(p => p.text).text : '');
        const d = ((e.meanings && e.meanings[0] && e.meanings[0].definitions) || [])[0] || {};
        out.def = d.definition || '';
        out.ex = d.example || '';
        return;
      }
    })()
  ]);
  return out;
}

/** Prefetch a batch of words so the first hover is already instant. */
async function prefetch(words){
  const missing = [...new Set(words)].filter(w => w.length > 1 && !mem.has(w) && !fromDisk(w));
  if (!missing.length) return;
  const slice = missing.slice(0, 120);
  try {
    const data = await localBatch(slice);
    for (const [w, v] of Object.entries(data)){
      const rec = { ru: v.ru || '', ipa: v.ipa || '', def: v.def || '', ex: v.ex || '', pos: v.pos || '', lemma: v.lemma || '', ru_def: v.ru_def || '', ru_src: v.ru_def_src || '', src: 'local' };
      mem.set(w, rec);
      if (rec.ru) toDisk(w, rec);
    }
  } catch {}
}

async function lookup(word){
  const hit = mem.get(word);
  // An online answer — in memory or on disk — must not hide a local dictionary that
  // was installed later: re-ask the server instead of trusting the old record.
  if (hit && hit.src !== 'online') return hit;
  const disk = fromDisk(word);
  if (disk && disk.src !== 'online'){ mem.set(word, disk); return disk; }

  // local first — this is the instant, zero-token path
  try {
    const data = await localBatch([word]);
    const v = data[word];
    if (v && v.ru){
      const rec = { ru: v.ru, ipa: v.ipa || '', def: v.def || '', ex: v.ex || '', pos: v.pos || '', lemma: v.lemma || '', ru_def: v.ru_def || '', ru_src: v.ru_def_src || '', src: 'local' };
      mem.set(word, rec); toDisk(word, rec);
      return rec;
    }
  } catch {}

  if (disk){ mem.set(word, disk); return disk; }

  if (STOPWORDS.has(word)){
    const rec = { ru: '', ipa: '', def: '', ex: '', pos: '', lemma: '', ru_def: '', src: 'stopword' };
    mem.set(word, rec);
    return rec;
  }

  const rec = await remoteLookup(word);
  rec.src = 'online';
  mem.set(word, rec);
  // Cache empty answers too: they no longer short-circuit in memory, and without a
  // disk record every hover would ask the translation API again.
  toDisk(word, rec);
  return rec;
}

/** Russian explanation of the definition — the server caches it in the database. */
async function gloss(word){
  try {
    const res = await withTimeout(fetch(LOCAL_SERVER + '/gloss?w=' + encodeURIComponent(word), { cache: 'no-store' }), 9000);
    if (!res.ok) return null;
    const j = await res.json();
    const rec = j[word] || {};
    return rec.ru_def ? { text: rec.ru_def, src: rec.ru_def_src || 'mt' } : null;
  } catch { return null; }
}

// ---------------------------------------------------------------- status card
// The card is a section on this bundle's own page in Plugins, so it appears and
// disappears together with the bundle's on/off switch.
let react = null;
try { react = require('react'); } catch (err) { react = null; }

function cardRow(label, value){
  return react.createElement('div', { style: { display: 'flex', gap: '8px', lineHeight: 1.5 } },
    react.createElement('span', { style: { opacity: 0.65, minWidth: '132px' } }, label),
    react.createElement('span', null, value));
}

function useHealth(){
  const [health, setHealth] = react.useState({ state: 'checking' });
  react.useEffect(() => {
    let alive = true;
    const read = () => fetch(LOCAL_SERVER + '/health', { cache: 'no-store' })
      .then(r => r.json())
      .then(j => { if (alive) setHealth(j.ok ? { state: 'up', ...j } : { state: 'down' }); })
      .catch(() => { if (alive) setHealth({ state: 'down' }); });
    read();
    const id = setInterval(read, 5000);
    return () => { alive = false; clearInterval(id); };
  }, []);
  return health;
}

function WordPopupCard(props){
  if (!react) return null;
  if (props && props.view === 'summary'){
    return 'Hover any English word in the chat to see its Russian translation, a Russian explanation, part of speech and an example. Local dictionary: instant and free.';
  }
  const health = useHealth();

  const status = health.state === 'checking' ? 'checking…'
    : health.state === 'down' ? 'not running — launchctl kickstart -k gui/$(id -u)/tech.bersenev.dsh-dict'
    : 'running on ' + LOCAL_SERVER;

  const rows = [
    cardRow('Dictionary server', status),
    health.state === 'up' ? cardRow('Headwords', health.entries.toLocaleString('en-US') + ' with a Russian translation') : null,
    health.state === 'up' ? cardRow('Explanations', health.explained.toLocaleString('en-US') + ' rows (' + health.hints + ' written by hand, the rest translated from Wiktionary definitions)') : null,
    health.state === 'up'
      ? cardRow('Lookup', 'local SQLite, about 0.5 ms, no network, no tokens')
      : cardRow('Lookup', 'online fallback (MyMemory, dictionaryapi.dev) until the local dictionary runs'),
    cardRow('Hover', 'caret API + CSS highlight, the page is never rewritten'),
    cardRow('Turn off', 'switch Word popup off on this page in Plugins, then restart the app'),
  ].filter(Boolean);

  return react.createElement('div', { style: { display: 'grid', gap: '4px', fontSize: '13px' } }, ...rows);
}

/** `plugins.detail.section` renders for any subject; only this bundle's pages get the card. */
function WordPopupSection(props){
  if (!react) return null;
  const subject = props && props.subject;
  if (!subject) return null;
  const pkg = subject.pkg;
  if (pkg && pkg.name === 'dsh-word-popup') return WordPopupCard(props);
  return null;
}

// ---------------------------------------------------------------- popup UI
const POPUP_CSS = `
#dshw-pop{position:fixed;z-index:2147483647;width:320px;max-width:92vw;display:none;
  background:#1e2128;color:#e6e6e6;border:1px solid #3a3f4b;border-radius:12px;padding:10px 12px;
  font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;
  box-shadow:0 14px 36px rgba(0,0,0,.5)}
#dshw-pop.open{display:block}
#dshw-pop .dshw-head{display:flex;align-items:baseline;gap:8px}
#dshw-pop .dshw-w{font-weight:700;font-size:17px;color:#fff}
#dshw-pop .dshw-ipa{color:#9aa0a6;font-size:12px}
#dshw-pop .dshw-pos{color:#8b909a;font-size:12px;font-style:italic}
#dshw-pop .dshw-spacer{flex:1}
#dshw-pop button.dshw-ico{border:0;background:transparent;color:#9aa0a6;cursor:pointer;font-size:15px;padding:0 3px}
#dshw-pop button.dshw-ico:hover{color:#fff}
#dshw-pop .dshw-ru{font-size:16px;color:#34d399;margin:2px 0 6px;min-height:22px}
#dshw-pop .dshw-rudef{font-size:13px;color:#b8bfc9;margin:0 0 6px}
#dshw-pop .dshw-rudef:empty{display:none}
#dshw-pop .dshw-def{font-size:12.5px;color:#c9ced6}
#dshw-pop .dshw-ex{font-size:12.5px;color:#8b909a;margin-top:4px;font-style:italic}
#dshw-pop .dshw-foot{display:flex;gap:8px;align-items:center;margin-top:8px}
#dshw-pop button.dshw-add{font-size:12px;padding:4px 8px;border-radius:7px;border:1px solid #3a3f4b;
  background:#262a33;color:#e6e6e6;cursor:pointer}
#dshw-pop button.dshw-add:hover{border-color:#5a6270}
#dshw-pop .dshw-src{font-size:11px;color:#6b7280}
::highlight(dshw-hl){background-color:rgba(122,162,247,.32)}
@media (prefers-color-scheme: light){
  #dshw-pop{background:#fff;color:#1f2328;border-color:#e5e7eb;box-shadow:0 14px 36px rgba(0,0,0,.18)}
  #dshw-pop .dshw-w{color:#111}
  #dshw-pop .dshw-ru{color:#047857}
  #dshw-pop .dshw-def{color:#374151}
  #dshw-pop button.dshw-add{background:#f3f4f6;border-color:#e5e7eb;color:#1f2328}
}
`;

function ensurePopup(){
  if (pop) return;
  const style = document.createElement('style');
  style.textContent = POPUP_CSS;
  document.head.appendChild(style);

  pop = document.createElement('div');
  pop.id = 'dshw-pop';
  pop.setAttribute('data-word-popup', '1');
  pop.innerHTML =
    '<div class="dshw-head"><span class="dshw-w"></span><span class="dshw-ipa"></span><span class="dshw-pos"></span>' +
    '<span class="dshw-spacer"></span>' +
    '<button class="dshw-ico" data-say title="Say it">&#128266;</button>' +
    '<button class="dshw-ico" data-close title="Close">&#10005;</button></div>' +
    '<div class="dshw-ru">&hellip;</div><div class="dshw-rudef"></div><div class="dshw-def"></div><div class="dshw-ex"></div>' +
    '<div class="dshw-foot"><button class="dshw-add">+ vocab.md</button><span class="dshw-src"></span></div>';
  document.documentElement.appendChild(pop);

  parts = {
    word: pop.querySelector('.dshw-w'),
    ipa: pop.querySelector('.dshw-ipa'),
    pos: pop.querySelector('.dshw-pos'),
    ru: pop.querySelector('.dshw-ru'),
    rudef: pop.querySelector('.dshw-rudef'),
    def: pop.querySelector('.dshw-def'),
    ex: pop.querySelector('.dshw-ex'),
    src: pop.querySelector('.dshw-src')
  };

  pop.querySelector('[data-close]').addEventListener('click', () => { pinned = false; hide(); });
  pop.querySelector('[data-say]').addEventListener('click', () => {
    try {
      speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(parts.word.textContent);
      u.lang = 'en-US'; u.rate = 0.9;
      speechSynthesis.speak(u);
    } catch {}
  });
  pop.querySelector('.dshw-add').addEventListener('click', async () => {
    const today = new Date().toISOString().slice(0, 10);
    const row = '| ' + parts.word.textContent + ' | ' + pop.dataset.ru + ' | "' + (pop.dataset.sentence || '') +
      '" | ' + today + ' | ' + today + ' | 1 |';
    try { await navigator.clipboard.writeText(row); parts.src.textContent = 'row copied'; }
    catch { parts.src.textContent = 'copy failed'; }
  });
  pop.addEventListener('mouseenter', () => { clearTimeout(timer); clearTimeout(hideTimer); });
  pop.addEventListener('mouseleave', () => { if (!pinned) hide(); });
}

function hide(){
  if (pop) pop.classList.remove('open');
  if (window.CSS && CSS.highlights) CSS.highlights.delete('dshw-hl');
  current = null;
}

function sentenceOf(node){
  const el = node && (node.nodeType === 3 ? node.parentElement : node);
  const box = el && el.closest && el.closest('p,li,blockquote,td,div');
  return ((box && box.innerText) || '').replace(/\s+/g, ' ').trim().slice(0, 110);
}

async function show(word, x, y, node, range){
  ensurePopup();
  clearTimeout(hideTimer);
  current = word;
  if (range) highlight(range);
  pop.classList.add('open');
  parts.word.textContent = word;
  parts.ipa.textContent = '';
  parts.pos.textContent = '';
  parts.def.textContent = '';
  parts.ex.textContent = '';
  parts.rudef.textContent = '';
  parts.src.textContent = 'looking up';
  parts.ru.textContent = '…';
  pop.dataset.ru = '';
  pop.dataset.sentence = sentenceOf(node);

  const known = mem.get(word) || fromDisk(word);
  if (known && known.ru){
    parts.ipa.textContent = known.ipa || '';
    parts.pos.textContent = [known.pos || '', known.lemma ? '= ' + known.lemma : ''].filter(Boolean).join(' · ');
    parts.ru.textContent = known.ru;
    parts.rudef.textContent = ruLine(known.ru_def, known.ru_src);
    parts.def.textContent = known.def || '';
    parts.ex.textContent = known.ex ? 'e.g. ' + known.ex : '';
    parts.src.textContent = known.src === 'local' ? 'local dictionary' : 'cache';
  }
  place(x, y);

  const d = await lookup(word);
  if (current !== word) return;
  parts.ipa.textContent = d.ipa || '';
  parts.pos.textContent = [d.pos || '', d.lemma ? '= ' + d.lemma : ''].filter(Boolean).join(' · ');
  parts.ru.textContent = d.ru || (d.src === 'stopword' ? 'нет в локальном словаре' : '—');
  parts.rudef.textContent = ruLine(d.ru_def, d.ru_src);
  parts.def.textContent = d.def || '';
  parts.ex.textContent = d.ex ? 'e.g. ' + d.ex : '';
  parts.src.textContent = d.src === 'local' ? 'local dictionary' : (d.src === 'stopword' ? 'local dictionary' : (d.ru || d.def ? 'online' : 'no data'));
  pop.dataset.ru = d.ru || '';
  place(x, y);

  // second stage: a Russian explanation, fetched once and cached in the database
  if (!d.ru_def && d.def && d.ru){
    parts.rudef.textContent = '…';
    const g = await gloss(word);
    if (current !== word) return;
    parts.rudef.textContent = g ? ruLine(g.text, g.src) : '';
    if (g) { d.ru_def = g.text; d.ru_src = g.src; toDisk(word, d); }
    place(x, y);
  }
}

function place(x, y){
  const w = pop.offsetWidth || 320;
  const h = pop.offsetHeight || 90;
  const left = Math.max(12, Math.min(x, innerWidth - w - 12));
  const top = y + h + 24 > innerHeight ? Math.max(12, y - h - 18) : y + 16;
  pop.style.left = left + 'px';
  pop.style.top = top + 'px';
}

// ---------------------------------------------------------------- hit testing
function rangeFromPoint(x, y){
  if (document.caretRangeFromPoint){
    const r = document.caretRangeFromPoint(x, y);
    return r || null;
  }
  if (document.caretPositionFromPoint){
    const p = document.caretPositionFromPoint(x, y);
    if (!p) return null;
    const r = document.createRange();
    r.setStart(p.offsetNode, p.offset);
    r.collapse(true);
    return r;
  }
  return null;
}

/** The English word under (x, y), or null. Never touches the DOM. */
function wordAt(x, y){
  const r = rangeFromPoint(x, y);
  if (!r || !r.startContainer || r.startContainer.nodeType !== 3) return null;
  const node = r.startContainer;
  const el = node.parentElement;
  if (!el) return null;
  if (SKIP_TAGS.has(el.tagName)) return null;
  if (el.closest(SKIP_SELECTOR)) return null;

  const text = node.nodeValue || '';
  let start = r.startOffset, end = r.startOffset;
  if (start < text.length && WORD_CHAR.test(text[start])) end = start + 1;
  else if (start > 0 && WORD_CHAR.test(text[start - 1])) start = start - 1;
  else return null;
  while (start > 0 && WORD_CHAR.test(text[start - 1])) start--;
  while (end < text.length && WORD_CHAR.test(text[end])) end++;
  if (end <= start) return null;

  // the pointer must sit inside the word itself, not in the gap beside it
  const box = document.createRange();
  box.setStart(node, start);
  box.setEnd(node, end);
  const rect = box.getBoundingClientRect();
  if (!rect.width || x < rect.left - 2 || x > rect.right + 2 || y < rect.top - 2 || y > rect.bottom + 2) return null;

  const raw = text.slice(start, end).replace(/^['’]+|['’]+$/g, '');
  if (!/[A-Za-z]/.test(raw)) return null;
  return { word: raw.toLowerCase(), node, range: box };
}

function highlight(range){
  if (!window.CSS || !CSS.highlights || typeof Highlight === 'undefined') return false;
  try {
    CSS.highlights.set('dshw-hl', new Highlight(range));
    return true;
  } catch (err) {
    console.warn('[dsh-word-popup] highlight failed', err);
    return false;
  }
}

// ---------------------------------------------------------------- wiring
function scanAndPrefetch(){
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {
    acceptNode(n){
      const p = n.parentElement;
      if (!p || SKIP_TAGS.has(p.tagName)) return NodeFilter.FILTER_REJECT;
      if (p.closest(SKIP_SELECTOR) || p.closest('#dshw-pop')) return NodeFilter.FILTER_REJECT;
      if (!/[A-Za-z]/.test(n.nodeValue || '')) return NodeFilter.FILTER_REJECT;
      return NodeFilter.FILTER_ACCEPT;
    }
  });
  const words = [];
  let n;
  while ((n = walker.nextNode()) && words.length < 400){
    WORD_RE.lastIndex = 0;
    let m;
    while ((m = WORD_RE.exec(n.nodeValue)) !== null) words.push(m[0].toLowerCase().replace(/^'+|'+$/g, ''));
  }
  if (words.length) prefetch(words);
}

function start(){
  if (window.__dshWordPopupOn) return;
  window.__dshWordPopupOn = true;

  const boot = () => {
    let scanTimer = null;
    const queueScan = () => {
      clearTimeout(scanTimer);
      scanTimer = setTimeout(scanAndPrefetch, 700);
    };
    queueScan();

    let queued = null;
    new MutationObserver(() => {
      if (queued) return;
      queued = requestAnimationFrame(() => { queued = null; queueScan(); });
    }).observe(document.body, { childList: true, subtree: true, characterData: true });

    document.addEventListener('mousemove', e => {
      if (pop && pop.contains(e.target)) return;
      clearTimeout(hideTimer);
      const hit = wordAt(e.clientX, e.clientY);
      if (!hit){
        if (current && !pinned) hideTimer = setTimeout(hide, HIDE_DELAY);
        return;
      }
      if (hit.word === current) return;
      clearTimeout(timer);
      const { word, node, range } = hit;
      const x = e.clientX, y = e.clientY;
      timer = setTimeout(() => { show(word, x, y, node, range); }, HOVER_DELAY);
    }, true);

    document.addEventListener('click', e => {
      if (pop && (pop.contains(e.target) || e.target === pop)) { pinned = true; return; }
      const hit = wordAt(e.clientX, e.clientY);
      if (hit){
        clearTimeout(timer);
        show(hit.word, e.clientX, e.clientY, hit.node, hit.range);
        pinned = true;
      } else if (!pinned){
        hide();
      } else {
        pinned = false;
        hide();
      }
    }, true);

    document.addEventListener('keydown', e => {
      if (e.key === 'Escape'){
        pinned = false;
        clearTimeout(timer);
        hide();
      }
    });

    // small hook so the feature can be probed from the devtools console
    window.__dshWordPopup = {
      wordAt,
      lookup,
      highlight,
      get current(){ return current; },
      get words(){ return mem.size; },
      get highlights(){ return window.CSS && CSS.highlights ? [...CSS.highlights.keys()] : []; }
    };

    console.log('[dsh-word-popup] ready (caret mode)');
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
}

// the status card needs the slot registry, so the plugin waits for it
const inject = ['slots'];

function apply(ctx){
  try { start(); }
  catch (err) { console.error('[dsh-word-popup] failed', err); }

  // The Plugins page declares `plugins.detail.section` only while it is open, so
  // the registration waits for the slot with `slots.inject`. Registering at
  // startup into an undeclared slot throws and the card never appears.
  try {
    if (ctx && ctx.slots && react && typeof ctx.slots.inject === 'function'){
      ctx.slots.inject('plugins.detail.section', () => ctx.slots.register(
        { name: 'plugins.detail.section', id: 'word-popup-status', order: 40 },
        WordPopupSection));
      console.log('[dsh-word-popup] bundle status section registered');
    } else {
      console.warn('[dsh-word-popup] slot registry unavailable — no status card');
    }
  } catch (err) { console.warn('[dsh-word-popup] status section unavailable', err); }
}

exports.apply = apply;
exports.inject = inject;
return module.exports}});
