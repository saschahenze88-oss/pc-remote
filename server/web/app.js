'use strict';
const UI_VERSION = '__VERSION__';
const REPO = 'saschahenze88-oss/pc-remote';
/* PC Remote – Handy-App */
const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmtB = b => { if (!b) return '0 B'; const u=['B','KB','MB','GB','TB']; const i=Math.min(4,Math.floor(Math.log(b)/Math.log(1024))); return (b/1024**i).toFixed(i?1:0)+' '+u[i]; };
const fmtUp = s => { const d=Math.floor(s/86400), h=Math.floor(s%86400/3600), m=Math.floor(s%3600/60); return (d?d+' T ':'')+h+' h '+m+' min'; };

/* ---------- Speicher ---------- */
const store = {
  get devices() { try { return JSON.parse(localStorage.devices || '[]'); } catch { return []; } },
  set devices(v) { localStorage.devices = JSON.stringify(v); backupState(); },
  get cur() { return localStorage.cur || ''; },
  set cur(v) { localStorage.cur = v; backupState(); },
};
function backupState() {
  try { if (window.Native && window.Native.saveState) window.Native.saveState(JSON.stringify({ devices: localStorage.devices || '[]', cur: localStorage.cur || '', apps: localStorage.hist || '[]', home: localStorage.home || '[]' })); } catch {}
}
// Geräte aus der App-Sicherung zurückholen, falls der Browser-Speicher leer ist
(() => {
  try {
    if (!window.Native || !window.Native.loadState) return;
    const st = JSON.parse(window.Native.loadState() || '{}');
    const have = JSON.parse(localStorage.devices || '[]');
    if (!have.length && st.devices && JSON.parse(st.devices).length) { localStorage.devices = st.devices; localStorage.cur = st.cur || ''; }
    if (!JSON.parse(localStorage.home || '[]').length && st.home && JSON.parse(st.home).length) localStorage.home = st.home;
    else if (have.length) backupState();
  } catch {}
})();
const devs = () => store.devices;
const cur = () => devs().find(d => d.id === store.cur) || devs()[0];
function saveDev(d) { const l = devs(); const i = l.findIndex(x => x.id === d.id); if (i >= 0) l[i] = d; else l.push(d); store.devices = l; }
const status = {}; // id -> {online, info}

/* ---------- UI-Helfer ---------- */
let toastT;
function toast(msg, err) { const t = $('#toast'); t.textContent = msg; t.className = 'show' + (err ? ' err' : ''); clearTimeout(toastT); toastT = setTimeout(() => t.className = '', 2600); }
function sheet(html, onMount) {
  $('#sheetBox').innerHTML = html; $('#sheet').classList.remove('hidden');
  if (onMount) onMount($('#sheetBox'));
}
function closeSheet() { $('#sheet').classList.add('hidden'); $('#sheetBox').innerHTML = ''; }
$('#sheet').addEventListener('click', e => { if (e.target.id === 'sheet') closeSheet(); });
function menu(title, items) {
  sheet(`<h3>${esc(title)}</h3>` + items.map((it, i) => `<button class="btn ${it.cls||''}" data-i="${i}">${it.label}</button>`).join('') + `<button class="btn" data-x>Abbrechen</button>`, box => {
    box.querySelectorAll('[data-i]').forEach(b => b.onclick = () => { closeSheet(); items[b.dataset.i].fn(); });
    box.querySelector('[data-x]').onclick = closeSheet;
  });
}
function choose(title, opts) {
  return new Promise(res => {
    sheet(`<h3>${esc(title)}</h3>` + opts.map((o, i) => `<button class="btn" data-c="${i}">${esc(o[0])}</button>`).join('') + `<button class="btn" data-x>Abbrechen</button>`, box => {
      box.querySelectorAll('[data-c]').forEach(b => b.onclick = () => { closeSheet(); res(opts[b.dataset.c][1]); });
      box.querySelector('[data-x]').onclick = () => { closeSheet(); res(null); };
    });
  });
}
function ask(title, value = '', ph = '') {
  return new Promise(res => {
    sheet(`<h3>${esc(title)}</h3><input id="askIn" value="${esc(value)}" placeholder="${esc(ph)}"><div class="row"><button class="btn" id="askNo">Abbrechen</button><button class="btn primary" id="askOk" style="flex:1">OK</button></div>`, box => {
      const i = box.querySelector('#askIn'); setTimeout(() => { i.focus(); i.select(); }, 50);
      const done = v => { closeSheet(); res(v); };
      box.querySelector('#askOk').onclick = () => done(i.value);
      box.querySelector('#askNo').onclick = () => done(null);
      i.onkeydown = e => { if (e.key === 'Enter') done(i.value); };
    });
  });
}
function confirmBox(title, okLabel = 'Ja', danger = true) {
  return new Promise(res => {
    sheet(`<h3>${esc(title)}</h3><div class="row"><button class="btn" id="cNo" style="flex:1">Abbrechen</button><button class="btn ${danger?'danger':'primary'}" id="cOk" style="flex:1">${esc(okLabel)}</button></div>`, box => {
      box.querySelector('#cOk').onclick = () => { closeSheet(); res(true); };
      box.querySelector('#cNo').onclick = () => { closeSheet(); res(false); };
    });
  });
}

