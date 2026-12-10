package de.pcremote.app;

import android.Manifest;
import android.app.Activity;
import android.content.Context;
import android.app.KeyguardManager;
import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.SystemClock;
import android.provider.MediaStore;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.util.Base64;
import android.view.View;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.PermissionRequest;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.HttpURLConnection;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.InterfaceAddress;
import java.net.NetworkInterface;
import java.net.ServerSocket;
import java.net.Socket;
import java.net.URL;
import java.security.MessageDigest;
import java.security.cert.CertificateException;
import java.security.cert.X509Certificate;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Enumeration;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

import javax.net.ssl.SSLContext;
import javax.net.ssl.SSLSocket;
import javax.net.ssl.TrustManager;
import javax.net.ssl.X509TrustManager;

/**
 * PC Remote – Android-App.
 * Die Oberflaeche kommt aus der App selbst (lokal), alle Verbindungen zum PC laufen
 * durch einen TLS-Tunnel, der ausschliesslich das gekoppelte Zertifikat akzeptiert.
 */
public class MainActivity extends Activity implements Host {
    static final int REQ_UNLOCK = 1, REQ_FILE = 2, REQ_MIC = 3, REQ_CONFIRM = 4, REQ_NOTIFY = 5, REQ_BLE = 6;
    static final int UI_PORT = 47831;

    WebView web;
    boolean started = false, unlocked = false;
    long backgroundSince = 0;
    String pendingLink = null;
    ValueCallback<Uri[]> fileCb;
    PermissionRequest pendingPerm;
    SpeechRecognizer speech;
    int uiPort = UI_PORT;
    int confirmId = 0;
    boolean shareWaiting = false;

