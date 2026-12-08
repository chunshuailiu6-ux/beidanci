package com.beidanci.app;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.database.Cursor;
import android.graphics.drawable.ColorDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.provider.MediaStore;
import android.speech.tts.TextToSpeech;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.TreeMap;

/**
 * 单 Activity 外壳：WebView 承载离线词书界面，
 * 原生侧负责 TTS 发音、振动、系统栏配色、窗口内边距与状态持久化。
 */
public class MainActivity extends Activity {

    private static final String STATE_FILE = "state.json";
    private static final int PAPER = 0xFFF6F0E2;
    private static final int INK = 0xFF131211;

    private WebView web;
    private TextToSpeech tts;
    private Vibrator vib;
    private volatile boolean ttsReady = false;

    @SuppressLint("SetJavaScriptEnabled")
    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);

        web = new WebView(this);
        web.setLayoutParams(new ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        setContentView(web);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(true);
        s.setAllowFileAccessFromFileURLs(true);
        s.setAllowUniversalAccessFromFileURLs(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setTextZoom(100);
        s.setSupportZoom(false);
        s.setBuiltInZoomControls(false);

        web.setBackgroundColor(PAPER);
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        web.setHapticFeedbackEnabled(false);
        web.setWebViewClient(new WebViewClient());
        web.setWebChromeClient(new WebChromeClient());
        web.addJavascriptInterface(new Bridge(), "AndroidBridge");
        web.addJavascriptInterface(new StoreBridge(), "AndroidStore");
        web.addJavascriptInterface(new BackupBridge(), "AndroidBackup");

        // 仅调试包开放 WebView 远程调试，正式包保持关闭
        boolean debuggable = (getApplicationInfo().flags & android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE) != 0;
        if (debuggable) WebView.setWebContentsDebuggingEnabled(true);

        setupInsets();

        vib = (Vibrator) getSystemService(Context.VIBRATOR_SERVICE);
        tts = new TextToSpeech(this, new TextToSpeech.OnInitListener() {
            @Override
            public void onInit(int status) {
                ttsReady = status == TextToSpeech.SUCCESS;
                if (ttsReady) {
                    tts.setSpeechRate(0.95f);
                    tts.setPitch(1.0f);
                }
            }
        });

        // 首帧就用上次的主题色，避免深色用户看到一闪的浅底
        applyChrome(savedDark());
        web.loadUrl("file:///android_asset/index.html");
    }

    /** 读上次保存的主题，仅用于冷启动的首帧底色 */
    private boolean savedDark() {
        File f = new File(getFilesDir(), STATE_FILE);
        if (!f.exists()) return false;
        try (BufferedReader r = new BufferedReader(
                new InputStreamReader(new FileInputStream(f), "UTF-8"))) {
            StringBuilder sb = new StringBuilder();
            String line;
            while ((line = r.readLine()) != null && sb.length() < 4096) sb.append(line);
            return sb.indexOf("\"theme\":\"dark\"") >= 0;
        } catch (Exception e) {
            return false;
        }
    }

    private void setupInsets() {
        // targetSdk 34：系统栏由原生上色，内容不进状态栏区域，无需手动接管 insets
    }

    /** 系统栏与页面底色跟随主题 */
    private void applyChrome(boolean dark) {
        int bg = dark ? INK : PAPER;
        Window w = getWindow();
        w.setBackgroundDrawable(new ColorDrawable(bg));
        if (web != null) web.setBackgroundColor(bg);
        w.setStatusBarColor(bg);
        w.setNavigationBarColor(bg);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            View dv = w.getDecorView();
            int flags = dv.getSystemUiVisibility();
            if (dark) {
                flags &= ~View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR;
            } else {
                flags |= View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR;
            }
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                if (dark) {
                    flags &= ~View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
                } else {
                    flags |= View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
                }
            }
            dv.setSystemUiVisibility(flags);
        }
    }

    /** 页面会用的原生能力 */
    private class Bridge {
        @JavascriptInterface
        public void speak(final String text, final String accent) {
            if (text == null || text.isEmpty()) return;
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    if (!ttsReady || tts == null) return;
                    tts.setLanguage("uk".equals(accent) ? Locale.UK : Locale.US);
                    tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "word");
                }
            });
        }

        @JavascriptInterface
        public void tap() {
            if (vib == null || !vib.hasVibrator()) return;
            try {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    vib.vibrate(VibrationEffect.createOneShot(8, 90));
                } else {
                    vib.vibrate(8);
                }
            } catch (Exception ignored) {
            }
        }

        @JavascriptInterface
        public void chrome(final String mode) {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    applyChrome("dark".equals(mode));
                }
            });
        }

        @JavascriptInterface
        public String platform() {
            return "android";
        }
    }

    /** 收藏 / 进度落到 App 私有目录（卸载才清） */
    private class StoreBridge {
        private File file() {
            return new File(getFilesDir(), STATE_FILE);
        }

        @JavascriptInterface
        public String load(String key) {
            File f = file();
            if (!f.exists()) return null;
            StringBuilder sb = new StringBuilder();
            try (BufferedReader r = new BufferedReader(
                    new InputStreamReader(new FileInputStream(f), "UTF-8"))) {
                String line;
                while ((line = r.readLine()) != null) sb.append(line);
            } catch (Exception e) {
                return null;
            }
            return sb.toString();
        }

        @JavascriptInterface
        public void save(String key, String value) {
            if (value == null) return;
            File tmp = new File(getFilesDir(), STATE_FILE + ".tmp");
            File dst = file();
            byte[] bytes;
            try {
                bytes = value.getBytes("UTF-8");
            } catch (Exception e) {
                return;
            }
            try (FileOutputStream fo = new FileOutputStream(tmp)) {
                fo.write(bytes);
                fo.flush();
            } catch (Exception e) {
                return;
            }
            if (dst.exists() && !dst.delete()) {
                try (FileOutputStream fo = new FileOutputStream(dst)) {
                    fo.write(bytes);
                } catch (Exception ignored) {
                }
                return;
            }
            if (!tmp.renameTo(dst)) {
                try (FileOutputStream fo = new FileOutputStream(dst)) {
                    fo.write(bytes);
                } catch (Exception ignored) {
                }
            }
        }
    }

    /* ===================== 备份：导出 / 导入 ===================== */

    private static final int REQ_PICK = 2001;
    private static final String BACKUP_DIRNAME = "beidanci";
    private static final String NAME_RE = "[A-Za-z0-9_.-]{1,64}\\.json";

    private File backupDir() {
        File d = new File(getFilesDir(), "backups");
        if (!d.exists()) d.mkdirs();
        return d;
    }

    private static String q(String s) {
        return JSONObject.quote(s == null ? "" : s);
    }

    private void jsCb(final String src) {
        runOnUiThread(new Runnable() {
            @Override
            public void run() {
                if (web != null) web.evaluateJavascript(src, null);
            }
        });
    }

    private static void writeBytes(File f, byte[] bytes) throws Exception {
        try (FileOutputStream fo = new FileOutputStream(f)) {
            fo.write(bytes);
            fo.flush();
        }
    }

    private static String readText(File f) {
        StringBuilder sb = new StringBuilder();
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(f), "UTF-8"))) {
            String line;
            while ((line = r.readLine()) != null) sb.append(line);
        } catch (Exception e) {
            return null;
        }
        return sb.toString();
    }

    private static String downloadRel() {
        return Environment.DIRECTORY_DOWNLOADS + "/" + BACKUP_DIRNAME + "/";
    }

    /** 写一份到「下载/beidanci」，返回给人看的路径；失败返回 null */
    private String writeDownloads(String name, byte[] bytes) {
        try {
            if (Build.VERSION.SDK_INT >= 29) {
                ContentResolver cr = getContentResolver();
                Uri coll = MediaStore.Downloads.EXTERNAL_CONTENT_URI;
                String rel = downloadRel();
                try {
                    cr.delete(coll, MediaStore.MediaColumns.DISPLAY_NAME + "=? AND "
                            + MediaStore.MediaColumns.RELATIVE_PATH + "=?", new String[]{name, rel});
                } catch (Exception ignored) {
                }
                ContentValues cv = new ContentValues();
                cv.put(MediaStore.MediaColumns.DISPLAY_NAME, name);
                cv.put(MediaStore.MediaColumns.MIME_TYPE, "application/json");
                cv.put(MediaStore.MediaColumns.RELATIVE_PATH, rel);
                Uri uri = cr.insert(coll, cv);
                if (uri == null) return null;
                try (OutputStream out = cr.openOutputStream(uri)) {
                    if (out == null) return null;
                    out.write(bytes);
                    out.flush();
                }
                return "下载/" + BACKUP_DIRNAME + "/" + name;
            }
            File dir = new File(Environment.getExternalStoragePublicDirectory(
                    Environment.DIRECTORY_DOWNLOADS), BACKUP_DIRNAME);
            if (!dir.exists() && !dir.mkdirs()) return null;
            writeBytes(new File(dir, name), bytes);
            return "下载/" + BACKUP_DIRNAME + "/" + name;
        } catch (Exception e) {
            return null;
        }
    }

    private String readDownloads(String name) {
        try {
            if (Build.VERSION.SDK_INT >= 29) {
                ContentResolver cr = getContentResolver();
                try (Cursor c = cr.query(MediaStore.Downloads.EXTERNAL_CONTENT_URI,
                        new String[]{MediaStore.MediaColumns._ID},
                        MediaStore.MediaColumns.DISPLAY_NAME + "=? AND "
                                + MediaStore.MediaColumns.RELATIVE_PATH + "=?",
                        new String[]{name, downloadRel()}, null)) {
                    if (c == null || !c.moveToFirst()) return null;
                    long id = c.getLong(0);
                    Uri uri = android.content.ContentUris.withAppendedId(
                            MediaStore.Downloads.EXTERNAL_CONTENT_URI, id);
                    try (InputStream in = cr.openInputStream(uri)) {
                        if (in == null) return null;
                        ByteArrayOutputStream bo = new ByteArrayOutputStream();
                        byte[] buf = new byte[8192];
                        int n, total = 0;
                        while ((n = in.read(buf)) > 0) {
                            total += n;
                            if (total > 8 * 1024 * 1024) break;
                            bo.write(buf, 0, n);
                        }
                        return new String(bo.toByteArray(), "UTF-8");
                    }
                }
            }
            File f = new File(Environment.getExternalStoragePublicDirectory(
                    Environment.DIRECTORY_DOWNLOADS), BACKUP_DIRNAME + "/" + name);
            return f.exists() ? readText(f) : null;
        } catch (Exception e) {
            return null;
        }
    }

    /** 同一 tag 只留最近 6 份，避免下载目录堆满 */
    private void prune(String tag) {
        try {
            File[] fs = backupDir().listFiles();
            if (fs == null) return;
            java.util.List<File> mine = new java.util.ArrayList<>();
            for (File f : fs) {
                String n = f.getName();
                if (n.matches(NAME_RE) && n.startsWith(tag + "-")) mine.add(f);
            }
            if (mine.size() <= 6) return;
            mine.sort((a, b) -> Long.compare(a.lastModified(), b.lastModified()));
            for (int i = 0; i < mine.size() - 6; i++) {
                String n = mine.get(i).getName();
                mine.get(i).delete();
                if (Build.VERSION.SDK_INT >= 29) {
                    try {
                        getContentResolver().delete(MediaStore.Downloads.EXTERNAL_CONTENT_URI,
                                MediaStore.MediaColumns.DISPLAY_NAME + "=? AND "
                                        + MediaStore.MediaColumns.RELATIVE_PATH + "=?",
                                new String[]{n, downloadRel()});
                    } catch (Exception ignored) {
                    }
                }
            }
        } catch (Exception ignored) {
        }
    }

    private class BackupBridge {
        /** 保存备份：私有目录 + 下载目录各一份 */
        @JavascriptInterface
        public String save(String json, String tag) {
            if (json == null || json.length() < 2) return "{\"ok\":false,\"err\":\"没有数据\"}";
            String t = (tag == null ? "" : tag).replaceAll("[^A-Za-z0-9_-]", "");
            if (t.isEmpty()) t = "backup";
            String stamp = new SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US).format(new Date());
            String name = t + "-" + stamp + ".json";
            byte[] bytes;
            try {
                bytes = json.getBytes("UTF-8");
            } catch (Exception e) {
                return "{\"ok\":false,\"err\":\"编码失败\"}";
            }
            boolean local = false;
            try {
                writeBytes(new File(backupDir(), name), bytes);
                local = true;
            } catch (Exception ignored) {
            }
            String where = writeDownloads(name, bytes);
            prune(t);
            if (!local && where == null) return "{\"ok\":false,\"err\":\"写入失败\"}";
            return "{\"ok\":true,\"name\":" + q(name) + ",\"local\":" + local
                    + ",\"where\":" + q(where == null ? "" : where) + "}";
        }

        /** 列出可恢复的备份（私有目录 + 下载目录） */
        @JavascriptInterface
        public String list() {
            JSONArray arr = new JSONArray();
            TreeMap<String, JSONObject> map = new TreeMap<>();
            try {
                File[] fs = backupDir().listFiles();
                if (fs != null) for (File f : fs) {
                    String n = f.getName();
                    if (!n.matches(NAME_RE)) continue;
                    JSONObject o = new JSONObject();
                    try {
                        o.put("name", n).put("size", f.length())
                                .put("time", f.lastModified()).put("where", "内部");
                        map.put(n, o);
                    } catch (Exception ignored) {
                    }
                }
            } catch (Exception ignored) {
            }
            try {
                if (Build.VERSION.SDK_INT >= 29) {
                    try (Cursor c = getContentResolver().query(MediaStore.Downloads.EXTERNAL_CONTENT_URI,
                            new String[]{MediaStore.MediaColumns.DISPLAY_NAME,
                                    MediaStore.MediaColumns.SIZE,
                                    MediaStore.MediaColumns.DATE_MODIFIED},
                            MediaStore.MediaColumns.RELATIVE_PATH + "=?",
                            new String[]{downloadRel()}, null)) {
                        while (c != null && c.moveToNext()) {
                            String n = c.getString(0);
                            if (n == null || !n.matches(NAME_RE) || map.containsKey(n)) continue;
                            JSONObject o = new JSONObject();
                            try {
                                o.put("name", n).put("size", c.getLong(1))
                                        .put("time", c.getLong(2) * 1000L).put("where", "下载");
                                map.put(n, o);
                            } catch (Exception ignored) {
                            }
                        }
                    }
                }
            } catch (Exception ignored) {
            }
            for (JSONObject o : map.values()) arr.put(o);
            return arr.toString();
        }

        @JavascriptInterface
        public String read(String name) {
            if (name == null || !name.matches(NAME_RE)) return "{\"ok\":false,\"err\":\"文件名不对\"}";
            File f = new File(backupDir(), name);
            if (f.exists()) {
                String t = readText(f);
                if (t != null) return "{\"ok\":true,\"data\":" + q(t) + ",\"where\":\"内部\"}";
            }
            String t = readDownloads(name);
            if (t != null) return "{\"ok\":true,\"data\":" + q(t) + ",\"where\":\"下载\"}";
            return "{\"ok\":false,\"err\":\"读不到这个文件（可用「选择文件」）\"}";
        }

        @JavascriptInterface
        public void share(final String json) {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    Intent i = new Intent(Intent.ACTION_SEND);
                    i.setType("text/plain");
                    i.putExtra(Intent.EXTRA_SUBJECT, "背单词备份 "
                            + new SimpleDateFormat("yyyy-MM-dd HH:mm", Locale.US).format(new Date()));
                    i.putExtra(Intent.EXTRA_TEXT, json);
                    try {
                        startActivity(Intent.createChooser(i, "分享备份"));
                    } catch (Exception ignored) {
                    }
                }
            });
        }

        @JavascriptInterface
        public void copy(final String text) {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    try {
                        ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
                        if (cm != null) {
                            cm.setPrimaryClip(ClipData.newPlainText("背单词备份", text == null ? "" : text));
                        }
                    } catch (Exception ignored) {
                    }
                }
            });
        }

        @JavascriptInterface
        public String paste() {
            try {
                ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
                if (cm == null || !cm.hasPrimaryClip() || cm.getPrimaryClip() == null) return "";
                CharSequence cs = cm.getPrimaryClip().getItemAt(0).coerceToText(MainActivity.this);
                return cs == null ? "" : cs.toString();
            } catch (Exception e) {
                return "";
            }
        }

        @JavascriptInterface
        public void pick() {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                    i.addCategory(Intent.CATEGORY_OPENABLE);
                    i.setType("*/*");
                    i.putExtra(Intent.EXTRA_MIME_TYPES, new String[]{
                            "application/json", "text/plain", "application/octet-stream"});
                    // 让选择器直接落在「下载/beidanci」，少点几层
                    if (Build.VERSION.SDK_INT >= 26) {
                        try {
                            i.putExtra(android.provider.DocumentsContract.EXTRA_INITIAL_URI,
                                    Uri.parse("content://com.android.externalstorage.documents/document/primary%3A"
                                            + Environment.DIRECTORY_DOWNLOADS + "%2F" + BACKUP_DIRNAME));
                        } catch (Exception ignored) {
                        }
                    }
                    try {
                        startActivityForResult(i, REQ_PICK);
                    } catch (Exception e) {
                        jsCb("window.__onBackupPick&&window.__onBackupPick(null)");
                    }
                }
            });
        }

        @JavascriptInterface
        public String info() {
            return "{\"dir\":" + q("下载/" + BACKUP_DIRNAME) + ",\"platform\":" + q("android") + "}";
        }
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (req != REQ_PICK) return;
        String text = null;
        if (res == RESULT_OK && data != null && data.getData() != null) {
            try (InputStream in = getContentResolver().openInputStream(data.getData())) {
                if (in != null) {
                    ByteArrayOutputStream bo = new ByteArrayOutputStream();
                    byte[] buf = new byte[8192];
                    int n, total = 0;
                    while ((n = in.read(buf)) > 0) {
                        total += n;
                        if (total > 8 * 1024 * 1024) break;
                        bo.write(buf, 0, n);
                    }
                    text = new String(bo.toByteArray(), "UTF-8");
                }
            } catch (Exception ignored) {
            }
        }
        jsCb("window.__onBackupPick&&window.__onBackupPick("
                + (text == null ? "null" : q(text)) + ")");
    }

    @Override
    public void onBackPressed() {
        web.evaluateJavascript("(window.onAndroidBack?window.onAndroidBack():false)", value -> {
            if (!"true".equals(value)) {
                finish();
            }
        });
    }

    @Override
    protected void onPause() {
        super.onPause();
        web.evaluateJavascript("try{window.Store&&window.Store.flush()}catch(e){}", null);
    }

    @Override
    protected void onDestroy() {
        if (tts != null) {
            tts.stop();
            tts.shutdown();
            tts = null;
        }
        if (web != null) {
            web.removeJavascriptInterface("AndroidBridge");
            web.removeJavascriptInterface("AndroidStore");
            web.removeJavascriptInterface("AndroidBackup");
            web.destroy();
            web = null;
        }
        super.onDestroy();
    }
}
