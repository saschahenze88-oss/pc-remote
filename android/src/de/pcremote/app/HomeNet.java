package de.pcremote.app;

import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothGatt;
import android.bluetooth.BluetoothGattCallback;
import android.bluetooth.BluetoothGattCharacteristic;
import android.bluetooth.BluetoothGattDescriptor;
import android.bluetooth.BluetoothGattService;
import android.bluetooth.le.BluetoothLeScanner;
import android.bluetooth.le.ScanCallback;
import android.bluetooth.le.ScanResult;
import android.content.Context;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.ParcelUuid;
import android.util.SparseArray;
import java.util.UUID;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;
import android.hardware.ConsumerIrManager;
import android.net.nsd.NsdManager;
import android.net.nsd.NsdServiceInfo;
import android.net.wifi.WifiManager;
import android.util.Base64;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.math.BigInteger;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.HttpURLConnection;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.net.SocketTimeoutException;
import java.net.URL;
import java.security.KeyFactory;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.PrivateKey;
import java.security.Signature;
import java.security.cert.CertificateFactory;
import java.security.cert.X509Certificate;
import java.security.interfaces.RSAPublicKey;
import java.security.spec.PKCS8EncodedKeySpec;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.HashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.TimeZone;

import javax.net.ssl.HostnameVerifier;
import javax.net.ssl.HttpsURLConnection;
import javax.net.ssl.SSLContext;
import javax.net.ssl.SSLSession;
import javax.net.ssl.SSLSocket;
import javax.net.ssl.TrustManager;
import javax.net.ssl.X509TrustManager;

/**
 * "Zuhause": Bausteine, mit denen die Oberflaeche direkt vom Handy aus mit Geraeten im Heimnetz spricht
 * (Fernseher, Konsolen, Saugroboter) und den Infrarot-Sender nutzt. Die Geraete-"Sprachen" selbst
 * stecken in der Oberflaeche (home.js) und kommen so per Update ohne neue App.
 *
 * Sicherheit: Verbindungen sind nur zu Adressen im eigenen Netz erlaubt (privat, link-local, Tailscale).
 */
public class HomeNet {
    final Host act;
    final Map<String, Socket> socks = new HashMap<>();
    WifiManager.MulticastLock mlock;

    HomeNet(Host a) { act = a; }

    // ------------------------------------------------------------ Hilfen
    static boolean localAddr(InetAddress a) {
        if (a.isSiteLocalAddress() || a.isLinkLocalAddress()) return true;
        byte[] b = a.getAddress();
        if (a instanceof Inet4Address) {
            int b0 = b[0] & 255, b1 = b[1] & 255;
            if (b0 == 100 && b1 >= 64 && b1 < 128) return true;      // Tailscale / CGNAT
            if (b0 == 255 && (b[1] & 255) == 255) return true;       // Broadcast
            if (b0 == 239 && b1 == 255) return true;                  // SSDP-Multicast
            if (b0 == 224 && b1 == 0 && (b[2] & 255) == 0 && (b[3] & 255) == 251) return true;  // mDNS
            return false;
        }
        return (b[0] & 0xfe) == 0xfc;  // IPv6 ULA
    }

    static InetAddress checked(String host) throws Exception {
        InetAddress a = InetAddress.getByName(host);
        if (!localAddr(a)) throw new SecurityException("Nur Geraete im eigenen Netz erlaubt");
        return a;
    }

    void cb(String fn, String id, String a, String b) {
        act.js("window." + fn + "&&" + fn + "(" + JSONObject.quote(id) + "," + JSONObject.quote(a) + "," + JSONObject.quote(b == null ? "" : b) + ")");
    }

    static final TrustManager TRUST_ALL = new X509TrustManager() {
        public void checkClientTrusted(X509Certificate[] c, String a) {}
        public void checkServerTrusted(X509Certificate[] c, String a) {}
        public X509Certificate[] getAcceptedIssuers() { return new X509Certificate[0]; }
    };

    static String hex(byte[] b) {
        StringBuilder sb = new StringBuilder();
        for (byte x : b) sb.append(String.format("%02X", x));
        return sb.toString();
    }

    static String bigHex(BigInteger v) {
        byte[] b = v.toByteArray();
        int s = 0;
        while (s < b.length - 1 && b[s] == 0) s++;  // Vorzeichen-Null entfernen
        byte[] r = new byte[b.length - s];
        System.arraycopy(b, s, r, 0, r.length);
        return hex(r);
    }

