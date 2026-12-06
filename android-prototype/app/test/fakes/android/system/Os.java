package android.system;
import java.io.FileDescriptor;
/** Host-only fake: tests recovery logic, not actual filesystem durability. */
public final class Os {
    public static FileDescriptor open(String path,int flags,int mode) throws ErrnoException {return FileDescriptor.in;}
    public static void fsync(FileDescriptor fd) throws ErrnoException {}
    public static void close(FileDescriptor fd) throws ErrnoException {}
}
