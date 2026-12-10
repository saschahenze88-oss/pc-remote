'use strict';
/* PC Remote – „Zuhause“: Fernseher, Konsolen, Saugroboter, Licht & Co. direkt vom Handy steuern.
 * Alles läuft auf dem Handy (kein PC, keine Zusatz-Hardware): WLAN-Geräte über ihre eigenen Schnittstellen,
 * alles andere über den Infrarot-Sender des Handys (wie bei Honor AI Space).
 * Sicherheit: Verbindungen nur ins eigene Netz (prüft die App), TLS-Zertifikate werden beim Koppeln gemerkt (TOFU). */
const Home = (() => {
  const N = window.Native || null;
  const hasN = f => !!(N && typeof N[f] === 'function');

  /* ---------- Bytes ---------- */
  const b64e = u8 => { let s = ''; for (let i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000)); return btoa(s); };
  const b64d = s => Uint8Array.from(atob(s || ''), c => c.charCodeAt(0));
  const utf8 = s => new TextEncoder().encode(s);
  const unutf8 = b => new TextDecoder().decode(b);
  const cat = (...a) => { const r = new Uint8Array(a.reduce((x, y) => x + y.length, 0)); let o = 0; for (const x of a) { r.set(x, o); o += x.length; } return r; };
  const find = (b, pat) => { outer: for (let i = 0; i <= b.length - pat.length; i++) { for (let j = 0; j < pat.length; j++) if (b[i + j] !== pat[j]) continue outer; return i; } return -1; };
  const hex2b = h => Uint8Array.from((h.length % 2 ? '0' + h : h).match(/../g) || [], x => parseInt(x, 16));
  const sleep = ms => new Promise(r => setTimeout(r, ms));

  /* ---------- Brücke zur App: HTTP, UDP, mDNS ---------- */
  let seq = 0; const pend = {};
  const call = (fn, ...args) => new Promise((res, rej) => {
    if (!hasN(fn)) return rej(new Error('Das geht nur in der PC-Remote-App auf dem Handy.'));
    const id = 'q' + (++seq); pend[id] = res; N[fn](id, ...args);
  });
  const done = (id, json) => { const f = pend[id]; delete pend[id]; if (f) { try { f(JSON.parse(json)); } catch { f(null); } } };
  window.nativeHttp = done; window.nativeUdp = done; window.nativeMdns = done; window.nativeBle = done;

  async function http(method, url, opt = {}) {
    const body = opt.body == null ? '' : b64e(typeof opt.body === 'string' ? utf8(opt.body) : opt.body);
    const r = await call('http', method, url, JSON.stringify(opt.headers || {}), body, opt.timeout || 6000);
    if (!r || r.status === 0) throw new Error('Gerät nicht erreichbar' + (r && r.error ? ' (' + r.error + ')' : ''));
    const bytes = b64d(r.body); const text = unutf8(bytes);
    return { status: r.status, headers: r.headers || {}, text, json() { return JSON.parse(text); } };
  }
  const udp = (host, port, data, wait = 2500) => call('udp', host, port, b64e(typeof data === 'string' ? utf8(data) : data), wait).then(r => (r || []).filter(x => !x.error));
  const mdns = (type, wait = 3500) => call('mdns', type, wait).then(r => r || []);
  // Bluetooth LE: Suche und kurze Verbindung (verbinden, Befehl senden, trennen)
  const bleScan = (ms = 6000) => call('bleScan', ms).then(r => { if (r && r.error) throw new Error(r.error); return r || []; });
  const bleTx = async (addr, steps) => { const r = await call('bleTx', addr, JSON.stringify(steps)); if (!r) throw new Error('Keine Antwort'); if (r.error) throw new Error(r.error); return (r.got || []).map(b64d); };
  const irInfo = () => { try { return hasN('irInfo') ? JSON.parse(N.irInfo()) : { has: false }; } catch { return { has: false }; } };

  /* ---------- Sockets (TCP/TLS) ---------- */
  let sid = 0; const socks = {};
  window.nativeSock = (id, kind, data) => { const s = socks[id]; if (s) s._ev(kind, data); };
  class Sock {
    constructor(host, port, mode, fp) {
      this.id = 's' + (++sid); this.buf = new Uint8Array(0); this.waiters = []; this.closed = false; this.fp = fp;
      this.ready = new Promise((res, rej) => { this._res = res; this._rej = rej; });
      this.ready.catch(() => {});
      socks[this.id] = this;
      if (!hasN('sockOpen')) { setTimeout(() => this._ev('error', 'Das geht nur in der PC-Remote-App auf dem Handy.')); return; }
      this._t = setTimeout(() => this._ev('error', 'Zeitüberschreitung'), 12000);
      N.sockOpen(this.id, host, port, mode);
    }
    _ev(kind, data) {
      if (this.ended) return;
      if (kind === 'open') {
        clearTimeout(this._t); this.info = JSON.parse(data || '{}');
        if (this.fp && this.info.fp && this.fp !== this.info.fp) {
          this._fail('⚠ Sicherheitswarnung: Das Gerät meldet sich mit einem anderen Zertifikat als beim Koppeln. Wenn du es nicht zurückgesetzt hast, könnte jemand dazwischen sitzen. Lösche das Gerät und füge es neu hinzu.');
          return;
        }
        this._res(this.info);
      } else if (kind === 'data') {
        const d = b64d(data);
        if (this.ondata) this.ondata(d); else { this.buf = cat(this.buf, d); this._wake(); }
      } else this._fail(kind === 'error' ? (data || 'Verbindungsfehler') : 'Verbindung beendet');
    }
    _fail(msg) {
      if (this.ended) return;
      this.ended = this.closed = true; clearTimeout(this._t); delete socks[this.id];
      try { if (hasN('sockClose')) N.sockClose(this.id); } catch {}
      const e = new Error(msg); this._rej(e); this._wake(e); if (this.onclose) this.onclose(e);
    }
    _wake(e) { const w = this.waiters; this.waiters = []; w.forEach(f => f(e)); }
    waitFor(pred, timeout = 8000) {
      return new Promise((res, rej) => {
        let t;
        const check = e => {
          const v = pred(); if (v !== undefined) { clearTimeout(t); res(v); return; }
          if (e || this.closed) { clearTimeout(t); rej(e || new Error('Verbindung beendet')); return; }
          this.waiters.push(check);
        };
        t = setTimeout(() => { this.waiters = this.waiters.filter(f => f !== check); rej(new Error('Keine Antwort vom Gerät')); }, timeout);
        check();
      });
    }
    take(n) { const r = this.buf.slice(0, n); this.buf = this.buf.slice(n); return r; }
    send(u8) { if (this.closed) throw new Error('Verbindung beendet'); N.sockWrite(this.id, b64e(u8)); }
    close() { this._fail('geschlossen'); }
  }

  /* ---------- WebSocket über den Socket (eigene Zertifikate der Geräte sind selbst signiert) ---------- */
  async function wsOpen(host, port, tls, path, fp) {
    const s = new Sock(host, port, tls ? 'tls' : 'tcp', fp);
    const info = await s.ready;
    const key = b64e(crypto.getRandomValues(new Uint8Array(16)));
    s.send(utf8(`GET ${path} HTTP/1.1\r\nHost: ${host}:${port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: ${key}\r\nSec-WebSocket-Version: 13\r\n\r\n`));
    const end = await s.waitFor(() => { const i = find(s.buf, [13, 10, 13, 10]); return i >= 0 ? i : undefined; }, 10000);
    const head = unutf8(s.take(end + 4));
    if (!/^HTTP\/1\.\d 101/.test(head)) { s.close(); throw new Error('Gerät lehnt ab: ' + head.split('\r\n')[0]); }
    const ws = {
      info, sock: s, onmessage: null, onclose: null,
      frame(op, payload) {
        const mask = crypto.getRandomValues(new Uint8Array(4)); const n = payload.length;
        const h = n < 126 ? [0x80 | op, 0x80 | n] : n < 65536 ? [0x80 | op, 0xfe, n >> 8, n & 255] : [0x80 | op, 0xff, 0, 0, 0, 0, (n >>> 24) & 255, (n >> 16) & 255, (n >> 8) & 255, n & 255];
        const m = new Uint8Array(n); for (let i = 0; i < n; i++) m[i] = payload[i] ^ mask[i & 3];
        s.send(cat(new Uint8Array(h), mask, m));
      },
      send(text) { this.frame(1, utf8(text)); },
      close() { try { this.frame(8, new Uint8Array(0)); } catch {} s.close(); },
    };
    let frag = [];
    const pump = () => {
      for (;;) {
        const b = s.buf; if (b.length < 2) return;
        let n = b[1] & 127, o = 2;
        if (n === 126) { if (b.length < 4) return; n = (b[2] << 8) | b[3]; o = 4; }
        else if (n === 127) { if (b.length < 10) return; n = ((b[6] << 24) >>> 0) + (b[7] << 16) + (b[8] << 8) + b[9]; o = 10; }
        const masked = b[1] & 128; const mk = masked ? b.slice(o, o + 4) : null; if (masked) o += 4;
        if (b.length < o + n) return;
        let p = b.slice(o, o + n); s.buf = b.slice(o + n);
        if (mk) p = p.map((x, i) => x ^ mk[i & 3]);
        const op = b[0] & 15, fin = b[0] & 128;
        if (op === 9) { ws.frame(10, p); continue; }
        if (op === 8) { s.close(); return; }
        if (op === 10) continue;
        frag.push(p);
        if (fin) { const msg = cat(...frag); frag = []; if (ws.onmessage) { try { ws.onmessage(unutf8(msg)); } catch (e) { console.error(e); } } }
      }
    };
    s.ondata = d => { s.buf = cat(s.buf, d); pump(); };
    s.onclose = e => { if (ws.onclose) ws.onclose(e); };
    pump();
    return ws;
  }

  /* ---------- Protobuf (für Android/Google TV) ---------- */
  const PB = {
    vint(n) { const o = []; while (n > 127) { o.push((n & 127) | 128); n = Math.floor(n / 128); } o.push(n); return o; },
    enc(fields) {
      const parts = [];
      for (const [f, v] of fields) {
        if (v == null) continue;
        if (typeof v === 'number') parts.push(new Uint8Array([...PB.vint(f * 8), ...PB.vint(v)]));
        else { const b = typeof v === 'string' ? utf8(v) : v; parts.push(cat(new Uint8Array([...PB.vint(f * 8 + 2), ...PB.vint(b.length)]), b)); }
      }
      return cat(...parts);
    },
    dec(b) {
      const r = {}; let i = 0;
      const rv = () => { let x = 0, m = 1, c; do { c = b[i++]; x += (c & 127) * m; m *= 128; } while (c & 128 && i < b.length); return x; };
      while (i < b.length) {
        const k = rv(), f = Math.floor(k / 8), t = k & 7; let v;
        if (t === 0) v = rv(); else if (t === 2) { const n = rv(); v = b.subarray(i, i + n); i += n; }
        else if (t === 5) { v = b.subarray(i, i + 4); i += 4; } else if (t === 1) { v = b.subarray(i, i + 8); i += 8; } else break;
        (r[f] = r[f] || []).push(v);
      }
      return r;
    },
    frame(msg) { return cat(new Uint8Array(PB.vint(msg.length)), msg); },
    // liest längen-präfixierte Nachrichten aus einem Socket
    reader(s, onMsg) {
      s.ondata = d => {
        s.buf = cat(s.buf, d);
        for (;;) {
          let n = 0, m = 1, i = 0, c;
          do { if (i >= s.buf.length) return; c = s.buf[i++]; n += (c & 127) * m; m *= 128; } while (c & 128);
          if (s.buf.length < i + n) return;
          const msg = s.buf.slice(i, i + n); s.buf = s.buf.slice(i + n);
          try { onMsg(PB.dec(msg)); } catch (e) { console.error(e); }
        }
      };
    },
  };

  /* ================================================================ Infrarot ================================================================ */
  const IR = {
    // Code ("P:Protokoll:Adresse:Befehl" oder "R:Frequenz:Dauern") -> {freq, pattern}
    encode(code) {
      const [t, a, b, c] = code.split(':');
      if (t === 'R') return { freq: +a || 38000, pattern: b.split(',').map(Number) };
      return IR.proto(a, parseInt(b, 16) || 0, parseInt(c, 16) || 0);
    },
    bytesBits(bytes) { const r = []; for (const x of bytes) for (let i = 0; i < 8; i++) r.push((x >> i) & 1); return r; },
    fieldBits(fields) { const r = []; for (const [v, n] of fields) for (let i = 0; i < n; i++) r.push(Math.floor(v / 2 ** i) & 1); return r; },  // LSB zuerst
    msb(v, n) { const r = []; for (let i = n - 1; i >= 0; i--) r.push((v >> i) & 1); return r; },
    // Pulsabstand-Kodierung: Kopf, Bits, Stopp-Puls, Pause bis zur Rahmenlänge
    pd(t, bits) {
      const d = [t.hdr[0], t.hdr[1]];
      for (const x of bits) d.push(...(x ? t.one : t.zero));
      if (t.stop) d.push(t.stop); else d.pop();
      const sum = d.reduce((x, y) => x + y, 0);
      d.push(t.period ? Math.max(t.period - sum, 4000) : t.gap);
      return d;
    },
    // Manchester (RC5/RC6): Liste aus [an?, Dauer] zusammenfassen
    levels(items, gapTo) {
      const d = []; let lvl = null, sum = 0;
      for (const [on, dur] of items) {
        if (!d.length && !on) continue;
        if (on === lvl) d[d.length - 1] += dur; else { d.push(dur); lvl = on; }
        sum += dur;
      }
      if (lvl) d.push(Math.max(gapTo - sum, 4000)); else d[d.length - 1] += Math.max(gapTo - sum, 0);
      return d;
    },
    proto(p, a, c) {
      const NEC = { hdr: [9000, 4500], one: [560, 1690], zero: [560, 560], stop: 560, period: 110000 };
      const inv = x => (~x) & 255;
      let f = 38000, frame, times = 1;
      switch (p) {
        case 'NEC': frame = IR.pd(NEC, IR.bytesBits([a & 255, inv(a), c & 255, inv(c)])); break;
        case 'NECext': frame = IR.pd(NEC, IR.bytesBits([a & 255, (a >> 8) & 255, c & 255, (c >> 8) & 255])); break;
        case 'NEC42': frame = IR.pd(NEC, IR.fieldBits([[a & 0x1fff, 13], [(~a) & 0x1fff, 13], [c & 255, 8], [inv(c), 8]])); break;
        case 'NEC42ext': frame = IR.pd(NEC, IR.fieldBits([[a & 0x3ffffff, 26], [c & 0xffff, 16]])); break;
        case 'Samsung32': frame = IR.pd({ hdr: [4500, 4500], one: [550, 1650], zero: [550, 550], stop: 550, gap: 46000 }, IR.bytesBits([a & 255, a & 255, c & 255, inv(c)])); break;
        case 'Pioneer': f = 40000; times = 2; frame = IR.pd({ hdr: [8500, 4225], one: [500, 1500], zero: [500, 500], stop: 500, gap: 26000 }, IR.bytesBits([a & 255, inv(a), c & 255, inv(c)])); break;
        case 'RCA': times = 2; frame = IR.pd({ hdr: [4000, 4000], one: [500, 2000], zero: [500, 1000], stop: 500, gap: 8000 }, IR.fieldBits([[a & 15, 4], [c & 255, 8], [(~a) & 15, 4], [inv(c), 8]])); break;
        case 'Kaseikyo': {
          const id = (a >>> 24) & 3, vendor = (a >>> 8) & 0xffff, g1 = (a >> 4) & 15, g2 = a & 15;
          const d = [vendor & 255, vendor >> 8]; let par = d[0] ^ d[1]; par = (par & 15) ^ (par >> 4);
          d.push((par & 15) | (g1 << 4), (g2 & 15) | ((c & 15) << 4), ((id << 6) | (c >> 4)) & 255);
          d.push(d[2] ^ d[3] ^ d[4]);
          frame = IR.pd({ hdr: [3456, 1728], one: [432, 1296], zero: [432, 432], stop: 432, period: 130000 }, IR.bytesBits(d));
          break;
        }
        case 'SIRC': case 'SIRC15': case 'SIRC20': {
          f = 40000; times = 3;
          const n = p === 'SIRC' ? 5 : p === 'SIRC15' ? 8 : 13;
          frame = IR.pd({ hdr: [2400, 600], one: [1200, 600], zero: [600, 600], period: 45000 }, IR.fieldBits([[c & 127, 7], [a & (2 ** n - 1), n]]));
          break;
        }
        case 'RC5': case 'RC5X': {
          f = 36000; const T = 889;
          const bits = [1, p === 'RC5X' ? 0 : 1, 0, ...IR.msb(a & 31, 5), ...IR.msb(c & 63, 6)];
          const items = []; for (const x of bits) items.push(...(x ? [[false, T], [true, T]] : [[true, T], [false, T]]));
          frame = IR.levels(items, 114000); break;
        }
        case 'RC6': {
          f = 36000; const T = 444;
          const items = [[true, 2666], [false, 889]];
          const bit = (x, k = 1) => items.push(...(x ? [[true, T * k], [false, T * k]] : [[false, T * k], [true, T * k]]));
          bit(1); bit(0); bit(0); bit(0); bit(0, 2);
          IR.msb(a & 255, 8).forEach(x => bit(x)); IR.msb(c & 255, 8).forEach(x => bit(x));
          frame = IR.levels(items, 107000); break;
        }
        default: throw new Error('Unbekanntes Infrarot-Protokoll: ' + p);
      }
      let pattern = []; for (let i = 0; i < times; i++) pattern = pattern.concat(frame);
      return { freq: f, pattern };
    },
    send(code) {
      if (!hasN('irSend')) throw new Error('Das geht nur in der PC-Remote-App auf dem Handy.');
      const { freq, pattern } = IR.encode(code);
      const r = N.irSend(freq, pattern.map(x => Math.max(1, Math.round(x))).join(','));
      if (r !== 'ok') throw new Error(r);
      if (navigator.vibrate) navigator.vibrate(15);
    },
    db: {},
    async load(cat) {
      if (!IR.db[cat]) { const r = await fetch('ir/' + cat + '.json'); if (!r.ok) throw new Error('Datenbank fehlt'); IR.db[cat] = await r.json(); }
      return IR.db[cat];
    },
    async index() { if (!IR.idx) IR.idx = await (await fetch('ir/index.json')).json(); return IR.idx; },
  };

  // Tasten-Namen aus der Datenbank -> einheitliche Tasten der Fernbedienung
  const KEYMAP = [
    ['power', /^(POWER|POWER_?TOGGLE|ON_?OFF|ON\/OFF|STANDBY|PWR|POWA|TV_?POWER|POWER_?ON_?OFF|POWER_?ON\/OFF)$/],
    ['power_on', /^(POWER_?ON|ON)$/], ['power_off', /^(POWER_?OFF|OFF)$/],
    ['vol_up', /^(VOL(UME)?_?(UP|\+)|VOL\+|PLUS)$/], ['vol_down', /^(VOL(UME)?_?(DN|DOWN|-)|VOL-|MINUS)$/],
    ['mute', /^(MUTE|MUTING)$/],
    ['ch_up', /^(CH(ANNEL)?_?(UP|NEXT|\+)|P\+|PROG\+|PAGE_?UP)$/], ['ch_down', /^(CH(ANNEL)?_?(DN|DOWN|PREV|-)|P-|PROG-|PAGE_?DOWN)$/],
    ['up', /^(UP|CURSOR_?UP|ARROW_?UP|NAV_?UP)$/], ['down', /^(DOWN|CURSOR_?DOWN|ARROW_?DOWN|NAV_?DOWN)$/],
    ['left', /^(LEFT|CURSOR_?LEFT|ARROW_?LEFT|NAV_?LEFT)$/], ['right', /^(RIGHT|CURSOR_?RIGHT|ARROW_?RIGHT|NAV_?RIGHT)$/],
    ['ok', /^(OK|ENTER|SELECT|CONFIRM|CURSOR_?ENTER)$/], ['back', /^(BACK|RETURN|RTN)$/], ['home', /^(HOME|SMART_?HUB|SMART)$/],
    ['menu', /^(MENU|SETUP|SETTINGS|OPTIONS?)$/], ['input', /^(SOURCE|INPUT|INPUT_?SOURCE|AV|TV\/AV|INPUT_?SELECT|AV_?TV)$/],
    ['info', /^(INFO|DISPLAY)$/], ['guide', /^(GUIDE|EPG)$/], ['exit', /^EXIT$/],
    ['playpause', /^PLAY[_\/]?PAUSE$/], ['play', /^PLAY$/], ['pause', /^PAUSE$/], ['stop', /^STOP$/],
    ['rew', /^(REWIND|REW|FAST_?BA(CK)?|RWD)$/], ['ff', /^(FAST_?FO(RWARD)?|FF|FWD|FORWARD|FASTFORWARD)$/],
    ['prev', /^(PREV(IOUS)?|SKIP_?BACK)$/], ['next', /^(NEXT|SKIP_?(FWD|FORWARD))$/],
    ['netflix', /^NETFLIX$/], ['youtube', /^YOUTUBE$/], ['prime', /^(PRIME(_?VIDEO)?|AMAZON)$/], ['disney', /^DISNEY\+?$/],
    ['red', /^RED$/], ['green', /^GREEN$/], ['yellow', /^YELLOW$/], ['blue', /^BLUE$/],
  ];
  function canon(name) {
    const n = String(name).toUpperCase().replace(/^KEY_/, '').replace(/\s+/g, '_');
    const d = n.match(/^(?:NUM_?|DIGIT_?)?([0-9])$/); if (d) return 'n' + d[1];
    for (const [k, re] of KEYMAP) if (re.test(n)) return k;
    return null;
  }
  const DE = {  // häufige Tasten-Namen verständlich machen
    OFF: 'Aus', ON: 'Ein', POWER: 'Ein/Aus', DH: 'Entfeuchten', DRY: 'Entfeuchten', COOL_HI: 'Kühlen stark', COOL_LO: 'Kühlen schwach',
    HEAT_HI: 'Heizen stark', HEAT_LO: 'Heizen schwach', MODE: 'Modus', SPEED: 'Stufe', SPEED_UP: 'Stufe +', SPEED_DN: 'Stufe −', FAN: 'Lüfter',
    FAN_SPEED: 'Lüfterstufe', SWING: 'Schwenken', ROTATE: 'Drehen', OSCILLATE: 'Schwenken', OSC: 'Schwenken', TIMER: 'Timer', SLEEP: 'Schlaf',
    'TEMP+': 'Temp +', 'TEMP-': 'Temp −', TEMP_UP: 'Temp +', TEMP_DN: 'Temp −', TEMP_DOWN: 'Temp −', AUTO: 'Automatik', LIGHT: 'Licht',
    BRIGHTNESS_UP: 'Heller', BRIGHT_UP: 'Heller', BRIGHTNESS_DOWN: 'Dunkler', BRIGHT_DN: 'Dunkler', WHITE: 'Weiß', RED: 'Rot', GREEN: 'Grün',
    BLUE: 'Blau', YELLOW: 'Gelb', SOURCE: 'Quelle', INPUT: 'Eingang', MUTE: 'Stumm', BACK: 'Zurück', HOME: 'Start', EXIT: 'Beenden',
    START: 'Start', CLEAN: 'Saugen', DOCK: 'Zur Station', CHARGE: 'Laden', SPOT: 'Punkt-Reinigung', EDGE: 'Kanten',
  };
  const label = n => DE[String(n).toUpperCase().replace(/\s+/g, '_')] || String(n).replace(/_/g, ' ');

  /* ================================================================ Geräte-Treiber ================================================================ */
  const conns = {};  // offene Verbindungen je Gerät
  function dropConn(id) { const c = conns[id]; delete conns[id]; if (c) try { c.close(); } catch {} }
  function idle(dev, c) { clearTimeout(c._idle); c._idle = setTimeout(() => { if (conns[dev.id] === c) dropConn(dev.id); }, 90000); }

  const APPS = { netflix: '🎬 Netflix', youtube: '▶ YouTube', prime: '📦 Prime', disney: '✨ Disney+' };

  const drivers = {
    /* ---------- Infrarot ---------- */
    ir: {
      title: 'Infrarot',
      keys(d) { const k = new Set(); for (const [n] of d.codes) { const c = canon(n); if (c) k.add(c); } if (k.has('power_on') || k.has('power_off')) k.add('power'); return k; },
      async send(d, key) {
        let hit = d.codes.find(([n]) => canon(n) === key);
        if (!hit && key === 'power') hit = d.codes.find(([n]) => canon(n) === 'power_on') || d.codes.find(([n]) => canon(n) === 'power_off');
        if (!hit && key === 'playpause') hit = d.codes.find(([n]) => canon(n) === 'play');
        if (!hit) throw new Error('Diese Taste gibt es bei dieser Fernbedienung nicht');
        IR.send(hit[1]);
      },
      raw(d, name) { const hit = d.codes.find(([n]) => n === name); if (hit) IR.send(hit[1]); },
    },

    /* ---------- Samsung (Tizen, ab 2016) ---------- */
    samsung: {
      title: 'Samsung Smart TV',
      K: { power: 'KEY_POWER', input: 'KEY_SOURCE', mute: 'KEY_MUTE', up: 'KEY_UP', down: 'KEY_DOWN', left: 'KEY_LEFT', right: 'KEY_RIGHT', ok: 'KEY_ENTER',
        back: 'KEY_RETURN', home: 'KEY_HOME', menu: 'KEY_MENU', vol_up: 'KEY_VOLUP', vol_down: 'KEY_VOLDOWN', ch_up: 'KEY_CHUP', ch_down: 'KEY_CHDOWN',
        play: 'KEY_PLAY', pause: 'KEY_PAUSE', playpause: 'KEY_PLAY', stop: 'KEY_STOP', rew: 'KEY_REWIND', ff: 'KEY_FF', info: 'KEY_INFO', guide: 'KEY_GUIDE',
        exit: 'KEY_EXIT', red: 'KEY_RED', green: 'KEY_GREEN', yellow: 'KEY_YELLOW', blue: 'KEY_CYAN',
        n0: 'KEY_0', n1: 'KEY_1', n2: 'KEY_2', n3: 'KEY_3', n4: 'KEY_4', n5: 'KEY_5', n6: 'KEY_6', n7: 'KEY_7', n8: 'KEY_8', n9: 'KEY_9' },
      A: { netflix: '3201907018807', youtube: '111299001912', prime: '3201910019365', disney: '3201901017640' },
      keys() { return new Set([...Object.keys(this.K), ...Object.keys(this.A)]); },
      async info(host) { const r = await http('GET', `http://${host}:8001/api/v2/`, { timeout: 4000 }); return r.json(); },
      async conn(d, pairing) {
        if (conns[d.id]) return conns[d.id];
        const name = b64e(utf8('PC Remote'));
        let ws;
        try { ws = await wsOpen(d.host, 8002, true, `/api/v2/channels/samsung.remote.control?name=${name}${d.token ? '&token=' + d.token : ''}`, d.fp); }
        catch (e) { if (/Sicherheitswarnung/.test(e.message)) throw e; ws = await wsOpen(d.host, 8001, false, `/api/v2/channels/samsung.remote.control?name=${name}`); }
        await new Promise((res, rej) => {
          const t = setTimeout(() => rej(new Error(pairing ? 'Keine Freigabe am Fernseher – bitte nochmal versuchen und „Zulassen“ wählen.' : 'Fernseher antwortet nicht')), pairing ? 40000 : 8000);
          ws.onmessage = m => {
            const j = JSON.parse(m);
            if (j.event === 'ms.channel.connect') { clearTimeout(t); if (j.data && j.data.token) d.token = j.data.token; res(); }
            else if (j.event === 'ms.channel.unauthorized' || j.event === 'ms.channel.timeOut') { clearTimeout(t); rej(new Error('Der Fernseher hat die Verbindung nicht erlaubt.')); }
          };
          ws.onclose = e => { clearTimeout(t); rej(e); };
        });
        if (ws.info.fp && !d.fp) d.fp = ws.info.fp;
        ws.onmessage = null; ws.onclose = () => { if (conns[d.id] === ws) delete conns[d.id]; };
        conns[d.id] = ws; return ws;
      },
      async pair(d) {
        const i = await this.info(d.host).catch(() => null);
        if (i && i.device) { d.mac = i.device.wifiMac || d.mac; d.name = d.name || i.device.name; d.model = i.device.modelName; }
        await this.conn(d, true); return d;
      },
      async send(d, key) {
        let ws;
        try { ws = await this.conn(d); }
        catch (e) { if (key === 'power' && d.mac) { wake(d.mac); return 'Einschalt-Signal gesendet'; } throw e; }
        if (this.A[key]) ws.send(JSON.stringify({ method: 'ms.channel.emit', params: { event: 'ed.apps.launch', to: 'host', data: { action_type: key === 'youtube' ? 'DEEP_LINK' : 'NATIVE_LAUNCH', appId: this.A[key], metaTag: '' } } }));
        else ws.send(JSON.stringify({ method: 'ms.remote.control', params: { Cmd: 'Click', DataOfCmd: this.K[key], Option: 'false', TypeOfRemote: 'SendRemoteKey' } }));
        idle(d, ws);
      },
    },

    /* ---------- LG (webOS) ---------- */
    lg: {
      title: 'LG webOS TV',
      B: { up: 'UP', down: 'DOWN', left: 'LEFT', right: 'RIGHT', ok: 'ENTER', back: 'BACK', home: 'HOME', menu: 'MENU', exit: 'EXIT', info: 'INFO',
        vol_up: 'VOLUMEUP', vol_down: 'VOLUMEDOWN', mute: 'MUTE', ch_up: 'CHANNELUP', ch_down: 'CHANNELDOWN', play: 'PLAY', pause: 'PAUSE', playpause: 'PLAY',
        stop: 'STOP', rew: 'REWIND', ff: 'FASTFORWARD', red: 'RED', green: 'GREEN', yellow: 'YELLOW', blue: 'BLUE', guide: 'GUIDE',
        n0: '0', n1: '1', n2: '2', n3: '3', n4: '4', n5: '5', n6: '6', n7: '7', n8: '8', n9: '9' },
      A: { netflix: 'netflix', youtube: 'youtube.leanback.v4', prime: 'amazon', disney: 'com.disney.disneyplus-prod' },
      keys() { return new Set(['power', 'input', ...Object.keys(this.B), ...Object.keys(this.A)]); },
      REG: { forcePairing: false, pairingType: 'PROMPT', manifest: { manifestVersion: 1, appVersion: '1.1', signed: { created: '20140509', appId: 'com.lge.test', vendorId: 'com.lge', localizedAppNames: { '': 'LG Remote App' }, localizedVendorNames: { '': 'LG Electronics' }, permissions: ['TEST_SECURE', 'CONTROL_INPUT_TEXT', 'CONTROL_MOUSE_AND_KEYBOARD', 'READ_INSTALLED_APPS', 'READ_LGE_SDX', 'READ_NOTIFICATIONS', 'SEARCH', 'WRITE_SETTINGS', 'WRITE_NOTIFICATION_ALERT', 'CONTROL_POWER', 'READ_CURRENT_CHANNEL', 'READ_RUNNING_APPS', 'READ_UPDATE_INFO', 'UPDATE_FROM_REMOTE_APP', 'READ_LGE_TV_INPUT_EVENTS', 'READ_TV_CURRENT_TIME'], serial: '2f930e2d2cfe083771f68e4fe7bb07' }, permissions: ['LAUNCH', 'LAUNCH_WEBAPP', 'APP_TO_APP', 'CLOSE', 'TEST_OPEN', 'TEST_PROTECTED', 'CONTROL_AUDIO', 'CONTROL_DISPLAY', 'CONTROL_INPUT_JOYSTICK', 'CONTROL_INPUT_MEDIA_RECORDING', 'CONTROL_INPUT_MEDIA_PLAYBACK', 'CONTROL_INPUT_TV', 'CONTROL_POWER', 'CONTROL_TV_SCREEN', 'READ_APP_STATUS', 'READ_CURRENT_CHANNEL', 'READ_INPUT_DEVICE_LIST', 'READ_NETWORK_STATE', 'READ_RUNNING_APPS', 'READ_TV_CHANNEL_LIST', 'WRITE_NOTIFICATION_TOAST', 'READ_POWER_STATE', 'READ_COUNTRY_INFO', 'CONTROL_INPUT_TEXT', 'CONTROL_MOUSE_AND_KEYBOARD', 'READ_INSTALLED_APPS', 'READ_SETTINGS'], signatures: [{ signatureVersion: 1, signature: 'eyJhbGdvcml0aG0iOiJSU0EtU0hBMjU2Iiwia2V5SWQiOiJ0ZXN0LXNpZ25pbmctY2VydCIsInNpZ25hdHVyZVZlcnNpb24iOjF9.hrVRgjCwXVvE2OOSpDZ58hR+59aFNwYDyjQgKk3auukd7pcegmE2CzPCa0bJ0ZsRAcKkCTJrWo5iDzNhMBWRyaMOv5zWSrthlf7G128qvIlpMT0YNY+n/FaOHE73uLrS/g7swl3/qH/BGFG2Hu4RlL48eb3lLKqTt2xKHdCs6Cd4RMfJPYnzgvI4BNrFUKsjkcu+WD4OO2A27Pq1n50cMchmcaXadJhGrOqH5YmHdOCj5NSHzJYrsW0HPlpuAx/ECMeIZYDh6RMqaFM2DXzdKX9NmmyqzJ3o/0lkk/N97gfVRLW5hA29yeAwaCViZNCP8iC9aO0q9fQojoa7NQnAtw==' }] } },
      async conn(d, pairing) {
        if (conns[d.id]) return conns[d.id];
        let ws, tls = true;
        try { ws = await wsOpen(d.host, 3001, true, '/', d.fp); }
        catch (e) { if (/Sicherheitswarnung/.test(e.message)) throw e; ws = await wsOpen(d.host, 3000, false, '/'); tls = false; }
        const c = { ws, n: 0, wait: {}, tls, close() { ws.close(); } };
        c.req = (uri, payload) => new Promise((res, rej) => {
          const id = 'r' + (++c.n); c.wait[id] = { res, rej };
          ws.send(JSON.stringify({ id, type: 'request', uri, payload: payload || {} }));
          setTimeout(() => { if (c.wait[id]) { delete c.wait[id]; rej(new Error('Fernseher antwortet nicht')); } }, 8000);
        });
        await new Promise((res, rej) => {
          const t = setTimeout(() => rej(new Error(pairing ? 'Keine Freigabe am Fernseher – bitte nochmal versuchen und „Annehmen“ wählen.' : 'Fernseher antwortet nicht')), pairing ? 60000 : 8000);
          ws.onmessage = m => {
            const j = JSON.parse(m);
            if (j.type === 'registered') { clearTimeout(t); d.key = j.payload['client-key']; res(); }
            else if (j.type === 'error' && j.id === 'reg') { clearTimeout(t); rej(new Error('Der Fernseher hat die Verbindung nicht erlaubt.')); }
          };
          ws.onclose = e => { clearTimeout(t); rej(e); };
          const p = JSON.parse(JSON.stringify(this.REG)); if (d.key) p['client-key'] = d.key;
          ws.send(JSON.stringify({ type: 'register', id: 'reg', payload: p }));
        });
        if (tls && ws.info.fp && !d.fp) d.fp = ws.info.fp;
        ws.onmessage = m => { const j = JSON.parse(m); const w = c.wait[j.id]; if (w) { delete c.wait[j.id]; j.type === 'error' ? w.rej(new Error(j.error || 'Fehler')) : w.res(j.payload || {}); } };
        ws.onclose = () => { if (conns[d.id] === c) delete conns[d.id]; if (c.ptr) try { c.ptr.close(); } catch {} };
        conns[d.id] = c; return c;
      },
      async pointer(d, c) {
        if (c.ptr) return c.ptr;
        const r = await c.req('ssap://com.webos.service.networkinput/getPointerInputSocket');
        const u = new URL(r.socketPath);
        c.ptr = await wsOpen(d.host, +u.port || (u.protocol === 'wss:' ? 3001 : 3000), u.protocol === 'wss:', u.pathname + u.search, d.fp);
        c.ptr.onclose = () => { c.ptr = null; };
        return c.ptr;
      },
      async pair(d) {
        const c = await this.conn(d, true);
        try { const i = await c.req('ssap://com.webos.service.connectionmanager/getinfo'); d.mac = (i.wifiInfo && i.wifiInfo.macAddress) || (i.wiredInfo && i.wiredInfo.macAddress) || d.mac; } catch {}
        try { const s = await c.req('ssap://system/getSystemInfo'); d.model = s.modelName; } catch {}
        return d;
      },
      async send(d, key) {
        let c;
        try { c = await this.conn(d); }
        catch (e) { if (key === 'power' && d.mac) { wake(d.mac); return 'Einschalt-Signal gesendet'; } throw e; }
        idle(d, c);
        if (key === 'power') return void await c.req('ssap://system/turnOff');
        if (key === 'input') return void await c.req('ssap://system.launcher/launch', { id: 'com.webos.app.inputpicker' });
        if (this.A[key]) return void await c.req('ssap://system.launcher/launch', { id: this.A[key] });
        if (key === 'vol_up') return void await c.req('ssap://audio/volumeUp');
        if (key === 'vol_down') return void await c.req('ssap://audio/volumeDown');
        const p = await this.pointer(d, c);
        p.send(`type:button\nname:${this.B[key]}\n\n`);
      },
    },

    /* ---------- Android TV / Google TV (Sony, Philips, TCL, Hisense, Xiaomi, Chromecast, Nvidia Shield …) ---------- */
    atv: {
      title: 'Android / Google TV',
      K: { power: 26, input: 178, mute: 164, up: 19, down: 20, left: 21, right: 22, ok: 23, back: 4, home: 3, menu: 82, vol_up: 24, vol_down: 25,
        ch_up: 166, ch_down: 167, playpause: 85, play: 126, pause: 127, stop: 86, rew: 89, ff: 90, prev: 88, next: 87, info: 165, guide: 172,
        red: 183, green: 184, yellow: 185, blue: 186, n0: 7, n1: 8, n2: 9, n3: 10, n4: 11, n5: 12, n6: 13, n7: 14, n8: 15, n9: 16 },
      A: { netflix: 'https://www.netflix.com/title', youtube: 'https://www.youtube.com', prime: 'https://app.primevideo.com', disney: 'https://www.disneyplus.com' },
      keys() { return new Set([...Object.keys(this.K), ...Object.keys(this.A)]); },
      cert() { const r = JSON.parse(N.clientCert()); if (r.error) throw new Error(r.error); return r; },
      // Schritt 1: Kopplung starten – der Fernseher zeigt einen 6-stelligen Code
      async pairStart(d) {
        const s = new Sock(d.host, 6467, 'tlsc'); const info = await s.ready;
        const q = []; let waiter = null;
        PB.reader(s, m => { q.push(m); if (waiter) waiter(); });
        const next = () => new Promise((res, rej) => {
          const t = setTimeout(() => rej(new Error('Fernseher antwortet nicht')), 15000);
          const go = () => { if (q.length) { clearTimeout(t); waiter = null; const m = q.shift(); if (m[2] && m[2][0] !== 200) rej(new Error('Kopplung abgelehnt (' + m[2][0] + ')')); else res(m); } };
          waiter = go; s.onclose = e => { clearTimeout(t); rej(e); }; go();
        });
        const out = f => s.send(PB.frame(PB.enc([[1, 2], [2, 200], ...f])));
        const enc = PB.enc([[1, 3], [2, 6]]);
        out([[10, PB.enc([[1, 'atvremote'], [2, 'PC Remote']])]]);
        await next();                                                   // pairing_request_ack
        out([[20, PB.enc([[1, enc], [3, 1]])]]);
        await next();                                                   // options
        out([[30, PB.enc([[1, enc], [2, 1]])]]);
        await next();                                                   // configuration_ack -> Code wird angezeigt
        return { s, info, next, out };
      },
      async pairFinish(d, st, code) {
        code = String(code).trim().toUpperCase();
        if (!/^[0-9A-F]{6}$/.test(code)) throw new Error('Der Code hat 6 Zeichen (0-9, A-F).');
        const c = this.cert();
        const h = new Uint8Array(await crypto.subtle.digest('SHA-256', cat(hex2b(c.mod), hex2b(c.exp), hex2b(st.info.mod), hex2b(st.info.exp), hex2b(code.slice(2)))));
        if (h[0] !== parseInt(code.slice(0, 2), 16)) throw new Error('Code passt nicht – bitte genau abtippen.');
        st.out([[40, PB.enc([[1, h]])]]);
        await st.next();                                                // secret_ack
        st.s.close();
        d.fp = st.info.fp;
        return d;
      },
      async conn(d) {
        if (conns[d.id]) return conns[d.id];
        const s = new Sock(d.host, 6466, 'tlsc', d.fp); await s.ready;
        const FEAT = 1 | 2 | 32 | 64 | 512;
        const c = { s, on: null, close() { s.close(); } };
        await new Promise((res, rej) => {
          const t = setTimeout(() => rej(new Error('Fernseher antwortet nicht – evtl. neu koppeln.')), 10000);
          PB.reader(s, m => {
            const send = f => s.send(PB.frame(PB.enc(f)));
            if (m[1]) {                                           // remote_configure
              const cfg = PB.dec(m[1][0]); const sup = (cfg[1] && cfg[1][0]) || FEAT;
              c.feat = FEAT & sup;
              send([[1, PB.enc([[1, c.feat], [2, PB.enc([[3, 1], [4, '1'], [5, 'atvremote'], [6, '1.0.0']])]])]]);
            } else if (m[2]) { send([[2, PB.enc([[1, c.feat || FEAT]])]]); clearTimeout(t); res(); }   // remote_set_active
            else if (m[8]) { const p = PB.dec(m[8][0]); send([[9, PB.enc([[1, (p[1] && p[1][0]) || 0]])]]); }  // ping
            else if (m[40]) { const st = PB.dec(m[40][0]); c.on = !!(st[1] && st[1][0]); }
          });
          s.onclose = e => { clearTimeout(t); rej(e); };
        });
        s.onclose = () => { if (conns[d.id] === c) delete conns[d.id]; };
        conns[d.id] = c; return c;
      },
      async send(d, key) {
        const c = await this.conn(d); idle(d, c);
        if (this.A[key]) c.s.send(PB.frame(PB.enc([[90, PB.enc([[1, this.A[key]]])]])));
        else c.s.send(PB.frame(PB.enc([[10, PB.enc([[1, this.K[key]], [2, 3]])]])));
      },
    },

    /* ---------- Roku (auch TCL/Hisense Roku TV) ---------- */
    roku: {
      title: 'Roku',
      K: { power: 'Power', mute: 'VolumeMute', up: 'Up', down: 'Down', left: 'Left', right: 'Right', ok: 'Select', back: 'Back', home: 'Home', info: 'Info',
        vol_up: 'VolumeUp', vol_down: 'VolumeDown', ch_up: 'ChannelUp', ch_down: 'ChannelDown', playpause: 'Play', play: 'Play', pause: 'Play', rew: 'Rev', ff: 'Fwd', prev: 'InstantReplay', input: 'InputHDMI1' },
      A: { netflix: '12', youtube: '837', prime: '13', disney: '291097' },
      keys() { return new Set([...Object.keys(this.K), ...Object.keys(this.A)]); },
      async pair(d) { const r = await http('GET', `http://${d.host}:8060/query/device-info`); const m = r.text.match(/<friendly-device-name>([^<]*)/); if (m) d.name = d.name || m[1]; return d; },
      async send(d, key) {
        const r = await http('POST', `http://${d.host}:8060/` + (this.A[key] ? 'launch/' + this.A[key] : 'keypress/' + this.K[key]), { body: '' });
        if (r.status === 403) throw new Error('Am Roku: Einstellungen › System › Erweitert › „Steuerung per Mobil-App“ auf „Aktiviert“ stellen.');
      },
    },

    /* ---------- iRobot Roomba (lokal, MQTT) ---------- */
    roomba: {
      title: 'iRobot Roomba', robot: true,
      keys() { return new Set(); },
      async password(host) {
        const s = new Sock(host, 8883, 'tls'); await s.ready;
        s.send(hex2b('f005efcc3b2900'));
        const data = await s.waitFor(() => (s.buf.length >= 7 && s.buf.length >= s.buf[1] + 2) || (s.buf.length === 7 && s.buf[6] === 3) ? s.buf : undefined, 10000);
        s.close();
        if (data.length <= 7 && data[6] === 3) throw new Error('Dieses Modell gibt sein Passwort nur über die iRobot-Cloud heraus.');
        return unutf8(data.slice(7)).replace(/\0+$/, '');
      },
      mqStr: s => { const b = utf8(s); return cat(new Uint8Array([b.length >> 8, b.length & 255]), b); },
      mqPkt(type, body) { return cat(new Uint8Array([type, ...PB.vint(body.length)]), body); },
      async conn(d) {
        if (conns[d.id]) return conns[d.id];
        const s = new Sock(d.host, 8883, 'tls', d.fp); await s.ready;
        const c = { s, state: {}, close() { clearInterval(c.ping); s.close(); } };
        s.send(this.mqPkt(0x10, cat(new Uint8Array([0, 4, 77, 81, 84, 84, 4, 0xc2, 0, 60]), this.mqStr(d.blid), this.mqStr(d.blid), this.mqStr(d.pass))));
        await new Promise((res, rej) => {
          const t = setTimeout(() => rej(new Error('Roboter antwortet nicht')), 10000);
          s.ondata = b => {
            s.buf = cat(s.buf, b);
            for (;;) {
              if (s.buf.length < 2) return;
              let n = 0, m = 1, i = 1, x;
              do { if (i >= s.buf.length) return; x = s.buf[i++]; n += (x & 127) * m; m *= 128; } while (x & 128);
              if (s.buf.length < i + n) return;
              const h0 = s.buf[0], type = h0 >> 4, body = s.buf.slice(i, i + n); s.buf = s.buf.slice(i + n);
              if (type === 2) { clearTimeout(t); body[1] === 0 ? res() : rej(new Error('Roboter lehnt ab – Passwort falsch? Bitte neu hinzufügen.')); }
              else if (type === 3) {
                const tl = (body[0] << 8) | body[1]; const qos = (h0 & 6) ? 2 : 0;
                try { const j = JSON.parse(unutf8(body.slice(2 + tl + qos))); const rep = j.state && j.state.reported; if (rep) { Object.assign(c.state, rep); if (c.onstate) c.onstate(c.state); } } catch {}
              }
            }
          };
          s.onclose = e => { clearTimeout(t); rej(e); };
        });
        if (!d.fp && s.info.fp) d.fp = s.info.fp;
        c.ping = setInterval(() => { try { s.send(new Uint8Array([0xc0, 0])); } catch {} }, 30000);
        s.onclose = () => { clearInterval(c.ping); if (conns[d.id] === c) delete conns[d.id]; };
        conns[d.id] = c; return c;
      },
      async cmd(d, command) {
        const c = await this.conn(d); idle(d, c);
        const payload = utf8(JSON.stringify({ command, time: Math.floor(Date.now() / 1000), initiator: 'localApp' }));
        c.s.send(this.mqPkt(0x30, cat(this.mqStr('cmd'), payload)));
      },
      status(st) {
        const ph = { charge: 'lädt', run: 'saugt', stop: 'gestoppt', pause: 'pausiert', hmUsrDock: 'fährt zur Station', hmPostMsn: 'fährt zur Station', hmMidMsn: 'fährt zum Laden', stuck: '⚠ steckt fest', evac: 'entleert' };
        const ms = st.cleanMissionStatus || {};
        return [st.batPct != null ? '🔋 ' + st.batPct + ' %' : '', ph[ms.phase] || ms.phase || '', st.bin && st.bin.full ? '🗑 Behälter voll' : ''].filter(Boolean).join(' · ');
      },
    },

    /* ---------- Philips Hue ---------- */
    hue: {
      title: 'Philips Hue Bridge', lights: true,
      keys() { return new Set(); },
      async pair(d) {
        for (let i = 0; i < 30; i++) {
          const r = (await http('POST', `http://${d.host}/api`, { body: JSON.stringify({ devicetype: 'pcremote#handy' }) })).json();
          if (r[0] && r[0].success) { d.user = r[0].success.username; return d; }
          await sleep(1000);
        }
        throw new Error('Knopf auf der Hue Bridge wurde nicht gedrückt.');
      },
      async list(d) {
        const j = (await http('GET', `http://${d.host}/api/${d.user}/lights`)).json();
        if (Array.isArray(j)) throw new Error('Hue Bridge lehnt ab – bitte neu hinzufügen.');
        return Object.entries(j).map(([id, l]) => ({ id, name: l.name, on: l.state.on, bri: l.state.bri != null ? Math.round(l.state.bri / 2.54) : null }));
      },
      set(d, id, st) { const s = {}; if (st.on != null) s.on = st.on; if (st.bri != null) { s.bri = Math.max(1, Math.round(st.bri * 2.54)); s.on = true; } return http('PUT', `http://${d.host}/api/${d.user}/${id === 'all' ? 'groups/0/action' : 'lights/' + id + '/state'}`, { body: JSON.stringify(s) }); },
    },

    /* ---------- Shelly (Steckdosen, Schalter) ---------- */
    shelly: {
      title: 'Shelly', lights: true,
      keys() { return new Set(); },
      async pair(d) { const j = (await http('GET', `http://${d.host}/shelly`)).json(); d.gen = j.gen || 1; d.name = d.name || j.name || j.id || j.type || 'Shelly'; return d; },
      async list(d) {
        if (d.gen >= 2) {
          const out = [];
          for (let i = 0; i < 4; i++) { const r = await http('GET', `http://${d.host}/rpc/Switch.GetStatus?id=${i}`); if (r.status !== 200) break; out.push({ id: i, name: 'Schalter ' + (i + 1), on: !!r.json().output, bri: null }); }
          return out;
        }
        const j = (await http('GET', `http://${d.host}/status`)).json();
        if (j.lights) return j.lights.map((l, i) => ({ id: 'l' + i, name: 'Licht ' + (i + 1), on: l.ison, bri: l.brightness ?? null }));
        return (j.relays || []).map((r, i) => ({ id: i, name: 'Schalter ' + (i + 1), on: r.ison, bri: null }));
      },
      // Einschalten mit Auto-Aus (Timer läuft in der Steckdose selbst, auch wenn die App zu ist)
      async setTimed(d, id, secs) {
        if (d.gen >= 2) return http('GET', `http://${d.host}/rpc/Switch.Set?id=${id}&on=true&toggle_after=${secs}`);
        return http('GET', `http://${d.host}/relay/${id}?turn=on&timer=${secs}`);
      },
      async set(d, id, st) {
        if (d.gen >= 2) return http('GET', `http://${d.host}/rpc/Switch.Set?id=${id}&on=${!!st.on}`);
        if (String(id).startsWith('l')) return http('GET', `http://${d.host}/light/${String(id).slice(1)}?` + (st.bri != null ? 'turn=on&brightness=' + st.bri : 'turn=' + (st.on ? 'on' : 'off')));
        return http('GET', `http://${d.host}/relay/${id}?turn=${st.on ? 'on' : 'off'}`);
      },
    },

    /* ---------- Tasmota ---------- */
    tasmota: {
      title: 'Tasmota', lights: true,
      keys() { return new Set(); },
      async pair(d) { const j = (await http('GET', `http://${d.host}/cm?cmnd=Status`)).json(); d.name = d.name || (j.Status && (j.Status.DeviceName || j.Status.FriendlyName[0])) || 'Tasmota'; return d; },
      async list(d) { const j = (await http('GET', `http://${d.host}/cm?cmnd=State`)).json(); return [{ id: 1, name: d.name, on: j.POWER === 'ON' || j.POWER1 === 'ON', bri: j.Dimmer ?? null }]; },
      set(d, id, st) { return http('GET', `http://${d.host}/cm?cmnd=` + encodeURIComponent(st.bri != null ? 'Dimmer ' + st.bri : 'Power ' + (st.on ? 'On' : 'Off'))); },
    },

    /* ---------- WLED (LED-Streifen) ---------- */
    wled: {
      title: 'WLED', lights: true,
      keys() { return new Set(); },
      async pair(d) { const j = (await http('GET', `http://${d.host}/json/info`)).json(); d.name = d.name || j.name || 'WLED'; return d; },
      async list(d) { const j = (await http('GET', `http://${d.host}/json/state`)).json(); return [{ id: 0, name: d.name, on: j.on, bri: Math.round(j.bri / 2.55) }]; },
      set(d, id, st) { const s = {}; if (st.on != null) s.on = st.on; if (st.bri != null) { s.bri = Math.round(st.bri * 2.55); s.on = true; } return http('POST', `http://${d.host}/json/state`, { body: JSON.stringify(s), headers: { 'Content-Type': 'application/json' } }); },
    },
  };

  /* ---------- Bluetooth: SwitchBot (Knopfdrücker, Vorhang, Steckdose) ---------- */
  const SB = { svc: 'cba20d00-224d-11e6-9fb8-0002a5d5c51b', wr: 'cba20002-224d-11e6-9fb8-0002a5d5c51b', nt: 'cba20003-224d-11e6-9fb8-0002a5d5c51b' };
  const hexb = h => hex2b(h.replace(/\s/g, ''));
  drivers.switchbot = {
    title: 'SwitchBot (Bluetooth)', ui: true,
    keys() { return new Set(); },
    models: { bot: 'Knopfdrücker', curtain: 'Vorhang', plug: 'Steckdose' },
    // Typ aus den Werbedaten des Geräts (erstes Byte = Modellbuchstabe)
    typeOf(dev) {
      const sd = dev.sd || {}; const v = sd['0000fd3d-0000-1000-8000-00805f9b34fb'] || sd['00000d00-0000-1000-8000-00805f9b34fb'];
      const t = v ? String.fromCharCode(parseInt(v.slice(0, 2), 16) & 0x7f) : '';
      return { H: 'bot', c: 'curtain', '{': 'curtain', g: 'plug', j: 'plug' }[t] || (/wohand/i.test(dev.name) ? 'bot' : /wocurtain/i.test(dev.name) ? 'curtain' : null);
    },
    cmd(d, what, arg) {
      const C = {
        bot: { press: '570100', on: '570101', off: '570102' },
        plug: { on: '570f50010180', off: '570f50010100' },
        curtain: { open: '570f450105ff00', close: '570f450105ff64', pause: '570f45010001', pos: '570f450105ff' + (arg != null ? (arg & 255).toString(16).padStart(2, '0') : '00') },
      };
      return (C[d.model] || {})[what];
    },
    async send(d, what, arg) {
      const c = this.cmd(d, what, arg); if (!c) throw new Error('Das kann dieses Gerät nicht');
      const got = await bleTx(d.addr, [{ op: 'n', s: SB.svc, c: SB.nt }, { op: 'w', s: SB.svc, c: SB.wr, d: b64e(hexb(c)) }, { op: 'g', ms: 2500 }]);
      const r = got[0];
      if (r && r.length && r[0] !== 1) throw new Error(r[0] === 5 ? 'Das Gerät verlangt ein Passwort/Schlüssel (in der SwitchBot-App deaktivieren) – dieses wird noch nicht unterstützt.' : 'Gerät hat den Befehl abgelehnt (Code ' + r[0] + ')');
      if (!r || !r.length) return 'Gesendet (keine Bestätigung vom Gerät)';
    },
    ui(d, body) {
      const m = d.model;
      const B = (k, txt, a) => `<button class="tile" data-w="${k}" ${a != null ? `data-a="${a}"` : ''}>${txt}</button>`;
      let h = '<div class="robot"><div class="rbig">' + (m === 'curtain' ? '🪟' : m === 'plug' ? '🔌' : '🔘') + '</div><div class="mut">Bluetooth – Handy muss in der Nähe sein</div></div>';
      if (m === 'bot') h += '<div class="grid g3">' + B('press', '👆<span>Drücken</span>') + B('on', '🟢<span>An</span>') + B('off', '⚪<span>Aus</span>') + '</div>';
      else if (m === 'plug') h += '<div class="grid g2">' + B('on', '🟢<span>An</span>') + B('off', '⚪<span>Aus</span>') + '</div>';
      else h += '<div class="grid g3">' + B('open', '⬆<span>Öffnen</span>') + B('pause', '⏸<span>Stopp</span>') + B('close', '⬇<span>Schließen</span>') + '</div>' + '<input type="range" id="sbPos" min="0" max="100" value="0" class="wide"><p class="hint">Schieberegler: 0 % = offen, 100 % = geschlossen</p>';
      h += '<p class="hint">Die SwitchBot-App sollte beim Benutzen geschlossen sein. Geräte mit aktivem Passwort/Schlüssel werden noch nicht unterstützt.</p><div class="rrow foot"><button class="btn" data-ren>✏️ Umbenennen</button><button class="btn" data-del>🗑 Entfernen</button></div>';
      body.innerHTML = h; footer(d, body);
      const run = async (w, a, el) => { if (el) el.disabled = true; say('Verbinde…'); try { const msg = await drivers.switchbot.send(d, w, a); say(msg || 'Gesendet ✓'); } catch (e) { say(e.message, true); } if (el) el.disabled = false; };
      body.querySelectorAll('[data-w]').forEach(b => b.onclick = () => run(b.dataset.w, null, b));
      const pos = body.querySelector('#sbPos'); if (pos) pos.onchange = () => run('pos', +pos.value);
    },
  };

  /* ---------- Bluetooth: Govee-Lampen/-Streifen ---------- */
  const GV = { svc: '00010203-0405-0607-0809-0a0b0c0d1910', wr: '00010203-0405-0607-0809-0a0b0c0d2b11' };
  const goveePkt = (type, ...payload) => { const p = new Uint8Array(20); p[0] = 0x33; p[1] = type; payload.forEach((b, i) => { p[2 + i] = b & 255; }); let x = 0; for (let i = 0; i < 19; i++) x ^= p[i]; p[19] = x; return p; };
  drivers.govee = {
    title: 'Govee (Bluetooth)', lights: true,
    keys() { return new Set(); },
    pkt: goveePkt,
    async list(d) { return [{ id: 0, name: d.name, on: !!d.on, bri: d.bri != null ? d.bri : 100 }]; },
    async set(d, id, st) {
      const w = p => ({ op: 'w', s: GV.svc, c: GV.wr, d: b64e(p), nr: true });
      const steps = [];
      if (st.on != null) { steps.push(w(goveePkt(0x01, st.on ? 1 : 0))); d.on = !!st.on; }
      if (st.bri != null) { steps.push(w(goveePkt(0x04, Math.max(1, Math.round(st.bri * 2.54))))); d.bri = st.bri; d.on = true; }
      if (st.rgb) { const [r, g, b] = st.rgb; steps.push(w(goveePkt(0x05, 0x02, r, g, b))); d.on = true; }
      save(d);
      await bleTx(d.addr, steps);
    },
  };

  function wake(mac) { try { if (hasN('wol')) N.wol(mac); } catch {} }

  /* ================================================================ Speicher ================================================================ */
  const store = {
    get list() { try { return JSON.parse(localStorage.home || '[]'); } catch { return []; } },
    set list(v) { localStorage.home = JSON.stringify(v); if (typeof backupState === 'function') backupState(); },
  };
  const get = id => store.list.find(d => d.id === id);
  function save(d) { const l = store.list; const i = l.findIndex(x => x.id === d.id); if (i >= 0) l[i] = d; else l.push(d); store.list = l; }
  function remove(id) { dropConn(id); store.list = store.list.filter(d => d.id !== id); }
  const newId = () => 'h' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);

  const ICON = { tv: '📺', projector: '📽', soundbar: '🔊', receiver: '🎚', speaker: '🔈', streaming: '📡', settop: '📡', bluray: '💿', console: '🎮', monitor: '🖥',
    ac: '❄️', fan: '🌀', purifier: '🍃', heater: '🔥', humidifier: '💧', light: '💡', fireplace: '🔥', vacuum: '🤖', audio: '📻',
    samsung: '📺', lg: '📺', atv: '📺', roku: '📺', roomba: '🤖', hue: '💡', govee: '💡', ps: '🎮', btpad: '🎮', switchbot: '🔘', shelly: '🔌', tasmota: '🔌', wled: '🌈', coffee: '☕' };
  const iconOf = d => d.icon || ICON[d.kind === 'ir' ? d.cat : d.kind] || '📦';

  /* ================================================================ Handy als Tastatur & Controller (Bluetooth) ================================================================ */
  const Hid = {
    state: 'off', name: '', addr: '', err: '', subs: [],
    ok() { try { return hasN('hidInfo') && JSON.parse(N.hidInfo()).ok; } catch { return false; } },
    on(f) { this.subs.push(f); return () => { this.subs = this.subs.filter(x => x !== f); }; },
    emit() { this.subs.slice().forEach(f => { try { f(this); } catch {} }); },
    wait(states, ms) {
      return new Promise((res, rej) => {
        if (states.includes(this.state)) return res();
        const t = setTimeout(() => { off(); rej(new Error(this.err || 'Keine Antwort – ist Bluetooth an?')); }, ms);
        const off = this.on(() => { if (states.includes(this.state)) { clearTimeout(t); off(); res(); } else if (this.err && this.state === 'error') { clearTimeout(t); off(); rej(new Error(this.err)); } });
      });
    },
    async ready() { if (this.state === 'off' || this.state === 'error') { this.err = ''; this.state = 'starting'; this.emit(); N.hidStart(); } await this.wait(['ready', 'connected'], 10000); },
    devices() { try { return JSON.parse(N.hidDevices() || '[]'); } catch { return []; } },
    async connect(addr) {
      await this.ready();
      if (this.state === 'connected' && this.addr === addr) return;
      const r = N.hidConnect(addr); if (r !== 'ok') throw new Error(r);
      await this.wait(['connected'], 12000);
    },
    send(id, bytes) { return !!(hasN('hidSend') && N.hidSend(id, b64e(Uint8Array.from(bytes)))); },
    stop() { if (hasN('hidStop')) N.hidStop(); this.state = 'off'; this.emit(); },
  };
  window.nativeHid = (kind, name, addr) => {
    if (kind === 'ready') { if (Hid.state !== 'connected') Hid.state = 'ready'; }
    else if (kind === 'connected') { Hid.state = 'connected'; Hid.name = name; Hid.addr = addr; }
    else if (kind === 'disconnected') { if (Hid.addr === addr) { Hid.state = 'ready'; Hid.addr = ''; Hid.name = ''; } }
    else if (kind === 'unregistered') { Hid.state = 'off'; }
    else if (kind === 'error') { Hid.state = 'error'; Hid.err = name; }
    Hid.emit();
  };

  // Tastatur: Zeichen -> USB-Tastencode (+ Umschalt/AltGr). Der Empfänger bestimmt das Layout (meist DE oder US).
  const KB = {
    layout: () => localStorage.homeKbLayout || 'de',
    SHIFT: 0x02, ALTGR: 0x40,
    map(ch, layout) {
      const U = {}; // Zeichen -> [Modifier, Code]
      for (let i = 0; i < 26; i++) { U[String.fromCharCode(97 + i)] = [0, 4 + i]; U[String.fromCharCode(65 + i)] = [2, 4 + i]; }
      '1234567890'.split('').forEach((c, i) => { U[c] = [0, 0x1e + i]; });
      Object.assign(U, { ' ': [0, 0x2c], '\n': [0, 0x28], '\t': [0, 0x2b] });
      if (layout === 'us') {
        '!@#$%^&*()'.split('').forEach((c, i) => { U[c] = [2, 0x1e + i]; });
        Object.assign(U, { '-': [0, 0x2d], '_': [2, 0x2d], '=': [0, 0x2e], '+': [2, 0x2e], '[': [0, 0x2f], '{': [2, 0x2f], ']': [0, 0x30], '}': [2, 0x30], '\\': [0, 0x31], '|': [2, 0x31],
          ';': [0, 0x33], ':': [2, 0x33], "'": [0, 0x34], '"': [2, 0x34], '`': [0, 0x35], '~': [2, 0x35], ',': [0, 0x36], '<': [2, 0x36], '.': [0, 0x37], '>': [2, 0x37], '/': [0, 0x38], '?': [2, 0x38] });
      } else {
        Object.assign(U, { y: [0, 0x1d], Y: [2, 0x1d], z: [0, 0x1c], Z: [2, 0x1c],
          '!': [2, 0x1e], '"': [2, 0x1f], '§': [2, 0x20], '$': [2, 0x21], '%': [2, 0x22], '&': [2, 0x23], '/': [2, 0x24], '(': [2, 0x25], ')': [2, 0x26], '=': [2, 0x27],
          'ß': [0, 0x2d], '?': [2, 0x2d], '´': [0, 0x2e], '`': [2, 0x2e], 'ü': [0, 0x2f], 'Ü': [2, 0x2f], '+': [0, 0x30], '*': [2, 0x30], '#': [0, 0x32], "'": [2, 0x32],
          'ö': [0, 0x33], 'Ö': [2, 0x33], 'ä': [0, 0x34], 'Ä': [2, 0x34], '^': [0, 0x35], '°': [2, 0x35], ',': [0, 0x36], ';': [2, 0x36], '.': [0, 0x37], ':': [2, 0x37],
          '-': [0, 0x38], '_': [2, 0x38], '<': [0, 0x64], '>': [2, 0x64],
          '@': [0x40, 0x14], '€': [0x40, 0x08], '[': [0x40, 0x25], ']': [0x40, 0x26], '{': [0x40, 0x24], '}': [0x40, 0x27], '\\': [0x40, 0x2d], '|': [0x40, 0x64], '~': [0x40, 0x30] });
      }
      return U[ch] || null;
    },
    report(mod, codes) { const r = [mod & 255, 0, 0, 0, 0, 0, 0, 0]; codes.slice(0, 6).forEach((c, i) => { r[2 + i] = c; }); return r; },
    tap(mod, code) { Hid.send(1, this.report(mod, [code])); return sleep(18).then(() => Hid.send(1, this.report(0, []))).then(() => sleep(18)); },
    async type(text) { let skipped = 0; for (const ch of String(text)) { const k = this.map(ch, this.layout()); if (!k) { skipped++; continue; } await this.tap(k[0], k[1]); } return skipped; },
    media(usage) { Hid.send(3, [usage & 255, usage >> 8]); return sleep(30).then(() => Hid.send(3, [0, 0])); },
  };
  const MEDIA = { playpause: 0xcd, next: 0xb5, prev: 0xb6, vol_up: 0xe9, vol_down: 0xea, mute: 0xe2, home: 0x223, back: 0x224, menu: 0x40, ff: 0xb3, rew: 0xb4, stop: 0xb7 };

  // Controller: 16 Tasten, Steuerkreuz, 2 Sticks, 2 Trigger (Belegung wie bei Android/Linux-Gamepads)
  const Pad = {
    btn: 0, hat: 0, ax: [128, 128, 128, 128], lt: 0, rt: 0, timer: null, dirty: false,
    BTN: { a: 0, b: 1, x: 3, y: 4, l1: 6, r1: 7, l2: 8, r2: 9, select: 10, start: 11, home: 12, l3: 13, r3: 14 },
    report() { return [this.btn & 255, this.btn >> 8, this.hat & 15, this.ax[0], this.ax[1], this.ax[2], this.ax[3], this.lt, this.rt]; },
    set(name, down) { const b = 1 << this.BTN[name]; this.btn = down ? this.btn | b : this.btn & ~b; if (name === 'l2') this.lt = down ? 255 : 0; if (name === 'r2') this.rt = down ? 255 : 0; this.dirty = true; this.flush(); },
    dpad(dirs) { // dirs: {up,down,left,right}
      const u = dirs.up, d = dirs.down, l = dirs.left, r = dirs.right;
      this.hat = u && r ? 2 : r && d ? 4 : d && l ? 6 : l && u ? 8 : u ? 1 : r ? 3 : d ? 5 : l ? 7 : 0; this.dirty = true; this.flush();
    },
    stick(which, x, y) { const i = which === 'l' ? 0 : 2; this.ax[i] = Math.max(0, Math.min(255, Math.round(128 + x * 127))); this.ax[i + 1] = Math.max(0, Math.min(255, Math.round(128 + y * 127))); this.dirty = true; },
    flush() { if (this.dirty) { this.dirty = false; Hid.send(2, this.report()); } },
    start() { this.stop(); this.timer = setInterval(() => this.flush(), 20); },
    stop() { clearInterval(this.timer); this.timer = null; },
    release() { this.btn = 0; this.hat = 0; this.ax = [128, 128, 128, 128]; this.lt = 0; this.rt = 0; this.stop(); if (Hid.state === 'connected') Hid.send(2, this.report()); },
  };

  const typeOf = d => d.type || (d.kind === 'ir' ? (d.cat === 'console' ? 'console' : 'tv') : ({ ps: 'console', btpad: 'pc' }[d.kind] || 'tv'));
  const BRAND_NOTE = {
    ps: 'Sony nimmt über Bluetooth nur Original-PlayStation-Controller an. Der Controller-Modus funktioniert hier deshalb meist nicht – die Tastatur zum Tippen kann gehen. Probier es aus.',
    xbox: 'Microsoft nimmt über Bluetooth nur Original-Xbox-Controller an. Der Controller-Modus funktioniert hier deshalb meist nicht.',
    switch: 'Nintendo nimmt über Bluetooth nur eigene Controller an. Der Controller-Modus funktioniert hier meist nicht.',
  };

  /* ---------- Kaffeemaschine (an einer Shelly-/Tasmota-Steckdose) ---------- */
  drivers.coffee = {
    title: 'Kaffeemaschine', ui: true, keys() { return new Set(); },
    plug(d) { const p = get(d.plug); if (!p) throw new Error('Die Steckdose gibt es nicht mehr'); return p; },
    canTimer(d) { try { return this.plug(d).kind === 'shelly'; } catch { return false; } },
    async status(d) { const p = this.plug(d); const l = await drivers[p.kind].list(p); const x = l.find(y => String(y.id) === String(d.ch)) || l[0]; return !!(x && x.on); },
    async on(d, mins) {
      const p = this.plug(d);
      if (mins && p.kind === 'shelly') return void await drivers.shelly.setTimed(p, d.ch, mins * 60);
      await drivers[p.kind].set(p, d.ch, { on: true });
    },
    async off(d) { const p = this.plug(d); await drivers[p.kind].set(p, d.ch, { on: false }); },
    ui(d, body) {
      const drv = this; let mins = d.cfMin == null ? 30 : d.cfMin;
      const tm = drv.canTimer(d);
      body.innerHTML = `<div class="robot"><div class="rbig">☕</div><div id="cfSt" class="mut">Prüfe…</div></div>
        <button class="btn primary big" id="cfOn">☕ Kaffee kochen</button>
        ${tm ? `<p class="hint">Automatisch ausschalten nach:</p><div class="seg" id="cfT">${[[15, '15 Min'], [30, '30 Min'], [45, '45 Min'], [60, '60 Min'], [0, 'nie']].map(([m, t]) => `<button data-m="${m}" class="${m === mins ? 'on' : ''}">${t}</button>`).join('')}</div>` : '<p class="hint">Auto-Aus gibt es nur mit einer Shelly-Steckdose. Mit Tasmota bitte selbst ausschalten.</p>'}
        <button class="btn" id="cfOff">⏹ Ausschalten</button>
        <p class="hint">Gilt für Maschinen, die beim Einschalten sofort loslegen (Filter-, Pad-, Kapselmaschinen). Wasser und Kaffee vorher einfüllen. Lass Heizgeräte nicht ohne Auto-Aus unbeaufsichtigt laufen.</p>
        <div class="rrow foot"><button class="btn" data-ren>✏️ Umbenennen</button><button class="btn" data-del>🗑 Entfernen</button></div>`;
      footer(d, body);
      const st = body.querySelector('#cfSt');
      const refresh = async () => { try { st.textContent = (await drv.status(d)) ? '🟢 Läuft' : '⚪ Aus'; } catch (e) { st.textContent = '⚠ ' + e.message; } };
      body.querySelectorAll('#cfT [data-m]').forEach(b => b.onclick = () => { mins = +b.dataset.m; d.cfMin = mins; save(d); body.querySelectorAll('#cfT [data-m]').forEach(x => x.classList.toggle('on', x === b)); });
      body.querySelector('#cfOn').onclick = async () => { try { await drv.on(d, tm ? mins : 0); say(tm && mins ? 'Kaffee läuft, aus nach ' + mins + ' Min' : 'Kaffee läuft'); } catch (e) { say(e.message, true); } refresh(); };
      body.querySelector('#cfOff').onclick = async () => { try { await drv.off(d); say('Ausgeschaltet'); } catch (e) { say(e.message, true); } refresh(); };
      refresh();
    }
  };
  async function addCoffee() {
    const plugs = store.list.filter(x => (x.kind === 'shelly' || x.kind === 'tasmota'));
    if (!plugs.length) return say('Füge zuerst eine Shelly- oder Tasmota-Steckdose hinzu („Im WLAN suchen“), an der die Maschine hängt.', true);
    const items = [];
    for (const p of plugs) {
      let l = []; try { l = (await drivers[p.kind].list(p)).filter(x => !String(x.id).startsWith('l')); } catch {}
      for (const x of l) items.push(['🔌 ' + p.name + (l.length > 1 ? ' · ' + x.name : ''), p.id + '|' + x.id]);
    }
    if (!items.length) return say('Keine Steckdose erreichbar. Ist sie im WLAN?', true);
    const v = await choose('Welche Steckdose?', items); if (!v) return;
    const [pid, ch] = v.split('|');
    const name = await ask('Wie soll das Gerät heißen?', 'Kaffeemaschine'); if (name == null) return;
    const d = { id: newId(), kind: 'coffee', plug: pid, ch: isNaN(+ch) ? ch : +ch, name: name || 'Kaffeemaschine', type: 'tv' };
    save(d); render(); open(d.id);
  }

  drivers.ps = { title: 'PlayStation', console: true, keys() { return new Set(); } };
  drivers.btpad = {
    title: 'Bluetooth-Gerät', console: true,
    keys() { return new Set(['up', 'down', 'left', 'right', 'ok', 'back', 'home', 'menu', 'vol_up', 'vol_down', 'mute', 'playpause', 'prev', 'next']); },
    async send(d, key) {
      await hidLink(d);
      const arrows = { up: 0x52, down: 0x51, left: 0x50, right: 0x4f, ok: 0x28 };
      if (arrows[key]) return void await KB.tap(0, arrows[key]);
      if (MEDIA[key]) return void await KB.media(MEDIA[key]);
    },
  };

  // Verbindung des Geräts zum Handy-als-Tastatur herstellen
  async function hidLink(d) {
    if (!Hid.ok()) throw new Error('Dafür braucht das Handy Android 9 oder neuer mit Bluetooth.');
    await Hid.ready();
    if (Hid.state === 'connected' && (!d.btAddr || Hid.addr === d.btAddr)) return;
    if (!d.btAddr) throw new Error('Noch nicht mit dem Gerät verbunden – oben auf „Verbinden“ tippen.');
    await Hid.connect(d.btAddr);
  }

  function hidBar(d, el) {
    const draw = () => {
      const on = Hid.state === 'connected' && (!d.btAddr || Hid.addr === d.btAddr);
      el.innerHTML = `<div class="hbar ${on ? 'on' : ''}"><span>${on ? '🟢 Verbunden mit ' + escH(Hid.name || d.btName || 'Gerät') : Hid.state === 'error' ? '⚠ ' + escH(Hid.err) : '⚪ Nicht verbunden'}</span>
        <button class="btn" data-hc>${on ? 'Trennen' : 'Verbinden'}</button></div>`;
      el.querySelector('[data-hc]').onclick = () => on ? (Hid.state === 'connected' && N.hidConnect && Hid.addr && (N.hidStop(), Hid.state = 'off', Hid.emit())) : hidPicker(d);
    };
    draw(); return Hid.on(draw);
  }

  async function hidPicker(d) {
    if (!Hid.ok()) return say('Dafür braucht das Handy Android 9 oder neuer mit Bluetooth.', true);
    try { await Hid.ready(); } catch (e) { return say(e.message, true); }
    const draw = () => {
      const l = Hid.devices();
      sheet(`<h3>🔵 Mit welchem Gerät verbinden?</h3>
        <p class="hint" style="margin:0">Beim ersten Mal koppeln: 1) Am Fernseher / an der Konsole in den Bluetooth-Einstellungen „Gerät hinzufügen“ wählen. 2) Hier auf „Handy sichtbar machen“ tippen. 3) Dort „PC Remote“ auswählen und bestätigen.</p>
        <button class="btn" id="hvis">👁 Handy sichtbar machen (3 Min.)</button>
        <div class="list">${l.length ? l.map((x, i) => `<button class="btn" data-i="${i}">${escH(x.name)}${x.connected ? ' ✓' : ''}</button>`).join('') : '<p class="hint">Noch keine gekoppelten Geräte.</p>'}</div>
        <div class="row"><button class="btn" id="hre">↻ Liste aktualisieren</button><button class="btn" data-x>Schließen</button></div>`, box => {
        box.querySelector('[data-x]').onclick = closeSheet;
        box.querySelector('#hre').onclick = draw;
        box.querySelector('#hvis').onclick = () => { N.hidDiscoverable(); say('Jetzt am Gerät nach „PC Remote“ suchen'); };
        box.querySelectorAll('[data-i]').forEach(b => b.onclick = async () => {
          const x = l[+b.dataset.i]; closeSheet(); say('Verbinde mit ' + x.name + '…');
          try { await Hid.connect(x.addr); d.btAddr = x.addr; d.btName = x.name; save(d); say('Verbunden ✓'); } catch (e) { say(e.message, true); }
        });
      });
    };
    draw();
  }

  function note(d) { const n = BRAND_NOTE[d.brandKey || (d.kind === 'ps' ? 'ps' : '')]; return n ? `<p class="hint warn">⚠ ${escH(n)}</p>` : ''; }

  // ---- Controller-Oberfläche
  function padUi(d, el) {
    el.innerHTML = `<div id="hb"></div>${note(d)}
      <div class="pad">
        <div class="prow sh"><button class="pb" data-b="l2">L2</button><button class="pb" data-b="l1">L1</button><span class="sp"></span><button class="pb" data-b="r1">R1</button><button class="pb" data-b="r2">R2</button></div>
        <div class="prow mid"><div class="dp"><button class="pb u" data-d="up">▲</button><button class="pb l" data-d="left">◀</button><button class="pb r" data-d="right">▶</button><button class="pb d" data-d="down">▼</button></div>
          <div class="cn"><button class="pb sm" data-b="select">Select</button><button class="pb sm" data-b="home">⌂</button><button class="pb sm" data-b="start">Start</button></div>
          <div class="fc"><button class="pb y" data-b="y">Y</button><button class="pb x" data-b="x">X</button><button class="pb b" data-b="b">B</button><button class="pb a" data-b="a">A</button></div></div>
        <div class="prow sticks"><div class="stick" data-s="l"><i></i></div><div class="stick" data-s="r"><i></i></div></div>
      </div>
      <p class="hint">Tipp: Stick-Druck (L3/R3) = Stick doppelt antippen. Belegung wie ein Android-Gamepad.</p>
      <div class="rrow foot"><button class="btn" data-ren>✏️ Umbenennen</button><button class="btn" data-del>🗑 Entfernen</button></div>`;
    footer(d, el);
    const offBar = hidBar(d, el.querySelector('#hb'));
    if (d.btAddr && Hid.state !== 'connected') hidLink(d).catch(() => {});
    Pad.start();
    const vib = () => { if (navigator.vibrate) navigator.vibrate(8); };
    el.querySelectorAll('[data-b]').forEach(b => {
      b.onpointerdown = e => { b.setPointerCapture(e.pointerId); b.classList.add('on'); Pad.set(b.dataset.b, true); vib(); };
      b.onpointerup = b.onpointercancel = () => { b.classList.remove('on'); Pad.set(b.dataset.b, false); };
    });
    const dirs = { up: 0, down: 0, left: 0, right: 0 };
    el.querySelectorAll('[data-d]').forEach(b => {
      b.onpointerdown = e => { b.setPointerCapture(e.pointerId); b.classList.add('on'); dirs[b.dataset.d] = 1; Pad.dpad(dirs); vib(); };
      b.onpointerup = b.onpointercancel = () => { b.classList.remove('on'); dirs[b.dataset.d] = 0; Pad.dpad(dirs); };
    });
    el.querySelectorAll('[data-s]').forEach(st => {
      const k = st.querySelector('i'); let lastTap = 0;
      const move = e => {
        const r = st.getBoundingClientRect(), R = r.width / 2;
        let x = (e.clientX - r.left - R) / R, y = (e.clientY - r.top - R) / R; const m = Math.hypot(x, y); if (m > 1) { x /= m; y /= m; }
        k.style.transform = `translate(${x * R * 0.55}px,${y * R * 0.55}px)`; Pad.stick(st.dataset.s, x, y);
      };
      st.onpointerdown = e => {
        st.setPointerCapture(e.pointerId); move(e);
        const now = Date.now(); if (now - lastTap < 300) { const n = st.dataset.s + '3'; Pad.set(n, true); setTimeout(() => Pad.set(n, false), 80); } lastTap = now;
      };
      st.onpointermove = e => { if (st.hasPointerCapture(e.pointerId)) move(e); };
      st.onpointerup = st.onpointercancel = () => { k.style.transform = ''; Pad.stick(st.dataset.s, 0, 0); };
    });
    el._cleanup = () => { Pad.release(); offBar(); };
  }

  // ---- Tastatur-Oberfläche
  function kbdUi(d, el) {
    const L = KB.layout();
    const keys = [['Esc', 0x29], ['Tab', 0x2b], ['⌫', 0x2a], ['Entf', 0x4c], ['⏎', 0x28], ['↑', 0x52], ['↓', 0x51], ['←', 0x50], ['→', 0x4f], ['Pos1', 0x4a], ['Ende', 0x4d], ['Bild↑', 0x4b], ['Bild↓', 0x4e]];
    const med = [['⏮', 'prev'], ['⏯', 'playpause'], ['⏭', 'next'], ['🔉', 'vol_down'], ['🔇', 'mute'], ['🔊', 'vol_up'], ['⌂', 'home'], ['↩', 'back']];
    el.innerHTML = `<div id="hb"></div>${note(d)}
      <div class="row"><input id="kbText" placeholder="Text eintippen…" autocapitalize="off" autocorrect="off" spellcheck="false"><button class="btn primary" id="kbSend">Senden</button></div>
      <label class="chk"><input type="checkbox" id="kbLive"> Live tippen (jeder Buchstabe sofort)</label>
      <div class="seg" id="kbLay" style="margin:6px 0"><button data-l="de" class="${L === 'de' ? 'on' : ''}">Deutsch (QWERTZ)</button><button data-l="us" class="${L === 'us' ? 'on' : ''}">US (QWERTY)</button></div>
      <p class="hint" style="margin:0 0 6px">Das Layout muss zur Tastatur-Einstellung am Gerät passen.</p>
      <div class="grid g4 kbk">${keys.map(([t, c]) => `<button class="rk" data-kc="${c}">${t}</button>`).join('')}</div>
      <h2>Strg / Alt / Umschalt</h2>
      <div class="grid g4 kbk"><button class="rk" data-mod="1">Strg</button><button class="rk" data-mod="4">Alt</button><button class="rk" data-mod="2">Shift</button><button class="rk" data-mod="8">Win</button></div>
      <h2>Medien</h2><div class="grid g4 kbk">${med.map(([t, k]) => `<button class="rk" data-md="${k}">${t}</button>`).join('')}</div>
      <div class="rrow foot"><button class="btn" data-ren>✏️ Umbenennen</button><button class="btn" data-del>🗑 Entfernen</button></div>`;
    footer(d, el);
    const offBar = hidBar(d, el.querySelector('#hb'));
    if (d.btAddr && Hid.state !== 'connected') hidLink(d).catch(() => {});
    const run = f => async (...a) => { try { await hidLink(d); await f(...a); } catch (e) { say(e.message, true); } };
    const mods = { v: 0 };
    el.querySelectorAll('[data-mod]').forEach(b => b.onclick = () => { mods.v ^= +b.dataset.mod; b.classList.toggle('sel'); });
    el.querySelectorAll('[data-kc]').forEach(b => b.onclick = run(async () => { await KB.tap(mods.v, +b.dataset.kc); mods.v = 0; el.querySelectorAll('[data-mod]').forEach(x => x.classList.remove('sel')); }));
    el.querySelectorAll('[data-md]').forEach(b => b.onclick = run(() => KB.media(MEDIA[b.dataset.md])));
    el.querySelectorAll('#kbLay [data-l]').forEach(b => b.onclick = () => { localStorage.homeKbLayout = b.dataset.l; el.querySelectorAll('#kbLay button').forEach(x => x.classList.toggle('on', x === b)); });
    const inp = el.querySelector('#kbText');
    const send = run(async () => { const sk = await KB.type(inp.value); inp.value = ''; if (sk) say(sk + ' Zeichen gibt es auf der Tastatur nicht'); });
    el.querySelector('#kbSend').onclick = send;
    inp.onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); send(); } };
    let prev = '';
    inp.oninput = e => {
      if (!el.querySelector('#kbLive').checked) return;
      const v = inp.value;
      if (v.length > prev.length && v.startsWith(prev)) run(() => KB.type(v.slice(prev.length)))();
      else if (v.length < prev.length) run(async () => { for (let i = 0; i < prev.length - v.length; i++) await KB.tap(0, 0x2a); })();
      prev = v;
    };
    el._cleanup = () => { offBar(); };
  }

  // ---- Umschalter: Fernbedienung / Controller / Tastatur
  function modesOf(d) {
    const m = []; const drv = drivers[d.kind];
    if (drv.keys(d).size > 0) m.push(['remote', typeOf(d) === 'console' && d.kind === 'ir' ? '📺 Menü' : '📺 Fernbedienung']);
    if (Hid.ok()) m.push(['pad', '🎮 Controller'], ['kbd', '⌨️ Tastatur']);
    return m;
  }
  function showMode(d, body) {
    if (body._main && body._main._cleanup) body._main._cleanup();
    const modes = modesOf(d);
    let cur = d.mode;
    if (!modes.some(m => m[0] === cur)) cur = typeOf(d) === 'console' && modes.some(m => m[0] === 'pad') ? 'pad' : (modes[0] ? modes[0][0] : 'remote');
    body.innerHTML = (modes.length > 1 ? `<div class="seg rmode">${modes.map(([k, t]) => `<button data-m="${k}" class="${k === cur ? 'on' : ''}">${t}</button>`).join('')}</div>` : '') + '<div id="rcMain"></div>';
    body.querySelectorAll('[data-m]').forEach(b => b.onclick = () => { d.mode = b.dataset.m; save(d); showMode(d, body); });
    const main = body.querySelector('#rcMain'); body._main = main;
    if (cur === 'pad') padUi(d, main); else if (cur === 'kbd') kbdUi(d, main); else remoteUi(d, main);
  }

  // ---- Bluetooth-Gerät hinzufügen (Controller & Tastatur)
  async function btPadSetup() {
    if (!N) return say('Das geht nur in der PC-Remote-App auf dem Handy.', true);
    if (!Hid.ok()) return say('Dafür braucht das Handy Android 9 oder neuer mit Bluetooth.', true);
    const t = await choose('Was möchtest du steuern?', [['📺 Fernseher / TV-Box (Android TV, Fire TV, Shield)', 'tv'], ['🎮 PlayStation', 'ps'], ['🎮 Xbox', 'xbox'], ['🎮 Nintendo Switch', 'switch'], ['💻 PC / Laptop / Tablet', 'pc']]);
    if (!t) return;
    const names = { tv: 'TV-Box', ps: 'PlayStation', xbox: 'Xbox', switch: 'Switch', pc: 'Computer' };
    const name = await ask('Wie soll das Gerät heißen?', names[t]); if (name == null) return;
    const d = { id: newId(), kind: t === 'ps' ? 'ps' : 'btpad', type: t === 'tv' ? 'tv' : t === 'pc' ? 'pc' : 'console', brandKey: t, name: name || names[t], mode: t === 'tv' || t === 'pc' ? 'remote' : 'pad' };
    save(d); render(); open(d.id);
    setTimeout(() => hidPicker(d), 300);
  }

  /* ================================================================ Oberfläche ================================================================ */
  const $h = s => document.querySelector(s);
  const escH = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const say = (m, e) => (typeof toast === 'function' ? toast(m, e) : console.log(m));

  function render() {
    const box = $h('#homeList'); if (!box) return;
    const l = store.list;
    box.innerHTML = l.length ? l.map(d => `<div class="hcard" data-id="${d.id}"><span class="hi">${iconOf(d)}</span><div class="hn">${escH(d.name)}</div>
      <div class="hs">${escH(d.kind === 'ir' ? 'Infrarot · ' + d.brand : (drivers[d.kind] || {}).title || '')}</div>
      ${drivers[d.kind] && (drivers[d.kind].lights || drivers[d.kind].robot || drivers[d.kind].ui || drivers[d.kind].console) ? '' : '<button class="hp" data-p>⏻</button>'}</div>`).join('')
      : '<p class="hint">Noch keine Geräte. Tippe auf „+ Gerät hinzufügen“ – Fernseher, Konsole, Saugroboter, Licht, Klimaanlage …</p>';
    box.querySelectorAll('.hcard').forEach(c => {
      c.onclick = e => { if (e.target.closest('[data-p]')) return; open(c.dataset.id); };
      const p = c.querySelector('[data-p]'); if (p) p.onclick = () => press(get(c.dataset.id), 'power');
    });
    if (typeof Auto !== 'undefined') Auto.render();
    const ir = irInfo();
    $h('#homeHint').textContent = ir.has ? '📡 Dein Handy hat einen Infrarot-Sender – damit lassen sich auch ältere Geräte steuern.' : (N ? 'ℹ️ Dein Handy hat keinen Infrarot-Sender – es gehen nur Geräte im WLAN.' : '');
  }

  async function press(d, key, quiet) {
    if (!d) return;
    try {
      const msg = await drivers[d.kind].send(d, key);
      save(d);  // z. B. neuer Token
      if (msg) say(msg);
    } catch (e) { if (!quiet) say(e.message, true); }
  }

  /* ---------- Fernbedienung ---------- */
  let curDev = null;
  function open(id) {
    const d = get(id); if (!d) return; curDev = d;
    const ov = $h('#rcOv'); ov.classList.remove('hidden');
    const drv = drivers[d.kind];
    $h('#rcName').textContent = d.name;
    $h('#rcState').textContent = drv.title + (d.kind === 'switchbot' ? '' : d.model ? ' · ' + d.model : '') + (d.kind !== 'ir' ? ' · ' + ({ tv: 'Fernseher', console: 'Konsole', pc: 'Computer' }[typeOf(d)] || '') : '');
    if (d.kind === 'ir') $h('#rcState').textContent = 'Infrarot · ' + d.brand + ' · ' + d.model;
    const body = $h('#rcBody');
    if (drv.ui) return drv.ui(d, body);
    if (drv.robot) return robotUi(d, body);
    if (drv.lights) return lightsUi(d, body);
    showMode(d, body);
  }
  function remoteUi(d, body) {
    const drv = drivers[d.kind];
    const k = drv.keys(d);
    const B = (key, txt, cls = '') => k.has(key) ? `<button class="rk ${cls}" data-k="${key}">${txt}</button>` : `<span class="rk none ${cls}"></span>`;
    const tvLike = d.kind !== 'ir' || ['tv', 'projector', 'streaming', 'settop', 'bluray', 'console', 'monitor', 'soundbar', 'receiver', 'speaker', 'audio'].includes(d.cat);
    let h = '';
    if (tvLike) {
      h += `<div class="rrow">${B('power', '⏻', 'pw')}${B('input', '⮂ Quelle')}${B('mute', '🔇')}</div>`;
      if (['up', 'down', 'left', 'right', 'ok'].some(x => k.has(x)))
        h += `<div class="dpad">${B('up', '▲', 'u')}${B('left', '◀', 'l')}${B('ok', 'OK', 'c')}${B('right', '▶', 'r')}${B('down', '▼', 'd')}</div>`;
      h += `<div class="rrow">${B('back', '↩ Zurück')}${B('home', '⌂ Start')}${B('menu', '☰ Menü')}</div>`;
      h += `<div class="rrow rock"><div class="rcol">${B('vol_up', '＋')}<small>Lautstärke</small>${B('vol_down', '－')}</div>
            <div class="rcol">${B('info', 'ⓘ Info')}${B('guide', '☷ Guide')}${B('exit', '✕ Exit')}</div>
            <div class="rcol">${B('ch_up', '＋')}<small>Kanal</small>${B('ch_down', '－')}</div></div>`;
      if (['play', 'pause', 'playpause', 'rew', 'ff', 'stop'].some(x => k.has(x)))
        h += `<div class="rrow">${B('rew', '⏪')}${k.has('playpause') ? B('playpause', '⏯') : B('play', '▶')}${k.has('pause') && !k.has('playpause') ? B('pause', '⏸') : B('stop', '⏹')}${B('ff', '⏩')}</div>`;
      const apps = Object.keys(APPS).filter(a => k.has(a));
      if (apps.length) h += `<div class="rrow apps">${apps.map(a => B(a, APPS[a])).join('')}</div>`;
      if (k.has('n1')) h += `<details class="rnum"><summary class="btn">🔢 Zahlen</summary><div class="grid g3">${[1, 2, 3, 4, 5, 6, 7, 8, 9].map(n => B('n' + n, n)).join('')}<span></span>${B('n0', 0)}<span></span></div></details>`;
      if (['red', 'green', 'yellow', 'blue'].some(x => k.has(x))) h += `<div class="rrow colors">${B('red', '', 'cr')}${B('green', '', 'cg')}${B('yellow', '', 'cy')}${B('blue', '', 'cb')}</div>`;
    }
    if (d.kind === 'ir') {
      h += `<h2>${tvLike ? 'Alle Tasten' : 'Tasten'}</h2><div class="grid g3 rall">${d.codes.map(([n], i) => `<button class="tile rk" data-raw="${i}">${escH(label(n))}</button>`).join('')}</div>`;
    }
    h += `<div class="rrow foot"><button class="btn" data-ren>✏️ Umbenennen</button><button class="btn" data-del>🗑 Entfernen</button></div>`;
    body.innerHTML = h;
    body.querySelectorAll('[data-k]').forEach(b => {
      let rep;
      const go = () => press(d, b.dataset.k);
      b.onclick = go;
      if (/^(vol_|ch_|up|down|left|right)/.test(b.dataset.k)) {   // gedrückt halten = wiederholen
        b.onpointerdown = () => { rep = setTimeout(function r() { go(); rep = setTimeout(r, 180); }, 500); };
        b.onpointerup = b.onpointerleave = b.onpointercancel = () => clearTimeout(rep);
      }
    });
    body.querySelectorAll('[data-raw]').forEach(b => b.onclick = () => { try { IR.send(d.codes[+b.dataset.raw][1]); } catch (e) { say(e.message, true); } });
    footer(d, body);
  }
  function footer(d, body) {
    body.querySelector('[data-ren]').onclick = async () => { const n = await ask('Name', d.name); if (n) { d.name = n; save(d); $h('#rcName').textContent = n; render(); } };
    body.querySelector('[data-del]').onclick = async () => { if (await confirmBox(`„${d.name}“ entfernen?`, 'Entfernen')) { remove(d.id); close(); render(); } };
  }
  function close() { const b = $h('#rcBody'); if (b && b._main && b._main._cleanup) { b._main._cleanup(); b._main = null; } $h('#rcOv').classList.add('hidden'); if (curDev && conns[curDev.id] && conns[curDev.id].onstate) conns[curDev.id].onstate = null; curDev = null; }

  async function robotUi(d, body) {
    body.innerHTML = `<div class="robot"><div class="rbig">🤖</div><div id="rbSt" class="mut">Verbinde…</div></div>
      <div class="grid g2"><button class="tile" data-c="start">▶<span>Saugen starten</span></button><button class="tile" data-c="pause">⏸<span>Pause</span></button>
      <button class="tile" data-c="resume">⏯<span>Weiter</span></button><button class="tile" data-c="dock">🏠<span>Zur Station</span></button>
      <button class="tile" data-c="stop">⏹<span>Stopp</span></button><button class="tile" data-c="find">🔔<span>Finden (piept)</span></button></div>
      <p class="hint">Hinweis: Der Roboter erlaubt nur eine Verbindung im WLAN gleichzeitig.</p>
      <div class="rrow foot"><button class="btn" data-ren>✏️ Umbenennen</button><button class="btn" data-del>🗑 Entfernen</button></div>`;
    footer(d, body);
    body.querySelectorAll('[data-c]').forEach(b => b.onclick = async () => { try { await drivers.roomba.cmd(d, b.dataset.c); say('Gesendet ✓'); } catch (e) { say(e.message, true); } });
    try {
      const c = await drivers.roomba.conn(d); save(d);
      const upd = st => { const el = $h('#rbSt'); if (el) el.textContent = drivers.roomba.status(st) || 'verbunden'; };
      c.onstate = upd; upd(c.state); idle(d, c);
    } catch (e) { const el = $h('#rbSt'); if (el) el.textContent = '⚠ ' + e.message; }
  }

  async function lightsUi(d, body) {
    const drv = drivers[d.kind];
    body.innerHTML = '<p class="hint">Lade…</p>';
    let l;
    try { l = await drv.list(d); } catch (e) { body.innerHTML = `<p class="hint">⚠ ${escH(e.message)}</p><div class="rrow foot"><button class="btn" data-ren>✏️ Umbenennen</button><button class="btn" data-del>🗑 Entfernen</button></div>`; footer(d, body); return; }
    const all = d.kind === 'hue' && l.length > 1 ? `<div class="row2"><button class="btn" data-all="1">💡 Alle an</button><button class="btn" data-all="0">🌙 Alle aus</button></div>` : '';
    body.innerHTML = all + '<div class="tgl-list">' + l.map(x => `<div class="tgl" data-id="${escH(x.id)}"><span class="ti">💡</span><div class="tx"><div class="t1">${escH(x.name)}</div>
      ${x.bri != null ? `<input type="range" min="1" max="100" value="${x.bri}" data-bri>` : ''}</div><label class="sw"><input type="checkbox" ${x.on ? 'checked' : ''} data-on><i></i></label></div>`).join('') + '</div>' +
      `<div class="rrow foot"><button class="btn" data-ren>✏️ Umbenennen</button><button class="btn" data-del>🗑 Entfernen</button></div>`;
    footer(d, body);
    body.querySelectorAll('[data-all]').forEach(b => b.onclick = async () => { await drv.set(d, 'all', { on: b.dataset.all === '1' }).catch(e => say(e.message, true)); lightsUi(d, body); });
    body.querySelectorAll('.tgl').forEach(r => {
      const id = r.dataset.id;
      r.querySelector('[data-on]').onchange = e => drv.set(d, id, { on: e.target.checked }).catch(er => say(er.message, true));
      const s = r.querySelector('[data-bri]'); if (s) s.onchange = () => { drv.set(d, id, { bri: +s.value }).catch(er => say(er.message, true)); r.querySelector('[data-on]').checked = true; };
    });
  }

  /* ---------- Gerät hinzufügen ---------- */
  function addMenu() {
    const ir = irInfo();
    menu('Gerät hinzufügen', [
      { label: '🔎 Im WLAN suchen <small class="mut">(Smart-TV, Roboter, Licht)</small>', fn: scan },
      { label: '🔵 Bluetooth <small class="mut">(Govee, SwitchBot)</small>', fn: btScan },
      { label: '🎮 Controller / Tastatur <small class="mut">(Konsole, TV-Box, PC)</small>', fn: btPadSetup },
      { label: '📡 Per Infrarot <small class="mut">' + (ir.has ? '(jedes Gerät mit Fernbedienung)' : '(dein Handy hat keinen IR-Sender)') + '</small>', fn: irWizard },
      { label: '☕ Kaffeemaschine <small class="mut">(an einer Steckdose)</small>', fn: addCoffee },
      { label: '⌨️ Per IP-Adresse', fn: manual },
    ]);
  }

  // Suche im Heimnetz: SSDP, mDNS und Roomba-Suche gleichzeitig
  async function discover(onFound) {
    const seen = new Set();
    const hit = (kind, host, name, extra = {}) => { const k = kind + host; if (seen.has(k) || store.list.some(d => d.kind === kind && d.host === host)) return; seen.add(k); onFound(Object.assign({ kind, host, name }, extra)); };
    const ssdp = st => udp('239.255.255.250', 1900, `M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: "ssdp:discover"\r\nMX: 2\r\nST: ${st}\r\n\r\n`, 3000)
      .then(rs => rs.map(r => ({ from: r.from, text: unutf8(b64d(r.data)) })));
    // PlayStation 4/5 melden sich auf eine Suchanfrage (Port 987 bzw. 9302) mit Name und Zustand
    const ddp = (port, ver) => udp('255.255.255.255', port, `SRCH * HTTP/1.1\ndevice-discovery-protocol-version:${ver}\n`, 3000).then(rs => rs.forEach(r => {
      const t = unutf8(b64d(r.data)); const g = k => ((t.match(new RegExp('^' + k + ':(.*)$', 'mi')) || [])[1] || '').trim();
      const ht = g('host-type'); if (!ht) return;
      hit('ps', r.from, g('host-name') || ht, { model: ht, type: 'console', brandKey: 'ps', psState: /^HTTP\/1\.1 200/.test(t) ? 'an' : 'Ruhemodus' });
    }));
    const jobs = [
      ssdp('urn:samsung.com:device:RemoteControlReceiver:1').then(rs => Promise.all(rs.map(async r => {
        const i = await drivers.samsung.info(r.from).catch(() => null);
        hit('samsung', r.from, i && i.device ? i.device.name : 'Samsung TV', { model: i && i.device && i.device.modelName });
      }))),
      ssdp('urn:lge-com:service:webos-second-screen:1').then(rs => rs.forEach(r => hit('lg', r.from, 'LG TV'))),
      ssdp('roku:ecp').then(rs => rs.forEach(r => hit('roku', r.from, 'Roku'))),
      mdns('_androidtvremote2._tcp').then(rs => rs.forEach(r => hit('atv', r.host, r.name || 'Android TV'))),
      mdns('_hue._tcp').then(rs => rs.forEach(r => hit('hue', r.host, 'Hue Bridge'))),
      mdns('_shelly._tcp').then(rs => rs.forEach(r => hit('shelly', r.host, r.name))),
      mdns('_wled._tcp').then(rs => rs.forEach(r => hit('wled', r.host, r.name))),
      ddp(987, '00020020'), ddp(9302, '00030010'),
      udp('255.255.255.255', 5678, 'irobotmcs', 3000).then(rs => rs.forEach(r => {
        try { const j = JSON.parse(unutf8(b64d(r.data))); if (/^(Roomba|iRobot)-/.test(j.hostname || '')) hit('roomba', j.ip || r.from, j.robotname || 'Roomba', { blid: j.hostname.split('-')[1], model: j.sku }); } catch {}
      })),
    ];
    await Promise.all(jobs.map(j => j.catch(e => console.warn(e))));
  }

  async function scan() {
    if (!N) return say('Die Suche geht nur in der PC-Remote-App auf dem Handy.', true);
    const found = [];
    sheet(`<h3>🔎 Suche im WLAN…</h3><div id="scList" class="list"></div><p class="hint" id="scHint">Fernseher sollten eingeschaltet sein.</p><button class="btn" data-x>Schließen</button>`, box => {
      box.querySelector('[data-x]').onclick = closeSheet;
    });
    const draw = () => {
      const el = $h('#scList'); if (!el) return;
      el.innerHTML = found.map((f, i) => `<div class="item"><span class="ic">${ICON[f.kind]}</span><div class="tx"><div class="t1">${escH(f.name)}</div><div class="t2">${escH(drivers[f.kind].title)} · ${escH(f.host)}${f.psState ? ' · ' + escH(f.psState) : ''}</div></div><div class="acts"><button data-i="${i}">Hinzufügen</button></div></div>`).join('');
      el.querySelectorAll('[data-i]').forEach(b => b.onclick = () => adopt(found[+b.dataset.i]));
    };
    await discover(f => { found.push(f); draw(); });
    const h = $h('#scHint'); if (!h) return;
    h.textContent = found.length ? 'Fertig. Nicht dabei? „Per IP-Adresse“ oder „Per Infrarot“ probieren.' : 'Nichts gefunden. Ist das Handy im selben WLAN? Sonst „Per Infrarot“ oder „Per IP-Adresse“ probieren.';
    const t = document.querySelector('#sheetBox h3'); if (t) t.textContent = '🔎 Gefundene Geräte';
  }

  // Bluetooth-Suche: zeigt unterstützte Geräte in der Nähe
  const isGovee = d => /^(ihoment_)?H6\d{3}|^Govee_/i.test(d.name || '') || (d.svc || []).includes(GV.svc);
  async function btScan() {
    if (!N) return say('Bluetooth geht nur in der PC-Remote-App auf dem Handy.', true);
    sheet('<h3>🔵 Suche per Bluetooth…</h3><div id="scList" class="list"></div><p class="hint" id="scHint">Gerät einschalten und nah ans Handy halten. Hersteller-App sollte geschlossen sein.</p><button class="btn" data-x>Schließen</button>', box => { box.querySelector('[data-x]').onclick = closeSheet; });
    let list;
    try { list = await bleScan(7000); } catch (e) { closeSheet(); return say(e.message, true); }
    const el = $h('#scList'); if (!el) return;
    const mine = new Set(store.list.filter(d => d.addr).map(d => d.addr));
    const found = [];
    for (const dv of list) {
      if (mine.has(dv.addr)) continue;
      const sb = drivers.switchbot.typeOf(dv);
      if (sb || (dv.svc || []).includes(SB.svc)) found.push({ kind: 'switchbot', model: sb || 'bot', addr: dv.addr, name: 'SwitchBot ' + (drivers.switchbot.models[sb || 'bot']), rssi: dv.rssi });
      else if (isGovee(dv)) found.push({ kind: 'govee', addr: dv.addr, name: (dv.name || 'Govee').replace(/^ihoment_/, ''), rssi: dv.rssi });
    }
    found.sort((a, b) => b.rssi - a.rssi);
    el.innerHTML = found.map((f, i) => `<div class="item"><span class="ic">${ICON[f.kind]}</span><div class="tx"><div class="t1">${escH(f.name)}</div><div class="t2">${escH(drivers[f.kind].title)} · Signal ${f.rssi} dBm</div></div><div class="acts"><button data-i="${i}">Hinzufügen</button></div></div>`).join('');
    el.querySelectorAll('[data-i]').forEach(b => b.onclick = () => { const f = found[+b.dataset.i]; closeSheet(); const d = Object.assign({ id: newId() }, f); delete d.rssi; save(d); render(); say('„' + d.name + '“ hinzugefügt ✓'); open(d.id); });
    const t = document.querySelector('#sheetBox h3'); if (t) t.textContent = '🔵 Bluetooth-Geräte';
    $h('#scHint').textContent = found.length ? `Gefunden: ${found.length}. (${list.length - found.length} andere Bluetooth-Geräte in der Nähe werden noch nicht unterstützt.)` : `Kein unterstütztes Gerät gefunden (${list.length} andere Bluetooth-Geräte in der Nähe). Näher ran, einschalten, Hersteller-App schließen.`;
  }

  function manual() {
    const kinds = ['samsung', 'lg', 'atv', 'roku', 'roomba', 'hue', 'shelly', 'tasmota', 'wled', 'ps'];
    sheet(`<h3>⌨️ Per IP-Adresse</h3><select id="mKind">${kinds.map(k => `<option value="${k}">${ICON[k]} ${drivers[k].title}</option>`).join('')}</select>
      <input id="mHost" placeholder="IP-Adresse, z. B. 192.168.178.40" inputmode="decimal">
      <p class="hint">Die IP-Adresse steht meist in den Netzwerk-Einstellungen des Geräts oder in deinem Router.</p>
      <div class="row"><button class="btn" data-x>Abbrechen</button><button class="btn primary" id="mOk" style="flex:1">Weiter</button></div>`, box => {
      box.querySelector('[data-x]').onclick = closeSheet;
      box.querySelector('#mOk').onclick = async () => {
        const kind = box.querySelector('#mKind').value, host = box.querySelector('#mHost').value.trim();
        if (!/^[\w.\-:]+$/.test(host)) return say('Bitte eine gültige IP-Adresse eingeben', true);
        let extra = {};
        if (kind === 'roomba') {
          const rs = await udp(host, 5678, 'irobotmcs', 2500).catch(() => []);
          try { const j = JSON.parse(unutf8(b64d(rs[0].data))); extra = { blid: j.hostname.split('-')[1], name: j.robotname }; } catch { return say('Kein Roomba unter dieser Adresse gefunden', true); }
        }
        adopt(Object.assign({ kind, host, name: extra.name || drivers[kind].title }, kind === 'ps' ? { type: 'console', brandKey: 'ps' } : {}, extra));
      };
    });
  }

  // Gefundenes Gerät koppeln (je nach Hersteller) und speichern
  async function adopt(f) {
    const d = Object.assign({ id: newId() }, f);
    const wait = (title, text) => sheet(`<h3>${title}</h3><p class="hint" style="font-size:15px;color:var(--txt)">${text}</p><div class="spin"></div><button class="btn" data-x>Abbrechen</button>`, box => box.querySelector('[data-x]').onclick = closeSheet);
    try {
      if (d.kind === 'samsung') { wait('📺 Mit Samsung koppeln', 'Am Fernseher erscheint gleich eine Meldung.<br><b>Bitte „Zulassen“ wählen.</b>'); await drivers.samsung.pair(d); }
      else if (d.kind === 'lg') { wait('📺 Mit LG koppeln', 'Am Fernseher erscheint gleich eine Meldung.<br><b>Bitte „Annehmen“ wählen.</b>'); await drivers.lg.pair(d); }
      else if (d.kind === 'atv') {
        wait('📺 Mit Android/Google TV koppeln', 'Verbinde…');
        const st = await drivers.atv.pairStart(d);
        for (let tries = 0; ; tries++) {
          const code = await ask('Code vom Fernseher eingeben (6 Zeichen)', '', 'z. B. 4A1F2C');
          if (code == null) { st.s.close(); return; }
          try { await drivers.atv.pairFinish(d, st, code); break; } catch (e) { say(e.message, true); if (tries > 3 || !/Code/.test(e.message)) throw e; }
        }
      }
      else if (d.kind === 'roomba') {
        const go = await confirmBox('🤖 Roboter koppeln\n\nHalte am Roboter die Taste „Home“ (Haus-Symbol) ca. 2 Sekunden gedrückt, bis er einen Ton macht. Dann sofort „Weiter“ tippen.', 'Weiter', false);
        if (!go) return;
        wait('🤖 Roboter koppeln', 'Hole das Passwort vom Roboter…');
        d.pass = await drivers.roomba.password(d.host);
        await drivers.roomba.conn(d);
      }
      else if (d.kind === 'hue') { wait('💡 Hue Bridge koppeln', '<b>Drücke jetzt den runden Knopf oben auf der Hue Bridge.</b><br>Ich warte 30 Sekunden.'); await drivers.hue.pair(d); }
      else if (drivers[d.kind].pair) { wait('Verbinde…', drivers[d.kind].title); await drivers[d.kind].pair(d); }
      else if (d.kind === 'roku') await drivers.roku.pair(d);
      else if (d.kind === 'ps') { d.mode = 'pad'; delete d.psState; }
    } catch (e) { closeSheet(); return say(e.message, true); }
    closeSheet();
    save(d); render(); say('„' + d.name + '“ hinzugefügt ✓'); open(d.id);
  }

  /* ---------- Infrarot-Assistent (wie bei Honor AI Space: Typ → Marke → testen) ---------- */
  async function irWizard() {
    if (!irInfo().has && N) return say('Dein Handy hat keinen Infrarot-Sender.', true);
    let idx; try { idx = await IR.index(); } catch { return say('Infrarot-Datenbank fehlt', true); }
    sheet(`<h3>📡 Was möchtest du steuern?</h3><button class="btn pri" data-auto>🔍 Gerät automatisch finden</button><button class="btn" data-prov>📺 TV-Anbieter-Box (GigaTV, MagentaTV, Sky Q, waipu.tv)</button><div class="grid g3">${idx.cats.map(c => `<button class="tile" data-c="${c.id}">${ICON[c.id] || '📦'}<span>${escH(c.name)}</span></button>`).join('')}</div><button class="btn" data-x>Abbrechen</button>`, box => {
      box.querySelector('[data-x]').onclick = closeSheet;
      box.querySelector('[data-prov]').onclick = providerWizard;
      box.querySelector('[data-auto]').onclick = () => autoFindPick(idx);
      box.querySelectorAll('[data-c]').forEach(b => b.onclick = () => pickBrand(b.dataset.c, idx.cats.find(c => c.id === b.dataset.c).name));
    });
  }
  /* ---------- Infrarot: Gerät automatisch finden ----------
     Infrarot ist eine Einbahnstrasse (das Gerät antwortet nicht). Darum sendet die App nacheinander das Ein/Aus-Signal
     vieler Marken, du tippst auf "Hat reagiert", dann wird das genaue Signal bestätigt und das Gerät benannt. */
  function autoFindPick(idx) {
    const cats = idx.cats.filter(c => ['tv', 'projector', 'soundbar', 'receiver', 'speaker', 'streaming', 'settop', 'bluray', 'ac', 'fan', 'light', 'audio', 'monitor', 'heater', 'purifier', 'humidifier'].includes(c.id));
    sheet(`<h3>🔍 Was soll gefunden werden?</h3><div class="grid g3">${cats.map(c => `<button class="tile" data-c="${c.id}">${ICON[c.id] || '📦'}<span>${escH(c.name)}</span></button>`).join('')}</div><button class="btn" data-x>Abbrechen</button>`, box => {
      box.querySelector('[data-x]').onclick = closeSheet;
      box.querySelectorAll('[data-c]').forEach(b => b.onclick = () => autoFind(b.dataset.c, cats.find(c => c.id === b.dataset.c).name));
    });
  }
  async function autoFind(cat, catName) {
    let db; try { db = await IR.load(cat); } catch (e) { return say(e.message, true); }
    const key = r => { for (const k of ['power', 'power_on']) { const h = r.codes.find(([n]) => canon(n) === k); if (h) return h; } return null; };
    const top = ['Samsung', 'LG', 'Sony', 'Philips', 'Panasonic', 'Hisense', 'TCL', 'Xiaomi', 'Grundig', 'Telefunken', 'Toshiba', 'Sharp', 'Medion', 'Thomson', 'Loewe', 'Bose', 'Yamaha', 'Denon', 'Daikin', 'Mitsubishi', 'Dyson'];
    const brands = [...top.filter(b => db[b]), ...Object.keys(db).filter(b => !top.includes(b))];
    const seen = new Set(), list = [];
    for (const b of brands) for (const [model, codes] of db[b]) {
      const r = { brand: b, model, codes }; const k = key(r); if (!k || seen.has(k[1])) continue; seen.add(k[1]); list.push({ brand: b, model, codes, k });
    }
    if (!list.length) return say('Keine Codes in dieser Kategorie', true);
    let i = -1, run = true, timer = null;
    const stop = () => { run = false; clearTimeout(timer); };
    sheet(`<h3>🔍 Suche läuft…</h3>
      <p class="hint" style="font-size:15px;color:var(--txt)">Richte das Handy (Oberkante) auf das Gerät. Die App probiert jetzt Marke für Marke das Ein/Aus-Signal. <b>Sobald das Gerät reagiert (an/aus, Ton, Licht), tippe auf „Hat reagiert“.</b></p>
      <p class="big" id="afN" style="text-align:center;font-size:20px;margin:10px 0">…</p>
      <div class="bar"><i id="afB" style="width:0"></i></div>
      <button class="btn primary big" id="afYes">✓ Hat reagiert</button>
      <button class="btn" id="afPause">⏸ Pause</button><button class="btn" data-x>Abbrechen</button>`, box => {
      box.querySelector('[data-x]').onclick = () => { stop(); closeSheet(); };
      const lbl = box.querySelector('#afN'), bar = box.querySelector('#afB'), pb = box.querySelector('#afPause');
      const tick = () => {
        if (!run) return;
        if (++i >= list.length) { stop(); closeSheet(); return say('Nichts hat reagiert. Ist das Gerät an und das Handy darauf gerichtet? Dann Marke von Hand wählen.', true); }
        try { IR.send(list[i].k[1]); } catch (e) { stop(); return say(e.message, true); }
        lbl.textContent = list[i].brand; bar.style.width = ((i + 1) / list.length * 100) + '%';
        timer = setTimeout(tick, 2200);
      };
      pb.onclick = () => { if (run) { stop(); pb.textContent = '▶ Weiter'; } else { run = true; pb.textContent = '⏸ Pause'; tick(); } };
      box.querySelector('#afYes').onclick = () => { stop(); autoConfirm(cat, list, i); };
      tick();
    });
  }
  // Reaktion kam verzögert: die letzten drei gesendeten Signale einzeln bestätigen (neuestes zuerst)
  function autoConfirm(cat, list, last) {
    const cands = []; for (let j = last; j >= Math.max(0, last - 3); j--) cands.push(list[j]);
    let n = 0;
    const step = () => {
      const c = cands[n];
      sheet(`<h3>🔍 Welche Marke war es?</h3>
        <p class="hint" style="font-size:15px;color:var(--txt)">Tippe auf „Senden“ und schau aufs Gerät (${n + 1} von ${cands.length}).</p>
        <button class="btn primary big" id="cSend">📡 Senden</button>
        <p class="hint">Hat das Gerät reagiert?</p>
        <div class="row"><button class="btn" id="cNo" style="flex:1">✗ Nein</button><button class="btn primary" id="cYes" style="flex:1">✓ Ja, das war es</button></div>
        <p class="hint mut">Marke: ${escH(c.brand)} · ${escH(c.model)}</p><button class="btn" data-x>Abbrechen</button>`, box => {
        box.querySelector('[data-x]').onclick = closeSheet;
        box.querySelector('#cSend').onclick = () => { try { IR.send(c.k[1]); } catch (e) { say(e.message, true); } };
        box.querySelector('#cNo').onclick = () => { if (++n >= cands.length) { closeSheet(); say('Nicht bestätigt. Suche nochmal starten oder Marke von Hand wählen.', true); } else step(); };
        box.querySelector('#cYes').onclick = async () => {
          const name = await ask('Wie soll das Gerät heißen?', (DEFNAME[cat] || 'Gerät') + ' ' + c.brand);
          if (name == null) return;
          const d = { id: newId(), kind: 'ir', cat, brand: c.brand, model: c.model, name: name || c.brand, codes: c.codes, type: cat === 'console' ? 'console' : 'tv' };
          save(d); render(); say('„' + d.name + '“ hinzugefügt ✓'); open(d.id);
        };
      });
    };
    step();
  }
  // TV-Anbieter: Android-TV-Boxen findet die App im WLAN; sonst Infrarot (nur mit echten Codes aus der Datenbank)
  const PROVIDERS = [
    { n: 'Vodafone GigaTV', ico: '📺', ir: null, txt: 'Die neuen GigaTV-Boxen (Net Box, Cable Box, GigaTV 4K) laufen mit Android TV und werden im WLAN gefunden. Ältere Kabel-Boxen haben nur Infrarot.' },
    { n: 'Telekom MagentaTV', ico: '📺', ir: ['tv', 'Telekom'], txt: 'MagentaTV One / Stick laufen mit Android TV und werden im WLAN gefunden. Ältere Media Receiver (Entertain) haben Infrarot.' },
    { n: 'Sky Q', ico: '📡', ir: ['settop', 'SkyQ'], txt: 'Sky Q hat eine Infrarot-Fernbedienung, die Codes sind in der Datenbank. Sky Stream / Sky Glass laufen mit eigener Software.' },
    { n: 'waipu.tv', ico: '📺', ir: null, txt: 'waipu.tv läuft über Android-TV-Stick oder Fire TV. Der Stick wird im WLAN gefunden.' }
  ];
  function providerWizard() {
    sheet(`<h3>📺 TV-Anbieter wählen</h3>${PROVIDERS.map((p, i) => `<button class="btn" data-p="${i}">${p.ico} ${escH(p.n)}</button>`).join('')}<button class="btn" data-x>Abbrechen</button>`, box => {
      box.querySelector('[data-x]').onclick = closeSheet;
      box.querySelectorAll('[data-p]').forEach(b => b.onclick = () => providerInfo(PROVIDERS[+b.dataset.p]));
    });
  }
  function providerInfo(p) {
    sheet(`<h3>${p.ico} ${escH(p.n)}</h3><p class="hint">${escH(p.txt)}</p><button class="btn pri" data-s>🔍 Im WLAN suchen</button>${p.ir ? '<button class="btn" data-i>📡 Mit Infrarot testen</button>' : '<button class="btn" data-i>📡 Infrarot: Marke suchen</button>'}<button class="btn" data-x>Abbrechen</button>`, box => {
      box.querySelector('[data-x]').onclick = closeSheet;
      box.querySelector('[data-s]').onclick = () => { closeSheet(); scan(); };
      box.querySelector('[data-i]').onclick = async () => {
        if (!p.ir) return pickBrand('settop', 'Receiver');
        try { const db = await IR.load(p.ir[0]); testFlow(p.ir[0], p.ir[1], db[p.ir[1]]); } catch (e) { say(e.message, true); }
      };
    });
  }
  async function pickBrand(cat, catName) {
    let db; try { db = await IR.load(cat); } catch (e) { return say(e.message, true); }
    const brands = Object.keys(db);
    const top = ['Samsung', 'LG', 'Sony', 'Philips', 'Panasonic', 'Hisense', 'TCL', 'Xiaomi', 'Grundig', 'Telefunken', 'Toshiba', 'Sharp', 'Medion', 'Thomson', 'Loewe', 'Bose', 'Yamaha', 'Denon', 'Microsoft', 'Dyson', 'Daikin', 'Mitsubishi', 'De Longhi', 'Rowenta', 'Xiaomi'].filter(b => db[b]);
    sheet(`<h3>${ICON[cat] || ''} ${escH(catName)}: Marke wählen</h3><input id="bSearch" placeholder="Marke suchen…"><div id="bList" class="list"></div><button class="btn" data-x>Abbrechen</button>`, box => {
      box.querySelector('[data-x]').onclick = closeSheet;
      const draw = q => {
        q = q.trim().toLowerCase();
        const l = q ? brands.filter(b => b.toLowerCase().includes(q)) : [...new Set([...top, ...brands])];
        box.querySelector('#bList').innerHTML = l.slice(0, 200).map(b => `<button class="btn" data-b="${escH(b)}">${escH(b)} <small class="mut">(${db[b].length})</small></button>`).join('') || '<p class="hint">Nicht gefunden – probiere „Sonstige“ oder eine ähnliche Marke.</p>';
        box.querySelectorAll('[data-b]').forEach(x => x.onclick = () => testFlow(cat, x.dataset.b, db[x.dataset.b]));
      };
      box.querySelector('#bSearch').oninput = e => draw(e.target.value);
      draw('');
    });
  }
  // nacheinander Fernbedienungen ausprobieren, bis das Gerät reagiert
  function testFlow(cat, brand, remotes) {
    const testKey = r => {
      for (const k of ['power', 'power_on', 'vol_up', 'mute', 'ok']) { const h = r.codes.find(([n]) => canon(n) === k); if (h) return h; }
      return r.codes[0];
    };
    // Fernbedienungen mit gleichem Testsignal nur einmal testen (die mit den meisten Tasten gewinnt)
    const seenCode = new Set();
    const cands = remotes.map(([model, codes]) => ({ model, codes })).filter(r => r.codes.length)
      .sort((a, b) => b.codes.length - a.codes.length)
      .filter(r => { const c = testKey(r)[1]; if (seenCode.has(c)) return false; seenCode.add(c); return true; });
    let i = 0;
    const KN = { power: 'Ein/Aus', power_on: 'Ein', vol_up: 'Lauter', mute: 'Stumm', ok: 'OK' };
    const tLabel = n => KN[canon(n)] || label(n);
    const step = () => {
      const r = cands[i]; const [tn] = testKey(r);
      sheet(`<h3>📡 ${escH(brand)} – Test ${i + 1} von ${cands.length}</h3>
        <p class="hint" style="font-size:15px;color:var(--txt)">Richte das Handy (Oberkante) auf das Gerät und tippe auf die Taste:</p>
        <button class="btn primary big" id="tSend">${canon(tn) === 'power' ? '⏻' : '📡'} ${escH(tLabel(tn))} senden</button>
        <p class="hint">Hat das Gerät reagiert?</p>
        <div class="row"><button class="btn" id="tNo" style="flex:1">✗ Nein, nächste</button><button class="btn primary" id="tYes" style="flex:1">✓ Ja</button></div>
        <p class="hint mut">Modell: ${escH(r.model)}</p><button class="btn" data-x>Abbrechen</button>`, box => {
        box.querySelector('[data-x]').onclick = closeSheet;
        box.querySelector('#tSend').onclick = () => { try { IR.send(testKey(r)[1]); } catch (e) { say(e.message, true); } };
        box.querySelector('#tNo').onclick = () => { if (++i >= cands.length) { closeSheet(); say('Keine passende Fernbedienung gefunden – andere Marke probieren?', true); } else step(); };
        box.querySelector('#tYes').onclick = async () => {
          const name = await ask('Wie soll das Gerät heißen?', (DEFNAME[cat] || 'Gerät') + ' ' + brand);
          if (name == null) return;
          const d = { id: newId(), kind: 'ir', cat, brand, model: r.model, name: name || brand, codes: r.codes, type: cat === 'console' ? 'console' : 'tv' };
          save(d); render(); say('„' + d.name + '“ hinzugefügt ✓'); open(d.id);
        };
      });
    };
    if (!cands.length) return say('Keine Codes für diese Marke', true);
    step();
  }
  const DEFNAME = { tv: 'Fernseher', projector: 'Beamer', soundbar: 'Soundbar', receiver: 'Receiver', speaker: 'Lautsprecher', streaming: 'Streaming-Box', settop: 'Receiver',
    bluray: 'Blu-ray', console: 'Konsole', monitor: 'Monitor', ac: 'Klimaanlage', fan: 'Ventilator', purifier: 'Luftreiniger', heater: 'Heizlüfter', humidifier: 'Luftbefeuchter',
    light: 'Licht', fireplace: 'Kamin', vacuum: 'Saugroboter', audio: 'Stereoanlage' };

  /* ---------- Start ---------- */

  /* ================================================================ Aktionen für Automationen ================================================================ */
  const KEYLBL = { power: '⏻ Ein/Aus-Taste', power_on: '⏻ Einschalten', power_off: '⏻ Ausschalten', mute: '🔇 Stumm', vol_up: '🔊 Lauter', vol_down: '🔉 Leiser', input: '⮂ Quelle', home: '⌂ Home' };
  function actionsOf(d) {
    const drv = drivers[d.kind]; if (!drv) return [];
    if (drv.lights) return d.kind === 'govee' || d.kind === 'tasmota' || d.kind === 'wled' || d.kind === 'shelly' || d.kind === 'hue'
      ? [['on', '💡 Einschalten'], ['off', '💡 Ausschalten'], ['bri:20', '🔅 Dimmen auf 20 %'], ['bri:50', '🔅 Dimmen auf 50 %'], ['bri:100', '🔆 Helligkeit 100 %']] : [];
    if (d.kind === 'coffee') return [['on', '☕ Kaffee kochen'], ...(drv.canTimer(d) ? [['on15', '☕ Kaffee kochen, nach 15 Min aus'], ['on30', '☕ Kaffee kochen, nach 30 Min aus'], ['on60', '☕ Kaffee kochen, nach 60 Min aus']] : []), ['off', '⏹ Ausschalten']];
    if (drv.robot) return [['start', '🤖 Putzen starten'], ['dock', '🔌 Zurück zur Station'], ['pause', '⏸ Pause']];
    if (d.kind === 'switchbot') {
      const L = { press: '👆 Drücken', on: 'Einschalten', off: 'Ausschalten', open: 'Öffnen', close: 'Schließen' };
      return Object.keys(L).filter(k => drv.cmd(d, k)).map(k => [k, L[k]]);
    }
    if (drv.console) return [];
    const k = drv.keys(d); return Object.keys(KEYLBL).filter(x => k.has(x)).map(x => ['key:' + x, KEYLBL[x]]);
  }
  async function act(d, id) {
    const drv = drivers[d.kind]; if (!drv) throw new Error('Gerät nicht mehr vorhanden');
    if (id.startsWith('key:')) { const m = await drv.send(d, id.slice(4)); save(d); return m; }
    if (drv.lights) {
      const st = id === 'on' ? { on: true } : id === 'off' ? { on: false } : id.startsWith('bri:') ? { bri: +id.slice(4) } : null;
      if (!st) throw new Error('Unbekannte Aktion');
      if (d.kind === 'hue') return void await drv.set(d, 'all', st);
      for (const l of await drv.list(d)) await drv.set(d, l.id, st);
      return;
    }
    if (d.kind === 'coffee') return void (id === 'off' ? await drv.off(d) : await drv.on(d, id.startsWith('on') ? +id.slice(2) || 0 : 0));
    if (drv.robot) return void await drv.cmd(d, id);
    if (d.kind === 'switchbot') return void await drv.send(d, id);
    throw new Error('Das kann dieses Gerät nicht');
  }

  function init() {
    const add = $h('#homeAdd'); if (!add) return;
    add.onclick = addMenu;
    $h('#rcBack').onclick = close;
    document.addEventListener('visibilitychange', () => { if (document.hidden) Object.keys(conns).forEach(dropConn); });
    render();
    if (typeof Auto !== 'undefined') Auto.schedule();
  }

  return { init, render, open, close, isOpen: () => !$h('#rcOv').classList.contains('hidden'), press, list: () => store.list, actionsOf, act, get, _t: { IR, canon, PB, drivers, discover, adopt, Sock, wsOpen, goveePkt, KB, Pad, Hid, typeOf } };
})();
