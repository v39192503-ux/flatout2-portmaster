package flatout.com;

/** Release application. Android retains its standard exception handling. */
public final class FlatOutApplication extends android.app.Application {
    @Override public void onCreate() {
        super.onCreate();
        L.init(this);
    }
}
