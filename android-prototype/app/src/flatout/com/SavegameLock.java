package flatout.com;

import java.io.File;
import java.io.IOException;
import java.io.RandomAccessFile;
import java.nio.channels.OverlappingFileLockException;

/** Keeps the native game and launcher save mutations in separate sessions. */
final class SavegameLock implements AutoCloseable {
    private static boolean held;
    private RandomAccessFile file;

    private SavegameLock(RandomAccessFile file) {
        this.file=file;
    }

    static synchronized SavegameLock acquire(File directory) throws IOException {
        // Closing another descriptor for the same file can release a POSIX lock.
        if(held)throw busy();
        RandomAccessFile file=new RandomAccessFile(new File(directory,"savegame.lock"),"rw");
        try {
            if(file.getChannel().tryLock()!=null){
                held=true;
                return new SavegameLock(file);
            }
        } catch(OverlappingFileLockException busy) {
            // The in-process guard also applies after launcher Activity recreation.
        } catch(IOException error) {
            try { file.close(); } catch(IOException cleanup) { error.addSuppressed(cleanup); }
            throw error;
        }
        file.close();
        throw busy();
    }

    private static IOException busy() {
        return new IOException("Сохранения заняты. Завершите игру или дождитесь окончания операции.");
    }

    @Override public void close() throws IOException {
        synchronized(SavegameLock.class){
            if(file==null)return;
            try { file.close(); }
            finally { file=null; held=false; }
        }
    }
}