    // ------------------------------------------------------------ TCP / TLS
    /** mode: tcp | tls | tlsc (TLS mit eigenem Client-Zertifikat, z. B. Android TV). Antwort ueber nativeSock(id, art, daten). */
    void open(final String id, final String host, final int port, final String mode) {
        new Thread(new Runnable() {
            public void run() {
                Socket s = null;
                try {
                    InetAddress addr = checked(host);
                    Socket raw = new Socket();
                    raw.connect(new InetSocketAddress(addr, port), 6000);
                    raw.setTcpNoDelay(true);
                    s = raw;
                    JSONObject info = new JSONObject();
                    if (mode.startsWith("tls")) {
                        SSLContext ctx = SSLContext.getInstance("TLS");
                        ctx.init("tlsc".equals(mode) ? clientKeyManagers() : null, new TrustManager[]{TRUST_ALL}, null);
                        SSLSocket ss = (SSLSocket) ctx.getSocketFactory().createSocket(raw, host, port, true);
                        ss.startHandshake();
                        X509Certificate c = (X509Certificate) ss.getSession().getPeerCertificates()[0];
                        info.put("fp", MainActivity.sha256(c.getEncoded()));
                        if (c.getPublicKey() instanceof RSAPublicKey) {
                            RSAPublicKey k = (RSAPublicKey) c.getPublicKey();
                            info.put("mod", bigHex(k.getModulus())).put("exp", bigHex(k.getPublicExponent()));
                        }
                        s = ss;
                    }
                    synchronized (socks) { socks.put(id, s); }
                    cb("nativeSock", id, "open", info.toString());
                    InputStream in = s.getInputStream();
                    byte[] buf = new byte[16384];
                    int n;
                    while ((n = in.read(buf)) > 0) {
                        byte[] d = new byte[n];
                        System.arraycopy(buf, 0, d, 0, n);
                        cb("nativeSock", id, "data", Base64.encodeToString(d, Base64.NO_WRAP));
                    }
                    cb("nativeSock", id, "close", "");
                } catch (Exception e) {
                    cb("nativeSock", id, "error", e.getClass().getSimpleName() + ": " + e.getMessage());
                } finally {
                    synchronized (socks) { socks.remove(id); }
                    MainActivity.closeQ(s);
                }
            }
        }).start();
    }

    void write(String id, String b64) {
        Socket s;
        synchronized (socks) { s = socks.get(id); }
        if (s == null) { cb("nativeSock", id, "error", "nicht verbunden"); return; }
        try {
            OutputStream o = s.getOutputStream();
            synchronized (s) {
                o.write(Base64.decode(b64, Base64.DEFAULT));
                o.flush();
            }
        } catch (Exception e) {
            cb("nativeSock", id, "error", e.getMessage());
            MainActivity.closeQ(s);
        }
    }

    void close(String id) {
        Socket s;
        synchronized (socks) { s = socks.remove(id); }
        MainActivity.closeQ(s);
    }

    // ------------------------------------------------------------ HTTP (Geraete-Schnittstellen im Heimnetz)
    void http(final String id, final String method, final String url, final String headers, final String bodyB64, final int timeout) {
        new Thread(new Runnable() {
            public void run() {
                JSONObject r = new JSONObject();
                try {
                    URL u = new URL(url);
                    checked(u.getHost());
                    HttpURLConnection c = (HttpURLConnection) u.openConnection();
                    if (c instanceof HttpsURLConnection) {
                        SSLContext ctx = SSLContext.getInstance("TLS");
                        ctx.init(null, new TrustManager[]{TRUST_ALL}, null);
                        ((HttpsURLConnection) c).setSSLSocketFactory(ctx.getSocketFactory());
                        ((HttpsURLConnection) c).setHostnameVerifier(new HostnameVerifier() {
                            public boolean verify(String h, SSLSession s) { return true; }
                        });
                    }
                    c.setInstanceFollowRedirects(false);
                    c.setConnectTimeout(Math.min(timeout, 8000));
                    c.setReadTimeout(timeout);
                    c.setRequestMethod(method);
                    if (headers != null && headers.length() > 2) {
                        JSONObject h = new JSONObject(headers);
                        Iterator<String> it = h.keys();
                        while (it.hasNext()) { String k = it.next(); c.setRequestProperty(k, h.getString(k)); }
                    }
                    if (bodyB64 != null && bodyB64.length() > 0) {
                        c.setDoOutput(true);
                        OutputStream o = c.getOutputStream();
                        o.write(Base64.decode(bodyB64, Base64.DEFAULT));
                        o.close();
                    }
                    int st = c.getResponseCode();
                    InputStream in = st >= 400 ? c.getErrorStream() : c.getInputStream();
                    ByteArrayOutputStream bo = new ByteArrayOutputStream();
                    if (in != null) { MainActivity.copy(in, bo); in.close(); }
                    r.put("status", st).put("body", Base64.encodeToString(bo.toByteArray(), Base64.NO_WRAP));
                    JSONObject hh = new JSONObject();
                    for (Map.Entry<String, List<String>> e : c.getHeaderFields().entrySet())
                        if (e.getKey() != null) hh.put(e.getKey().toLowerCase(Locale.ROOT), e.getValue().get(0));
                    r.put("headers", hh);
                } catch (Exception e) {
                    try { r.put("status", 0).put("error", e.getClass().getSimpleName() + ": " + e.getMessage()); } catch (Exception ignored) {}
                }
                cb("nativeHttp", id, r.toString(), "");
            }
        }).start();
    }

