// Sprachen: Die Texte im Programm sind Deutsch (Ausgangssprache). Für andere Sprachen liegt in lang/<code>.js ein Wörterbuch
// { "deutscher Text": "Übersetzung", ... }. Die Oberfläche wird beim Anzeigen automatisch übersetzt (auch später erzeugte Texte).
// Fehlt ein Eintrag, bleibt der deutsche Text stehen.
const I18N = (() => {
  const LANGS = [['de', 'Deutsch', 'de-DE'], ['en', 'English', 'en-US'], ['tr', 'Türkçe', 'tr-TR'], ['zh', '中文', 'zh-CN'], ['sw', 'Kiswahili', 'sw-KE'],
    ['es', 'Español', 'es-ES'], ['fr', 'Français', 'fr-FR'], ['ar', 'العربية', 'ar-SA'], ['ru', 'Русский', 'ru-RU'], ['pt', 'Português', 'pt-BR'],
    ['hi', 'हिन्दी', 'hi-IN'], ['it', 'Italiano', 'it-IT'], ['pl', 'Polski', 'pl-PL'], ['uk', 'Українська', 'uk-UA'], ['ja', '日本語', 'ja-JP'],
    ['ko', '한국어', 'ko-KR'], ['nl', 'Nederlands', 'nl-NL'], ['id', 'Bahasa Indonesia', 'id-ID'], ['vi', 'Tiếng Việt', 'vi-VN']];
  const have = window.I18N_AVAIL || ['de'];  // aus lang/_list.js: welche Wörterbücher es gibt
  const avail = () => LANGS.filter(l => l[0] === 'de' || have.includes(l[0]));
  let lang = 'de';
  try {
    lang = localStorage.lang || '';
    if (!lang) { const n = String(navigator.language || 'de').toLowerCase().slice(0, 2); lang = n; }
  } catch {}
  if (lang !== 'de' && !have.includes(lang)) lang = have.includes('en') ? 'en' : 'de';
  if (lang !== 'de') document.write('<script src="lang/' + lang + '.js"><\/script>');
  const dict = () => window.I18N_DICT || {};
  const exact = new Map(), pats = [], prefixes = [];
  let ready = false;
  function build() {
    const d = dict();
    for (const k of Object.keys(d)) {
      if (k === '__prefix') continue;
      if (/\{\d\}/.test(k)) {
        const parts = k.split(/\{\d\}/); const order = [...k.matchAll(/\{(\d)\}/g)].map(m => +m[1]);
        pats.push({ re: new RegExp('^' + parts.map(p => p.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('(.+?)') + '$', 's'), order, out: d[k] });
      } else exact.set(k, d[k]);
    }
    for (const p of d.__prefix || []) if (d[p]) prefixes.push([p, d[p]]);
    prefixes.sort((a, b) => b[0].length - a[0].length);
    ready = true;
  }
  function t(s) {
    if (lang === 'de' || !s) return s;
    if (!ready) build();
    const core = s.trim(); if (!core) return s;
    const lead = s.slice(0, s.indexOf(core)), trail = s.slice(s.indexOf(core) + core.length);
    let out = exact.get(core);
    if (out == null) {
      for (const p of pats) { const m = core.match(p.re); if (m) { out = p.out.replace(/\{(\d)\}/g, (_, n) => { const i = p.order.indexOf(+n); return i >= 0 ? (m[i + 1] === undefined ? '' : m[i + 1]) : ''; }); break; } }
    }
    if (out == null) for (const [p, o] of prefixes) if (core.startsWith(p)) { out = o + core.slice(p.length); break; }
    if (out == null) {  // Symbole (Emoji, ⚠, ✓ …) vorn oder hinten abtrennen und den Rest übersetzen
      const m = core.match(/^([^\p{L}\p{N}{„"(]+)(.*?)([^\p{L}\p{N}…)"“.!?]*)$/su);
      if (m && (m[1] || m[3]) && m[2]) { const r = t(m[2]); if (r !== m[2]) out = m[1] + r + m[3]; }
    }
    return out == null ? s : lead + out + trail;
  }
  // ---- DOM
  const seen = new WeakMap();
  const SKIP = /^(SCRIPT|STYLE|TEXTAREA|CODE|PRE)$/;
  function node(n) {
    if (n.nodeType === 3) {
      const p = n.parentNode; if (!p || SKIP.test(p.nodeName) || (p.closest && p.closest('[data-i18n-skip]'))) return;
      if (seen.get(n) === n.data) return;
      const o = t(n.data); if (o !== n.data) n.data = o; seen.set(n, n.data);
    } else if (n.nodeType === 1) {
      if (SKIP.test(n.nodeName) || n.hasAttribute('data-i18n-skip')) return;
      for (const a of ['placeholder', 'title', 'aria-label', 'alt']) { const v = n.getAttribute(a); if (v) { const o = t(v); if (o !== v) n.setAttribute(a, o); } }
      for (let c = n.firstChild; c; c = c.nextSibling) node(c);
    }
  }
  let q = new Set(), sched = false;
  function flush() { sched = false; const l = q; q = new Set(); l.forEach(x => { if (x.isConnected !== false) node(x); }); }
  function start() {
    document.documentElement.lang = lang; document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr';
    if (lang === 'de') return;
    const ti = t(document.title); if (ti !== document.title) document.title = ti;
    node(document.body);
    new MutationObserver(ms => {
      for (const m of ms) {
        if (m.type === 'childList') m.addedNodes.forEach(x => q.add(x));
        else if (m.type === 'characterData') q.add(m.target);
        else q.add(m.target);
      }
      if (!sched) { sched = true; queueMicrotask(flush); }
    }).observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ['placeholder', 'title', 'aria-label'] });
  }
  function set(code) { try { localStorage.lang = code; } catch {} location.reload(); }
  function speech() { const l = LANGS.find(x => x[0] === lang); return l ? l[2] : 'en-US'; }
  function pick() {
    const l = avail(); const cur = lang;
    sheet(`<h3>🌐 Sprache / Language</h3><div class="list">${l.map(x => `<button class="btn ${x[0] === cur ? 'primary' : ''}" data-l="${x[0]}" data-i18n-skip>${x[1]}${x[0] === cur ? ' ✓' : ''}</button>`).join('')}</div><button class="btn" data-x>Abbrechen</button>`, box => {
      box.querySelectorAll('[data-l]').forEach(b => b.onclick = () => set(b.dataset.l));
      box.querySelector('[data-x]').onclick = closeSheet;
    });
  }
  return { start, t, set, pick, speech, get lang() { return lang; }, avail, _setLang: v => { lang = v; } };
})();