/* ---------- Verbindung (sicher) ---------- */
// In der Android-App laufen alle Verbindungen durch einen verschlüsselten Tunnel (TLS),
// der nur das Zertifikat des gekoppelten PCs akzeptiert (Zertifikats-Pinning).
const NATIVE = window.Native || null;
const tunnels = {};
function hostOf(d) { if (!d.host && d.url) d.host = d.url.replace(/^\w+:\/\//, ''); return d.host; }
// Weg zum Gerät: im Heimnetz die normale Adresse, unterwegs die Tailscale-Adresse (gleiches Zertifikat!)
const via = {};
const routeOf = d => via[d.id] || hostOf(d);
function routes(d) { const port = hostOf(d).split(':')[1] || '8765'; return [...new Set([routeOf(d), hostOf(d), ...(d.ts || []).map(ip => ip + ':' + port)])]; }
function dropTunnels(d) { Object.keys(tunnels).forEach(k => { if (k.startsWith(d.id + '|')) delete tunnels[k]; }); }
function base(d) {
  const h = routeOf(d);
  if (!NATIVE) return 'https://' + h;
  const key = d.id + '|' + h;
  if (!tunnels[key]) {
    const r = JSON.parse(NATIVE.tunnel(h, d.fp || ''));
    if (r.error) throw new Error(r.error);
    tunnels[key] = 'http://127.0.0.1:' + r.port;
  }
  return tunnels[key];
}
function secErr(d) {
  if (!NATIVE) return null;
  const e = NATIVE.lastError(routeOf(d));
  return e ? new Error('⚠ ' + e) : null;
}

/* ---------- Fingerabdruck bei gefährlichen Aktionen ---------- */
let _gid = 0; const _gcb = {};
window.nativeConfirmed = (id, ok) => { const f = _gcb[id]; delete _gcb[id]; if (f) f(!!ok); };
async function guard(title, okLabel = 'Bestätigen') {
  if (NATIVE && NATIVE.confirm) return new Promise(res => { const id = ++_gid; _gcb[id] = res; NATIVE.confirm(id, title); });
  return confirmBox(title, okLabel);
}
const codeOf = fp => (fp || '').slice(0, 16).replace(/(.{4})(?!$)/g, '$1-');

/* ---------- API ---------- */
async function api(path, body, opt = {}) {
  const dev = opt.dev || cur();
  if (!dev) throw new Error('Kein Gerät gewählt');
  const ctl = new AbortController();
  const tm = setTimeout(() => ctl.abort(), opt.timeout || 10000);
  const isPost = body !== undefined;
  try {
    const r = await fetch(base(dev) + path, {
      method: isPost ? 'POST' : 'GET', signal: ctl.signal,
      headers: Object.assign({ Authorization: 'Bearer ' + (dev.token || '') }, isPost && !(body instanceof FormData) ? { 'Content-Type': 'application/json' } : {}),
      body: isPost ? (body instanceof FormData ? body : JSON.stringify(body)) : undefined,
    });
    const j = await r.json().catch(() => ({}));
    if (r.status === 401) { relogin(dev); throw new Error('Bitte neu anmelden'); }
    if (!r.ok) throw new Error(j.error || ('Fehler ' + r.status));
    return j;
  } catch (e) {
    if (e.name === 'AbortError') throw new Error(`${dev.name} antwortet nicht`);
    if (e instanceof TypeError) throw (secErr(dev) || new Error(`${dev.name} nicht erreichbar`));
    throw e;
  } finally { clearTimeout(tm); }
}
const act = (fn, msg) => async (...a) => { try { const r = await fn(...a); if (msg) toast(msg); return r; } catch (e) { toast(e.message, true); } };
const dlUrl = (path, inline) => { const d = cur(); return `${base(d)}/api/download?path=${encodeURIComponent(path)}&token=${encodeURIComponent(d.token)}${inline?'&inline=1':''}`; };

function normHost(u) {
  u = u.trim().replace(/^\w+:\/\//, '').replace(/\/.*$/, '');
  if (!/:\d+$/.test(u)) u += ':8765';
  return u;
}
const phoneName = () => (NATIVE && NATIVE.deviceName()) || (/Android/.test(navigator.userAgent) ? 'Android-Handy' : 'Browser');
async function login(host, pin, existing, knownFp) {
  let fp = knownFp || (existing && existing.fp) || '';
  if (NATIVE && !fp) {
    const pr = JSON.parse(NATIVE.probe(host));
    if (pr.error) throw new Error(pr.error);
    fp = pr.fp;
  }
  const tmp = { id: 'tmp' + Date.now(), host, fp, name: host };
  let r;
  try {
    r = await fetch(base(tmp) + '/api/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ pin, device: phoneName() }) });
  } catch (e) { throw (secErr(tmp) || new Error(NATIVE ? 'Gerät nicht erreichbar' : 'Nicht erreichbar – einmal https://' + host + ' im Browser öffnen und die Zertifikatswarnung bestätigen')); }
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.error || 'Anmeldung fehlgeschlagen');
  if (NATIVE && !knownFp && !(existing && existing.fp)) {
    const okCode = await confirmBox(`Sicherheitscode prüfen: ${codeOf(fp)}\n\nSteht am PC genau derselbe Code?`, 'Ja, stimmt', false);
    if (!okCode) throw new Error('Abgebrochen – Code stimmte nicht. Nicht verbinden!');
  }
  const d = Object.assign(existing || { id: Math.random().toString(36).slice(2, 10), macs: [], apps: null }, { host, fp, token: j.token, name: (existing && existing.customName) ? existing.name : j.name });
  delete d.url; dropTunnels(d);
  saveDev(d);
  if (!store.cur || !devs().find(x => x.id === store.cur)) store.cur = d.id;
  return d;
}
async function relogin(dev) {
  if (relogin.busy) return; relogin.busy = true;
  const pin = await ask(`PIN für ${dev.name}`, '', 'steht am PC auf der Einrichtungsseite');
  relogin.busy = false;
  if (pin) act(async () => { await login(hostOf(dev), pin, dev); refreshAll(); }, 'Angemeldet')();
}

/* ---------- Navigation ---------- */
let view = 'devices';
function show(v) {
  view = v;
  $$('.view').forEach(x => x.classList.toggle('active', x.id === 'v-' + v));
  $$('#tabs button').forEach(b => b.classList.toggle('on', b.dataset.v === v));
  if (v === 'screen') Screen.start(); else Screen.stop();
  if (v === 'control') { loadToggles(); loadVolume(); loadWindows(); loadPerf(); }
  if (v !== 'camera') Audio_.stopAll();
  if (v !== 'camera') Cam.stop();
  if (v === 'camera') Cam.loadList();
  if (v === 'files') Files.load(Files.path);
  if (v === 'system') { loadSys(); loadProcs(); }
  Act.toggle(v === 'activity');
  if (v === 'devices') renderDevices();
  if (v === 'home') Home.render(); else Home.close();
  localStorage.view = v;
}
$$('#tabs button').forEach(b => b.onclick = () => show(b.dataset.v));
$('#refreshBtn').onclick = () => { pingAll(); show(view); };
$('#devBtn').onclick = () => {
  const l = devs();
  if (!l.length) return show('devices');
  menu('Gerät wählen', l.map(d => ({ label: `${status[d.id]?.online ? '🟢' : '⚪'} ${esc(d.name)}`, fn: () => selectDev(d.id) })).concat([{ label: '⚙ Geräte verwalten', fn: () => show('devices') }]));
};
function selectDev(id) { Cam.stop(); store.cur = id; Files.path = ''; updateHeader(); Screen.stop(); show(['devices', 'home'].includes(view) ? 'screen' : view); }
function updateHeader() {
  const d = cur();
  $('#devName').textContent = d ? d.name : 'Kein Gerät';
  $('#devDot').className = 'dot ' + (d && status[d.id] ? (status[d.id].online ? 'on' : 'off') : '');
}

/* ---------- Geräte ---------- */
async function pingRoute(d, h) {
  const old = via[d.id]; via[d.id] = h;
  try {
    const ctl = new AbortController(); setTimeout(() => ctl.abort(), 3000);
    const r = await fetch(base(d) + '/api/ping', { signal: ctl.signal });
    if (!r.ok) throw 0;
    return await r.json().catch(() => ({}));
  } catch (e) { via[d.id] = old; throw e; }
}
async function ping(d) {
  try {
    let pj = null;
    for (const h of routes(d)) { try { pj = await pingRoute(d, h); break; } catch {} }
    if (!pj) throw 0;
    if (routeOf(d) === hostOf(d)) delete via[d.id];
    status[d.id] = { online: true, info: status[d.id]?.info, version: pj.version, remote: routeOf(d) !== hostOf(d) };
    if (d.token) {
      try {
        const info = await api('/api/info', undefined, { dev: d, timeout: 6000 });
        status[d.id].info = info;
        const macs = (info.macs || []).filter(m => m.up || m.ip).map(m => m.mac);
        const all = [...new Set([...macs, ...(d.macs || [])])].slice(0, 6);
        if (JSON.stringify(all) !== JSON.stringify(d.macs)) { d.macs = all; saveDev(d); }
        if (info.tailscale && JSON.stringify(info.tailscale) !== JSON.stringify(d.ts || [])) { d.ts = info.tailscale; saveDev(d); }
      } catch {}
    }
  } catch { status[d.id] = { online: false, info: status[d.id]?.info, err: secErr(d)?.message }; }
}
async function pingAll() {
  await Promise.all(devs().map(ping));
  updateHeader(); if (view === 'devices') renderDevices();
}
function renderDevices() {
  const l = devs(), c = cur();
  if (!l.length) { $('#devList').innerHTML = '<p class="hint">Noch kein Gerät. Am PC im Startmenü „PC Remote koppeln“ öffnen, dann hier „Gerät hinzufügen“ → „QR-Code scannen“.</p>'; return; }
  $('#devList').innerHTML = l.map(d => {
    const st = status[d.id], i = st?.info;
    const on = st ? st.online : null;
    const meta = [hostOf(d)];
    if (st?.err) meta.push(st.err);
    if (on && st.remote) meta.push('🌍 unterwegs über Tailscale');
    if (on && i) { meta.push('CPU ' + Math.round(i.cpu) + '%'); meta.push('RAM ' + Math.round(i.ram.used / i.ram.total * 100) + '%'); if (i.battery) meta.push('🔋' + Math.round(i.battery.percent) + '%' + (i.battery.plugged ? '⚡' : '')); }
    else if (on === false) meta.push('offline');
    return `<div class="dev ${c && c.id === d.id ? 'cur' : ''}">
      <div class="hd"><span class="dot ${on === null ? '' : on ? 'on' : 'off'}"></span><b>${esc(d.name)}</b><button class="mini" data-edit="${d.id}">✎</button></div>
      <div class="meta">${esc(meta.join(' · '))}</div>
      <div class="acts">${on ? `
        <button class="btn primary" data-open="${d.id}">Steuern</button>
        <button class="btn" data-pw="lock" data-d="${d.id}">🔒 Sperren</button>
        <button class="btn" data-pw="sleep" data-d="${d.id}">🌙 Schlafen</button>
        <button class="btn" data-pw="shutdown" data-d="${d.id}">⏻ Aus</button>` : `
        <button class="btn primary" data-wol="${d.id}">⚡ Einschalten</button>
        <button class="btn" data-open="${d.id}">Auswählen</button>`}
      </div></div>`;
  }).join('');
  $$('[data-open]').forEach(b => b.onclick = () => selectDev(b.dataset.open));
  $$('[data-edit]').forEach(b => b.onclick = () => editDev(b.dataset.edit));
  $$('[data-wol]').forEach(b => b.onclick = () => wake(b.dataset.wol));
  $$('[data-pw]').forEach(b => b.onclick = () => power(b.dataset.pw, devs().find(d => d.id === b.dataset.d)));
}
async function wake(id) {
  const d = devs().find(x => x.id === id);
  if (!d.macs || !d.macs.length) return toast('MAC-Adresse unbekannt – das Gerät muss einmal online gewesen sein (oder ✎ → MAC eintragen).', true);
  if (NATIVE) {
    d.macs.forEach(m => NATIVE.wol(m));
    toast('Einschalt-Signal vom Handy gesendet…');
    let n = 0; const t = setInterval(async () => { await ping(d); if (status[d.id].online || ++n > 24) { clearInterval(t); renderDevices(); updateHeader(); if (status[d.id].online) toast(d.name + ' ist online ✅'); } }, 5000);
    return;
  }
  const relays = devs().filter(x => x.id !== id && status[x.id]?.online && x.token);
  if (!relays.length) return toast('Kein anderes Gerät online, das das Einschalt-Signal senden kann.', true);
  try {
    for (const m of d.macs) await api('/api/wol', { mac: m }, { dev: relays[0] });
    toast(`Einschalt-Signal über ${relays[0].name} gesendet…`);
    let n = 0; const t = setInterval(async () => { await ping(d); if (status[d.id].online || ++n > 24) { clearInterval(t); renderDevices(); updateHeader(); if (status[d.id].online) toast(d.name + ' ist online ✅'); } }, 5000);
  } catch (e) { toast(e.message, true); }
}
function editDev(id) {
  const d = devs().find(x => x.id === id);
  menu(d.name, [
    { label: '✎ Umbenennen', fn: async () => { const n = await ask('Name', d.name); if (n) { d.name = n; d.customName = true; saveDev(d); renderDevices(); updateHeader(); } } },
    { label: '🌐 Adresse ändern', fn: async () => { const u = await ask('Adresse (IP)', hostOf(d)); if (u) { d.host = normHost(u); delete via[d.id]; dropTunnels(d); saveDev(d); pingAll(); } } },
    { label: '📱 Gekoppelte Handys / Zugriff sperren', fn: () => sessions(d) },
    { label: '🛡 Sicherheitscode anzeigen', fn: () => toast(d.fp ? 'Sicherheitscode: ' + codeOf(d.fp) : 'Im Browser-Modus nicht verfügbar') },
    { label: '🔑 Neu anmelden (PIN)', fn: () => relogin(d) },
    { label: '⚡ MAC-Adressen für Einschalten', fn: async () => { const m = await ask('MAC-Adressen (mit Komma getrennt)', (d.macs || []).join(', ')); if (m !== null) { d.macs = m.split(/[,\s]+/).filter(Boolean).map(x => x.toUpperCase().replace(/-/g, ':')); saveDev(d); } } },
    { label: '🗑 Entfernen', cls: 'danger', fn: async () => { if (await confirmBox(`${d.name} entfernen?`, 'Entfernen')) { store.devices = devs().filter(x => x.id !== id); if (store.cur === id) store.cur = devs()[0]?.id || ''; renderDevices(); updateHeader(); } } },
  ]);
}
async function sessions(d) {
  try {
    const l = await api('/api/sessions', undefined, { dev: d });
    sheet(`<h3>Gekoppelte Geräte – ${esc(d.name)}</h3>` + l.map(x => `<div class="item"><div class="tx"><div class="t1">${x.me ? '✅ ' : ''}${esc(x.name)}${x.me ? ' (dieses Handy)' : ''}</div><div class="t2">${esc(x.ip)} · seit ${new Date(x.created * 1000).toLocaleDateString('de')}</div></div>${x.me ? '' : `<div class="acts"><button data-rv="${x.id}">Sperren</button></div>`}</div>`).join('') +
      `<button class="btn danger" id="rvAll">Alle anderen Geräte sperren</button><button class="btn" onclick="closeSheet()">Schließen</button>`, box => {
      box.querySelectorAll('[data-rv]').forEach(b => b.onclick = act(async () => { await api('/api/sessions', { id: b.dataset.rv }, { dev: d }); sessions(d); }, 'Gesperrt'));
      box.querySelector('#rvAll').onclick = act(async () => { await api('/api/sessions', { all_others: true }, { dev: d }); sessions(d); }, 'Alle anderen gesperrt');
    });
  } catch (e) { toast(e.message, true); }
}
function scanNet() {
  if (!NATIVE) return toast('Suchen geht nur in der Android-App', true);
  $('#scanRes').innerHTML = '<p class="hint">Suche im WLAN… (ca. 5 Sek.)</p>';
  window.nativeScan = json => {
    const l = JSON.parse(json).filter(h => !devs().find(d => hostOf(d) === h && d.token));
    $('#scanRes').innerHTML = l.length ? l.map(h => `<button class="btn" data-h="${h}">🖥 ${h}</button>`).join('') : '<p class="hint">Nichts gefunden. Läuft PC Remote am PC? Adresse unten eintragen.</p>';
    $$('#scanRes [data-h]').forEach(b => b.onclick = () => { $('#aUrl').value = b.dataset.h; $('#aPin').focus(); });
  };
  NATIVE.scan(8765);
}
$('#addDevBtn').onclick = () => {
  sheet(`<h3>Gerät hinzufügen</h3>
    <p class="hint" style="margin:0">Am PC/Laptop: Startmenü → <b>„PC Remote koppeln“</b>. Dort erscheint ein QR-Code.</p>
    <button class="btn primary" id="qrBtn">📷 QR-Code scannen</button>
    <details id="otherWays"><summary class="hint" style="margin:6px 0;cursor:pointer">Andere Wege (WLAN-Suche oder Adresse eintippen)</summary>
    ${NATIVE ? '<button class="btn" id="scanBtn">🔍 Im WLAN suchen</button><div id="scanRes" class="list"></div>' : ''}
    <input id="aUrl" placeholder="Adresse, z. B. 192.168.178.25" inputmode="url">
    <input id="aPin" placeholder="PIN (6 Ziffern)" inputmode="numeric">
    <button class="btn" id="aOk">Verbinden</button></details>`, box => {
    box.querySelector('#qrBtn').onclick = () => { closeSheet(); QR.open(); };
    if (NATIVE) box.querySelector('#scanBtn').onclick = scanNet;
    box.querySelector('#aOk').onclick = act(async () => {
      const host = normHost(box.querySelector('#aUrl').value);
      const d = await login(host, box.querySelector('#aPin').value.trim(), devs().find(x => hostOf(x) === host));
      closeSheet(); store.cur = d.id; await pingAll(); toast(d.name + ' verbunden ✅');
    });
  });
};

/* ---------- QR-Code scannen (Kopplung ohne Tippen) ---------- */
const QR = {
  stream: null, timer: 0, busy: false,
  async open() {
    const ov = $('#qrOv');
    try {
      this.stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment', width: { ideal: 1280 } }, audio: false });
    } catch (e) {
      return toast(NATIVE && !NATIVE.confirm ? 'Für den QR-Scanner bitte zuerst das App-Update installieren (🔄 Updates)' : 'Kamera nicht verfügbar – bitte Kamera-Zugriff erlauben', true);
    }
    if (!window.jsQR && !('BarcodeDetector' in window)) await new Promise(r => { const s = document.createElement('script'); s.src = 'jsqr.js'; s.onload = s.onerror = r; document.head.appendChild(s); });
    const v = $('#qrVideo'); v.srcObject = this.stream; await v.play().catch(() => {});
    ov.classList.remove('hidden');
    let det = null; try { if ('BarcodeDetector' in window) det = new BarcodeDetector({ formats: ['qr_code'] }); } catch {}
    const c = document.createElement('canvas'), g = c.getContext('2d', { willReadFrequently: true });
    this.timer = setInterval(async () => {
      if (this.busy || !v.videoWidth) return; this.busy = true;
      try {
        let txt = null;
        if (det) { const r = await det.detect(v).catch(() => []); if (r.length) txt = r[0].rawValue; }
        if (!txt && window.jsQR) {
          const w = Math.min(800, v.videoWidth), h = Math.round(v.videoHeight * w / v.videoWidth);
          c.width = w; c.height = h; g.drawImage(v, 0, 0, w, h);
          const r = jsQR(g.getImageData(0, 0, w, h).data, w, h, { inversionAttempts: 'dontInvert' }); if (r) txt = r.data;
        }
        if (txt) this.found(txt);
      } finally { this.busy = false; }
    }, 250);
  },
  found(txt) {
    if (!/^pcremote:\/\/pair\?/.test(txt)) { $('#qrHint').textContent = 'Das ist kein PC-Remote-Code. Bitte den Code auf der Kopplungsseite am PC scannen.'; return; }
    this.close(); if (navigator.vibrate) navigator.vibrate(60);
    toast('Code erkannt – verbinde…'); handlePairLink(txt);
  },
  close() {
    clearInterval(this.timer); this.timer = 0;
    if (this.stream) this.stream.getTracks().forEach(t => t.stop()); this.stream = null;
    $('#qrOv').classList.add('hidden');
  },
};
$('#qrClose').onclick = () => QR.close();

/* ---------- Energie & Steuerung ---------- */
const POWER = [
  ['lock', '🔒', 'Sperren', false], ['sleep', '🌙', 'Energie sparen', true], ['monitor_off', '🖥', 'Bildschirm aus', false],
  ['restart', '🔄', 'Neustart', true], ['shutdown', '⏻', 'Herunterfahren', true], ['hibernate', '💤', 'Ruhezustand', true],
  ['logoff', '🚪', 'Abmelden', true], ['timer', '⏲', 'Aus in … Min.', false], ['cancel', '✋', 'Timer stoppen', false],
];
$('#powerGrid').innerHTML = POWER.map(([a, i, l, d]) => `<button class="tile ${d ? 'danger' : ''}" data-power="${a}">${i}<span>${l}</span></button>`).join('');
$$('[data-power]').forEach(b => b.onclick = () => power(b.dataset.power));
async function power(action, dev = cur()) {
  const p = POWER.find(x => x[0] === action);
  if (action === 'timer') {
    const m = await ask('Herunterfahren in wie vielen Minuten?', '30'); if (!m) return;
    if (!(await guard(`${dev.name} in ${m} Min. herunterfahren?`))) return;
    return act(() => api('/api/power', { action: 'shutdown', delay: Math.round(parseFloat(m) * 60) }, { dev }), `${dev.name} fährt in ${m} Min. herunter`)();
  }
  if (p[3] && !(await guard(`${dev.name}: ${p[2]}?`, p[2]))) return;
  act(() => api('/api/power', { action }, { dev }), `${p[2]}: gesendet`)();
}
$$('[data-keys]').forEach(b => b.onclick = act(() => api('/api/keys', { keys: b.dataset.keys.split('+'), times: +(b.dataset.times || 1) })));
let brT; $('#brightRange').oninput = e => { clearTimeout(brT); brT = setTimeout(act(() => api('/api/brightness', { value: +e.target.value })), 250); };

const DEFAULT_APPS = [
  ['📁', 'Explorer', 'explorer'], ['🌐', 'Browser', 'https://google.com'], ['📝', 'Editor', 'notepad'],
  ['📊', 'Task-Manager', 'taskmgr'], ['⚙', 'Einstellungen', 'ms-settings:'], ['▶', 'YouTube', 'https://youtube.com'],
];
function appsOf(d) { return (d && d.apps) || DEFAULT_APPS; }
function renderApps() {
  const d = cur(), apps = appsOf(d);
  $('#appGrid').innerHTML = apps.map((a, i) => `<button class="tile" data-app="${i}">${esc(a[0])}<span>${esc(a[1])}</span></button>`).join('') + `<button class="tile" id="appAdd">➕<span>Hinzufügen</span></button>`;
  $$('[data-app]').forEach(b => {
    let t; const a = apps[b.dataset.app];
    b.onclick = () => { if (b._long) return (b._long = false); openTarget(a[2]); };
    b.oncontextmenu = e => { e.preventDefault(); b._long = true;
      menu(a[1], [{ label: '🗑 Kachel entfernen', cls: 'danger', fn: () => { const l = appsOf(d).slice(); l.splice(b.dataset.app, 1); d.apps = l; saveDev(d); renderApps(); } }]); };
  });
  $('#appAdd').onclick = async () => {
    const target = await ask('Programm, Datei oder Webseite', '', 'z. B. spotify, steam://open/main, https://…'); if (!target) return;
    const name = await ask('Name der Kachel', target.replace(/^https?:\/\/(www\.)?/, '').split(/[/.\\]/)[0]); if (!name) return;
    const l = appsOf(d).slice(); l.push(['⭐', name, target]); d.apps = l; saveDev(d); renderApps();
  };
}
const openTarget = t => act(() => api('/api/open', { target: t }), 'Geöffnet: ' + t)();
$('#openBtn').onclick = () => { const v = $('#openInput').value.trim(); if (v) openTarget(v); };
$('#clipGet').onclick = act(async () => { $('#clipText').value = (await api('/api/clipboard')).text; }, 'Zwischenablage geholt');
$('#clipSet').onclick = act(() => api('/api/clipboard', { text: $('#clipText').value }), 'An PC gesendet');
const loadWindows = act(async () => {
  renderApps();
  const w = await api('/api/windows');
  $('#winList').innerHTML = w.length ? w.map(x => `<div class="item"><div class="tx"><div class="t1">${esc(x.title)}</div></div><div class="acts">
    <button data-w="${x.id}" data-a="focus">↗</button><button data-w="${x.id}" data-a="minimize">–</button><button data-w="${x.id}" data-a="maximize">□</button><button data-w="${x.id}" data-a="close">✕</button></div></div>`).join('') : '<p class="hint">Keine Fenster</p>';
  $$('[data-w]').forEach(b => b.onclick = act(async () => { await api('/api/windows', { id: +b.dataset.w, action: b.dataset.a }); setTimeout(loadWindows, 400); }));
});
$('#winRefresh').onclick = loadWindows;

/* ---------- Dateien ---------- */
const ICONS = { jpg: '🖼', jpeg: '🖼', png: '🖼', gif: '🖼', webp: '🖼', bmp: '🖼', mp4: '🎬', mkv: '🎬', avi: '🎬', mov: '🎬', mp3: '🎵', wav: '🎵', flac: '🎵', pdf: '📕', zip: '🗜', rar: '🗜', '7z': '🗜', exe: '⚙', msi: '⚙', txt: '📄', doc: '📘', docx: '📘', xls: '📗', xlsx: '📗', ppt: '📙', pptx: '📙' };
const TEXT_EXT = /\.(txt|md|json|js|ts|py|html?|css|xml|ya?ml|ini|cfg|conf|log|bat|cmd|ps1|csv|java|c|cpp|h|cs|php|sh|sql|toml|env|gitignore)$/i;
const IMG_EXT = /\.(jpe?g|png|gif|webp|bmp|svg)$/i;
const Files = {
  path: '', data: null,
  async load(p) {
    try {
      const j = await api('/api/files?path=' + encodeURIComponent(p || ''));
      this.path = j.path; this.data = j; this.render();
    } catch (e) { toast(e.message, true); }
  },
  render() {
    const j = this.data; if (!j) return;
    $('#fPath').textContent = j.path || 'Start';
    const f = $('#fFilter').value.toLowerCase();
    const items = j.items.filter(i => !f || i.name.toLowerCase().includes(f));
    $('#fList').innerHTML = items.length ? items.slice(0, 800).map((it, k) => {
      const ext = it.name.split('.').pop().toLowerCase();
      const ic = it.drive ? '💽' : it.dir ? '📂' : (ICONS[ext] || '📄');
      const sub = it.dir ? (it.mtime ? new Date(it.mtime * 1000).toLocaleDateString('de') : '') : fmtB(it.size) + ' · ' + new Date(it.mtime * 1000).toLocaleString('de', { dateStyle: 'short', timeStyle: 'short' });
      return `<div class="item" data-k="${j.items.indexOf(it)}"><span class="ic">${ic}</span><div class="tx"><div class="t1">${esc(it.name)}</div><div class="t2">${esc(sub)}</div></div></div>`;
    }).join('') : '<p class="hint">Leer</p>';
    $$('#fList .item').forEach(el => {
      const it = j.items[el.dataset.k];
      el.onclick = () => it.dir ? (($('#fFilter').value = ''), this.load(it.path)) : this.fileMenu(it);
      el.oncontextmenu = e => { e.preventDefault(); this.fileMenu(it); };
    });
  },
  fileMenu(it) {
    const items = [];
    if (!it.dir) {
      if (IMG_EXT.test(it.name)) items.push({ label: '👁 Vorschau', fn: () => sheet(`<h3>${esc(it.name)}</h3><img src="${dlUrl(it.path, true)}"><button class="btn" onclick="closeSheet()">Schließen</button>`) });
      if (TEXT_EXT.test(it.name) || it.size < 200000) items.push({ label: '✏ Bearbeiten', fn: () => this.edit(it) });
      items.push({ label: '⬇ Aufs Handy laden', fn: () => { if (NATIVE) { NATIVE.download(dlUrl(it.path), it.name); return toast('Download läuft… (Ordner Download)'); } const a = document.createElement('a'); a.href = dlUrl(it.path); a.download = it.name; document.body.appendChild(a); a.click(); a.remove(); } });
    }
    items.push({ label: '🖥 Am PC öffnen', fn: act(() => api('/api/fileop', { op: 'open', path: it.path }), 'Am PC geöffnet') });
    if (!it.drive && !it.fav) {
      items.push({ label: '✎ Umbenennen', fn: async () => { const n = await ask('Neuer Name', it.name); if (n && n !== it.name) act(async () => { await api('/api/fileop', { op: 'rename', path: it.path, name: n }); this.load(this.path); }, 'Umbenannt')(); } });
      items.push({ label: '🗑 Löschen (Papierkorb)', cls: 'danger', fn: async () => { if (await guard(`„${it.name}“ in den Papierkorb?`, 'Löschen')) act(async () => { await api('/api/fileop', { op: 'delete', path: it.path }); this.load(this.path); }, 'Gelöscht')(); } });
    }
    menu(it.name, items);
  },
  async edit(it) {
    try {
      const j = await api('/api/text?path=' + encodeURIComponent(it.path));
      sheet(`<h3>${esc(it.name)}</h3><textarea class="editor" id="edTxt" spellcheck="false"></textarea><div class="row"><button class="btn" id="edNo" style="flex:1">Schließen</button><button class="btn primary" id="edOk" style="flex:1">Speichern</button></div>`, box => {
        box.querySelector('#edTxt').value = j.text;
        box.querySelector('#edNo').onclick = closeSheet;
        box.querySelector('#edOk').onclick = act(async () => { await api('/api/text', { path: it.path, text: box.querySelector('#edTxt').value, encoding: j.encoding }); closeSheet(); this.load(this.path); }, 'Gespeichert ✅');
      });
    } catch (e) { toast(e.message, true); }
  },
};
$('#fUp').onclick = () => Files.data && Files.load(Files.data.parent ?? '');
$('#fFilter').oninput = () => Files.render();
$('#fMenu').onclick = () => {
  if (!Files.path) return toast('Erst einen Ordner öffnen');
  menu(Files.path, [
    { label: '⬆ Dateien vom Handy hochladen', fn: () => $('#upInput').click() },
    { label: '📂 Neuer Ordner', fn: async () => { const n = await ask('Ordnername'); if (n) act(async () => { await api('/api/fileop', { op: 'mkdir', path: Files.path, name: n }); Files.load(Files.path); })(); } },
    { label: '📄 Neue Textdatei', fn: async () => { const n = await ask('Dateiname', 'Neu.txt'); if (n) act(async () => { await api('/api/fileop', { op: 'newfile', path: Files.path, name: n }); Files.load(Files.path); })(); } },
    { label: '🖥 Ordner am PC öffnen', fn: act(() => api('/api/fileop', { op: 'open', path: Files.path }), 'Geöffnet') },
    { label: '⌨ Terminal hier', fn: () => { show('system'); runCmd(`Set-Location -LiteralPath '${Files.path.replace(/'/g, "''")}'`); } },
  ]);
};
$('#upInput').onchange = async e => {
  const files = [...e.target.files]; if (!files.length) return;
  const fd = new FormData(); files.forEach(f => fd.append('file', f, f.name));
  toast(`Lade ${files.length} Datei(en) hoch…`);
  try { await api('/api/upload?dir=' + encodeURIComponent(Files.path), fd, { timeout: 30 * 60000 }); toast('Hochgeladen ✅'); Files.load(Files.path); }
  catch (er) { toast(er.message, true); }
  e.target.value = '';
};

/* ---------- System ---------- */
const loadSys = act(async () => {
  const i = await api('/api/info');
  const pct = (u, t) => Math.round(u / t * 100);
  let h = `<div class="stat"><div class="k">CPU</div><div class="v">${Math.round(i.cpu)} %</div><div class="bar"><i style="width:${i.cpu}%"></i></div></div>
    <div class="stat"><div class="k">Arbeitsspeicher</div><div class="v">${fmtB(i.ram.used)} / ${fmtB(i.ram.total)}</div><div class="bar"><i style="width:${pct(i.ram.used, i.ram.total)}%"></i></div></div>`;
  i.disks.forEach(d => h += `<div class="stat"><div class="k">Laufwerk ${esc(d.mount)}</div><div class="v">${fmtB(d.total - d.used)} frei</div><div class="bar"><i style="width:${pct(d.used, d.total)}%"></i></div></div>`);
  if (i.battery) h += `<div class="stat"><div class="k">Akku</div><div class="v">${Math.round(i.battery.percent)} % ${i.battery.plugged ? '⚡' : ''}</div><div class="bar"><i style="width:${i.battery.percent}%"></i></div></div>`;
  h += `<div class="stat"><div class="k">Läuft seit</div><div class="v">${fmtUp(i.uptime)}</div></div><div class="stat"><div class="k">${esc(i.os)}</div><div class="v" style="font-size:14px">${esc(i.host)}<br>${esc(i.ip)}</div></div>`;
  $('#sysInfo').innerHTML = h;
});
let procs = [];
const loadProcs = act(async () => { procs = await api('/api/processes'); renderProcs(); });
function renderProcs() {
  const f = $('#procFilter').value.toLowerCase();
  $('#procList').innerHTML = procs.filter(p => !f || (p.name || '').toLowerCase().includes(f)).slice(0, 80).map(p =>
    `<div class="item"><div class="tx"><div class="t1">${esc(p.name)}</div><div class="t2">PID ${p.pid} · ${fmtB(p.mem)}</div></div><div class="acts"><button data-kill="${p.pid}" data-n="${esc(p.name)}">Beenden</button></div></div>`).join('');
  $$('[data-kill]').forEach(b => b.onclick = async () => { if (await guard(`${b.dataset.n} beenden?`, 'Beenden')) act(async () => { await api('/api/kill', { pid: +b.dataset.kill }); setTimeout(loadProcs, 500); }, 'Beendet')(); });
}
$('#procFilter').oninput = renderProcs;
$('#procRefresh').onclick = loadProcs;
const hist = JSON.parse(localStorage.hist || '[]'); let hi = -1;
let termOkUntil = 0;  // Terminal: einmal bestätigen, dann 5 Minuten frei
async function runCmd(cmd) {
  const out = $('#termOut');
  if (Date.now() > termOkUntil) {
    if (!(await guard('Terminal-Befehle am PC ausführen?'))) return;
    termOkUntil = Date.now() + 5 * 60e3;
  }
  out.textContent += `\nPS> ${cmd}\n`; out.scrollTop = 1e9;
  try {
    const r = await api('/api/shell', { cmd, timeout: 120 }, { timeout: 125000 });
    out.textContent += (r.output ? r.output + '\n' : '') ; out.dataset.cwd = r.cwd;
    $('#termIn').placeholder = r.cwd + '>';
  } catch (e) { out.textContent += '[Fehler] ' + e.message + '\n'; }
  out.scrollTop = 1e9;
}
$('#termRun').onclick = () => { const c = $('#termIn').value.trim(); if (!c) return; hist.unshift(c); localStorage.hist = JSON.stringify(hist.slice(0, 50)); hi = -1; $('#termIn').value = ''; runCmd(c); };
$('#termIn').onkeydown = e => {
  if (e.key === 'Enter') $('#termRun').click();
  else if (e.key === 'ArrowUp' && hist[hi + 1]) { hi++; e.target.value = hist[hi]; }
  else if (e.key === 'ArrowDown') { hi = Math.max(-1, hi - 1); e.target.value = hist[hi] || ''; }
};

/* ---------- Bildschirm ---------- */
const Screen = {
  ws: null, mode: localStorage.mode || 'touch', zoom: 1, ox: 0, oy: 0, rw: 1920, rh: 1080, cur: [0.5, 0.5], hold: false,
  canvas: $('#screen'), ctx: $('#screen').getContext('2d'), devId: null,
  start() {
    const d = cur(); if (!d) { $('#sMsg').textContent = 'Kein Gerät gewählt'; return; }
    if (this.ws && this.devId === d.id && this.ws.readyState <= 1) return;
    this.stop(); this.devId = d.id;
    $('#sMsg').textContent = 'Verbinde mit ' + d.name + '…';
    const ws = new WebSocket(base(d).replace(/^http/, 'ws') + '/ws/screen?token=' + encodeURIComponent(d.token));
    ws.binaryType = 'blob'; this.ws = ws; this.busy = false;
    ws.onopen = () => { this.sendCfg(); this.loadMonitors(); };
    ws.onmessage = async ev => {
      if (typeof ev.data === 'string') {
        const m = JSON.parse(ev.data);
        if (m.cursor) { this.cur = m.cursor; this.rw = m.w; this.rh = m.h; this.place(); }
        if (m.warn) $('#sMsg').textContent = m.warn;
        return;
      }
      if (this.busy) return; this.busy = true;
      try {
        const bmp = await createImageBitmap(ev.data);
        const c = this.canvas;
        if (c.width !== bmp.width || c.height !== bmp.height) { c.width = bmp.width; c.height = bmp.height; this.layout(); }
        this.ctx.drawImage(bmp, 0, 0); bmp.close && bmp.close();
        $('#sMsg').textContent = '';
      } catch {}
      this.busy = false;
    };
    ws.onclose = ev => {
      if (this.ws !== ws) return;
      $('#sMsg').textContent = ev.code === 1006 || ev.code === 1000 ? 'Verbindung getrennt – tippe ↻' : 'Getrennt';
      if (view === 'screen') setTimeout(() => { if (this.ws === ws && view === 'screen') { this.ws = null; this.start(); } }, 3000);
    };
  },
  stop() { if (this.ws) { const w = this.ws; this.ws = null; try { w.close(); } catch {} } },
  send(o) { if (this.ws && this.ws.readyState === 1) this.ws.send(JSON.stringify(o)); },
  sendCfg() {
    const [w, q, fps] = $('#qualSel').value.split(',').map(Number);
    this.send({ t: 'cfg', w, q, fps, mon: +($('#monSel').value || 0) });
  },
  async loadMonitors() {
    try {
      const i = await api('/api/info');
      const sel = $('#monSel'), v = sel.value;
      sel.innerHTML = i.monitors.map((m, k) => `<option value="${k}">Bildschirm ${k + 1} (${m.width}×${m.height})</option>`).join('');
      if (v && +v < i.monitors.length) sel.value = v;
    } catch {}
  },
  // Größe & Position des Bildes im Stage
  layout() {
    const st = $('#stage'), c = this.canvas;
    if (!c.width) return;
    const fit = Math.min(st.clientWidth / c.width, st.clientHeight / c.height);
    this.base = fit;
    const s = fit * this.zoom, w = c.width * s, h = c.height * s;
    // Begrenzen
    if (w <= st.clientWidth) this.ox = (st.clientWidth - w) / 2; else this.ox = Math.min(0, Math.max(st.clientWidth - w, this.ox));
    if (h <= st.clientHeight) this.oy = (st.clientHeight - h) / 2; else this.oy = Math.min(0, Math.max(st.clientHeight - h, this.oy));
    c.style.transform = `translate(${this.ox}px,${this.oy}px) scale(${s})`;
    this.place();
  },
  place() {
    const c = this.canvas, s = (this.base || 1) * this.zoom;
    const cu = $('#cursor');
    cu.style.left = (this.ox + this.cur[0] * c.width * s) + 'px';
    cu.style.top = (this.oy + this.cur[1] * c.height * s) + 'px';
  },
  setZoom(z, cx, cy) {
    const st = $('#stage').getBoundingClientRect();
    cx = cx ?? st.width / 2; cy = cy ?? st.height / 2;
    const old = this.zoom; z = Math.max(1, Math.min(4, z));
    // Punkt unter dem Finger bleibt stehen
    this.ox = cx - (cx - this.ox) * z / old; this.oy = cy - (cy - this.oy) * z / old;
    this.zoom = z; $('#zoomRange').value = z; this.layout();
  },
  norm(t) {
    const r = this.canvas.getBoundingClientRect();
    return { x: Math.max(0, Math.min(1, (t.clientX - r.left) / r.width)), y: Math.max(0, Math.min(1, (t.clientY - r.top) / r.height)) };
  },
};
window.addEventListener('resize', () => Screen.layout());
$('#qualSel').onchange = () => Screen.sendCfg();
$('#monSel').onchange = () => Screen.sendCfg();
$('#zoomRange').oninput = e => Screen.setZoom(+e.target.value);
$('#sOptBtn').onclick = () => { $('#sOpts').classList.toggle('hidden'); setTimeout(() => Screen.layout(), 50); };
$('#keysBtn').onclick = () => { $('#keysPanel').classList.toggle('hidden'); $('#keysBtn').classList.toggle('on'); setTimeout(() => Screen.layout(), 50); };
$('#fsBtn').onclick = () => {
  document.body.classList.toggle('fs');
  if (document.body.classList.contains('fs')) document.documentElement.requestFullscreen?.().catch(() => {});
  else document.exitFullscreen?.().catch(() => {});
  setTimeout(() => Screen.layout(), 300);
};
document.addEventListener('fullscreenchange', () => { if (!document.fullscreenElement) document.body.classList.remove('fs'); setTimeout(() => Screen.layout(), 200); });
function setMode(m) {
  Screen.mode = m; localStorage.mode = m;
  $$('#modeSeg button').forEach(b => b.classList.toggle('on', b.dataset.m === m));
  $('#padBtns').classList.toggle('hidden', m !== 'pad');
  setTimeout(() => Screen.layout(), 50);
}
$$('#modeSeg button').forEach(b => b.onclick = () => setMode(b.dataset.m));
setMode(Screen.mode);
$$('[data-pad]').forEach(b => b.onclick = () => {
  const a = b.dataset.pad;
  if (a === 'hold') { Screen.hold = !Screen.hold; b.classList.toggle('on', Screen.hold); Screen.send({ t: Screen.hold ? 'down' : 'up', b: 'left' }); }
  else Screen.send({ t: 'click', b: a });
});

// Sondertasten
const KEYS = [
  ['Esc', 'esc'], ['Tab', 'tab'], ['⏎', 'enter'], ['⌫', 'backspace'], ['Entf', 'delete'], ['Win', 'win'],
  ['←', 'left'], ['↑', 'up'], ['↓', 'down'], ['→', 'right'], ['Pos1', 'home'], ['Ende', 'end'], ['Bild↑', 'pageup'], ['Bild↓', 'pagedown'],
  ['Strg+C', 'ctrl+c'], ['Strg+V', 'ctrl+v'], ['Strg+X', 'ctrl+x'], ['Strg+Z', 'ctrl+z'], ['Strg+A', 'ctrl+a'], ['Strg+S', 'ctrl+s'], ['Strg+F', 'ctrl+f'],
  ['Alt+Tab', 'alt+tab'], ['Alt+F4', 'alt+f4'], ['Win+D', 'win+d'], ['Win+E', 'win+e'], ['Win+R', 'win+r'], ['Win+Tab', 'win+tab'], ['Strg+Shift+Esc', 'ctrl+shift+esc'],
  ['F5', 'f5'], ['F11', 'f11'], ['Druck', 'printscreen'], ['Strg+W', 'ctrl+w'], ['Strg+T', 'ctrl+t'], ['Strg+⇧+T', 'ctrl+shift+t'], ['Kombi…', '?'],
];
$('#keysPanel').innerHTML = KEYS.map(([l, k]) => `<button data-k="${k}">${l}</button>`).join('');
$$('#keysPanel [data-k]').forEach(b => b.onclick = async () => {
  let k = b.dataset.k;
  if (k === '?') { k = await ask('Tastenkombination', 'ctrl+shift+n', 'z. B. ctrl+alt+t, win+shift+s'); if (!k) return; }
  Screen.send({ t: 'key', keys: k.toLowerCase().split('+').map(s => s.trim()) });
});

// Handy-Tastatur
const kb = $('#kbInput'); let kbPrev = '';
const KB_SEED = '  ';
function kbReset() { kb.value = KB_SEED; kbPrev = KB_SEED; try { kb.setSelectionRange(2, 2); } catch {} }
$('#kbBtn').onclick = () => {
  if (document.activeElement === kb) { kb.blur(); $('#kbBtn').classList.remove('on'); }
  else { kbReset(); kb.focus(); $('#kbBtn').classList.add('on'); }
};
kb.addEventListener('blur', () => $('#kbBtn').classList.remove('on'));
kb.addEventListener('input', () => {
  const v = kb.value;
  let i = 0; while (i < v.length && i < kbPrev.length && v[i] === kbPrev[i]) i++;
  const del = kbPrev.length - i, add = v.slice(i);
  if (del > 0) Screen.send({ t: 'key', keys: ['backspace'], times: del });
  if (add) {
    const parts = add.split('\n');
    parts.forEach((p, k) => { if (p) Screen.send({ t: 'text', s: p }); if (k < parts.length - 1) Screen.send({ t: 'key', keys: ['enter'] }); });
  }
  kbPrev = v;
  if (v.length < 2 || v.length > 200 || add.includes('\n')) kbReset();
});
kb.addEventListener('keydown', e => {
  // Falls die Tastatur echte Tasten meldet (z. B. Bluetooth-Tastatur)
  const map = { Enter: 'enter', Tab: 'tab', Escape: 'esc', ArrowLeft: 'left', ArrowRight: 'right', ArrowUp: 'up', ArrowDown: 'down' };
  if (map[e.key]) { e.preventDefault(); Screen.send({ t: 'key', keys: [map[e.key]] }); }
  else if (e.key === 'Backspace' && kb.value.length <= 2) { e.preventDefault(); Screen.send({ t: 'key', keys: ['backspace'] }); }
});

// Touch-Steuerung
(() => {
  const st = $('#stage');
  let t1 = null, moved = false, dragging = false, longT = null, longDone = false, startT = 0;
  let pinch = null, twoMoved = false, twoStart = 0, lastPad = null, scrollAcc = 0, raf = null, pendingMove = null;
  const flushMove = () => { raf = null; if (pendingMove) { Screen.send(pendingMove); pendingMove = null; } };
  const queue = o => {
    if (o.t === 'rel' && pendingMove && pendingMove.t === 'rel') { pendingMove.dx += o.dx; pendingMove.dy += o.dy; }
    else { if (pendingMove && pendingMove.t !== o.t) Screen.send(pendingMove); pendingMove = o; }
    if (!raf) raf = requestAnimationFrame(flushMove);
  };
  const flushNow = () => { if (raf) cancelAnimationFrame(raf); flushMove(); };
  const mid = (a, b) => ({ x: (a.clientX + b.clientX) / 2, y: (a.clientY + b.clientY) / 2 });
  const dist = (a, b) => Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY);

  st.addEventListener('touchstart', e => {
    e.preventDefault();
    if (e.touches.length === 1) {
      const t = e.touches[0];
      t1 = { x: t.clientX, y: t.clientY, sx: t.clientX, sy: t.clientY }; moved = false; dragging = false; longDone = false; startT = Date.now();
      clearTimeout(longT);
      if (Screen.mode === 'touch') {
        const p = Screen.norm(t);
        longT = setTimeout(() => { if (!moved) { longDone = true; Screen.send({ t: 'click', b: 'right', ...p }); navigator.vibrate?.(30); } }, 550);
      }
    } else if (e.touches.length === 2) {
      clearTimeout(longT);
      if (dragging) { flushNow(); Screen.send({ t: 'up', b: 'left' }); dragging = false; }
      t1 = null;
      const [a, b] = e.touches;
      pinch = { d: dist(a, b), z: Screen.zoom, m: mid(a, b) }; twoMoved = false; twoStart = Date.now(); scrollAcc = 0;
    }
  }, { passive: false });

  st.addEventListener('touchmove', e => {
    e.preventDefault();
    if (e.touches.length === 1 && t1) {
      const t = e.touches[0];
      const dx = t.clientX - t1.x, dy = t.clientY - t1.y;
      if (!moved && Math.hypot(t.clientX - t1.sx, t.clientY - t1.sy) > 8) { moved = true; clearTimeout(longT); }
      if (!moved) return;
      if (Screen.mode === 'touch') {
        const p = Screen.norm(t);
        if (!dragging && !longDone) { Screen.send({ t: 'down', b: 'left', ...Screen.norm({ clientX: t1.sx, clientY: t1.sy }) }); dragging = true; }
        if (dragging) queue({ t: 'move', ...p });
      } else {
        const r = Screen.canvas.getBoundingClientRect();
        const k = Screen.rw / r.width * (Screen.zoom > 1 ? 1 : 1.4);
        const speed = Math.hypot(dx, dy); const acc = speed > 12 ? 1.8 : 1;
        queue({ t: 'rel', dx: Math.round(dx * k * acc), dy: Math.round(dy * k * acc) });
      }
      t1.x = t.clientX; t1.y = t.clientY;
    } else if (e.touches.length === 2 && pinch) {
      const [a, b] = e.touches;
      const d = dist(a, b), m = mid(a, b);
      const r = $('#stage').getBoundingClientRect();
      const dz = d / pinch.d;
      if (Math.abs(dz - 1) > 0.08 || Screen.zoom > 1 && Screen.mode === 'touch') {
        twoMoved = true;
        if (Math.abs(dz - 1) > 0.08) Screen.setZoom(pinch.z * dz, m.x - r.left, m.y - r.top);
        Screen.ox += m.x - pinch.m.x; Screen.oy += m.y - pinch.m.y; Screen.layout();
      } else {
        // Zwei Finger schieben = Scrollen am PC
        const dy = m.y - pinch.m.y, dx = m.x - pinch.m.x;
        if (Math.abs(dy) + Math.abs(dx) > 1) twoMoved = true;
        scrollAcc += dy;
        if (Math.abs(scrollAcc) > 6) { Screen.send({ t: 'scroll', dy: Math.round(scrollAcc * 6) }); scrollAcc = 0; }
      }
      pinch.m = m;
    }
  }, { passive: false });

  st.addEventListener('touchend', e => {
    e.preventDefault();
    clearTimeout(longT);
    if (pinch && e.touches.length < 2) {
      if (!twoMoved && Date.now() - twoStart < 300) Screen.send({ t: 'click', b: 'right' }); // Zwei-Finger-Tipp
      pinch = null; t1 = null; return;
    }
    if (!t1 || e.touches.length) return;
    flushNow();
    const t = e.changedTouches[0];
    if (Screen.mode === 'touch') {
      if (dragging) Screen.send({ t: 'up', b: 'left', ...Screen.norm(t) });
      else if (!longDone && !moved) Screen.send({ t: 'click', b: 'left', ...Screen.norm(t) });
    } else if (!moved && Date.now() - startT < 250) Screen.send({ t: 'click', b: 'left' });
    t1 = null; dragging = false;
  }, { passive: false });

  // Maus am Handy/Tablet (z. B. Desktop-Modus) bzw. zum Testen am PC
  st.addEventListener('mousedown', e => { if (Screen.mode === 'touch') Screen.send({ t: 'down', b: ['left', 'middle', 'right'][e.button], ...Screen.norm(e) }); });
  st.addEventListener('mouseup', e => { if (Screen.mode === 'touch') Screen.send({ t: 'up', b: ['left', 'middle', 'right'][e.button], ...Screen.norm(e) }); });
  st.addEventListener('mousemove', e => { if (Screen.mode === 'touch' && e.buttons) queue({ t: 'move', ...Screen.norm(e) }); });
  st.addEventListener('wheel', e => { e.preventDefault(); Screen.send({ t: 'scroll', dy: Math.round(-e.deltaY) }); }, { passive: false });
  st.addEventListener('contextmenu', e => e.preventDefault());
})();

/* ---------- Leistung & Lüfter ---------- */
function showPerf(p) {
  if (!p || p.max_cpu == null) return;
  $('#perfRange').value = p.max_cpu; $('#perfVal').textContent = p.max_cpu + ' %';
  $$('#coolSeg button').forEach(b => b.classList.toggle('on', +b.dataset.c === p.cooling));
  const mode = p.max_cpu <= 60 ? 'leise' : p.max_cpu < 100 ? 'kuehl' : 'max';
  $$('[data-perf]').forEach(b => b.classList.toggle('on', b.dataset.perf === mode));
}
const loadPerf = async () => { try { showPerf(await api('/api/perf')); } catch {} };
const setPerf = (body, msg) => act(async () => showPerf(await api('/api/perf', body)), msg)();
$$('[data-perf]').forEach(b => b.onclick = () => setPerf({ mode: b.dataset.perf }, b.querySelector('span').innerText.split('\n')[0] + ' aktiviert'));
$('#perfRange').oninput = e => $('#perfVal').textContent = e.target.value + ' %';
$('#perfRange').onchange = e => setPerf({ max_cpu: +e.target.value }, 'Max. CPU: ' + e.target.value + ' %');
$$('#coolSeg button').forEach(b => b.onclick = () => setPerf({ max_cpu: +$('#perfRange').value, cooling: +b.dataset.c }, 'Kühlung umgestellt'));

/* ---------- PC spricht ---------- */
const say = (text, dev) => act(() => api('/api/say', { text }, { dev }), 'PC spricht: ' + text)();
$('#sayBtn').onclick = () => { const t = $('#sayIn').value.trim(); if (t) say(t); };

/* ---------- Kamera ---------- */
const Cam = {
  ws: null, url: null,
  async loadList() {
    try {
      const r = await api('/api/cameras', undefined, { timeout: 15000 });
      if (r.error) { $('#camMsg').textContent = r.error; return; }
      const v = $('#camSel').value;
      $('#camSel').innerHTML = r.cameras.length ? r.cameras.map((c, i) => `<option value="${c}">Kamera ${i + 1}</option>`).join('') : '<option value="0">Keine Kamera gefunden</option>';
      if (r.cameras.includes(+v)) $('#camSel').value = v;
    } catch {}
  },
  start() {
    const d = cur(); if (!d) return;
    this.stop();
    $('#camMsg').textContent = 'Kamera startet…'; $('#camToggle').textContent = '■ Stopp';
    const ws = new WebSocket(base(d).replace(/^http/, 'ws') + `/ws/camera?cam=${$('#camSel').value}&token=${encodeURIComponent(d.token)}`);
    ws.binaryType = 'blob'; this.ws = ws;
    ws.onmessage = ev => {
      if (typeof ev.data === 'string') { const m = JSON.parse(ev.data); if (m.warn) $('#camMsg').textContent = m.warn; return; }
      const u = URL.createObjectURL(ev.data); const old = this.url; this.url = u;
      $('#camImg').src = u; $('#camMsg').textContent = '';
      if (old) setTimeout(() => URL.revokeObjectURL(old), 500);
    };
    ws.onclose = () => { if (this.ws === ws) { this.ws = null; $('#camToggle').textContent = '▶ Start'; if (!$('#camMsg').textContent) $('#camMsg').textContent = 'Kamera aus'; } };
  },
  stop() { if (this.ws) { const w = this.ws; this.ws = null; w.close(); } $('#camToggle').textContent = '▶ Start'; },
};
$('#camToggle').onclick = () => Cam.ws ? (Cam.stop(), $('#camMsg').textContent = 'Kamera aus') : Cam.start();
$('#camSel').onchange = () => { if (Cam.ws) Cam.start(); };
$('#camSnap').onclick = () => {
  if (!Cam.url) return toast('Erst die Kamera starten', true);
  if (NATIVE) { const c = document.createElement('canvas'), im = $('#camImg'); c.width = im.naturalWidth; c.height = im.naturalHeight; c.getContext('2d').drawImage(im, 0, 0);
    NATIVE.saveImage(c.toDataURL('image/jpeg', 0.92).split(',')[1], 'PC-Kamera-' + Date.now() + '.jpg'); return toast('Foto in der Galerie gespeichert'); }
  const a = document.createElement('a'); a.href = Cam.url; a.download = 'PC-Kamera-' + new Date().toISOString().slice(0, 19).replace(/:/g, '-') + '.jpg';
  document.body.appendChild(a); a.click(); a.remove(); toast('Foto gespeichert');
};
$('#camFull').onclick = () => $('#camBox').requestFullscreen?.().catch(() => {});
$('#phonePhoto').onclick = () => $('#photoIn').click();
$('#photoIn').onchange = async e => {
  const files = [...e.target.files]; if (!files.length) return;
  const fd = new FormData(); files.forEach(f => fd.append('file', f, f.name || ('Foto-' + Date.now() + '.jpg')));
  toast('Sende an PC…');
  try { await api('/api/upload?dir=' + encodeURIComponent('~/Pictures/PC Remote'), fd, { timeout: 10 * 60000 }); toast('Foto ist am PC ✅'); }
  catch (er) { toast(er.message, true); }
  e.target.value = '';
};

/* ---------- Sprachbefehle ---------- */
const SITES = { youtube: 'https://youtube.com', google: 'https://google.com', netflix: 'https://netflix.com', amazon: 'https://amazon.de',
  'prime video': 'https://primevideo.com', twitch: 'https://twitch.tv', facebook: 'https://facebook.com', instagram: 'https://instagram.com',
  whatsapp: 'https://web.whatsapp.com', gmail: 'https://mail.google.com', 'chat gpt': 'https://chatgpt.com', chatgpt: 'https://chatgpt.com', claude: 'https://claude.ai' };
const PROGS = { explorer: 'explorer', 'datei explorer': 'explorer', dateien: 'explorer', editor: 'notepad', notepad: 'notepad', rechner: 'calc',
  taschenrechner: 'calc', einstellungen: 'ms-settings:', 'task manager': 'taskmgr', taskmanager: 'taskmgr', paint: 'mspaint', spotify: 'spotify:',
  steam: 'steam://open/main', discord: 'discord://', chrome: 'chrome', edge: 'msedge', firefox: 'firefox', word: 'winword', excel: 'excel',
  powerpoint: 'powerpnt', outlook: 'outlook', terminal: 'wt', 'eingabeaufforderung': 'cmd', kamera: 'microsoft.windows.camera:' };
async function voiceCommand(raw) {
  let t = raw.trim(); if (!t) return;
  let low = t.toLowerCase().replace(/[.!?]$/, '');
  // Zielgerät: Name eines Geräts oder "pc"/"laptop" im Satz
  let dev = cur();
  for (const d of devs()) {
    const n = d.name.toLowerCase();
    if (low.includes(n) || (low.match(/\blaptop\b/) && /laptop|notebook|book/i.test(n)) || (low.match(/\b(pc|rechner|computer)\b/) && !/laptop|notebook|book/i.test(n))) { dev = d; break; }
  }
  const strip = s => s.replace(new RegExp('\\b(am|auf dem|beim|den|dem|der|die|das|bitte|mal)\\b|\\b(pc|laptop|computer|rechner)\\b|' + devs().map(d => d.name.toLowerCase().replace(/[^\w ]/g, '')).filter(Boolean).join('|'), 'g'), ' ').replace(/\s+/g, ' ').trim();
  const has = re => re.test(low);
  const keys = (k, n = 1) => act(() => api('/api/keys', { keys: k, times: n }, { dev }), '✓ ' + raw)();
  let m;
  if ((m = t.match(/^(sag|sage|sprich|vorlesen)\s+(.+)/i))) return say(m[2], dev);
  if ((m = t.match(/^(schreib|schreibe|tippe|tipp)\s+(.+)/i))) return act(() => api('/api/clipboard', { text: m[2] }, { dev }).then(() => api('/api/keys', { keys: ['ctrl', 'v'] }, { dev })), 'Geschrieben')();
  if ((m = low.match(/^(suche?|google|such)\s+(nach\s+)?(.+)/))) return act(() => api('/api/open', { target: 'https://www.google.com/search?q=' + encodeURIComponent(m[3]) }, { dev }), 'Suche: ' + m[3])();
  if (has(/bildschirm aus|monitor aus/)) return act(() => api('/api/power', { action: 'monitor_off' }, { dev }), 'Bildschirm aus')();
  if (has(/stumm|ton aus|ton an/)) return keys(['volumemute']);
  if (has(/^(leise|lüfter leise|ruhig|lüfter aus|lüfter runter)/)) return setPerf({ mode: 'leise' }, 'Leise-Modus');
  if (has(/kühl|turbo aus/)) return setPerf({ mode: 'kuehl' }, 'Kühl-Modus');
  if (has(/volle leistung|vollgas|turbo|lüfter (an|hoch|mehr)|maximal/)) return setPerf({ mode: 'max' }, 'Volle Leistung');
  if (has(/einschalten|anschalten|aufwecken|starte? (den )?(pc|laptop|computer)$|mach.*\ban\b/)) return wake(dev.id);
  if (has(/neu ?start/)) { if (await guard(`${dev.name} neu starten?`, 'Neustart')) act(() => api('/api/power', { action: 'restart' }, { dev }), 'Neustart')(); return; }
  if (has(/herunterfahren|ausschalten|abschalten|\baus\b|ausmachen/)) {
    if ((m = low.match(/in (\d+) ?min/))) return act(() => api('/api/power', { action: 'shutdown', delay: +m[1] * 60 }, { dev }), `Aus in ${m[1]} Min.`)();
    if (await guard(`${dev.name} ausschalten?`, 'Ausschalten')) act(() => api('/api/power', { action: 'shutdown' }, { dev }), 'Fährt herunter')(); return;
  }
  if (has(/sperr/)) return act(() => api('/api/power', { action: 'lock' }, { dev }), 'Gesperrt')();
  if (has(/schlaf|energie ?spar|standby/)) return act(() => api('/api/power', { action: 'sleep' }, { dev }), 'Schlafen')();
  if (has(/viel lauter/)) return keys(['volumeup'], 15);
  if (has(/lauter/)) return keys(['volumeup'], 5);
  if (has(/viel leiser/)) return keys(['volumedown'], 15);
  if (has(/leiser/)) return keys(['volumedown'], 5);
  if (has(/^(pause|stopp?|play|abspielen|weiter ?spielen|fortsetzen)$/)) return keys(['playpause']);
  if (has(/nächste|nächstes|skip/)) return keys(['nexttrack']);
  if (has(/vorherige|vorheriges|zurück/)) return keys(['prevtrack']);
  if (has(/screenshot|bildschirmfoto/)) return keys(['win', 'printscreen']);
  if (has(/desktop|alles minimieren/)) return keys(['win', 'd']);
  if (has(/fenster schließen|schließe? (das )?fenster/)) return keys(['alt', 'f4']);
  if ((m = low.match(/^(öffne|starte|start|öffnen|zeig|zeige|geh auf|gehe zu)\s+(.+)/))) {
    const name = strip(m[2]).replace(/^(mir )/, '');
    const target = SITES[name] || PROGS[name] || (/\.\w{2,}$/.test(name) ? 'https://' + name.replace(/\s/g, '') : name);
    return act(() => api('/api/open', { target }, { dev }), 'Öffne ' + name)();
  }
  toast('Nicht verstanden: „' + raw + '“', true);
}
const Voice = {
  rec: null,
  open() {
    $('#voiceOv').classList.remove('hidden'); $('#voiceIn').value = '';
    if (I18N.lang !== 'de') toast('Sprachbefehle verstehen vorerst nur Deutsch');
    if (NATIVE && NATIVE.hasSpeech()) {
      $('#voiceTxt').textContent = 'Ich höre zu…';
      window.nativeSpeech = (txt, final, err) => {
        if (err) return this.fallback();
        $('#voiceTxt').textContent = '„' + txt + '“'; $('#voiceIn').value = txt;
        if (final) { this.close(); voiceCommand(txt); }
      };
      NATIVE.listen(); return;
    }
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) return this.fallback();
    $('#voiceTxt').textContent = 'Ich höre zu…';
    try {
      const r = new SR(); this.rec = r; r.lang = 'de-DE'; r.interimResults = true; r.maxAlternatives = 1;
      r.onresult = e => { const txt = [...e.results].map(x => x[0].transcript).join(''); $('#voiceTxt').textContent = '„' + txt + '“'; $('#voiceIn').value = txt;
        if (e.results[e.results.length - 1].isFinal) { this.close(); voiceCommand(txt); } };
      r.onerror = e => { if (e.error === 'not-allowed' || e.error === 'service-not-allowed') this.fallback(); else if (e.error === 'no-speech') $('#voiceTxt').textContent = 'Nichts gehört – nochmal oder tippen'; };
      r.start();
    } catch { this.fallback(); }
  },
  fallback() {
    $('#voiceTxt').innerHTML = 'Tippe unten ins Feld und nutze das <b>🎤 der Handy-Tastatur</b>';
    setTimeout(() => $('#voiceIn').focus(), 100);
  },
  close() { if (NATIVE && NATIVE.hasSpeech()) NATIVE.stopListening(); try { this.rec && this.rec.abort(); } catch {} this.rec = null; $('#voiceOv').classList.add('hidden'); },
};
$('#langBtn').onclick = () => I18N.pick();
$('#micBtn').onclick = () => Voice.open();
$('#voiceBig').onclick = () => Voice.open();
$('#voiceNo').onclick = () => Voice.close();
$('#voiceOk').onclick = () => { const v = $('#voiceIn').value; Voice.close(); voiceCommand(v); };
$('#voiceIn').onkeydown = e => { if (e.key === 'Enter') $('#voiceOk').click(); };

/* ---------- Schalter (Lichtschalter) ---------- */
async function loadToggles() {
  const box = $('#toggles');
  try {
    const r = await api('/api/toggles', undefined, { timeout: 30000 });
    $('#tgAdmin').textContent = r.admin ? '🛡 volle Rechte' : '';
    box.innerHTML = r.items.map(t => `<div class="tgl" data-tg="${t.id}"><span class="ti">${t.icon}</span><div class="tx"><div class="t1">${esc(t.name)}</div><div class="t2">${esc(t.note)}</div></div>
      <label class="sw"><input type="checkbox" ${t.on ? 'checked' : ''}><i></i></label></div>`).join('') || '<p class="hint">Keine Schalter verfügbar</p>';
    box.querySelectorAll('[data-tg]').forEach(el => {
      const cb = el.querySelector('input');
      cb.onchange = async () => {
        const id = el.dataset.tg, on = cb.checked; let minutes = 0;
        if (id === 'wlan' && !on) {
          const ch = await choose('WLAN ausschalten? Das Handy verliert dann die Verbindung (außer das Gerät hängt am LAN-Kabel).', [
            ['⏱ Für 5 Minuten aus (danach automatisch wieder an)', 5], ['⏱ Für 30 Minuten aus', 30], ['⛔ Dauerhaft aus', -1]]);
          if (!ch) { cb.checked = true; return; }
          minutes = ch > 0 ? ch : 0;
        }
        el.classList.add('busy');
        try { await api('/api/toggles', { id, on, minutes }, { timeout: 30000 }); toast(`${el.querySelector('.t1').textContent}: ${on ? 'AN' : 'AUS'}`); }
        catch (e) { cb.checked = !on; toast(e.message, true); }
        el.classList.remove('busy');
        if (id === 'ton') loadVolume();
      };
    });
  } catch (e) { box.innerHTML = `<p class="hint">${esc(e.message)}</p>`; }
}
$('#tgRefresh').onclick = loadToggles;
async function loadVolume() { try { const v = await api('/api/volume'); $('#volRange').value = v.level; $('#volVal').textContent = v.muted ? '🔇' : v.level + ' %'; } catch {} }
let volT; $('#volRange').oninput = e => { $('#volVal').textContent = e.target.value + ' %'; clearTimeout(volT); volT = setTimeout(() => api('/api/volume', { level: +e.target.value }).catch(er => toast(er.message, true)), 150); };

/* ---------- Ton: Mithören & Sprechen ---------- */
const Audio_ = {
  ctx: null, lws: null, tws: null, next: 0, stream: null, node: null,
  ac() { if (!this.ctx) this.ctx = new (window.AudioContext || window.webkitAudioContext)(); this.ctx.resume(); return this.ctx; },
  listen(on) {
    if (this.lws) { const w = this.lws; this.lws = null; w.close(); }
    if (!on) return;
    const d = cur(), ctx = this.ac();
    const ws = new WebSocket(base(d).replace(/^http/, 'ws') + '/ws/listen?token=' + encodeURIComponent(d.token));
    ws.binaryType = 'arraybuffer'; this.lws = ws; this.next = 0;
    ws.onmessage = ev => {
      if (typeof ev.data === 'string') { const m = JSON.parse(ev.data); if (m.warn) toast(m.warn, true); return; }
      const i16 = new Int16Array(ev.data), buf = ctx.createBuffer(1, i16.length, 16000), ch = buf.getChannelData(0);
      for (let k = 0; k < i16.length; k++) ch[k] = i16[k] / 32768;
      const src = ctx.createBufferSource(); src.buffer = buf; src.connect(ctx.destination);
      if (this.next < ctx.currentTime + 0.05 || this.next > ctx.currentTime + 1) this.next = ctx.currentTime + 0.25;
      src.start(this.next); this.next += buf.duration;
    };
    ws.onclose = () => { if (this.lws === ws) { this.lws = null; $('#listenSw').checked = false; } };
  },
  async talk(on) {
    if (this.tws) { const w = this.tws; this.tws = null; w.close(); }
    if (this.node) { this.node.disconnect(); this.node = null; }
    if (this.stream) { this.stream.getTracks().forEach(t => t.stop()); this.stream = null; }
    if (!on) return;
    if (!navigator.mediaDevices?.getUserMedia) { $('#talkSw').checked = false; return toast('Live sprechen geht nur in der Android-App. Nutze „Sprachnachricht“.', true); }
    try { this.stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } }); }
    catch { $('#talkSw').checked = false; return toast('Kein Zugriff aufs Handy-Mikrofon', true); }
    const d = cur(), ctx = this.ac();
    const ws = new WebSocket(base(d).replace(/^http/, 'ws') + '/ws/talk?token=' + encodeURIComponent(d.token));
    ws.binaryType = 'arraybuffer'; this.tws = ws;
    const src = ctx.createMediaStreamSource(this.stream), node = ctx.createScriptProcessor(4096, 1, 1); this.node = node;
    const ratio = ctx.sampleRate / 16000;
    node.onaudioprocess = e => {
      if (ws.readyState !== 1) return;
      const inp = e.inputBuffer.getChannelData(0), n = Math.floor(inp.length / ratio), out = new Int16Array(n);
      for (let k = 0; k < n; k++) { const v = inp[Math.floor(k * ratio)]; out[k] = Math.max(-1, Math.min(1, v)) * 32767; }
      ws.send(out.buffer);
    };
    src.connect(node); node.connect(ctx.destination);
    ws.onclose = () => { if (this.tws === ws) this.talk(false).then(() => $('#talkSw').checked = false); };
    toast('Sprich jetzt – du bist am Gerät zu hören');
  },
  stopAll() { if (this.lws || this.tws) { this.listen(false); this.talk(false); $('#listenSw').checked = $('#talkSw').checked = false; } },
};
$('#listenSw').onchange = e => Audio_.listen(e.target.checked);
$('#talkSw').onchange = e => Audio_.talk(e.target.checked);
$('#voiceMsg').onclick = () => $('#voiceMsgIn').click();
$('#voiceMsgIn').onchange = async e => {
  const f = e.target.files[0]; if (!f) return;
  const fd = new FormData(); fd.append('file', f, f.name || ('Sprachnachricht-' + Date.now() + '.m4a'));
  try {
    const r = await api('/api/upload?dir=' + encodeURIComponent('~/Music/PC Remote'), fd, { timeout: 120000 });
    await api('/api/fileop', { op: 'open', path: r.paths[0] }); toast('Wird am Gerät abgespielt 🔊');
  } catch (er) { toast(er.message, true); }
  e.target.value = '';
};

