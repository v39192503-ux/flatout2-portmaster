package flatout.com;

import android.content.Context;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.provider.DocumentsContract;
import java.io.*;
import java.security.MessageDigest;

/** Game folder rules for the Zoom Platform build 18764761 (loaded from an external folder). */
final class GameData {
    static final long EXE_SIZE = 3004832L, DLL_SIZE = 2388176L;
    static final String EXE_MD5 = "1f8cae2b47276ca134750ba438aa35ca";
    static final String DLL_SHA = "5edeed79f2359527a55b8189cfa8b9b121cd608d44eead905a0f3436938ad532";
    /** Large archives are checked by exact size only; hashing 3 GB at every launch would be too slow. */
    static final String[] BFS = {"data.bfs", "langpack.bfs", "zoom_platform.bfs"};
    static final long[] BFS_SIZE = {2473174138L, 606759L, 751903850L};
    static final String[] REQUIRED = {"FlatOut2.exe", "d3dx9_30.dll", "data.bfs", "langpack.bfs", "zoom_platform.bfs", "filesystem"};
    private static final String PREFS = "fo2_game", KEY = "dir";

    /** Direct filesystem folder selected by the user; no private game copy or fallback. */
    static File external(Context c) {
        String p = c.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString(KEY, "");
        return p == null || p.isEmpty() ? null : new File(p);
    }
    static File game(Context c) { return external(c); }
    static boolean setExternal(Context c, File dir) {
        String path = "";
        if (dir != null) try { path = dir.getCanonicalPath(); } catch (IOException e) { return false; }
        return c.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putString(KEY, path).commit();
    }
    static boolean hasAllFilesAccess() {
        return Build.VERSION.SDK_INT < 30 || Environment.isExternalStorageManager();
    }
    /** Maps a Storage Access Framework tree (primary:Dir or XXXX-XXXX:Dir) to a plain path, or null. */
    @SuppressWarnings("deprecation")
    static File fromTreeUri(Uri tree) {
        try {
            String id = DocumentsContract.getTreeDocumentId(tree);
            int i = id.indexOf(':');
            if (i < 0) return null;
            String volume = id.substring(0, i), rel = id.substring(i + 1);
            File base = "primary".equals(volume) ? Environment.getExternalStorageDirectory() : new File("/storage/" + volume);
            if (rel.contains("..")) return null;
            File f = rel.isEmpty() ? base : new File(base, rel);
            return f.getCanonicalFile();
        } catch (IOException | RuntimeException e) { return null; }
    }
    static String digest(InputStream input, String algorithm) throws Exception {
        MessageDigest d = MessageDigest.getInstance(algorithm);
        try (InputStream in = input) { byte[] b = new byte[262144]; int n; while ((n = in.read(b)) != -1) d.update(b, 0, n); }
        StringBuilder s = new StringBuilder(); for (byte b : d.digest()) s.append(String.format(java.util.Locale.ROOT, "%02x", b & 255)); return s.toString();
    }
    static void identity(File f, long length, String algorithm, String expected) throws Exception {
        if (f.length() != length || !expected.equals(digest(new FileInputStream(f), algorithm))) throw new IOException(L.s(R.string.game_data_01) + f.getName());
    }
    static void check(Context c) throws Exception {
        File root = game(c);
        if (root == null) throw new IOException("Selecione a pasta externa do FlatOut 2.");
        check(root);
    }
    static void check(File root) throws Exception {
        if (!hasAllFilesAccess())
            throw new IOException(L.s(R.string.game_data_04));
        if (root == null || !root.isDirectory() || !root.canRead() || !root.canWrite())
            throw new IOException(L.s(R.string.game_data_05));
        for (String name : REQUIRED) { File f = new File(root, name); if (!f.isFile() || f.length() == 0) throw new IOException(L.s(R.string.game_data_02) + name); }
        for (int i = 0; i < BFS.length; i++) if (new File(root, BFS[i]).length() != BFS_SIZE[i]) throw new IOException(L.s(R.string.game_data_01) + BFS[i]);
        identity(new File(root, "FlatOut2.exe"), EXE_SIZE, "MD5", EXE_MD5);
        identity(new File(root, "d3dx9_30.dll"), DLL_SIZE, "SHA-256", DLL_SHA);
        File saves = new File(root, "Savegame");
        if (!saves.isDirectory() && !saves.mkdirs()) throw new IOException(L.s(R.string.game_data_03));
    }
    /** Compatibility call sites remain; release builds collect no host diagnostics. */
    static void log(Context c, String text) {}
}