    // ------------------------------------------------------------ UDP (Suche: SSDP, PlayStation, Roomba, Xbox ...)
    void udp(final String id, final String host, final int port, final String b64, final int waitMs) {
        new Thread(new Runnable() {
            public void run() {
                JSONArray res = new JSONArray();
                DatagramSocket ds = null;
                try {
                    lockMulticast(true);
                    InetAddress a = checked(host);
                    ds = new DatagramSocket();
                    ds.setBroadcast(true);
                    byte[] data = Base64.decode(b64, Base64.DEFAULT);
                    List<InetAddress> targets = new ArrayList<>();
                    targets.add(a);
                    if ("255.255.255.255".equals(host))
                        for (java.net.InterfaceAddress ia : MainActivity.Net.lanAddrs()) if (ia.getBroadcast() != null) targets.add(ia.getBroadcast());
                    for (int k = 0; k < 2; k++)
                        for (InetAddress t : targets) ds.send(new DatagramPacket(data, data.length, t, port));
                    long end = System.currentTimeMillis() + Math.min(waitMs, 10000);
                    byte[] buf = new byte[8192];
                    while (System.currentTimeMillis() < end) {
                        ds.setSoTimeout((int) Math.max(1, end - System.currentTimeMillis()));
                        DatagramPacket p = new DatagramPacket(buf, buf.length);
                        try { ds.receive(p); } catch (SocketTimeoutException e) { break; }
                        byte[] d = new byte[p.getLength()];
                        System.arraycopy(p.getData(), p.getOffset(), d, 0, d.length);
                        res.put(new JSONObject().put("from", p.getAddress().getHostAddress()).put("port", p.getPort())
                                .put("data", Base64.encodeToString(d, Base64.NO_WRAP)));
                    }
                } catch (Exception e) {
                    try { res.put(new JSONObject().put("error", e.getMessage())); } catch (Exception ignored) {}
                } finally {
                    if (ds != null) ds.close();
                    lockMulticast(false);
                }
                cb("nativeUdp", id, res.toString(), "");
            }
        }).start();
    }

    synchronized void lockMulticast(boolean on) {
        try {
            if (mlock == null) {
                WifiManager wm = (WifiManager) act.getApplicationContext().getSystemService(Context.WIFI_SERVICE);
                mlock = wm.createMulticastLock("pcremote");
                mlock.setReferenceCounted(true);
            }
            if (on) mlock.acquire(); else if (mlock.isHeld()) mlock.release();
        } catch (Exception ignored) {
        }
    }

