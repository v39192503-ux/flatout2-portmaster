package flatout.com;

import android.content.Context;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;

/** Materializes the signed release's career data for the native read-only archive mount. */
final class CareerArchive {
    private static final String ASSET = "career/patch1.bfs";
    private static final long STOCK_BYTES = 1041889;
    private static final String STOCK_SHA256 = "44161384b346e4ee3a0fc78062a60b82b50b0b67e0778b5e01b3fb24dadc7fd0";

    private CareerArchive() {}

    static String prepare(Context context) throws Exception {
        File stock = new File(GameData.game(context), "patch1.bfs");
        if (stock.length() != STOCK_BYTES
                || !STOCK_SHA256.equals(GameData.digest(new FileInputStream(stock), "SHA-256"))) {
            return "";
        }

        File directory = context.getFilesDir();
        File archive = new File(directory, "flatout2-career-patch1.bfs");
        File temporary = File.createTempFile("flatout2-career-", ".bfs", directory);
        try {
            try (InputStream input = context.getAssets().open(ASSET);
                    FileOutputStream output = new FileOutputStream(temporary)) {
                byte[] buffer = new byte[64 * 1024];
                int count;
                while ((count = input.read(buffer)) != -1) {
                    output.write(buffer, 0, count);
                }
                output.getFD().sync();
            }
            Files.move(temporary.toPath(), archive.toPath(), StandardCopyOption.ATOMIC_MOVE,
                    StandardCopyOption.REPLACE_EXISTING);
            return archive.getAbsolutePath();
        } finally {
            Files.deleteIfExists(temporary.toPath());
        }
    }
}
