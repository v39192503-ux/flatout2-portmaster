package flatout.com;

import android.content.Context;
import java.io.*;
import java.security.MessageDigest;

final class GameData {
    static final long EXE_SIZE = 2990080L, DLL_SIZE = 2388176L;
    static final String EXE_MD5 = "40078c35de1366488d7c3dc761008cd4";
    static final String DLL_SHA = "5edeed79f2359527a55b8189cfa8b9b121cd608d44eead905a0f3436938ad532";
    static final String[] REQUIRED = {"FlatOut2.exe", "d3dx9_30.dll", "fo2a.bfs", "fo2b.bfs", "fo2c.bfs", "patch1.bfs", "filesystem", "patch"};
    static File game(Context c) { return new File(c.getFilesDir(), "game"); }
    static String digest(InputStream input, String algorithm) throws Exception {
        MessageDigest d = MessageDigest.getInstance(algorithm);
        try (InputStream in = input) { byte[] b = new byte[262144]; int n; while ((n = in.read(b)) != -1) d.update(b, 0, n); }
        StringBuilder s = new StringBuilder(); for (byte b : d.digest()) s.append(String.format(java.util.Locale.ROOT, "%02x", b & 255)); return s.toString();
    }
    static void identity(File f, long length, String algorithm, String expected) throws Exception {
        if (f.length() != length || !expected.equals(digest(new FileInputStream(f), algorithm))) throw new IOException("Файл не поддерживается или повреждён: " + f.getName());
    }
    static void check(Context c) throws Exception {
        File root = game(c);
        for (String name : REQUIRED) { File f = new File(root, name); if (!f.isFile() || f.length() == 0) throw new IOException("В копии игры отсутствует файл: " + name); }
        identity(new File(root, "FlatOut2.exe"), EXE_SIZE, "MD5", EXE_MD5);
        identity(new File(root, "d3dx9_30.dll"), DLL_SIZE, "SHA-256", DLL_SHA);
        if (!new File(root, "Savegame").isDirectory()) throw new IOException("Отсутствует папка для сохранений игры.");
    }
    /** Compatibility call sites remain; release builds collect no host diagnostics. */
    static void log(Context c, String text) {}
}