    // ------------------------------------------------------------ mDNS (z. B. _androidtvremote2._tcp, _googlecast._tcp)
    void mdns(final String id, final String type, final int waitMs) {
        final NsdManager nsd = (NsdManager) act.getSystemService(Context.NSD_SERVICE);
        final JSONArray res = new JSONArray();
        final List<NsdServiceInfo> found = new ArrayList<>();
        final NsdManager.DiscoveryListener dl = new NsdManager.DiscoveryListener() {
            public void onStartDiscoveryFailed(String t, int e) {}
            public void onStopDiscoveryFailed(String t, int e) {}
            public void onDiscoveryStarted(String t) {}
            public void onDiscoveryStopped(String t) {}
            public void onServiceFound(NsdServiceInfo s) { synchronized (found) { found.add(s); } }
            public void onServiceLost(NsdServiceInfo s) {}
        };
        lockMulticast(true);
        try {
            nsd.discoverServices(type, NsdManager.PROTOCOL_DNS_SD, dl);
        } catch (Exception e) {
            lockMulticast(false);
            cb("nativeMdns", id, "[]", "");
            return;
        }
        new Thread(new Runnable() {
            public void run() {
                try { Thread.sleep(Math.min(waitMs, 8000)); } catch (InterruptedException ignored) {}
                try { nsd.stopServiceDiscovery(dl); } catch (Exception ignored) {}
                List<NsdServiceInfo> l;
                synchronized (found) { l = new ArrayList<>(found); }
                for (NsdServiceInfo s : l) {  // nacheinander aufloesen (aeltere Android-Versionen koennen nur eins gleichzeitig)
                    final Object done = new Object();
                    final NsdServiceInfo[] out = new NsdServiceInfo[1];
                    try {
                        nsd.resolveService(s, new NsdManager.ResolveListener() {
                            public void onResolveFailed(NsdServiceInfo si, int e) { synchronized (done) { done.notify(); } }
                            public void onServiceResolved(NsdServiceInfo si) { out[0] = si; synchronized (done) { done.notify(); } }
                        });
                        synchronized (done) { done.wait(3000); }
                    } catch (Exception ignored) {
                    }
                    NsdServiceInfo r = out[0];
                    if (r == null || r.getHost() == null) continue;
                    try {
                        JSONObject attrs = new JSONObject();
                        for (Map.Entry<String, byte[]> e : r.getAttributes().entrySet())
                            attrs.put(e.getKey(), e.getValue() == null ? "" : new String(e.getValue(), "UTF-8"));
                        res.put(new JSONObject().put("name", r.getServiceName()).put("host", r.getHost().getHostAddress())
                                .put("port", r.getPort()).put("attrs", attrs));
                    } catch (Exception ignored) {
                    }
                }
                lockMulticast(false);
                cb("nativeMdns", id, res.toString(), "");
            }
        }).start();
    }

    // ------------------------------------------------------------ Infrarot (wie eine echte Fernbedienung)
    String irInfo() {
        try {
            ConsumerIrManager ir = (ConsumerIrManager) act.getSystemService(Context.CONSUMER_IR_SERVICE);
            JSONObject r = new JSONObject().put("has", ir != null && ir.hasIrEmitter());
            if (ir != null && ir.hasIrEmitter()) {
                JSONArray f = new JSONArray();
                ConsumerIrManager.CarrierFrequencyRange[] rs = ir.getCarrierFrequencies();
                if (rs != null) for (ConsumerIrManager.CarrierFrequencyRange x : rs) f.put(x.getMinFrequency() + "-" + x.getMaxFrequency());
                r.put("freqs", f);
            }
            return r.toString();
        } catch (Exception e) {
            return "{\"has\":false}";
        }
    }

    String irSend(int freq, String pattern) {
        try {
            ConsumerIrManager ir = (ConsumerIrManager) act.getSystemService(Context.CONSUMER_IR_SERVICE);
            if (ir == null || !ir.hasIrEmitter()) return "Kein Infrarot-Sender in diesem Handy";
            String[] p = pattern.split(",");
            int[] d = new int[p.length];
            for (int i = 0; i < p.length; i++) d[i] = Math.max(1, Integer.parseInt(p[i].trim()));
            ir.transmit(freq, d);
            return "ok";
        } catch (Exception e) {
            return "Fehler: " + e.getMessage();
        }
    }


    // ------------------------------------------------------------ Handy als Tastatur / Gamepad (Bluetooth HID)
    HidPad pad;

    String hidInfo() {
        try {
            return new JSONObject().put("ok", android.os.Build.VERSION.SDK_INT >= 28 && BluetoothAdapter.getDefaultAdapter() != null).toString();
        } catch (Exception e) {
            return "{\"ok\":false}";
        }
    }

