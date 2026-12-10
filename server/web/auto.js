// Automationen: Zeitpläne und Szenen. Läuft in der App-Oberfläche (Bearbeiten) und im Hintergrund (bg.html, vom Wecker gestartet).
const Auto = (() => {
  const N = window.Native;
  const T = s => (typeof I18N !== 'undefined' ? I18N.t(s) : s);
  const DAYS = ['So', 'Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa'];
  const GRACE = 30 * 60000;  // verpasste Zeitpläne (Handy war aus) werden bis 30 Min. später nachgeholt
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const store = {
    get list() { try { return JSON.parse(localStorage.autos || '[]'); } catch { return []; } },
    set list(v) { localStorage.autos = JSON.stringify(v); if (typeof backupState === 'function') backupState(); },
  };
  const ymd = d => d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  const at = (day, hhmm) => { const [h, m] = hhmm.split(':').map(Number); const t = new Date(day); t.setHours(h, m, 0, 0); return t; };
  const isScene = r => !r.time;

  // nächster Ausführungszeitpunkt (ms) einer Regel nach "now", sonst 0
  function nextDue(r, now = new Date()) {
    if (!r.on || isScene(r) || !(r.days || []).length) return 0;
    for (let i = 0; i < 8; i++) {
      const day = new Date(now); day.setDate(day.getDate() + i);
      if (!r.days.includes(day.getDay())) continue;
      const t = at(day, r.time);
      if (t > now) return t.getTime();
    }
    return 0;
  }
  function schedule() {
    const t = store.list.map(r => nextDue(r)).filter(Boolean).sort((a, b) => a - b)[0] || 0;
    try { if (N && typeof N.autoSchedule === 'function') N.autoSchedule(String(t)); } catch {}
    return t;
  }

  async function runRule(r) {
    const res = { name: r.name, ok: 0, fail: 0, errs: [] };
    for (const a of r.acts || []) {
      const d = Home.get(a.dev);
      if (!d) { res.fail++; res.errs.push('Gerät fehlt'); continue; }
      try { await Home.act(d, a.act); res.ok++; } catch (e) { res.fail++; res.errs.push(d.name + ': ' + e.message); }
    }
    return res;
  }
  // alles ausführen, was fällig ist
  async function runDue(now = new Date()) {
    const out = [];
    for (const r of store.list) {
      if (!r.on || isScene(r) || !(r.days || []).includes(now.getDay())) continue;
      const t = at(now, r.time);
      if (t > now || now - t > GRACE || r.last === ymd(now)) continue;
      const l = store.list; const x = l.find(y => y.id === r.id); x.last = ymd(now); store.list = l;  // zuerst merken, damit nichts doppelt läuft
      out.push(await runRule(r));
    }
    schedule();
    return out;
  }

  // Aufruf aus bg.html (Hintergrund)
  async function bg(arg) {
    let out = [];
    try {
      if (arg && arg.startsWith('run=')) { const r = store.list.find(x => x.id === arg.slice(4)); if (r) out = [await runRule(r)]; schedule(); }
      else out = await runDue();
    } catch (e) { out = [{ name: 'Fehler', ok: 0, fail: 1, errs: [e.message] }]; }
    try { N.autoDone(JSON.stringify(out)); } catch {}
    return out;
  }

  /* ---------- Oberfläche ---------- */
  const say = (m, e) => (typeof toast === 'function' ? toast(m, e) : console.log(m));
  const newId = () => 'a' + Date.now().toString(36) + Math.random().toString(36).slice(2, 5);
  function summary(r) {
    const when = isScene(r) ? T('Szene (Knopf)') : r.time + ' · ' + (r.days.length === 7 ? T('täglich') : r.days.length === 5 && !r.days.includes(0) && !r.days.includes(6) ? T('Mo–Fr') : r.days.map(d => T(DAYS[d])).join(' '));
    const n = (r.acts || []).length;
    return when + ' · ' + n + ' ' + T(n === 1 ? 'Aktion' : 'Aktionen');
  }
  function render() {
    const el = document.querySelector('#homeAuto'); if (!el) return;
    const l = store.list;
    el.innerHTML = `<h2>⏰ Automationen</h2>` + (l.length ? l.map(r => `<div class="item" data-id="${r.id}"><div class="ico">${isScene(r) ? '▶️' : '⏰'}</div><div class="mid"><div class="t1">${esc(r.name)}</div><div class="t2">${esc(summary(r))}</div></div>
      <div class="acts">${isScene(r) ? `<button data-run="${r.id}">▶</button>` : `<label class="asw"><input type="checkbox" data-on="${r.id}" ${r.on ? 'checked' : ''}><span></span></label>`}</div></div>`).join('') : '<p class="hint">Noch keine. Zum Beispiel: „Abends um 22 Uhr alles ausschalten“.</p>')
      + `<button class="btn wide" id="autoAdd">＋ Automation / Szene</button>`;
    el.querySelectorAll('.item').forEach(i => i.onclick = e => { if (e.target.closest('.acts')) return; edit(i.dataset.id); });
    el.querySelectorAll('[data-on]').forEach(c => c.onchange = () => { const l2 = store.list; l2.find(x => x.id === c.dataset.on).on = c.checked; store.list = l2; schedule(); });
    el.querySelectorAll('[data-run]').forEach(b => b.onclick = async () => { b.disabled = true; say('Läuft…'); const r = await runRule(store.list.find(x => x.id === b.dataset.run)); say(r.fail ? '⚠ ' + r.errs[0] : 'Fertig ✓', !!r.fail); b.disabled = false; });
    el.querySelector('#autoAdd').onclick = () => edit(null);
  }
  function edit(id) {
    const base = { id: newId(), name: '', on: true, time: '22:00', days: [0, 1, 2, 3, 4, 5, 6], acts: [] };
    const r = id ? JSON.parse(JSON.stringify(store.list.find(x => x.id === id))) : base;
    const devs = () => Home.list().filter(d => Home.actionsOf(d).length);
    const draw = () => sheet(`<h3>${id ? 'Automation bearbeiten' : 'Neue Automation'}</h3>
      <input id="aName" placeholder="Name, z. B. Gute Nacht" value="${esc(r.name)}">
      <div class="seg" id="aKind"><button data-k="t" class="${isScene(r) ? '' : 'on'}">⏰ Zu einer Uhrzeit</button><button data-k="s" class="${isScene(r) ? 'on' : ''}">▶️ Per Knopf (Szene)</button></div>
      ${isScene(r) ? '' : `<input id="aTime" type="time" value="${esc(r.time)}"><div class="seg" id="aDays">${[1, 2, 3, 4, 5, 6, 0].map(d => `<button data-d="${d}" class="${r.days.includes(d) ? 'on' : ''}">${esc(T(DAYS[d]))}</button>`).join('')}</div>
      <p class="hint" style="margin:0">Das Handy muss um diese Zeit im Heim-WLAN sein. Verpasste Zeitpläne werden bis 30 Minuten später nachgeholt.</p>`}
      <h2>Aktionen</h2>
      ${r.acts.map((a, i) => { const d = Home.get(a.dev); const lbl = d ? (Home.actionsOf(d).find(x => x[0] === a.act) || [, a.act])[1] : '?'; return `<div class="item"><div class="mid"><div class="t1">${esc(d ? d.name : 'Gerät fehlt')}</div><div class="t2">${esc(lbl)}</div></div><div class="acts"><button data-x="${i}">✕</button></div></div>`; }).join('') || '<p class="hint">Noch keine Aktion.</p>'}
      <button class="btn" id="aAdd">＋ Aktion hinzufügen</button>
      <div class="row"><button class="btn" id="aCancel">Abbrechen</button>${id ? '<button class="btn danger" id="aDel">Löschen</button>' : ''}<button class="btn primary" id="aSave" style="flex:1">Speichern</button></div>`, box => {
      const keep = () => { r.name = box.querySelector('#aName').value; const t = box.querySelector('#aTime'); if (t) r.time = t.value || '22:00'; };
      box.querySelectorAll('#aKind [data-k]').forEach(b => b.onclick = () => { keep(); if (b.dataset.k === 's') { r.time = ''; r.days = []; } else { r.time = r.time || '22:00'; r.days = r.days.length ? r.days : [0, 1, 2, 3, 4, 5, 6]; } draw(); });
      box.querySelectorAll('#aDays [data-d]').forEach(b => b.onclick = () => { const d = +b.dataset.d; r.days = r.days.includes(d) ? r.days.filter(x => x !== d) : [...r.days, d]; b.classList.toggle('on'); });
      box.querySelectorAll('[data-x]').forEach(b => b.onclick = () => { keep(); r.acts.splice(+b.dataset.x, 1); draw(); });
      box.querySelector('#aAdd').onclick = async () => {
        keep(); const l = devs(); if (!l.length) return say('Erst ein Gerät unter „Zuhause“ hinzufügen', true);
        const dv = await choose('Welches Gerät?', l.map(d => [d.name, d.id])); if (!dv) return draw();
        const ac = await choose('Was soll passieren?', Home.actionsOf(Home.get(dv)).map(a => [a[1], a[0]])); if (ac) r.acts.push({ dev: dv, act: ac });
        draw();
      };
      box.querySelector('#aCancel').onclick = closeSheet;
      const del = box.querySelector('#aDel'); if (del) del.onclick = () => { store.list = store.list.filter(x => x.id !== id); schedule(); closeSheet(); render(); };
      box.querySelector('#aSave').onclick = () => {
        keep(); if (!r.name.trim()) return say('Bitte einen Namen eingeben', true);
        if (!r.acts.length) return say('Mindestens eine Aktion hinzufügen', true);
        if (!isScene(r) && !r.days.length) return say('Mindestens einen Wochentag wählen', true);
        r.name = r.name.trim(); r.last = ''; const l = store.list; const i = l.findIndex(x => x.id === r.id); if (i >= 0) l[i] = r; else l.push(r); store.list = l;
        schedule(); closeSheet(); render(); say('Gespeichert ✓');
      };
    });
    draw();
  }
  return { render, schedule, runDue, runRule, bg, nextDue, edit, list: () => store.list, _t: { store } };
})();
