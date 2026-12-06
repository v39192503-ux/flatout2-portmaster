package flatout.com;
import java.util.Arrays;

public final class LaunchSettingsTest {
    private static void check(boolean condition, String message) { if (!condition) throw new AssertionError(message); }
    public static void main(String[] ignored) {
        int combinations = 0;
        for (int resolution = 0; resolution < LaunchSettings.RENDERS.length; resolution++) {
            for (int fps : new int[]{30, 60}) for (int af : LaunchSettings.AF_LEVELS) for (boolean videos : new boolean[]{false, true}) {
                LaunchSettings settings = new LaunchSettings(LaunchSettings.RENDERS[resolution], fps, af, videos);
                String[] expected = {"/private/game", "--log-dir", "/private/logs", "--render", LaunchSettings.RENDERS[resolution], "--cap" + fps, "--videos=" + (videos ? 1 : 0), "--af", Integer.toString(af)};
                check(Arrays.equals(expected, settings.arguments("/private/game", "/private/logs")), "Native argument contract");
                check(settings.renderIndex() == resolution && settings.fps == fps && settings.videos == videos && settings.anisotropy == af, "Validated choices");
                check(LaunchSettings.AF_LEVELS[settings.afIndex()] == af, "AF selector index");
                String[] changed = settings.arguments("/private/game", "/private/logs"); changed[4] = "invalid";
                check(settings.arguments("/private/game", "/private/logs")[4].equals(expected[4]), "Argument snapshots must be independent");
                combinations++;
            }
        }
        for (String invalid : new String[]{null, "", "1600X720", "1x1", "640x480 --unsafe", "1280x721"}) check(new LaunchSettings(invalid, 0).render.equals("640x480"), "Unknown render rejected");
        for (int invalid : new int[]{-1, 0, 15, 59, 61, Integer.MAX_VALUE}) check(new LaunchSettings("1600x720", invalid).fps == 30, "Unknown FPS rejected");
        for (int invalid : new int[]{-1, 0, 3, 5, 17, Integer.MAX_VALUE}) check(new LaunchSettings("1600x720", 60, invalid, false).anisotropy == 1, "Unknown AF rejected");
        check(LaunchSettings.defaults().render.equals("640x480") && LaunchSettings.defaults().fps == 30 && LaunchSettings.defaults().anisotropy == 1 && LaunchSettings.defaults().videos, "Defaults include verified VP3 backend and AF off");
        System.out.println("PASS: " + combinations + " render/FPS/AF/video combinations, invalid settings, independent argument snapshots");
    }
}