/* ---------- Aktivität: was passiert gerade am PC? ---------- */
const APP_ICON = { 'chrome.exe': '🟡', 'msedge.exe': '🔷', 'firefox.exe': '🦊', 'opera.exe': '🔴', 'opera_gx.exe': '🔴', 'brave.exe': '🦁', 'vivaldi.exe': '🟥',
  'explorer.exe': '📁', 'code.exe': '💻', 'spotify.exe': '🎵', 'discord.exe': '💬', 'steam.exe': '🎮', 'steamwebhelper.exe': '🎮', 'winword.exe': '📘',
  'excel.exe': '📗', 'powerpnt.exe': '📙', 'outlook.exe': '📧', 'olk.exe': '📧', 'notepad.exe': '📝', 'whatsapp.exe': '💬', 'telegram.exe': '✈️',
  'vlc.exe': '🎬', 'obs64.exe': '🔴', 'taskmgr.exe': '📊', 'lockapp.exe': '🔒', '__idle__': '💤', 'claude.exe': '✳️', 'teams.exe': '👥', 'ms-teams.exe': '👥' };
const icon = exe => APP_ICON[(exe || '').toLowerCase()] || '🪟';
const dur = s => s < 60 ? Math.max(1, Math.round(s)) + ' s' : s < 3600 ? Math.round(s / 60) + ' Min' : (s / 3600).toFixed(1).replace('.', ',') + ' Std';
const Act = {
  t: null, thumbUrl: null,
  toggle(on) { clearInterval(this.t); this.t = null; if (on) { this.load(); this.t = setInterval(() => !document.hidden && this.load(), 4000); } },
  async load() {
    try {
      const a = await api('/api/activity', undefined, { timeout: 15000 });
      this.render(a);
    } catch (e) { $('#nowApp').textContent = e.message; $('#nowTitle').textContent = ''; }
    this.thumb();
  },
  async thumb() {
    try {
      const d = cur(); const r = await fetch(base(d) + '/api/thumb?w=720', { headers: { Authorization: 'Bearer ' + d.token } });
      if (!r.ok) return;
      const u = URL.createObjectURL(await r.blob()); const old = this.thumbUrl; this.thumbUrl = u; $('#thumb').src = u; if (old) setTimeout(() => URL.revokeObjectURL(old), 1000);
    } catch {}
  },
  render(a) {
    const st = $('#nowState');
    if (a.locked) { st.textContent = '🔒 Gesperrt'; st.className = 'pill lock'; }
    else if (a.idle > 300) { st.textContent = '💤 Inaktiv seit ' + dur(a.idle); st.className = 'pill idle'; }
    else { st.textContent = '🟢 Jemand ist aktiv'; st.className = 'pill ok'; }
    $('#nowIcon').textContent = icon(a.now.exe);
    $('#nowApp').textContent = a.now.app;
    $('#nowTitle').textContent = a.now.title || '';
    $('#nowSince').textContent = a.now.since ? 'seit ' + dur(a.now.since) : '';
    // Browser
    $('#brList').innerHTML = a.browsers.length ? a.browsers.map(b => b.windows.map(w => {
      const tabs = w.tabs.length ? w.tabs : [w.active_tab];
      return `<div class="br"><div class="bh">${icon(a.apps.find(x => x.name === b.name)?.exe)} ${esc(b.name)} <small class="mut">${tabs.length} Tab${tabs.length > 1 ? 's' : ''}${w.focused ? ' · im Vordergrund' : ''}</small></div>` +
        tabs.map(t => `<div class="tab ${t === w.active_tab ? 'on' : ''}"><span>${t === w.active_tab ? '▶ ' : ''}${esc(t)}</span></div>`).join('') + '</div>';
    }).join('')).join('') : '<p class="hint">Kein Browser geöffnet</p>';
    // Programme
    $('#appList').innerHTML = a.apps.map((p, i) => `<div class="item app"><span class="ic">${icon(p.exe)}</span><div class="tx">
        <div class="t1">${p.active ? '▶ ' : ''}${esc(p.name)} ${p.windows.length > 1 ? `<small class="mut">(${p.windows.length} Fenster)</small>` : ''}</div>
        <div class="t2">${esc(p.windows.map(w => w.title).filter(Boolean)[0] || '')}</div>
        <div class="t2">CPU ${p.cpu} % · RAM ${fmtB(p.mem)}</div></div>
        <div class="acts"><button data-ap="${i}" data-a="focus">↗</button><button data-ap="${i}" data-a="close">✕</button></div></div>`).join('') || '<p class="hint">Keine Programme mit Fenster</p>';
    $$('[data-ap]').forEach(b => b.onclick = async () => {
      const p = a.apps[b.dataset.ap];
      if (b.dataset.a === 'close' && !(await confirmBox(`${p.name} schließen?`, 'Schließen'))) return;
      act(async () => { for (const w of p.windows) await api('/api/windows', { id: w.id, action: b.dataset.a }); setTimeout(() => this.load(), 600); }, b.dataset.a === 'close' ? 'Geschlossen' : 'In den Vordergrund geholt')();
    });
    // Verlauf
    $('#histList').innerHTML = a.history.map(h => `<div class="hist"><span class="tm">${new Date(h.start * 1000).toLocaleTimeString('de', { hour: '2-digit', minute: '2-digit' })}</span>
      <span>${icon(h.exe)}</span><div class="tx"><div class="t1">${esc(h.app)}${h.now ? ' <small style="color:var(--ok)">● jetzt</small>' : ''}</div><div class="t2">${esc(h.title)}</div></div>
      <span class="du">${dur(h.end - h.start)}</span></div>`).join('') || '<p class="hint">Noch kein Verlauf (wird ab jetzt aufgezeichnet)</p>';
  },
};
$('#thumb').onclick = () => show('screen');