    void hidStart() {
        if (android.os.Build.VERSION.SDK_INT < 28) { cb("nativeHid", "error", "Dafür braucht das Handy Android 9 oder neuer", ""); return; }
        needBle("hid", false, new Runnable() {
            public void run() {
                if (pad == null && act instanceof MainActivity) pad = new HidPad((MainActivity) act, HomeNet.this);
                if (pad == null) return;
                pad.start();
            }
        });
    }

    String hidDevices() { return pad == null ? "[]" : pad.devices(); }

    String hidConnect(String addr) { return pad == null ? "Nicht gestartet" : pad.connect(addr); }

    boolean hidSend(int id, String b64) { return pad != null && pad.send(id, Base64.decode(b64, Base64.DEFAULT)); }

    void hidStop() { if (pad != null) { pad.stop(); pad = null; } }

    void hidDiscoverable() {
        act.runOnUiThread(new Runnable() {
            public void run() {
                try {
                    android.content.Intent i = new android.content.Intent(BluetoothAdapter.ACTION_REQUEST_DISCOVERABLE);
                    i.putExtra(BluetoothAdapter.EXTRA_DISCOVERABLE_DURATION, 180);
                    act.startActivity(i);
                } catch (Exception e) {
                    act.startActivity(new android.content.Intent(android.provider.Settings.ACTION_BLUETOOTH_SETTINGS));
                }
            }
        });
    }

    // ------------------------------------------------------------ Bluetooth LE (Lampen, SwitchBot ...)
    Runnable blePending;
    String blePendingId;

    void needBle(final String id, boolean scan, Runnable r) {
        final List<String> need = new ArrayList<>();
        if (Build.VERSION.SDK_INT >= 31) {
            for (String p : new String[]{"android.permission.BLUETOOTH_SCAN", "android.permission.BLUETOOTH_CONNECT"})
                if (act.checkSelfPermission(p) != PackageManager.PERMISSION_GRANTED) need.add(p);
        } else if (scan && act.checkSelfPermission("android.permission.ACCESS_FINE_LOCATION") != PackageManager.PERMISSION_GRANTED) {
            need.add("android.permission.ACCESS_FINE_LOCATION");
        }
        if (need.isEmpty()) { r.run(); return; }
        blePending = r;
        blePendingId = id;
        act.runOnUiThread(new Runnable() {
            public void run() { act.requestPermissions(need.toArray(new String[0]), MainActivity.REQ_BLE); }
        });
    }

    void bleGranted(boolean ok) {
        Runnable r = blePending;
        String id = blePendingId;
        blePending = null;
        if (ok && r != null) r.run();
        else if ("hid".equals(id)) cb("nativeHid", "error", "Bluetooth-Berechtigung fehlt – bitte in den Android-Einstellungen erlauben", "");
        else if (id != null) cb("nativeBle", id, MainActivity.err("Bluetooth-Berechtigung fehlt – bitte in den Android-Einstellungen erlauben"), "");
    }

    static String uuidShort(UUID u) { return u.toString().toLowerCase(Locale.ROOT); }

    void bleScan(final String id, final int ms) {
        needBle(id, true, new Runnable() {
            public void run() {
                try {
                    BluetoothAdapter ad = BluetoothAdapter.getDefaultAdapter();
                    if (ad == null || !ad.isEnabled()) { cb("nativeBle", id, MainActivity.err("Bluetooth ist ausgeschaltet"), ""); return; }
                    final BluetoothLeScanner sc = ad.getBluetoothLeScanner();
                    final Map<String, JSONObject> found = new java.util.LinkedHashMap<>();
                    final ScanCallback c = new ScanCallback() {
                        public void onScanResult(int type, ScanResult r) {
                            try {
                                JSONObject o = new JSONObject();
                                String addr = r.getDevice().getAddress();
                                o.put("addr", addr).put("rssi", r.getRssi());
                                android.bluetooth.le.ScanRecord rec = r.getScanRecord();
                                String name = rec != null ? rec.getDeviceName() : null;
                                if (name == null) name = r.getDevice().getName();
                                o.put("name", name == null ? "" : name);
                                JSONArray sv = new JSONArray();
                                JSONObject sd = new JSONObject();
                                JSONObject mf = new JSONObject();
                                if (rec != null) {
                                    if (rec.getServiceUuids() != null) for (ParcelUuid u : rec.getServiceUuids()) sv.put(uuidShort(u.getUuid()));
                                    if (rec.getServiceData() != null) for (Map.Entry<ParcelUuid, byte[]> e : rec.getServiceData().entrySet()) sd.put(uuidShort(e.getKey().getUuid()), hex(e.getValue()));
                                    SparseArray<byte[]> m = rec.getManufacturerSpecificData();
                                    if (m != null) for (int i = 0; i < m.size(); i++) mf.put(String.valueOf(m.keyAt(i)), hex(m.valueAt(i)));
                                }
                                o.put("svc", sv).put("sd", sd).put("mfr", mf);
                                synchronized (found) { found.put(addr, o); }
                            } catch (Exception ignored) {
                            }
                        }
                    };
                    sc.startScan(c);
                    new Thread(new Runnable() {
                        public void run() {
                            try { Thread.sleep(Math.min(Math.max(ms, 1000), 12000)); } catch (InterruptedException ignored) {}
                            try { sc.stopScan(c); } catch (Exception ignored) {}
                            JSONArray a = new JSONArray();
                            synchronized (found) { for (JSONObject o : found.values()) a.put(o); }
                            cb("nativeBle", id, a.toString(), "");
                        }
                    }).start();
                } catch (Exception e) {
                    cb("nativeBle", id, MainActivity.err(e.getClass().getSimpleName() + ": " + e.getMessage()), "");
                }
            }
        });
    }

