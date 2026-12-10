package de.pcremote.app;

import android.annotation.TargetApi;
import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothDevice;
import android.bluetooth.BluetoothHidDevice;
import android.bluetooth.BluetoothHidDeviceAppSdpSettings;
import android.bluetooth.BluetoothProfile;
import android.content.Context;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.concurrent.Executor;

/**
 * Das Handy als Bluetooth-Tastatur / Gamepad / Mediatasten (Android 9+).
 * Der Empfaenger (Fernseher, TV-Box, PC, Konsole ...) sieht ein ganz normales Eingabegeraet.
 * Reports: 1 = Tastatur (8 Byte), 2 = Gamepad (9 Byte), 3 = Mediatasten (2 Byte).
 */
@TargetApi(28)
final class HidPad {
    static final byte[] DESCRIPTOR = {
        (byte) 0x05, (byte) 0x01, (byte) 0x09, (byte) 0x06, (byte) 0xA1, (byte) 0x01, (byte) 0x85, (byte) 0x01, (byte) 0x05, (byte) 0x07, (byte) 0x19, (byte) 0xE0, (byte) 0x29, (byte) 0xE7, (byte) 0x15, (byte) 0x00,
        (byte) 0x25, (byte) 0x01, (byte) 0x75, (byte) 0x01, (byte) 0x95, (byte) 0x08, (byte) 0x81, (byte) 0x02, (byte) 0x95, (byte) 0x01, (byte) 0x75, (byte) 0x08, (byte) 0x81, (byte) 0x03, (byte) 0x95, (byte) 0x06,
        (byte) 0x75, (byte) 0x08, (byte) 0x15, (byte) 0x00, (byte) 0x25, (byte) 0x65, (byte) 0x05, (byte) 0x07, (byte) 0x19, (byte) 0x00, (byte) 0x29, (byte) 0x65, (byte) 0x81, (byte) 0x00, (byte) 0xC0, (byte) 0x05,
        (byte) 0x01, (byte) 0x09, (byte) 0x05, (byte) 0xA1, (byte) 0x01, (byte) 0x85, (byte) 0x02, (byte) 0x05, (byte) 0x09, (byte) 0x19, (byte) 0x01, (byte) 0x29, (byte) 0x10, (byte) 0x15, (byte) 0x00, (byte) 0x25,
        (byte) 0x01, (byte) 0x75, (byte) 0x01, (byte) 0x95, (byte) 0x10, (byte) 0x81, (byte) 0x02, (byte) 0x05, (byte) 0x01, (byte) 0x09, (byte) 0x39, (byte) 0x15, (byte) 0x01, (byte) 0x25, (byte) 0x08, (byte) 0x35,
        (byte) 0x00, (byte) 0x46, (byte) 0x3B, (byte) 0x01, (byte) 0x65, (byte) 0x14, (byte) 0x75, (byte) 0x04, (byte) 0x95, (byte) 0x01, (byte) 0x81, (byte) 0x42, (byte) 0x65, (byte) 0x00, (byte) 0x75, (byte) 0x04,
        (byte) 0x95, (byte) 0x01, (byte) 0x81, (byte) 0x03, (byte) 0x09, (byte) 0x30, (byte) 0x09, (byte) 0x31, (byte) 0x09, (byte) 0x32, (byte) 0x09, (byte) 0x35, (byte) 0x15, (byte) 0x00, (byte) 0x26, (byte) 0xFF,
        (byte) 0x00, (byte) 0x75, (byte) 0x08, (byte) 0x95, (byte) 0x04, (byte) 0x81, (byte) 0x02, (byte) 0x05, (byte) 0x02, (byte) 0x09, (byte) 0xC5, (byte) 0x09, (byte) 0xC4, (byte) 0x15, (byte) 0x00, (byte) 0x26,
        (byte) 0xFF, (byte) 0x00, (byte) 0x75, (byte) 0x08, (byte) 0x95, (byte) 0x02, (byte) 0x81, (byte) 0x02, (byte) 0xC0, (byte) 0x05, (byte) 0x0C, (byte) 0x09, (byte) 0x01, (byte) 0xA1, (byte) 0x01, (byte) 0x85,
        (byte) 0x03, (byte) 0x15, (byte) 0x00, (byte) 0x26, (byte) 0xFF, (byte) 0x03, (byte) 0x19, (byte) 0x00, (byte) 0x2A, (byte) 0xFF, (byte) 0x03, (byte) 0x75, (byte) 0x10, (byte) 0x95, (byte) 0x01, (byte) 0x81,
        (byte) 0x00, (byte) 0xC0
    };