/* ---------- Updates ---------- */
const vt = v => String(v || '0').split('.').map(n => parseInt(n) || 0);
const newer = (a, b) => { a = vt(a); b = vt(b); for (let i = 0; i < 3; i++) if ((a[i] || 0) !== (b[i] || 0)) return (a[i] || 0) > (b[i] || 0); return false; };
// Neue Oberfläche automatisch vom eigenen PC übernehmen (kommt dort per signiertem Update an)
function autoUiUpdate() {
  if (!NATIVE || UI_VERSION.startsWith('__')) return;
  const cands = devs().filter(d => d.token && status[d.id]?.online && newer(status[d.id].version, UI_VERSION))
    .sort((a, b) => newer(status[a.id].version, status[b.id].version) ? -1 : 1);
  const d = cands[0]; if (!d) return repoUiUpdate(false);
  const v = status[d.id].version;
  if (sessionStorage['uiTried'] === v) return;
  sessionStorage['uiTried'] = v;
  const r = NATIVE.installUi(base(d) + '/webbundle.zip');
  if (r === 'ok') { localStorage.uiUpdated = v; location.reload(); }
}
// Oberfläche direkt von GitHub holen (ohne PC). Die App prüft die digitale Signatur selbst.
window.onUiUpdate = (state, v, msg) => {
  const manual = window._uiManual; window._uiManual = false;
  if (state === 'ok') { localStorage.uiUpdated = v; location.reload(); }
  else if (manual) toast(state === 'current' ? 'Oberfläche ist aktuell ✓' : (msg || 'Fehler'), state === 'error');
  else if (state === 'error') console.warn('UI-Update:', msg);
};
function repoUiUpdate(manual) {
  if (!NATIVE || !NATIVE.startUiUpdate || UI_VERSION.startsWith('__')) return;
  if (!manual && Date.now() - (+localStorage.uiChecked || 0) < 6 * 3600e3) return;
  localStorage.uiChecked = Date.now(); window._uiManual = !!manual;
  NATIVE.startUiUpdate(REPO, UI_VERSION);
}
function appUpdateInfo() { try { return NATIVE ? JSON.parse(NATIVE.checkAppUpdate(REPO)) : null; } catch { return null; } }
async function autoAppUpdateCheck() {
  if (!NATIVE) return;
  if (Date.now() - (+localStorage.appUpdChecked || 0) < 6 * 3600e3) return;
  localStorage.appUpdChecked = Date.now();
  await new Promise(r => setTimeout(r, 1500));
  const u = appUpdateInfo();
  if (u && !u.error && u.latest > u.current && localStorage.appUpdSkip !== String(u.latest)) {
    $('#updBadge').textContent = '●';
    if (await confirmBox(`App-Update ${u.name} ist da.\n${u.notes || ''}\n\nJetzt installieren?`, 'Installieren', false)) NATIVE.installAppUpdate(u.url);
    else localStorage.appUpdSkip = String(u.latest);
  }
}
async function showUpdates() {
  const app = NATIVE ? JSON.parse(NATIVE.appVersion()) : null;
  let h = `<h3>🔄 Updates</h3><div class="item"><span class="ic">📱</span><div class="tx"><div class="t1">Handy-App ${esc(app ? app.name : 'Browser')}</div><div class="t2">Oberfläche ${esc(UI_VERSION)}</div></div>${NATIVE ? '<div class="acts"><button id="uApp">Prüfen</button></div>' : ''}</div>`;
  const rows = [];
  for (const d of devs().filter(x => x.token)) {
    try { const u = await api('/api/update', undefined, { dev: d, timeout: 6000 }); rows.push([d, u]); }
    catch (e) { rows.push([d, { error: e.message }]); }
  }
  h += rows.map(([d, u], i) => `<div class="item"><span class="ic">🖥</span><div class="tx"><div class="t1">${esc(d.name)} ${esc(u.version || '')}</div>
    <div class="t2">${u.error && !u.version ? esc(u.error) : u.available ? '⬆ Version ' + esc(u.latest) + ' verfügbar' : u.state === 'installing' ? 'Installiert gerade…' : '✓ aktuell' + (u.error ? ' (' + esc(u.error) + ')' : '')}</div>
    ${u.version ? `<label class="t2"><input type="checkbox" data-auto="${i}" ${u.auto ? 'checked' : ''} style="width:auto"> automatisch aktualisieren</label>` : ''}</div>
    ${u.version ? `<div class="acts"><button data-chk="${i}">Prüfen</button>${u.available ? `<button data-inst="${i}">Jetzt</button>` : ''}</div>` : ''}</div>`).join('');
  h += `<p class="hint" style="margin:4px">Updates kommen von GitHub und sind digital signiert (die App prüft das selbst). PCs aktualisieren sich automatisch (alle 6 Std.). Die App prüft ebenfalls regelmäßig – auch ohne PC.</p><button class="btn" onclick="closeSheet()">Schließen</button>`;
  sheet(h, box => {
    box.querySelector('#uApp') && (box.querySelector('#uApp').onclick = () => {
      const u = appUpdateInfo();
      if (!u || u.error) return toast(u ? u.error : 'Fehler', true);
      if (u.latest > u.current) { closeSheet(); NATIVE.installAppUpdate(u.url); } else { toast('App ist aktuell ✓'); repoUiUpdate(true); }
    });
    box.querySelectorAll('[data-auto]').forEach(c => c.onchange = act(() => api('/api/update', { auto: c.checked }, { dev: rows[c.dataset.auto][0] }), 'Gespeichert'));
    box.querySelectorAll('[data-chk]').forEach(b => b.onclick = act(async () => { await api('/api/update', { action: 'check' }, { dev: rows[b.dataset.chk][0], timeout: 30000 }); showUpdates(); }));
    box.querySelectorAll('[data-inst]').forEach(b => b.onclick = act(async () => {
      const d = rows[b.dataset.inst][0];
      await api('/api/update', { action: 'install' }, { dev: d, timeout: 60000 }); closeSheet();
      toast(d.name + ' aktualisiert sich und startet neu (ca. 1 Min.)');
      setTimeout(() => pingAll().then(autoUiUpdate), 45000);
    }));
  });
}
$('#updBtn').onclick = showUpdates;
if ($('#homeUpd')) $('#homeUpd').onclick = showUpdates;