    /** Verbindet, fuehrt die Schritte nacheinander aus (w=schreiben, n=Meldungen einschalten, g=auf Meldung warten, r=lesen) und trennt wieder. */
    void bleTx(final String id, final String addr, final String steps) {
        needBle(id, false, new Runnable() {
            public void run() {
                new Thread(new Runnable() {
                    public void run() { bleTxRun(id, addr, steps); }
                }).start();
            }
        });
    }

    void bleTxRun(String id, String addr, String stepsJson) {
        BluetoothGatt gatt = null;
        final LinkedBlockingQueue<Object[]> ev = new LinkedBlockingQueue<>();
        final LinkedBlockingQueue<byte[]> notes = new LinkedBlockingQueue<>();
        try {
            if (!addr.matches("(?i)[0-9a-f]{2}(:[0-9a-f]{2}){5}")) throw new IllegalArgumentException("Ungueltige Bluetooth-Adresse");
            BluetoothAdapter ad = BluetoothAdapter.getDefaultAdapter();
            if (ad == null || !ad.isEnabled()) throw new IllegalStateException("Bluetooth ist ausgeschaltet");
            JSONArray steps = new JSONArray(stepsJson);
            gatt = ad.getRemoteDevice(addr.toUpperCase(Locale.ROOT)).connectGatt(act.getApplicationContext(), false, new BluetoothGattCallback() {
                public void onConnectionStateChange(BluetoothGatt g, int st, int ns) {
                    ev.add(new Object[]{ns == 2 ? "conn" : "disc", st, null});
                }
                public void onServicesDiscovered(BluetoothGatt g, int st) { ev.add(new Object[]{"svc", st, null}); }
                public void onCharacteristicWrite(BluetoothGatt g, BluetoothGattCharacteristic c, int st) { ev.add(new Object[]{"wr", st, null}); }
                public void onDescriptorWrite(BluetoothGatt g, BluetoothGattDescriptor d, int st) { ev.add(new Object[]{"dw", st, null}); }
                public void onCharacteristicRead(BluetoothGatt g, BluetoothGattCharacteristic c, int st) { ev.add(new Object[]{"rd", st, c.getValue()}); }
                public void onCharacteristicChanged(BluetoothGatt g, BluetoothGattCharacteristic c) { notes.add(c.getValue()); }
            }, android.bluetooth.BluetoothDevice.TRANSPORT_LE);
            bleWait(ev, "conn", 12000);
            gatt.discoverServices();
            bleWait(ev, "svc", 10000);
            JSONArray got = new JSONArray();
            for (int i = 0; i < steps.length(); i++) {
                JSONObject s = steps.getJSONObject(i);
                String op = s.getString("op");
                if (op.equals("g")) {
                    byte[] n = notes.poll(s.optInt("ms", 2000), TimeUnit.MILLISECONDS);
                    got.put(n == null ? "" : Base64.encodeToString(n, Base64.NO_WRAP));
                    continue;
                }
                BluetoothGattService svc = gatt.getService(UUID.fromString(s.getString("s")));
                if (svc == null) throw new IllegalStateException("Dienst am Geraet nicht gefunden – ist es das richtige Geraet?");
                BluetoothGattCharacteristic ch = svc.getCharacteristic(UUID.fromString(s.getString("c")));
                if (ch == null) throw new IllegalStateException("Funktion am Geraet nicht gefunden");
                if (op.equals("w")) {
                    ch.setWriteType(s.optBoolean("nr") ? BluetoothGattCharacteristic.WRITE_TYPE_NO_RESPONSE : BluetoothGattCharacteristic.WRITE_TYPE_DEFAULT);
                    ch.setValue(Base64.decode(s.getString("d"), Base64.DEFAULT));
                    if (!gatt.writeCharacteristic(ch)) throw new IllegalStateException("Senden fehlgeschlagen");
                    bleWait(ev, "wr", 6000);
                } else if (op.equals("n")) {
                    gatt.setCharacteristicNotification(ch, true);
                    BluetoothGattDescriptor d = ch.getDescriptor(UUID.fromString("00002902-0000-1000-8000-00805f9b34fb"));
                    if (d != null) {
                        d.setValue(BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE);
                        gatt.writeDescriptor(d);
                        bleWait(ev, "dw", 6000);
                    }
                } else if (op.equals("r")) {
                    if (!gatt.readCharacteristic(ch)) throw new IllegalStateException("Lesen fehlgeschlagen");
                    Object[] r = bleWait(ev, "rd", 6000);
                    got.put(Base64.encodeToString((byte[]) r[2], Base64.NO_WRAP));
                }
            }
            cb("nativeBle", id, new JSONObject().put("ok", true).put("got", got).toString(), "");
        } catch (Exception e) {
            cb("nativeBle", id, MainActivity.err(e.getMessage() == null ? e.getClass().getSimpleName() : e.getMessage()), "");
        } finally {
            if (gatt != null) {
                try { gatt.disconnect(); } catch (Exception ignored) {}
                try { gatt.close(); } catch (Exception ignored) {}
            }
        }
    }

