package de.pcremote.app;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Build;
import android.os.IBinder;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import javax.net.ssl.SSLSocket;

/**
 * Benachrichtigungen: haelt eine sparsame Verbindung zu jedem gekoppelten PC (Long-Polling auf /api/events,
 * ueber TLS mit Zertifikats-Pinning) und meldet z. B. "PC eingeschaltet" oder "Spiel gestartet".
 */
public class NotifyService extends Service {
    static final String CH_WATCH = "watch", CH_EVENTS = "events";
    static final int FGS_SPECIAL_USE = 0x40000000;  // ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE
    static volatile boolean running = false;
    final Map<String, Thread> workers = new HashMap<>();
    Thread supervisor;
    int notifId = 100;

    static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences("pcremote", MODE_PRIVATE);
    }

    static boolean enabled(Context c) {
        try {
            return new JSONObject(prefs(c).getString("notify", "{}")).optBoolean("on", false);
        } catch (Exception e) {
            return false;
        }
    }

    static void update(Context c) {
        Intent i = new Intent(c, NotifyService.class);
        if (enabled(c)) {
            if (Build.VERSION.SDK_INT >= 26) c.startForegroundService(i);
            else c.startService(i);
        } else {
            c.stopService(i);
        }
    }

    @Override
    public IBinder onBind(Intent i) { return null; }

    @Override
    public void onCreate() {
        super.onCreate();
        NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        NotificationChannel w = new NotificationChannel(CH_WATCH, "Verbindung (still)", NotificationManager.IMPORTANCE_MIN);
        w.setShowBadge(false);
        nm.createNotificationChannel(w);
        nm.createNotificationChannel(new NotificationChannel(CH_EVENTS, "PC-Ereignisse", NotificationManager.IMPORTANCE_DEFAULT));
    }

    PendingIntent openApp() {
        Intent i = new Intent(this, MainActivity.class);
        i.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        return PendingIntent.getActivity(this, 0, i, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    }

    Notification watchNote(int n) {
        return new Notification.Builder(this, CH_WATCH)
                .setSmallIcon(android.R.drawable.stat_notify_sync_noanim)
                .setContentTitle("PC Remote wacht")
                .setContentText(n == 1 ? "Meldet sich bei Ereignissen auf deinem PC" : "Meldet sich bei Ereignissen auf " + n + " Geraeten")
                .setContentIntent(openApp()).setOngoing(true).build();
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        Notification n = watchNote(devices().size());
        if (Build.VERSION.SDK_INT >= 29) startForeground(1, n, FGS_SPECIAL_USE);
        else startForeground(1, n);
        if (!enabled(this)) {
            stopSelf();
            return START_NOT_STICKY;
        }
        if (supervisor == null) {
            running = true;
            supervisor = new Thread(new Runnable() {
                public void run() { supervise(); }
            });
            supervisor.setDaemon(true);
            supervisor.start();
        }
        return START_STICKY;
    }

    @Override
    public void onDestroy() {
        running = false;
        if (supervisor != null) supervisor.interrupt();
        synchronized (workers) {
            for (Thread t : workers.values()) t.interrupt();
            workers.clear();
        }
        super.onDestroy();
    }

    /** Gekoppelte Geraete aus der App-Sicherung. */
    List<JSONObject> devices() {
        List<JSONObject> r = new ArrayList<>();
        try {
            JSONObject st = new JSONObject(prefs(this).getString("state", "{}"));
            JSONArray a = new JSONArray(st.optString("devices", "[]"));
            for (int i = 0; i < a.length(); i++) {
                JSONObject d = a.getJSONObject(i);
                if (d.optString("token").length() > 0 && d.optString("fp").length() > 0) r.add(d);
            }
        } catch (Exception ignored) {
        }
        return r;
    }

    void supervise() {
        while (running && enabled(this)) {
            List<JSONObject> l = devices();
            synchronized (workers) {
                for (final JSONObject d : l) {
                    final String id = d.optString("id");
                    Thread t = workers.get(id);
                    if (t == null || !t.isAlive()) {
                        t = new Thread(new Runnable() {
                            public void run() { watch(id); }
                        });
                        t.setDaemon(true);
                        workers.put(id, t);
                        t.start();
                    }
                }
            }
            ((NotificationManager) getSystemService(NOTIFICATION_SERVICE)).notify(1, watchNote(l.size()));
            try { Thread.sleep(60_000); } catch (InterruptedException e) { return; }
        }
        stopSelf();
    }

    JSONObject findDevice(String id) {
        for (JSONObject d : devices()) if (id.equals(d.optString("id"))) return d;
        return null;
    }

    static List<String> routes(JSONObject d) {
        List<String> r = new ArrayList<>();
        String host = d.optString("host");
        if (host.isEmpty()) return r;
        r.add(host);
        int i = host.lastIndexOf(':');
        String port = i > 0 ? host.substring(i + 1) : "8765";
        JSONArray ts = d.optJSONArray("ts");
        if (ts != null) for (int k = 0; k < ts.length(); k++) r.add(ts.optString(k) + ":" + port);
        return r;
    }

    void watch(String id) {
        int fails = 0;
        String good = null;
        while (running) {
            JSONObject d = findDevice(id);
            if (d == null) return;  // Geraet entfernt
            List<String> rs = routes(d);
            if (good != null && rs.contains(good)) { rs.remove(good); rs.add(0, good); }
            boolean ok = false;
            for (String h : rs) {
                try {
                    poll(d, h);
                    good = h;
                    ok = true;
                    fails = 0;
                    break;
                } catch (Exception ignored) {
                }
            }
            if (!ok) {
                fails++;
                try { Thread.sleep(Math.min(30_000L * fails, 180_000L)); } catch (InterruptedException e) { return; }
            }
        }
    }

    void poll(JSONObject d, String hostPort) throws Exception {
        String key = "ev_" + d.optString("id");
        long after = prefs(this).getLong(key, 0);
        int i = hostPort.lastIndexOf(':');
        String h = i > 0 ? hostPort.substring(0, i) : hostPort;
        int port = i > 0 ? Integer.parseInt(hostPort.substring(i + 1)) : 8765;
        SSLSocket s = MainActivity.Tunnel.open(h, port, d.optString("fp").toUpperCase(), "notify|" + hostPort);
        try {
            s.setSoTimeout(75_000);
            OutputStream out = s.getOutputStream();
            out.write(("GET /api/events?after=" + after + "&wait=" + (after == 0 ? 0 : 50) + " HTTP/1.1\r\nHost: " + hostPort +
                    "\r\nAuthorization: Bearer " + d.optString("token") + "\r\nConnection: close\r\n\r\n").getBytes("UTF-8"));
            out.flush();
            InputStream in = s.getInputStream();
            ByteArrayOutputStream bo = new ByteArrayOutputStream();
            byte[] buf = new byte[8192];
            int n;
            while ((n = in.read(buf)) > 0) bo.write(buf, 0, n);
            String resp = bo.toString("UTF-8");
            if (!resp.startsWith("HTTP/1.1 200")) {
                Thread.sleep(60_000);  // z. B. abgemeldet: nicht dauernd anfragen
                throw new Exception("HTTP " + resp.substring(0, Math.min(12, resp.length())));
            }
            JSONObject j = new JSONObject(resp.substring(resp.indexOf("\r\n\r\n") + 4));
            JSONArray ev = j.getJSONArray("events");
            if (after == 0) {
                // erste Verbindung: alte Ereignisse nicht nachmelden
                prefs(this).edit().putLong(key, j.optLong("now", System.currentTimeMillis())).apply();
                return;
            }
            JSONObject kinds = new JSONObject(prefs(this).getString("notify", "{}")).optJSONObject("kinds");
            long last = after;
            for (int k = 0; k < ev.length(); k++) {
                JSONObject e = ev.getJSONObject(k);
                last = Math.max(last, e.optLong("id"));
                if (kinds != null && !kinds.optBoolean(e.optString("kind"), true)) continue;
                show(e);
            }
            prefs(this).edit().putLong(key, last).apply();
        } finally {
            try { s.close(); } catch (Exception ignored) {}
        }
    }

    void show(JSONObject e) {
        String kind = e.optString("kind");
        String title = "boot".equals(kind) ? "Eingeschaltet" : "login".equals(kind) ? "Anmeldung" : "game".equals(kind) ? "Spiel gestartet"
                : "pair".equals(kind) ? "Neues Geraet gekoppelt" : "alarm".equals(kind) ? "Sicherheitswarnung"
                : "battery".equals(kind) ? "Akku fast leer" : "update".equals(kind) ? "Update" : "PC Remote";
        Notification n = new Notification.Builder(this, CH_EVENTS)
                .setSmallIcon("alarm".equals(kind) ? android.R.drawable.stat_sys_warning : android.R.drawable.stat_notify_more)
                .setContentTitle(title + " – " + e.optString("pc"))
                .setContentText(e.optString("text"))
                .setStyle(new Notification.BigTextStyle().bigText(e.optString("text")))
                .setContentIntent(openApp()).setAutoCancel(true).build();
        ((NotificationManager) getSystemService(NOTIFICATION_SERVICE)).notify(++notifId, n);
    }

    /** Nach dem Neustart des Handys wieder starten. */
    public static class Boot extends BroadcastReceiver {
        @Override
        public void onReceive(Context c, Intent i) {
            if (enabled(c)) update(c);
        }
    }
}