/* ---------- Protokoll ---------- */
const tm = t => new Date(t * 1000).toLocaleString('de', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });
async function showAudit(dev = cur()) {
  try {
    const l = await api('/api/audit', undefined, { dev });
    sheet(`<h3>📜 Protokoll – ${esc(dev.name)}</h3><p class="hint" style="margin:0 0 6px">Wer hat wann was gemacht. Am PC: Startmenü → „PC Remote Protokoll“.</p>` +
      (l.length ? l.slice(0, 150).map(e => `<div class="item ${e.ok === false ? 'bad' : ''}"><div class="tx"><div class="t1">${esc(e.what)}${e.n > 1 ? ` <small>(${e.n}×)</small>` : ''}</div>
        <div class="t2">${tm(e.t)} · ${esc(e.who)}${e.detail ? ' · ' + esc(e.detail) : ''}</div></div></div>`).join('') : '<p class="hint">Noch keine Einträge.</p>') +
      `<button class="btn" onclick="closeSheet()">Schließen</button>`);
  } catch (e) { toast(e.message, true); }
}
$('#auditBtn').onclick = () => showAudit();

/* ---------- Selbsttest ---------- */
const ST_ICON = { ok: '✅', warnung: '⚠️', fehler: '❌', info: 'ℹ️' };
async function selfTest(dev = cur()) {
  if (!dev) return;
  sheet(`<h3>🩺 Selbsttest – ${esc(dev.name)}</h3><p class="hint">Prüfe alle Funktionen… (bis zu 1 Minute)</p>`);
  try {
    const r = await api('/api/selftest', undefined, { dev, timeout: 120000 });
    const app = NATIVE ? JSON.parse(NATIVE.appVersion()) : null;
    const text = r.text + `\n\nHandy: ${phoneName()} | App ${app ? app.name + ' (' + app.code + ')' : 'Browser'} | Oberfläche ${UI_VERSION} | Verbindung: ${status[dev.id]?.remote ? 'Tailscale' : 'Heimnetz'}`;
    const bad = r.results.filter(x => x.status === 'fehler').length, warn = r.results.filter(x => x.status === 'warnung').length;
    sheet(`<h3>🩺 Selbsttest – ${esc(dev.name)}</h3>
      <p class="hint" style="margin:0 0 6px">${bad ? `❌ ${bad} Fehler` : '✅ Keine Fehler'}${warn ? ` · ⚠️ ${warn} Hinweise` : ''} · Version ${esc(r.info.version)}</p>` +
      r.results.map(x => `<div class="item"><span class="ic">${ST_ICON[x.status] || '•'}</span><div class="tx"><div class="t1">${esc(x.name)}</div><div class="t2" style="white-space:normal">${esc(x.detail)}</div></div></div>`).join('') +
      `<button class="btn primary" id="stShare">📤 Fehlerbericht teilen</button><button class="btn" onclick="closeSheet()">Schließen</button>`, box => {
      box.querySelector('#stShare').onclick = () => shareText('PC Remote Fehlerbericht', text);
    });
  } catch (e) { closeSheet(); toast(e.message, true); }
}
function shareText(title, text) {
  if (NATIVE && NATIVE.shareText) return NATIVE.shareText(title, text);
  (navigator.clipboard ? navigator.clipboard.writeText(text) : Promise.reject()).then(() => toast('Bericht kopiert – jetzt z. B. in WhatsApp einfügen'), () => {
    sheet(`<h3>Fehlerbericht</h3><textarea style="width:100%;height:50vh">${esc(text)}</textarea><button class="btn" onclick="closeSheet()">Schließen</button>`);
  });
}
$('#testBtn').onclick = () => selfTest();