    static final Map<String, Tunnel> TUNNELS = new HashMap<>();
    static final Map<String, String> ERRORS = Collections.synchronizedMap(new HashMap<String, String>());

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().setStatusBarColor(Color.parseColor("#0f1115"));
        getWindow().setNavigationBarColor(Color.parseColor("#181b22"));
        handleIntent(getIntent());
        requestUnlock();
    }

    // ------------------------------------------------------------ App-Sperre (Fingerabdruck / Handy-PIN)
    void requestUnlock() {
        KeyguardManager km = (KeyguardManager) getSystemService(KEYGUARD_SERVICE);
        if (km != null && km.isDeviceSecure()) {
            Intent i = km.createConfirmDeviceCredentialIntent("PC Remote", "Entsperren, um deine Geraete zu steuern");
            if (i != null) {
                unlocked = false;
                startActivityForResult(i, REQ_UNLOCK);
                return;
            }
        }
        unlocked = true;
        start();
    }

    @Override
    protected void onPause() {
        super.onPause();
        backgroundSince = SystemClock.elapsedRealtime();
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (started && unlocked && backgroundSince > 0 && SystemClock.elapsedRealtime() - backgroundSince > 60_000) {
            if (web != null) web.setVisibility(View.INVISIBLE);
            requestUnlock();
        } else if (started && unlocked && shareWaiting) {
            shareWaiting = false;
            js("window.onShare&&onShare()");
        }
        backgroundSince = 0;
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        if (req == REQ_UNLOCK) {
            if (res == RESULT_OK) {
                unlocked = true;
                if (web != null) web.setVisibility(View.VISIBLE);
                boolean fresh = !started;
                start();
                if (!fresh && shareWaiting) { shareWaiting = false; js("window.onShare&&onShare()"); }
            } else {
                finish();
            }
        } else if (req == REQ_CONFIRM) {
            js("nativeConfirmed(" + confirmId + "," + (res == RESULT_OK) + ")");
        } else if (req == REQ_FILE && fileCb != null) {
            Uri[] r = WebChromeClient.FileChooserParams.parseResult(res, data);
            if (r == null && data != null && data.getData() != null) r = new Uri[]{data.getData()};
            fileCb.onReceiveValue(r);
            fileCb = null;
        }
    }

    // ------------------------------------------------------------ Start
    void start() {
        if (started) return;
        started = true;
        uiPort = AssetServer.start(this, UI_PORT);
        web = new WebView(this);
        web.setBackgroundColor(Color.parseColor("#0f1115"));
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        web.addJavascriptInterface(new Bridge(), "Native");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, String url) {
                return !url.startsWith("http://127.0.0.1:" + uiPort);  // nichts Fremdes laden
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onPermissionRequest(final PermissionRequest r) {
                runOnUiThread(new Runnable() {
                    public void run() {
                        if (!r.getOrigin().toString().startsWith("http://127.0.0.1:" + uiPort)) { r.deny(); return; }
                        // Mikrofon (Durchsage) und Kamera (QR-Code scannen) nur fuer die eigene Oberflaeche
                        List<String> need = new ArrayList<>();
                        for (String res : r.getResources()) {
                            String perm = PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(res) ? Manifest.permission.RECORD_AUDIO
                                    : PermissionRequest.RESOURCE_VIDEO_CAPTURE.equals(res) ? Manifest.permission.CAMERA : null;
                            if (perm != null && checkSelfPermission(perm) != PackageManager.PERMISSION_GRANTED) need.add(perm);
                        }
                        if (need.isEmpty()) {
                            r.grant(r.getResources());
                        } else {
                            if (pendingPerm != null) pendingPerm.deny();
                            pendingPerm = r;
                            requestPermissions(need.toArray(new String[0]), REQ_MIC);
                        }
                    }
                });
            }

            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams p) {
                if (fileCb != null) fileCb.onReceiveValue(null);
                fileCb = cb;
                Intent i;
                String[] types = p.getAcceptTypes();
                boolean audio = types != null && types.length > 0 && types[0].startsWith("audio");
                if (audio && p.isCaptureEnabled()) {
                    i = new Intent(MediaStore.Audio.Media.RECORD_SOUND_ACTION);
                    Intent pick = p.createIntent();
                    i = Intent.createChooser(pick, "Sprachnachricht");
                    i.putExtra(Intent.EXTRA_INITIAL_INTENTS, new Intent[]{new Intent(MediaStore.Audio.Media.RECORD_SOUND_ACTION)});
                } else {
                    Intent pick = p.createIntent();
                    pick.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, p.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE);
                    i = Intent.createChooser(pick, "Datei waehlen");
                }
                try {
                    startActivityForResult(i, REQ_FILE);
                } catch (Exception e) {
                    fileCb = null;
                    return false;
                }
                return true;
            }
        });
        // Android 15+: App liegt unter Status- und Navigationsleiste -> Abstaende selbst setzen
        final android.widget.FrameLayout root = new android.widget.FrameLayout(this);
        root.setBackgroundColor(Color.parseColor("#0f1115"));
        root.addView(web, new android.widget.FrameLayout.LayoutParams(-1, -1));
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        root.setOnApplyWindowInsetsListener(new View.OnApplyWindowInsetsListener() {
            @SuppressWarnings("deprecation")
            public android.view.WindowInsets onApplyWindowInsets(View v, android.view.WindowInsets in) {
                v.setPadding(in.getSystemWindowInsetLeft(), in.getSystemWindowInsetTop(),
                        in.getSystemWindowInsetRight(), in.getSystemWindowInsetBottom());
                return in.consumeSystemWindowInsets();
            }
        });
        setContentView(root);
        root.requestApplyInsets();
        web.loadUrl("http://127.0.0.1:" + uiPort + "/index.html");
        watchUi();
    }

    @Override
    public void onRequestPermissionsResult(int req, String[] perms, int[] res) {
        boolean ok = res.length > 0 && res[0] == PackageManager.PERMISSION_GRANTED;
        if (req == REQ_NOTIFY) {
            try { NotifyService.update(this); } catch (Exception ignored) {}
            return;
        }
        if (req == REQ_BLE) {
            for (int g : res) ok = ok && g == PackageManager.PERMISSION_GRANTED;
            home().bleGranted(ok);
            return;
        }
        if (req == REQ_MIC && pendingPerm != null) {
            for (int g : res) ok = ok && g == PackageManager.PERMISSION_GRANTED;
            if (ok) pendingPerm.grant(pendingPerm.getResources());
            else pendingPerm.deny();
            pendingPerm = null;
        }
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        setIntent(i);
        handleIntent(i);
        if (AssetServer.shareKey != null && web != null) shareWaiting = true;  // wird in onResume zugestellt
        if (pendingLink != null && web != null && unlocked) {
            final String l = pendingLink;
            pendingLink = null;
            js("handlePairLink(" + JSONObject.quote(l) + ")");
        }
    }

    void handleIntent(Intent i) {
        if (i != null && i.getData() != null && "pcremote".equals(i.getData().getScheme())) {
            pendingLink = i.getData().toString();
        }
        // "Teilen -> PC Remote": Text/Links und Dateien merken, die Oberflaeche holt sie ab
        if (i != null && (Intent.ACTION_SEND.equals(i.getAction()) || Intent.ACTION_SEND_MULTIPLE.equals(i.getAction()))) {
            List<Uri> uris = new ArrayList<>();
            try {
                if (Intent.ACTION_SEND_MULTIPLE.equals(i.getAction())) {
                    ArrayList<Uri> l = i.getParcelableArrayListExtra(Intent.EXTRA_STREAM);
                    if (l != null) uris.addAll(l);
                } else {
                    Uri u = i.getParcelableExtra(Intent.EXTRA_STREAM);
                    if (u != null) uris.add(u);
                }
            } catch (Exception ignored) {
            }
            CharSequence t = i.getCharSequenceExtra(Intent.EXTRA_TEXT);
            AssetServer.share(uris, t == null ? "" : t.toString());
            i.setAction(Intent.ACTION_MAIN);  // nicht nochmal verarbeiten (z. B. nach Drehen)
        }
    }

    String shareInfo() {
        try {
            if (AssetServer.shareKey == null) return "";
            JSONArray files = new JSONArray();
            ContentResolver cr = getContentResolver();
            for (int k = 0; k < AssetServer.shareUris.size(); k++) {
                Uri u = AssetServer.shareUris.get(k);
                String name = "Datei-" + (k + 1);
                long size = -1;
                android.database.Cursor c = null;
                try {
                    c = cr.query(u, new String[]{android.provider.OpenableColumns.DISPLAY_NAME, android.provider.OpenableColumns.SIZE}, null, null, null);
                    if (c != null && c.moveToFirst()) {
                        if (!c.isNull(0)) name = c.getString(0);
                        if (!c.isNull(1)) size = c.getLong(1);
                    }
                } catch (Exception ignored) {
                } finally {
                    if (c != null) c.close();
                }
                name = name.replaceAll("[\\\\/:*?\"<>|]", "_");
                files.put(new JSONObject().put("i", k).put("name", name).put("size", size).put("type", cr.getType(u)));
            }
            JSONObject r = new JSONObject().put("key", AssetServer.shareKey).put("text", AssetServer.shareText).put("files", files);
            if (files.length() == 0) AssetServer.clearShare();  // Text ist abgeholt
            return r.toString();
        } catch (Exception e) {
            return "";
        }
    }

    @Override
    public void onBackPressed() {
        if (web == null) { super.onBackPressed(); return; }
        web.evaluateJavascript("(function(){var s=document.getElementById('sheet');if(s&&!s.classList.contains('hidden')){closeSheet();return 1}" +
                "var v=document.getElementById('voiceOv');if(v&&!v.classList.contains('hidden')){Voice.close();return 1}" +
                "var q=document.getElementById('qrOv');if(q&&!q.classList.contains('hidden')){QR.close();return 1}" +
                "if(window.appBack&&window.appBack())return 1;" +
                "if(document.body.classList.contains('fs')){document.getElementById('fsBtn').click();return 1}return 0})()", new ValueCallback<String>() {
            public void onReceiveValue(String v) {
                if (!"1".equals(v)) moveTaskToBack(true);
            }
        });
    }

    HomeNet homeNet;

    synchronized HomeNet home() {
        if (homeNet == null) homeNet = new HomeNet(this);
        return homeNet;
    }

    public void js(final String code) {
        runOnUiThread(new Runnable() {
            public void run() {
                if (web != null) web.evaluateJavascript(code, null);
            }
        });
    }

    // ------------------------------------------------------------ Bestaetigung per Fingerabdruck
    void askConfirm(final int id, final String title) {
        KeyguardManager km = (KeyguardManager) getSystemService(KEYGUARD_SERVICE);
        if (km == null || !km.isDeviceSecure()) {
            // keine Displaysperre eingerichtet -> normale Rueckfrage
            js("confirmBox(" + JSONObject.quote(title) + ",'Ja').then(function(o){nativeConfirmed(" + id + ",o)})");
            return;
        }
        if (Build.VERSION.SDK_INT >= 29) {
            try {
                @SuppressWarnings("deprecation")
                android.hardware.biometrics.BiometricPrompt p = new android.hardware.biometrics.BiometricPrompt.Builder(this)
                        .setTitle(title).setDescription("Zur Sicherheit bitte bestaetigen").setDeviceCredentialAllowed(true).build();
                p.authenticate(new android.os.CancellationSignal(), getMainExecutor(), new android.hardware.biometrics.BiometricPrompt.AuthenticationCallback() {
                    public void onAuthenticationSucceeded(android.hardware.biometrics.BiometricPrompt.AuthenticationResult r) {
                        backgroundSince = 0;
                        js("nativeConfirmed(" + id + ",true)");
                    }

                    public void onAuthenticationError(int code, CharSequence msg) {
                        backgroundSince = 0;
                        js("nativeConfirmed(" + id + ",false)");
                    }
                });
                return;
            } catch (Exception ignored) {
            }
        }
        Intent i = km.createConfirmDeviceCredentialIntent(title, "Zur Sicherheit bitte bestaetigen");
        if (i == null) { js("nativeConfirmed(" + id + ",true)"); return; }
        confirmId = id;
        startActivityForResult(i, REQ_CONFIRM);
    }

    void askBatteryExemption() {
        try {
            android.os.PowerManager pm = (android.os.PowerManager) getSystemService(POWER_SERVICE);
            if (pm != null && !pm.isIgnoringBatteryOptimizations(getPackageName())) {
                @SuppressWarnings("BatteryLife")
                Intent i = new Intent(android.provider.Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, Uri.parse("package:" + getPackageName()));
                startActivity(i);
            }
        } catch (Exception ignored) {
        }
    }

    // ------------------------------------------------------------ Bruecke fuer die Oberflaeche
    class Bridge {
        @JavascriptInterface
        public String tunnel(String host, String fp) {
            try {
                synchronized (TUNNELS) {
                    String key = host + "|" + fp;
                    Tunnel t = TUNNELS.get(key);
                    if (t == null) {
                        t = new Tunnel(host, fp);
                        TUNNELS.put(key, t);
                    }
                    return new JSONObject().put("port", t.localPort).toString();
                }
            } catch (Exception e) {
                return err(e.getMessage());
            }
        }

        @JavascriptInterface
        public String probe(String host) {
            try {
                return new JSONObject().put("fp", Tunnel.fetchFingerprint(host)).toString();
            } catch (Exception e) {
                return err("Geraet nicht erreichbar (" + e.getClass().getSimpleName() + ")");
            }
        }

        @JavascriptInterface
        public String lastError(String host) {
            String e = ERRORS.get(host);
            return e == null ? "" : e;
        }

        @JavascriptInterface
        public void wol(String mac) {
            try {
                Net.wakeOnLan(mac);
            } catch (Exception ignored) {
            }
        }

        @JavascriptInterface
        public void scan(final int port) {
            new Thread(new Runnable() {
                public void run() {
                    List<String> found = Net.scan(port);
                    js("window.nativeScan&&nativeScan(" + JSONObject.quote(new JSONArray(found).toString()) + ")");
                }
            }).start();
        }

        @JavascriptInterface
        public String deviceName() {
            return Build.MANUFACTURER.substring(0, 1).toUpperCase() + Build.MANUFACTURER.substring(1) + " " + Build.MODEL;
        }

        @JavascriptInterface
        public String pendingLink() {
            String l = pendingLink;
            pendingLink = null;
            return l == null ? "" : l;
        }

        @JavascriptInterface
        public void download(final String url, final String name) {
            new Thread(new Runnable() {
                public void run() {
                    try {
                        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
                        c.setReadTimeout(60000);
                        InputStream in = c.getInputStream();
                        ContentValues v = new ContentValues();
                        v.put(MediaStore.MediaColumns.DISPLAY_NAME, name);
                        v.put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/PC Remote");
                        ContentResolver cr = getContentResolver();
                        Uri u = cr.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v);
                        OutputStream out = cr.openOutputStream(u);
                        copy(in, out);
                        out.close();
                        in.close();
                        js("toast(" + JSONObject.quote("Gespeichert: Download/PC Remote/" + name) + ")");
                    } catch (Exception e) {
                        js("toast(" + JSONObject.quote("Download fehlgeschlagen: " + e.getMessage()) + ",true)");
                    }
                }
            }).start();
        }

        @JavascriptInterface
        public void saveImage(String b64, String name) {
            try {
                byte[] data = Base64.decode(b64, Base64.DEFAULT);
                ContentValues v = new ContentValues();
                v.put(MediaStore.MediaColumns.DISPLAY_NAME, name);
                v.put(MediaStore.MediaColumns.MIME_TYPE, "image/jpeg");
                v.put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_PICTURES + "/PC Remote");
                Uri u = getContentResolver().insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, v);
                OutputStream out = getContentResolver().openOutputStream(u);
                out.write(data);
                out.close();
            } catch (Exception e) {
                js("toast(" + JSONObject.quote("Speichern fehlgeschlagen") + ",true)");
            }
        }

        @JavascriptInterface
        public void uiOk() { uiConfirmed = true; }

        /** Fingerabdruck / Handy-PIN fuer gefaehrliche Aktionen. Ergebnis: nativeConfirmed(id, ok). */
        @JavascriptInterface
        public void confirm(final int id, final String title) {
            runOnUiThread(new Runnable() {
                public void run() { askConfirm(id, title); }
            });
        }

        @JavascriptInterface
        public String pendingShare() { return shareInfo(); }

        @JavascriptInterface
        public void shareText(String title, String text) {
            Intent i = new Intent(Intent.ACTION_SEND);
            i.setType("text/plain");
            i.putExtra(Intent.EXTRA_SUBJECT, title);
            i.putExtra(Intent.EXTRA_TEXT, text);
            startActivity(Intent.createChooser(i, title));
        }

        /** Benachrichtigungen ein/aus (Einstellungen kommen als JSON von der Oberflaeche). */
        @JavascriptInterface
        public void setNotify(final String json) {
            boolean was = NotifyService.enabled(MainActivity.this);
            NotifyService.prefs(MainActivity.this).edit().putString("notify", json).apply();
            final boolean on = NotifyService.enabled(MainActivity.this);
            runOnUiThread(new Runnable() {
                public void run() {
                    if (on && Build.VERSION.SDK_INT >= 33 && checkSelfPermission("android.permission.POST_NOTIFICATIONS") != PackageManager.PERMISSION_GRANTED) {
                        requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, REQ_NOTIFY);
                        return;
                    }
                    try { NotifyService.update(MainActivity.this); } catch (Exception ignored) {}
                }
            });
            if (on && !was) askBatteryExemption();
        }

        /** Sicherung der gekoppelten Geraete im privaten App-Speicher (ueberlebt Updates/Portwechsel). */
        @JavascriptInterface
        public void saveState(String json) {
            getSharedPreferences("pcremote", MODE_PRIVATE).edit().putString("state", json).apply();
        }

        @JavascriptInterface
        public String loadState() {
            return getSharedPreferences("pcremote", MODE_PRIVATE).getString("state", "");
        }

        @JavascriptInterface
        public String appVersion() {
            try {
                android.content.pm.PackageInfo pi = getPackageManager().getPackageInfo(getPackageName(), 0);
                return new JSONObject().put("name", pi.versionName).put("code", pi.versionCode).toString();
            } catch (Exception e) {
                return "{}";
            }
        }

        /** Neue Oberflaeche vom PC laden (ueber den gesicherten Tunnel) und aktivieren. */
        @JavascriptInterface
        public String installUi(String url) {
            try {
                HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
                c.setReadTimeout(30000);
                return installUiZip(c.getInputStream());
            } catch (Exception ex) {
                return "Fehler: " + ex.getMessage();
            }
        }

        /**
         * Neueste Oberflaeche direkt von GitHub holen (ohne PC). Das Update-Manifest ist digital signiert und wird hier
         * geprueft; das Paket muss zur Pruefsumme im Manifest passen. Ergebnis kommt als onUiUpdate(zustand, version, text).
         */
        @JavascriptInterface
        public void startUiUpdate(final String repo, final String curVersion) {
            new Thread(new Runnable() {
                public void run() {
                    String state = "error", ver = "", msg = "";
                    try {
                        JSONObject m = fetchManifest(repo);
                        ver = m.getString("version");
                        int mine = getPackageManager().getPackageInfo(getPackageName(), 0).versionCode;
                        if (!m.has("web") || !newerVersion(ver, curVersion)) { state = "current"; }
                        else if (mine < m.optInt("web_needs_apk", 0)) { state = "needs_app"; msg = "Bitte zuerst die App aktualisieren (Version " + ver + ")"; }
                        else {
                            HttpURLConnection c = (HttpURLConnection) new URL("https://github.com/" + repo + "/releases/download/v" + ver + "/" + m.getString("web")).openConnection();
                            c.setConnectTimeout(10000);
                            c.setReadTimeout(60000);
                            ByteArrayOutputStream bo = new ByteArrayOutputStream();
                            InputStream in = c.getInputStream();
                            byte[] buf = new byte[65536];
                            int n;
                            while ((n = in.read(buf)) > 0) {
                                bo.write(buf, 0, n);
                                if (bo.size() > 30 * 1024 * 1024) throw new Exception("Paket zu gross");
                            }
                            byte[] zip = bo.toByteArray();
                            if (!sha256(zip).equalsIgnoreCase(m.getString("web_sha256"))) throw new Exception("Pruefsumme stimmt nicht – Update abgelehnt");
                            String r = installUiZip(new java.io.ByteArrayInputStream(zip));
                            if ("ok".equals(r)) state = "ok"; else throw new Exception(r);
                        }
                    } catch (Exception e) {
                        state = "error";
                        msg = e.getMessage() == null ? e.getClass().getSimpleName() : e.getMessage();
                    }
                    js("window.onUiUpdate&&onUiUpdate(" + JSONObject.quote(state) + "," + JSONObject.quote(ver) + "," + JSONObject.quote(msg) + ")");
                }
            }).start();
        }

        @JavascriptInterface
        public void resetUi() {
            deleteRec(new java.io.File(getFilesDir(), "web"));
        }

        /** Neueste App-Version auf GitHub nachsehen (Manifest ist digital signiert). */
        @JavascriptInterface
        public String checkAppUpdate(String repo) {
            try {
                JSONObject m = fetchManifest(repo);
                int mine = getPackageManager().getPackageInfo(getPackageName(), 0).versionCode;
                return new JSONObject().put("current", mine).put("latest", m.getInt("apk_code")).put("name", m.getString("version"))
                        .put("notes", m.optString("notes")).put("url", "https://github.com/" + repo + "/releases/download/v" + m.getString("version") + "/" + m.getString("apk")).toString();
            } catch (Exception e) {
                return err(e.getMessage() != null && e.getMessage().contains("Signatur") ? e.getMessage() : "Keine Verbindung zu GitHub");
            }
        }

        /** App-Update laden und den Android-Installer oeffnen (die Signatur prueft Android selbst). */
        @JavascriptInterface
        public void installAppUpdate(final String url) {
            if (!getPackageManager().canRequestPackageInstalls()) {
                js("toast(" + JSONObject.quote("Bitte \"Apps aus dieser Quelle zulassen\" fuer PC Remote einschalten und dann erneut tippen") + ")");
                startActivity(new Intent(android.provider.Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:" + getPackageName())));
                return;
            }
            new Thread(new Runnable() {
                public void run() {
                    try {
                        js("toast('Lade Update...')");
                        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
                        c.setReadTimeout(60000);
                        ContentValues v = new ContentValues();
                        v.put(MediaStore.MediaColumns.DISPLAY_NAME, "PCRemote-Update-" + System.currentTimeMillis() + ".apk");
                        v.put(MediaStore.MediaColumns.MIME_TYPE, "application/vnd.android.package-archive");
                        v.put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS);
                        Uri u = getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v);
                        OutputStream out = getContentResolver().openOutputStream(u);
                        copy(c.getInputStream(), out);
                        out.close();
                        Intent i = new Intent(Intent.ACTION_VIEW);
                        i.setDataAndType(u, "application/vnd.android.package-archive");
                        i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
                        startActivity(i);
                    } catch (Exception e) {
                        js("toast(" + JSONObject.quote("Update-Download fehlgeschlagen: " + e.getMessage()) + ",true)");
                    }
                }
            }).start();
        }

        @JavascriptInterface
        public boolean hasSpeech() {
            return SpeechRecognizer.isRecognitionAvailable(MainActivity.this);
        }

        @JavascriptInterface
        public void listen() {
            runOnUiThread(new Runnable() {
                public void run() {
                    if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
                        requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, 9);
                        js("nativeSpeech('',false,1)");
                        return;
                    }
                    if (speech != null) speech.destroy();
                    speech = SpeechRecognizer.createSpeechRecognizer(MainActivity.this);
                    speech.setRecognitionListener(new RecognitionListener() {
                        public void onReadyForSpeech(Bundle p) {}
                        public void onBeginningOfSpeech() {}
                        public void onRmsChanged(float v) {}
                        public void onBufferReceived(byte[] b) {}
                        public void onEndOfSpeech() {}
                        public void onEvent(int t, Bundle p) {}
                        public void onError(int e) { js("nativeSpeech('',false," + e + ")"); }
                        public void onResults(Bundle r) { send(r, true); }
                        public void onPartialResults(Bundle r) { send(r, false); }
                        void send(Bundle r, boolean fin) {
                            ArrayList<String> l = r.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
                            if (l != null && !l.isEmpty()) js("nativeSpeech(" + JSONObject.quote(l.get(0)) + "," + fin + ")");
                        }
                    });
                    Intent i = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
                    i.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
                    i.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "de-DE");
                    i.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true);
                    speech.startListening(i);
                }
            });
        }

        // ---- Zuhause: direkte Steuerung von Geraeten im Heimnetz + Infrarot (Logik in home.js)
        @JavascriptInterface
        public void sockOpen(String id, String host, int port, String mode) { home().open(id, host, port, mode); }

        @JavascriptInterface
        public void sockWrite(String id, String b64) { home().write(id, b64); }

        @JavascriptInterface
        public void sockClose(String id) { home().close(id); }

        @JavascriptInterface
        public void http(String id, String method, String url, String headers, String body, int timeout) {
            home().http(id, method, url, headers, body, timeout);
        }

        @JavascriptInterface
        public void udp(String id, String host, int port, String b64, int waitMs) { home().udp(id, host, port, b64, waitMs); }

        @JavascriptInterface
        public void mdns(String id, String type, int waitMs) { home().mdns(id, type, waitMs); }

        @JavascriptInterface
        public String hidInfo() { return home().hidInfo(); }

        @JavascriptInterface
        public void hidStart() { home().hidStart(); }

        @JavascriptInterface
        public String hidDevices() { return home().hidDevices(); }

        @JavascriptInterface
        public String hidConnect(String addr) { return home().hidConnect(addr); }

        @JavascriptInterface
        public boolean hidSend(int id, String b64) { return home().hidSend(id, b64); }

        @JavascriptInterface
        public void hidStop() { home().hidStop(); }

        @JavascriptInterface
        public void hidDiscoverable() { home().hidDiscoverable(); }

        @JavascriptInterface
        public void bleScan(String id, int ms) { home().bleScan(id, ms); }

        @JavascriptInterface
        public void bleTx(String id, String addr, String steps) { home().bleTx(id, addr, steps); }

        @JavascriptInterface
        public String irInfo() { return home().irInfo(); }

        @JavascriptInterface
        public String irSend(int freq, String pattern) { return home().irSend(freq, pattern); }

        @JavascriptInterface
        public void autoSchedule(String ms) { try { AutoService.schedule(MainActivity.this, Long.parseLong(ms)); } catch (Exception ignored) {} }

        @JavascriptInterface
        public void autoDone(String json) { }

        @JavascriptInterface
        public String clientCert() { return home().clientCertInfo(); }

        @JavascriptInterface
        public void stopListening() {
            runOnUiThread(new Runnable() {
                public void run() {
                    if (speech != null) { speech.destroy(); speech = null; }
                }
            });
        }
    }

    static String err(String m) {
        try {
            return new JSONObject().put("error", m == null ? "Fehler" : m).toString();
        } catch (Exception e) {
            return "{\"error\":\"Fehler\"}";
        }
    }

    static void copy(InputStream in, OutputStream out) throws java.io.IOException {
        byte[] buf = new byte[65536];
        int n;
        while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
    }

    // ------------------------------------------------------------ Sicherer Tunnel (TLS + Zertifikats-Pinning)
    static class Tunnel {
        final String host, fp;
        final int remotePort;
        final ServerSocket server;
        final int localPort;

        Tunnel(String hostPort, String fp) throws Exception {
            this.host = hostPort;
            this.fp = fp == null ? "" : fp.toUpperCase();
            int i = hostPort.lastIndexOf(':');
            this.remotePort = i > 0 ? Integer.parseInt(hostPort.substring(i + 1)) : 8765;
            server = new ServerSocket(0, 50, InetAddress.getByName("127.0.0.1"));
            localPort = server.getLocalPort();
            Thread t = new Thread(new Runnable() {
                public void run() { acceptLoop(); }
            });
            t.setDaemon(true);
            t.start();
        }

        String hostOnly() {
            int i = host.lastIndexOf(':');
            return i > 0 ? host.substring(0, i) : host;
        }

        void acceptLoop() {
            while (true) {
                try {
                    final Socket local = server.accept();
                    new Thread(new Runnable() {
                        public void run() { handle(local); }
                    }).start();
                } catch (Exception e) {
                    return;
                }
            }
        }

        void handle(Socket local) {
            SSLSocket remote = null;
            try {
                remote = open(hostOnly(), remotePort, fp, host);
                ERRORS.remove(host);
                final SSLSocket r = remote;
                final Socket l = local;
                Thread up = new Thread(new Runnable() {
                    public void run() { pipe(l, r); }
                });
                up.start();
                pipe(r, l);
            } catch (Exception e) {
                closeQ(local);
                closeQ(remote);
            }
        }

        static SSLSocket open(String h, int port, final String pin, final String key) throws Exception {
            TrustManager tm = new X509TrustManager() {
                public void checkClientTrusted(X509Certificate[] c, String a) throws CertificateException {
                    throw new CertificateException();
                }

                public void checkServerTrusted(X509Certificate[] c, String a) throws CertificateException {
                    String got = sha256(c[0].getEncoded());
                    if (pin != null && !pin.isEmpty() && !pin.equals(got)) {
                        ERRORS.put(key, "SICHERHEITSWARNUNG: Das Zertifikat passt nicht zum gekoppelten Geraet. " +
                                "Verbindung blockiert (moeglicher Angriff oder PC Remote neu installiert – dann neu koppeln).");
                        throw new CertificateException("pin mismatch");
                    }
                }

                public X509Certificate[] getAcceptedIssuers() { return new X509Certificate[0]; }
            };
            SSLContext ctx = SSLContext.getInstance("TLS");
            ctx.init(null, new TrustManager[]{tm}, null);
            Socket raw = new Socket();
            raw.connect(new InetSocketAddress(h, port), 5000);
            raw.setTcpNoDelay(true);
            SSLSocket s = (SSLSocket) ctx.getSocketFactory().createSocket(raw, h, port, true);
            s.startHandshake();
            return s;
        }

        /** Erstes Verbinden (ohne bekannten Fingerabdruck): Fingerabdruck auslesen und anzeigen. */
        static String fetchFingerprint(String hostPort) throws Exception {
            int i = hostPort.lastIndexOf(':');
            String h = i > 0 ? hostPort.substring(0, i) : hostPort;
            int p = i > 0 ? Integer.parseInt(hostPort.substring(i + 1)) : 8765;
            SSLSocket s = open(h, p, "", hostPort);
            String fp = sha256(s.getSession().getPeerCertificates()[0].getEncoded());
            s.close();
            return fp;
        }

        static void pipe(Socket from, Socket to) {
            try {
                InputStream in = from.getInputStream();
                OutputStream out = to.getOutputStream();
                byte[] buf = new byte[65536];
                int n;
                while ((n = in.read(buf)) > 0) {
                    out.write(buf, 0, n);
                    out.flush();
                }
            } catch (Exception ignored) {
            } finally {
                closeQ(from);
                closeQ(to);
            }
        }
    }

    static final byte[] UPDATE_PUBKEY = Base64.decode("aGOIOakSiRwmK5zC9S5B0cSqJ9U0cH3BNrI3sQW1iMA=", Base64.DEFAULT);

    /** Manifest von GitHub holen und die Ed25519-Signatur pruefen. */
    static JSONObject fetchManifest(String repo) throws Exception {
        if (!repo.matches("[A-Za-z0-9_][\\w.-]*/[A-Za-z0-9_][\\w.-]*") || repo.contains("..")) throw new Exception("Ungueltiges Repository");
        byte[] man = httpGetBytes("https://github.com/" + repo + "/releases/latest/download/manifest.json", 512 * 1024);
        byte[] sig = Base64.decode(new String(httpGetBytes("https://github.com/" + repo + "/releases/latest/download/manifest.sig", 4096), "UTF-8").trim(), Base64.DEFAULT);
        if (!Ed25519.verify(UPDATE_PUBKEY, man, sig)) throw new Exception("Signatur des Updates ist ungueltig – abgelehnt");
        return new JSONObject(new String(man, "UTF-8"));
    }

    static byte[] httpGetBytes(String url, int max) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        c.setConnectTimeout(8000);
        c.setReadTimeout(20000);
        InputStream in = c.getInputStream();
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        byte[] buf = new byte[8192];
        int n;
        while ((n = in.read(buf)) > 0) {
            bo.write(buf, 0, n);
            if (bo.size() > max) throw new Exception("Antwort zu gross");
        }
        in.close();
        return bo.toByteArray();
    }

    static boolean newerVersion(String a, String b) {
        String[] x = a.split("\\."), y = b.split("\\.");
        for (int i = 0; i < 3; i++) {
            int p = i < x.length ? safeInt(x[i]) : 0, q = i < y.length ? safeInt(y[i]) : 0;
            if (p != q) return p > q;
        }
        return false;
    }

    static int safeInt(String s) {
        try { return Integer.parseInt(s.replaceAll("[^0-9]", "")); } catch (Exception e) { return 0; }
    }

    /** Oberflaechen-Paket (ZIP) entpacken und aktivieren. */
    String installUiZip(InputStream raw) {
        java.io.File tmp = new java.io.File(getFilesDir(), "web_new");
        try {
            deleteRec(tmp);
            tmp.mkdirs();
            java.util.zip.ZipInputStream z = new java.util.zip.ZipInputStream(raw);
            java.util.zip.ZipEntry e;
            int count = 0;
            while ((e = z.getNextEntry()) != null) {
                String n = e.getName();
                if (e.isDirectory() || n.contains("..") || n.startsWith("/")) continue;
                java.io.File f = new java.io.File(tmp, n);
                f.getParentFile().mkdirs();
                OutputStream o = new java.io.FileOutputStream(f);
                copy(z, o);
                o.close();
                count++;
            }
            z.close();
            if (count < 3 || !new java.io.File(tmp, "index.html").isFile() || !new java.io.File(tmp, "app.js").isFile())
                throw new Exception("Paket unvollstaendig");
            java.io.File cur = new java.io.File(getFilesDir(), "web");
            deleteRec(cur);
            if (!tmp.renameTo(cur)) throw new Exception("Konnte nicht aktivieren");
            runOnUiThread(new Runnable() { public void run() { watchUi(); } });
            return "ok";
        } catch (Exception ex) {
            deleteRec(tmp);
            return "Fehler: " + ex.getMessage();
        }
    }

    static void closeQ(Socket s) {
        try {
            if (s != null) s.close();
        } catch (Exception ignored) {
        }
    }

    static String sha256(byte[] d) {
        try {
            byte[] h = MessageDigest.getInstance("SHA-256").digest(d);
            StringBuilder sb = new StringBuilder();
            for (byte b : h) sb.append(String.format("%02X", b));
            return sb.toString();
        } catch (Exception e) {
            return "";
        }
    }

    // ------------------------------------------------------------ Netzwerk: Wake-on-LAN & Suche
    static class Net {
        static List<InterfaceAddress> lanAddrs() {
            List<InterfaceAddress> r = new ArrayList<>();
            try {
                Enumeration<NetworkInterface> en = NetworkInterface.getNetworkInterfaces();
                while (en.hasMoreElements()) {
                    NetworkInterface ni = en.nextElement();
                    if (!ni.isUp() || ni.isLoopback()) continue;
                    for (InterfaceAddress a : ni.getInterfaceAddresses()) {
                        if (a.getAddress() instanceof Inet4Address && a.getAddress().isSiteLocalAddress()) r.add(a);
                    }
                }
            } catch (Exception ignored) {
            }
            return r;
        }

        static void wakeOnLan(String mac) throws Exception {
            String hex = mac.replaceAll("[^0-9A-Fa-f]", "");
            if (hex.length() != 12) return;
            byte[] m = new byte[6];
            for (int i = 0; i < 6; i++) m[i] = (byte) Integer.parseInt(hex.substring(i * 2, i * 2 + 2), 16);
            byte[] pkt = new byte[102];
            for (int i = 0; i < 6; i++) pkt[i] = (byte) 0xff;
            for (int i = 6; i < 102; i += 6) System.arraycopy(m, 0, pkt, i, 6);
            List<InetAddress> targets = new ArrayList<>();
            targets.add(InetAddress.getByName("255.255.255.255"));
            for (InterfaceAddress a : lanAddrs()) if (a.getBroadcast() != null) targets.add(a.getBroadcast());
            DatagramSocket ds = new DatagramSocket();
            ds.setBroadcast(true);
            for (int k = 0; k < 3; k++)
                for (InetAddress t : targets)
                    for (int port : new int[]{9, 7}) {
                        try { ds.send(new DatagramPacket(pkt, pkt.length, t, port)); } catch (Exception ignored) {}
                    }
            ds.close();
        }

        static List<String> scan(final int port) {
            final List<String> found = Collections.synchronizedList(new ArrayList<String>());
            ExecutorService ex = Executors.newFixedThreadPool(64);
            for (InterfaceAddress a : lanAddrs()) {
                byte[] ip = a.getAddress().getAddress();
                final String prefix = (ip[0] & 255) + "." + (ip[1] & 255) + "." + (ip[2] & 255) + ".";
                final int self = ip[3] & 255;
                for (int i = 1; i < 255; i++) {
                    if (i == self) continue;
                    final String h = prefix + i;
                    ex.execute(new Runnable() {
                        public void run() {
                            Socket s = new Socket();
                            try {
                                s.connect(new InetSocketAddress(h, port), 500);
                                found.add(h + ":" + port);
                            } catch (Exception ignored) {
                            } finally {
                                closeQ(s);
                            }
                        }
                    });
                }
            }
            ex.shutdown();
            try { ex.awaitTermination(15, TimeUnit.SECONDS); } catch (InterruptedException ignored) {}
            return new ArrayList<>(found);
        }
    }

    // ------------------------------------------------------------ Oberflaechen-Updates (kommen vom eigenen PC)
    static volatile boolean uiConfirmed = false;

    static boolean useDownloadedUi(android.content.Context c) {
        return new java.io.File(c.getFilesDir(), "web/index.html").isFile();
    }

    static void deleteRec(java.io.File f) {
        java.io.File[] l = f.listFiles();
        if (l != null) for (java.io.File x : l) deleteRec(x);
        f.delete();
    }

    /** Wenn eine neue Oberflaeche nicht startet, automatisch zur eingebauten zurueck. */
    void watchUi() {
        uiConfirmed = false;
        if (!useDownloadedUi(this)) return;
        web.postDelayed(new Runnable() {
            public void run() {
                if (!uiConfirmed && useDownloadedUi(MainActivity.this)) {
                    deleteRec(new java.io.File(getFilesDir(), "web"));
                    web.loadUrl("http://127.0.0.1:" + uiPort + "/index.html");
                }
            }
        }, 15000);
    }

    // ------------------------------------------------------------ Lokaler Server fuer die App-Oberflaeche
    static class AssetServer {
        // geteilte Inhalte ("Teilen -> PC Remote"): nur mit geheimem Schluessel abrufbar
        static volatile String shareKey = null, shareText = "";
        static volatile List<Uri> shareUris = new ArrayList<>();
        static volatile long shareTime = 0;

        static void share(List<Uri> uris, String text) {
            byte[] r = new byte[16];
            new java.security.SecureRandom().nextBytes(r);
            StringBuilder sb = new StringBuilder();
            for (byte b : r) sb.append(String.format("%02x", b));
            shareUris = uris;
            shareText = text;
            shareTime = SystemClock.elapsedRealtime();
            shareKey = sb.toString();
        }

        static void clearShare() {
            shareKey = null;
            shareText = "";
            shareUris = new ArrayList<>();
        }

        /** /share/<key>/<nr> -> Inhalt der geteilten Datei streamen */
        static boolean serveShare(Context act, String path, OutputStream out) throws Exception {
            String key = shareKey;
            if (key == null || !path.startsWith("/share/")) return false;
            String[] p = path.split("/");
            if (p.length != 4 || !MessageDigest.isEqual(p[2].getBytes("UTF-8"), key.getBytes("UTF-8"))
                    || SystemClock.elapsedRealtime() - shareTime > 3_600_000) return false;
            int idx = Integer.parseInt(p[3]);
            List<Uri> l = shareUris;
            if (idx < 0 || idx >= l.size()) return false;
            InputStream in = act.getContentResolver().openInputStream(l.get(idx));
            out.write(("HTTP/1.1 200 OK\r\nContent-Type: application/octet-stream\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n").getBytes("UTF-8"));
            copy(in, out);
            in.close();
            out.flush();
            if (idx == l.size() - 1) clearShare();  // letzte Datei abgeholt
            return true;
        }

        static volatile int running = 0;

        static synchronized int start(final Context act, int port) {
            if (running != 0) return running;
            ServerSocket ss = null;
            for (int p = port; p < port + 10 && ss == null; p++) {
                try { ss = new ServerSocket(p, 50, InetAddress.getByName("127.0.0.1")); } catch (Exception ignored) {}
            }
            if (ss == null) return port;
            final ServerSocket server = ss;
            Thread t = new Thread(new Runnable() {
                public void run() {
                    while (true) {
                        try {
                            final Socket c = server.accept();
                            new Thread(new Runnable() {
                                public void run() { serve(act, c); }
                            }).start();
                        } catch (Exception e) {
                            return;
                        }
                    }
                }
            });
            t.setDaemon(true);
            t.start();
            running = server.getLocalPort();
            return running;
        }

        static void serve(Context act, Socket c) {
            try {
                InputStream in = c.getInputStream();
                StringBuilder line = new StringBuilder();
                int ch;
                while ((ch = in.read()) != -1 && ch != '\n') line.append((char) ch);
                String[] parts = line.toString().trim().split(" ");
                String path = parts.length > 1 ? parts[1] : "/";
                int q = path.indexOf('?');
                if (q >= 0) path = path.substring(0, q);
                if (path.equals("/")) path = "/index.html";
                if (path.contains("..")) path = "/404";
                OutputStream out = c.getOutputStream();
                if (path.startsWith("/share/") && serveShare(act, path, out)) return;
                byte[] body;
                String status = "200 OK";
                try {
                    java.io.File upd = new java.io.File(act.getFilesDir(), "web" + path);
                    InputStream a = (useDownloadedUi(act) && upd.isFile()) ? new java.io.FileInputStream(upd) : act.getAssets().open("web" + path);
                    ByteArrayOutputStream bo = new ByteArrayOutputStream();
                    copy(a, bo);
                    body = bo.toByteArray();
                } catch (Exception e) {
                    status = "404 Not Found";
                    body = "Nicht gefunden".getBytes("UTF-8");
                }
                String type = path.endsWith(".html") ? "text/html; charset=utf-8" : path.endsWith(".js") ? "application/javascript; charset=utf-8"
                        : path.endsWith(".css") ? "text/css; charset=utf-8" : path.endsWith(".png") ? "image/png"
                        : path.endsWith(".json") ? "application/json" : "application/octet-stream";
                String hdr = "HTTP/1.1 " + status + "\r\nContent-Type: " + type + "\r\nContent-Length: " + body.length +
                        "\r\nCache-Control: no-cache\r\nX-Content-Type-Options: nosniff\r\nConnection: close\r\n\r\n";
                out.write(hdr.getBytes("UTF-8"));
                out.write(body);
                out.flush();
            } catch (Exception ignored) {
            } finally {
                closeQ(c);
            }
        }
    }
}