    final MainActivity act;
    final HomeNet home;
    BluetoothHidDevice hid;
    BluetoothDevice host;
    boolean registered;

    HidPad(MainActivity a, HomeNet h) { act = a; home = h; }

    static boolean supported() {
        return android.os.Build.VERSION.SDK_INT >= 28 && BluetoothAdapter.getDefaultAdapter() != null;
    }

    void event(String kind, String name, String addr) {
        home.cb("nativeHid", kind, name == null ? "" : name, addr == null ? "" : addr);
    }

    /** Beim Android-Bluetooth anmelden (einmalig) - ab dann kann sich ein Geraet verbinden. */
    void start() {
        if (hid != null) { if (registered) event("ready", "", ""); return; }
        BluetoothAdapter ad = BluetoothAdapter.getDefaultAdapter();
        if (ad == null || !ad.isEnabled()) { event("error", "Bluetooth ist ausgeschaltet", ""); return; }
        boolean ok = ad.getProfileProxy(act, new BluetoothProfile.ServiceListener() {
            public void onServiceConnected(int profile, BluetoothProfile proxy) {
                hid = (BluetoothHidDevice) proxy;
                BluetoothHidDeviceAppSdpSettings sdp = new BluetoothHidDeviceAppSdpSettings("PC Remote", "Tastatur und Controller",
                        "PC Remote", BluetoothHidDevice.SUBCLASS1_COMBO, DESCRIPTOR);
                hid.registerApp(sdp, null, null, new Executor() {
                    public void execute(Runnable r) { r.run(); }
                }, new BluetoothHidDevice.Callback() {
                    public void onAppStatusChanged(BluetoothDevice pluggedDevice, boolean r) {
                        registered = r;
                        event(r ? "ready" : "unregistered", "", "");
                    }
                    public void onConnectionStateChanged(BluetoothDevice d, int state) {
                        String name = "";
                        try { name = d.getName(); } catch (SecurityException ignored) {}
                        if (state == BluetoothProfile.STATE_CONNECTED) { host = d; event("connected", name, d.getAddress()); }
                        else if (state == BluetoothProfile.STATE_DISCONNECTED) { if (host != null && host.equals(d)) host = null; event("disconnected", name, d.getAddress()); }
                    }
                });
            }
            public void onServiceDisconnected(int profile) { hid = null; registered = false; host = null; event("unregistered", "", ""); }
        }, 19 /* BluetoothProfile.HID_DEVICE */);
        if (!ok) event("error", "Dieses Handy unterstützt „Handy als Tastatur/Controller“ nicht", "");
    }

    /** Schon gekoppelte Bluetooth-Geraete (Fernseher, Konsolen ...). */
    String devices() {
        JSONArray a = new JSONArray();
        try {
            BluetoothAdapter ad = BluetoothAdapter.getDefaultAdapter();
            for (BluetoothDevice d : ad.getBondedDevices())
                a.put(new JSONObject().put("addr", d.getAddress()).put("name", d.getName() == null ? d.getAddress() : d.getName())
                        .put("connected", host != null && host.equals(d)));
        } catch (Exception ignored) {
        }
        return a.toString();
    }

    String connect(String addr) {
        try {
            if (hid == null || !registered) return "Noch nicht bereit - bitte kurz warten";
            if (!addr.matches("(?i)[0-9a-f]{2}(:[0-9a-f]{2}){5}")) return "Ungueltige Adresse";
            BluetoothDevice d = BluetoothAdapter.getDefaultAdapter().getRemoteDevice(addr.toUpperCase(java.util.Locale.ROOT));
            return hid.connect(d) ? "ok" : "Verbinden fehlgeschlagen";
        } catch (Exception e) {
            return "Fehler: " + e.getMessage();
        }
    }

    void disconnect() {
        try { if (hid != null && host != null) hid.disconnect(host); } catch (Exception ignored) {}
    }

    boolean send(int id, byte[] data) {
        try {
            return hid != null && host != null && hid.sendReport(host, id, data);
        } catch (Exception e) {
            return false;
        }
    }

    void stop() {
        try {
            if (hid != null) {
                hid.unregisterApp();
                BluetoothAdapter.getDefaultAdapter().closeProfileProxy(19, hid);
            }
        } catch (Exception ignored) {
        }
        hid = null; registered = false; host = null;
    }
}