/* ---------- Von unterwegs (Tailscale) ---------- */
function showRemote() {
  const l = devs().filter(d => d.token);
  const rows = l.map(d => `<div class="item"><span class="ic">${d.ts && d.ts.length ? '✅' : '⚪'}</span><div class="tx"><div class="t1">${esc(d.name)}</div>
    <div class="t2">${d.ts && d.ts.length ? 'Bereit: ' + esc(d.ts.join(', ')) + (status[d.id]?.remote ? ' · gerade unterwegs verbunden 🌍' : '') : 'Tailscale am PC noch nicht eingerichtet'}</div></div></div>`).join('');
  sheet(`<h3>🌍 Von unterwegs steuern</h3>
    <p class="hint" style="margin:0">Mit <b>Tailscale</b> (kostenlos) sind Handy und PCs auch unterwegs in einem privaten, verschlüsselten Netz. Nichts wird ins Internet geöffnet – PC Remote bleibt zusätzlich an das Zertifikat deines PCs gebunden.</p>
    ${rows}
    <ol>
      <li>Am <b>PC und Laptop</b>: <b>tailscale.com/download</b> öffnen, installieren und mit Google/Microsoft anmelden.</li>
      <li>Auf dem <b>Handy</b>: App <b>„Tailscale“</b> aus dem Play Store/AppGallery installieren, <b>mit demselben Konto</b> anmelden und einschalten.</li>
      <li>Einmal hier im WLAN die App öffnen – PC Remote merkt sich die Tailscale-Adresse automatisch (oben erscheint ✅).</li>
      <li>Fertig: Unterwegs einfach Tailscale am Handy einschalten und PC Remote wie gewohnt benutzen.</li>
    </ol>
    <p class="hint" style="margin:0">Hinweis: Einschalten (Wake-on-LAN) geht nur im Heimnetz. Ein PC, der aus ist, kann unterwegs nicht geweckt werden.</p>
    <button class="btn" onclick="closeSheet()">Schließen</button>`);
}
$('#remoteBtn').onclick = showRemote;

