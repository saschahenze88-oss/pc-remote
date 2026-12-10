package de.pcremote.app;

import android.content.Context;
import android.content.Intent;

/** Was HomeNet vom Umfeld braucht: die sichtbare App (MainActivity) oder der Hintergrunddienst (AutoService). */
interface Host {
    void js(String code);
    void runOnUiThread(Runnable r);
    Object getSystemService(String name);
    Context getApplicationContext();
    java.io.File getFilesDir();
    int checkSelfPermission(String p);
    void requestPermissions(String[] p, int code);
    void startActivity(Intent i);
}