    static Object[] bleWait(LinkedBlockingQueue<Object[]> ev, String want, int ms) throws Exception {
        long end = System.currentTimeMillis() + ms;
        for (;;) {
            Object[] e = ev.poll(Math.max(1, end - System.currentTimeMillis()), TimeUnit.MILLISECONDS);
            if (e == null) throw new IllegalStateException("Keine Antwort vom Bluetooth-Geraet (zu weit weg oder von der Hersteller-App belegt?)");
            if (e[0].equals("disc")) throw new IllegalStateException("Bluetooth-Verbindung abgebrochen (Geraet in Reichweite? Hersteller-App geschlossen?)");
            if (e[0].equals(want)) {
                if ((Integer) e[1] != 0) throw new IllegalStateException("Bluetooth-Fehler " + e[1]);
                return e;
            }
        }
    }

    // ------------------------------------------------------------ eigenes Client-Zertifikat (Android TV verlangt eins)
    KeyPair kp;
    X509Certificate cert;

    synchronized void ensureCert() throws Exception {
        if (cert != null) return;
        File kf = new File(act.getFilesDir(), "client.key"), cf = new File(act.getFilesDir(), "client.crt");
        if (kf.isFile() && cf.isFile()) {
            PrivateKey pk = KeyFactory.getInstance("RSA").generatePrivate(new PKCS8EncodedKeySpec(readAll(kf)));
            cert = (X509Certificate) CertificateFactory.getInstance("X.509").generateCertificate(new FileInputStream(cf));
            kp = new KeyPair(cert.getPublicKey(), pk);
            return;
        }
        KeyPairGenerator g = KeyPairGenerator.getInstance("RSA");
        g.initialize(2048);
        kp = g.generateKeyPair();
        byte[] der = selfSigned(kp, "CN=PC Remote");
        cert = (X509Certificate) CertificateFactory.getInstance("X.509").generateCertificate(new java.io.ByteArrayInputStream(der));
        FileOutputStream o = new FileOutputStream(kf);
        o.write(kp.getPrivate().getEncoded());
        o.close();
        o = new FileOutputStream(cf);
        o.write(der);
        o.close();
    }

    String clientCertInfo() {
        try {
            ensureCert();
            RSAPublicKey k = (RSAPublicKey) cert.getPublicKey();
            return new JSONObject().put("mod", bigHex(k.getModulus())).put("exp", bigHex(k.getPublicExponent())).toString();
        } catch (Exception e) {
            return MainActivity.err(e.getMessage());
        }
    }