/* ---------- Benachrichtigungen ---------- */
const NOTIFY_KINDS = [['boot', '⚡ PC/Laptop wurde eingeschaltet'], ['login', '👤 Jemand hat sich angemeldet'], ['game', '🎮 Spiel gestartet'],
  ['pair', '📱 Neues Handy gekoppelt'], ['alarm', '🚨 Falsche PIN-Eingaben (Angriff?)'], ['battery', '🪫 Laptop-Akku fast leer'], ['update', '🔄 Updates']];
function notifyCfg() { try { return Object.assign({ on: false, kinds: Object.fromEntries(NOTIFY_KINDS.map(k => [k[0], true])) }, JSON.parse(localStorage.notify || '{}')); } catch { return { on: false, kinds: {} }; } }
function applyNotify() { try { if (NATIVE && NATIVE.setNotify) NATIVE.setNotify(JSON.stringify(notifyCfg())); } catch {} }
function showNotify() {
  if (!NATIVE || !NATIVE.setNotify) return toast(NATIVE ? 'Dafür bitte zuerst das App-Update installieren (🔄 Updates)' : 'Geht nur in der Android-App', true);
  const c = notifyCfg();
  sheet(`<h3>🔔 Benachrichtigungen</h3>
    <label class="chk"><input type="checkbox" id="nOn" ${c.on ? 'checked' : ''}><b>Benachrichtigungen einschalten</b></label>
    ${NOTIFY_KINDS.map(([k, l]) => `<label class="chk"><input type="checkbox" data-k="${k}" ${c.kinds[k] !== false ? 'checked' : ''}>${l}</label>`).join('')}
    <p class="hint" style="margin:0">Die App hält dafür eine kleine, stromsparende Verbindung zu deinen Geräten (Hinweis „PC Remote wacht“). Bei Honor ggf. unter Einstellungen → Akku → App-Start „PC Remote“ auf <b>manuell verwalten</b> und alles erlauben.</p>
    <button class="btn primary" id="nSave">Speichern</button>`, box => {
    box.querySelector('#nSave').onclick = () => {
      const n = { on: box.querySelector('#nOn').checked, kinds: {} };
      box.querySelectorAll('[data-k]').forEach(i => n.kinds[i.dataset.k] = i.checked);
      localStorage.notify = JSON.stringify(n); applyNotify(); closeSheet();
      toast(n.on ? 'Benachrichtigungen an 🔔' : 'Benachrichtigungen aus');
    };
  });
}
$('#notifyBtn').onclick = showNotify;

