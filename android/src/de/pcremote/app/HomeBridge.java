package de.pcremote.app;

import android.webkit.JavascriptInterface;

/** Schmale Native-Bruecke fuer den Hintergrund: nur Geraete im Heimnetz (WLAN, Bluetooth, Infrarot), nichts vom PC-Tunnel. */
class HomeBridge {
    final HomeNet h;
    final AutoService svc;
    HomeBridge(HomeNet h, AutoService svc) { this.h = h; this.svc = svc; }

    @JavascriptInterface public void sockOpen(String id, String host, int port, String mode) { h.open(id, host, port, mode); }
    @JavascriptInterface public void sockWrite(String id, String b64) { h.write(id, b64); }
    @JavascriptInterface public void sockClose(String id) { h.close(id); }
    @JavascriptInterface public void http(String id, String method, String url, String headers, String body, int timeout) { h.http(id, method, url, headers, body, timeout); }
    @JavascriptInterface public void udp(String id, String host, int port, String b64, int waitMs) { h.udp(id, host, port, b64, waitMs); }
    @JavascriptInterface public void mdns(String id, String type, int waitMs) { h.mdns(id, type, waitMs); }
    @JavascriptInterface public void bleScan(String id, int ms) { h.bleScan(id, ms); }
    @JavascriptInterface public void bleTx(String id, String addr, String steps) { h.bleTx(id, addr, steps); }
    @JavascriptInterface public String irInfo() { return h.irInfo(); }
    @JavascriptInterface public String irSend(int freq, String pattern) { return h.irSend(freq, pattern); }
    @JavascriptInterface public String clientCert() { return h.clientCertInfo(); }
    @JavascriptInterface public String hidInfo() { return "{\"ok\":false}"; }
    @JavascriptInterface public void wol(String mac) { try { MainActivity.Net.wakeOnLan(mac); } catch (Exception ignored) {} }
    @JavascriptInterface public void autoSchedule(String ms) { try { AutoService.schedule(svc, Long.parseLong(ms)); } catch (Exception ignored) {} }
    @JavascriptInterface public void autoDone(String json) { svc.done(json); }
}
