package de.pcremote.app;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.net.Uri;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import org.json.JSONArray;
import org.json.JSONObject;

/**
 * Automationen im Hintergrund: Ein Wecker (AlarmManager) startet diesen kurzen Dienst. Er laedt unsichtbar die Seite bg.html,
 * fuehrt dort die faelligen Zeitplaene mit denselben Geraete-Treibern aus wie die App und beendet sich wieder.
 */
public class AutoService extends Service implements Host {
    static final String CH_RUN = "autorun", CH_RES = "autores";
    static final long MAX_MS = 90_000;
    WebView web;
    HomeNet home;
    final Handler main = new Handler(Looper.getMainLooper());
    boolean finished = false;

    static SharedPreferences prefs(Context c) { return c.getSharedPreferences("pcremote", MODE_PRIVATE); }

    /** Naechsten Start planen (ms seit 1970; 0 = nichts geplant). */
    static void schedule(Context c, long ms) {
        prefs(c).edit().putLong("autoNext", ms).apply();
        AlarmManager am = (AlarmManager) c.getSystemService(ALARM_SERVICE);
        PendingIntent pi = PendingIntent.getBroadcast(c, 77, new Intent(c, Alarm.class).setAction("de.pcremote.AUTO"), PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        am.cancel(pi);
        if (ms <= 0) return;
        long t = ms + 2000;  // kleine Zugabe, damit die Uhrzeit sicher erreicht ist
        if (canExact(am)) am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, t, pi);
        else am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, t, pi);
    }

    static boolean canExact(AlarmManager am) {
        if (Build.VERSION.SDK_INT < 31) return true;
        try { return (Boolean) AlarmManager.class.getMethod("canScheduleExactAlarms").invoke(am); } catch (Exception e) { return false; }
    }

    static void start(Context c, String arg) {
        Intent i = new Intent(c, AutoService.class).putExtra("arg", arg == null ? "" : arg);
        if (Build.VERSION.SDK_INT >= 26) c.startForegroundService(i); else c.startService(i);
    }

    public static class Alarm extends BroadcastReceiver {
        @Override
        public void onReceive(Context c, Intent i) {
            String a = i.getAction();
            if (Intent.ACTION_BOOT_COMPLETED.equals(a)) {
                if (prefs(c).getLong("autoNext", 0) > 0) start(c, "");  // verpasste nachholen + neu planen
            } else {
                start(c, "");
            }
        }
    }

    @Override public IBinder onBind(Intent i) { return null; }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        NotificationChannel c1 = new NotificationChannel(CH_RUN, "Automation läuft", NotificationManager.IMPORTANCE_MIN);
        c1.setShowBadge(false);
        nm.createNotificationChannel(c1);
        nm.createNotificationChannel(new NotificationChannel(CH_RES, "Automationen (Ergebnis)", NotificationManager.IMPORTANCE_DEFAULT));
        Notification n = new Notification.Builder(this, CH_RUN).setSmallIcon(android.R.drawable.stat_notify_sync_noanim)
                .setContentTitle("PC Remote").setContentText("Automation läuft …").setOngoing(true).build();
        if (Build.VERSION.SDK_INT >= 29) startForeground(2, n, NotifyService.FGS_SPECIAL_USE); else startForeground(2, n);
        if (web == null) {
            String arg = intent == null ? "" : intent.getStringExtra("arg");
            try { loadPage(arg == null ? "" : arg); } catch (Exception e) { done("[]"); }
            main.postDelayed(new Runnable() { public void run() { done("[]"); } }, MAX_MS);
        }
        return START_NOT_STICKY;
    }

    void loadPage(String arg) {
        int port = MainActivity.AssetServer.start(this, MainActivity.UI_PORT);
        home = new HomeNet(this);
        web = new WebView(this);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        web.addJavascriptInterface(new HomeBridge(home, this), "Native");
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) { return !"127.0.0.1".equals(r.getUrl().getHost()); }
        });
        web.loadUrl("http://127.0.0.1:" + port + "/bg.html" + (arg.length() > 0 ? "#" + Uri.encode(arg, "=") : ""));
    }

    /** Von der Seite aufgerufen, wenn alle Aktionen fertig sind. */
    void done(final String json) {
        main.post(new Runnable() {
            public void run() {
                if (finished) return;
                finished = true;
                try { report(json); } catch (Exception ignored) {}
                if (web != null) { web.stopLoading(); web.destroy(); web = null; }
                stopForeground(true);
                stopSelf();
            }
        });
    }

    void report(String json) throws Exception {
        JSONArray a = new JSONArray(json);
        if (a.length() == 0) return;
        StringBuilder sb = new StringBuilder();
        boolean bad = false;
        for (int i = 0; i < a.length(); i++) {
            JSONObject o = a.getJSONObject(i);
            int fail = o.optInt("fail");
            if (fail > 0) bad = true;
            sb.append(o.optString("name")).append(fail > 0 ? ": ⚠ " + o.optJSONArray("errs").optString(0) : " ✓").append("\n");
        }
        Intent oi = new Intent(this, MainActivity.class).setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        Notification n = new Notification.Builder(this, CH_RES).setSmallIcon(android.R.drawable.stat_notify_sync_noanim)
                .setContentTitle(bad ? "Automation: nicht alles hat geklappt" : "Automation ausgeführt")
                .setContentText(sb.toString().trim()).setStyle(new Notification.BigTextStyle().bigText(sb.toString().trim()))
                .setAutoCancel(true).setContentIntent(PendingIntent.getActivity(this, 1, oi, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT)).build();
        ((NotificationManager) getSystemService(NOTIFICATION_SERVICE)).notify(200 + (int) (System.currentTimeMillis() % 50), n);
    }

    @Override public void onDestroy() { super.onDestroy(); if (web != null) { web.destroy(); web = null; } }

    // ---- Host
    @Override public void js(final String code) { main.post(new Runnable() { public void run() { if (web != null) web.evaluateJavascript(code, null); } }); }
    @Override public void runOnUiThread(Runnable r) { main.post(r); }
    @Override public void requestPermissions(String[] p, int code) { if (home != null) home.bleGranted(false); }  // im Hintergrund kann man nicht fragen
    @Override public void startActivity(Intent i) { i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK); super.startActivity(i); }
}
