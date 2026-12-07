package flatout.com;

import android.content.Context;
import android.content.SharedPreferences;
import android.content.res.Configuration;
import java.util.Locale;

/** UI text lookup with a manual language override ("" = follow the system). */
final class L {
    static final String PREFS = "fo2_ui", KEY = "lang";
    private static Context ctx;

    private L() {}

    static void init(Context app) { ctx = wrap(app); }

    static String pref(Context c) {
        try {
            SharedPreferences p = c.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
            String v = p.getString(KEY, "");
            return v == null ? "" : v;
        } catch (RuntimeException e) { return ""; }
    }

    /** Returns a context whose resources follow the saved language, or base if none. */
    static Context wrap(Context base) {
        String lang = pref(base);
        if (lang.isEmpty()) return base;
        Configuration c = new Configuration(base.getResources().getConfiguration());
        c.setLocale(Locale.forLanguageTag(lang));
        return base.createConfigurationContext(c);
    }

    static void setLanguage(Context app, String tag) {
        app.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putString(KEY, tag).commit();
        init(app.getApplicationContext());
    }

    static String s(int id) { return ctx == null ? "" : ctx.getString(id); }
}