/* ---------- Teilen → PC Remote (Fotos, Dateien, Links vom Handy an den PC) ---------- */
async function handleShare() {
  if (!NATIVE || !NATIVE.pendingShare) return;
  let s; try { s = JSON.parse(NATIVE.pendingShare() || 'null'); } catch { return; }
  if (!s || (!s.text && !(s.files || []).length)) return;
  const targets = devs().filter(d => d.token);
  if (!targets.length) return toast('Bitte zuerst einen PC koppeln', true);
  if (!Object.keys(status).length) await pingAll();
  let dev = targets.length === 1 ? targets[0] : null;
  if (!dev) {
    const id = await choose('An welches Gerät senden?', targets.map(d => [(status[d.id]?.online ? '🟢 ' : '⚪ ') + d.name, d.id]));
    dev = targets.find(d => d.id === id); if (!dev) return;
  }
  const files = s.files || [];
  if (files.length) {
    const dir = '~/Downloads/PC Remote';
    try {
      let done = 0;
      for (const f of files) {
        toast(`Sende ${files.length > 1 ? (done + 1) + '/' + files.length + ': ' : ''}${f.name}…`);
        const blob = await (await fetch(`/share/${s.key}/${f.i}`)).blob();
        const fd = new FormData(); fd.append('file', blob, f.name);
        const r = await api('/api/upload?dir=' + encodeURIComponent(dir), fd, { dev, timeout: 30 * 60000 });
        f.path = r.paths && r.paths[0]; done++;
      }
      const what = files.length === 1 ? files[0].name : files.length + ' Dateien';
      const open = await choose(`✅ ${what} ist auf ${dev.name} (Downloads\\PC Remote)`, [['🖥 Am PC öffnen', 'file'], ['📂 Ordner am PC öffnen', 'dir'], ['Fertig', '']]);
      if (open === 'file') for (const f of files.slice(0, 5)) if (f.path) await api('/api/fileop', { op: 'open', path: f.path }, { dev }).catch(() => {});
      const folder = (files[0].path || '').replace(/[\\/][^\\/]*$/, '');
      if (open === 'dir' && folder) await api('/api/fileop', { op: 'open', path: folder }, { dev }).catch(e => toast(e.message, true));
    } catch (e) { toast('Senden fehlgeschlagen: ' + e.message, true); }
    return;
  }
  const text = s.text.trim();
  const url = (text.match(/https?:\/\/[^\s<>"]+/) || [])[0];
  const opts = url ? [['🌐 Am PC im Browser öffnen', 'open'], ['📋 In die Zwischenablage des PCs', 'clip']] : [['📋 In die Zwischenablage des PCs', 'clip'], ['🔊 Vom PC vorlesen lassen', 'say']];
  const how = await choose(`An ${dev.name}: ${text.length > 80 ? text.slice(0, 80) + '…' : text}`, opts);
  if (how === 'open') act(() => api('/api/open', { target: url }, { dev }), 'Am PC geöffnet 🌐')();
  if (how === 'clip') act(() => api('/api/clipboard', { text }, { dev }), 'Ist in der Zwischenablage des PCs 📋')();
  if (how === 'say') say(text, dev);
}
window.onShare = handleShare;

/* ---------- Kopplung per QR-Code (pcremote://pair?...) ---------- */
window.handlePairLink = async link => {
  try {
    const q = new URL(link.replace(/^pcremote:\/\//, 'http://x/')).searchParams;
    const host = q.get('h'), fp = (q.get('fp') || '').toUpperCase(), pin = q.get('pin');
    if (!host || !fp || !pin) return;
    const ex = devs().find(x => hostOf(x) === host);
    if (ex && ex.fp && ex.fp !== fp && !(await confirmBox('Das Zertifikat dieses PCs hat sich geändert (Neuinstallation?). Neu koppeln?', 'Neu koppeln'))) return;
    if (ex) ex.fp = fp;
    const d = await login(host, pin, ex, fp);
    store.cur = d.id; toast(d.name + ' sicher gekoppelt ✅'); refreshAll();
  } catch (e) { toast(e.message, true); }
};

/* ---------- Start ---------- */
function refreshAll() { pingAll().then(() => show(view)); }
(async () => {
  // alte Einträge (http) auf sichere Verbindung umstellen
  store.devices = devs().map(d => { hostOf(d); delete d.url; return d; });
  // Browser-Modus: der PC, von dem die Seite kommt, ist das erste Gerät
  if (!NATIVE && location.protocol === 'https:' && !devs().find(x => hostOf(x) === location.host)) {
    try { const r = await fetch('/api/ping'); const j = await r.json(); if (j.app === 'pcremote') saveDev({ id: Math.random().toString(36).slice(2, 10), host: location.host, token: '', name: j.name, macs: [] }); } catch {}
  }
  if (NATIVE) { const link = NATIVE.pendingLink(); if (link) handlePairLink(link); }
  updateHeader();
  Home.init();
  const start = localStorage.view && localStorage.view !== 'screen' && (devs().length || localStorage.view === 'home') ? localStorage.view : (devs().length ? 'devices' : 'home');
  show(start);
  if (NATIVE) NATIVE.uiOk();
  applyNotify();
  await pingAll();
  handleShare();
  if (localStorage.uiUpdated) { toast('Oberfläche aktualisiert auf ' + localStorage.uiUpdated + ' ✅'); delete localStorage.uiUpdated; }
  autoUiUpdate();
  autoAppUpdateCheck();
  const c = cur(); if (c && !c.token && status[c.id]?.online) relogin(c);
  setInterval(() => { if (!document.hidden && view === 'devices') pingAll(); }, 15000);
  if ('serviceWorker' in navigator && window.isSecureContext) navigator.serviceWorker.register('sw.js').catch(() => {});
})();
// Zurück-Taste des Handys (von der App aufgerufen)
window.appBack = () => { if (Home.isOpen()) { Home.close(); return true; } return false; };
document.addEventListener('visibilitychange', () => {
  if (document.hidden) { Screen.stop(); Cam.stop(); QR.close(); } else if (view === 'screen') Screen.start();
});