    javax.net.ssl.KeyManager[] clientKeyManagers() throws Exception {
        ensureCert();
        final PrivateKey pk = kp.getPrivate();
        final X509Certificate[] chain = new X509Certificate[]{cert};
        return new javax.net.ssl.KeyManager[]{new javax.net.ssl.X509ExtendedKeyManager() {
            public String[] getClientAliases(String t, java.security.Principal[] i) { return new String[]{"c"}; }
            public String chooseClientAlias(String[] t, java.security.Principal[] i, Socket s) { return "c"; }
            public String chooseEngineClientAlias(String[] t, java.security.Principal[] i, javax.net.ssl.SSLEngine e) { return "c"; }
            public String[] getServerAliases(String t, java.security.Principal[] i) { return null; }
            public String chooseServerAlias(String t, java.security.Principal[] i, Socket s) { return null; }
            public X509Certificate[] getCertificateChain(String a) { return chain; }
            public PrivateKey getPrivateKey(String a) { return pk; }
        }};
    }

    static byte[] readAll(File f) throws Exception {
        FileInputStream in = new FileInputStream(f);
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        MainActivity.copy(in, bo);
        in.close();
        return bo.toByteArray();
    }

    // --- minimales DER/X.509 (selbst signiert), ohne Zusatzbibliothek
    static byte[] der(int tag, byte[]... parts) {
        ByteArrayOutputStream c = new ByteArrayOutputStream();
        for (byte[] p : parts) c.write(p, 0, p.length);
        byte[] body = c.toByteArray();
        ByteArrayOutputStream o = new ByteArrayOutputStream();
        o.write(tag);
        int n = body.length;
        if (n < 128) o.write(n);
        else if (n < 256) { o.write(0x81); o.write(n); }
        else if (n < 65536) { o.write(0x82); o.write(n >> 8); o.write(n & 255); }
        else { o.write(0x83); o.write(n >> 16); o.write((n >> 8) & 255); o.write(n & 255); }
        o.write(body, 0, n);
        return o.toByteArray();
    }

    static byte[] seq(byte[]... p) { return der(0x30, p); }

    static byte[] oid(int... v) {
        ByteArrayOutputStream o = new ByteArrayOutputStream();
        o.write(v[0] * 40 + v[1]);
        for (int i = 2; i < v.length; i++) {
            int x = v[i];
            byte[] tmp = new byte[5];
            int k = 0;
            do { tmp[k++] = (byte) (x & 0x7f); x >>>= 7; } while (x > 0);
            for (int j = k - 1; j >= 0; j--) o.write(tmp[j] | (j > 0 ? 0x80 : 0));
        }
        return der(0x06, o.toByteArray());
    }

    static byte[] name(String cn) throws Exception {
        return seq(der(0x31, seq(oid(2, 5, 4, 3), der(0x0c, cn.getBytes("UTF-8")))));
    }

    static byte[] time(Date d) throws Exception {
        SimpleDateFormat f = new SimpleDateFormat("yyyyMMddHHmmss'Z'", Locale.ROOT);
        f.setTimeZone(TimeZone.getTimeZone("UTC"));
        return der(0x18, f.format(d).getBytes("US-ASCII"));  // GeneralizedTime
    }

    static byte[] selfSigned(KeyPair kp, String subject) throws Exception {
        String cn = subject.replace("CN=", "");
        byte[] algo = seq(oid(1, 2, 840, 113549, 1, 1, 11), new byte[]{0x05, 0x00});  // sha256WithRSAEncryption
        long now = System.currentTimeMillis();
        byte[] tbs = seq(
                der(0xa0, der(0x02, new byte[]{2})),                                   // Version 3
                der(0x02, BigInteger.valueOf(now).toByteArray()),                      // Seriennummer
                algo, name(cn),
                seq(time(new Date(now - 86400000L)), time(new Date(now + 20L * 365 * 86400000L))),
                name(cn),
                kp.getPublic().getEncoded());                                          // SubjectPublicKeyInfo
        Signature s = Signature.getInstance("SHA256withRSA");
        s.initSign(kp.getPrivate());
        s.update(tbs);
        byte[] sig = s.sign();
        byte[] bits = new byte[sig.length + 1];
        System.arraycopy(sig, 0, bits, 1, sig.length);
        return seq(tbs, algo, der(0x03, bits));
    }
}
