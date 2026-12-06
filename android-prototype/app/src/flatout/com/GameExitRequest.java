package flatout.com;

import java.io.File;
import java.io.IOException;
import java.util.UUID;

/** Carries the confirmed exit across the separate native game process. */
final class GameExitRequest {
    static final String SESSION = "game_exit_session";

    private GameExitRequest() {}

    static void confirm(File directory, String session) throws IOException {
        File marker = marker(directory, session);
        if (marker == null) throw new IOException("Missing game session");
        if (!marker.createNewFile() && !marker.isFile()) {
            throw new IOException("Could not record the confirmed exit");
        }
    }

    static boolean consume(File directory, String session) {
        File marker = marker(directory, session);
        return marker != null && marker.isFile() && marker.delete();
    }

    static boolean isConfirmed(File directory, String session) {
        File marker = marker(directory, session);
        return marker != null && marker.isFile();
    }

    private static File marker(File directory, String session) {
        if (session == null) return null;
        try {
            if (UUID.fromString(session).toString().equals(session)) {
                return new File(directory, "confirmed-game-exit-" + session);
            }
        } catch (IllegalArgumentException ignored) {}
        return null;
    }
}
