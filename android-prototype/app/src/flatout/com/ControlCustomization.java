package flatout.com;

/** Independent, viewport-relative menu and race layouts. */
public final class ControlCustomization {
    public static final float MIN_SIZE = 0.05f;
    public static final float MAX_SIZE = 1.60f;
    public static final float MIN_ASPECT_RATIO = 0.5f;
    public static final float MAX_ASPECT_RATIO = 2f;
    private static final float DEFAULT_ASPECT_RATIO = 1.5f;

    public enum ButtonShape {
        DEFAULT, CIRCLE, OVAL, SQUARE, RECTANGLE;

        public boolean hasAspectRatio() {
            return this == OVAL || this == RECTANGLE;
        }
    }

    private static final class Placement {
        final float x, y, size, aspectRatio;
        final boolean hidden;
        final ButtonShape shape;

        Placement(float x, float y, float size, boolean hidden, ButtonShape shape, float aspectRatio) {
            this.x = x;
            this.y = y;
            this.size = size;
            this.hidden = hidden;
            this.shape = shape;
            this.aspectRatio = aspectRatio;
        }
    }

    private static final Placement DEFAULT = new Placement(Float.NaN, Float.NaN, 1, false,
            ButtonShape.DEFAULT, DEFAULT_ASPECT_RATIO);
    private final Placement[][] profiles = new Placement[2][ControlsLayout.COUNT];
    private final boolean flatOutUp;

    public ControlCustomization() { this(false); }
    private ControlCustomization(boolean flatOutUp) { this.flatOutUp = flatOutUp; }
    boolean isFlatOutUp() { return flatOutUp; }
    boolean editable(int id, boolean race) {
        return flatOutUp ? race && FlatOutUpControls.button(id) != null : ControlsLayout.editable(id, race);
    }

    private Placement get(boolean race, int id) {
        if (!editable(id, race)) return DEFAULT;
        Placement value = profiles[race ? 1 : 0][id];
        return value == null ? DEFAULT : value;
    }

    private void put(boolean race, int id, Placement value) {
        if (editable(id, race)) profiles[race ? 1 : 0][id] = value;
    }

    float x(boolean race, int id) { return get(race, id).x; }
    float y(boolean race, int id) { return get(race, id).y; }
    public float size(boolean race, int id) { return get(race, id).size; }
    public boolean isHidden(boolean race, int id) { return get(race, id).hidden; }
    public ButtonShape shape(boolean race, int id) { return get(race, id).shape; }
    public float aspectRatio(boolean race, int id) { return get(race, id).aspectRatio; }

    public void setPosition(boolean race, int id, float x, float y) {
        if (!Float.isFinite(x) || !Float.isFinite(y)) return;
        Placement before = get(race, id);
        put(race, id, new Placement(clamp(x, 0, 1), clamp(y, 0, 1), before.size, before.hidden,
                before.shape, before.aspectRatio));
    }

    public void setSize(boolean race, int id, float size) {
        if (!Float.isFinite(size)) return;
        Placement before = get(race, id);
        put(race, id, new Placement(before.x, before.y, clamp(size, MIN_SIZE, MAX_SIZE), before.hidden,
                before.shape, before.aspectRatio));
    }

    public void setHidden(boolean race, int id, boolean hidden) {
        Placement before = get(race, id);
        put(race, id, new Placement(before.x, before.y, before.size, hidden,
                before.shape, before.aspectRatio));
    }

    public void setShape(boolean race, int id, ButtonShape shape) {
        if (shape == null) return;
        Placement before = get(race, id);
        put(race, id, new Placement(before.x, before.y, before.size, before.hidden, shape, before.aspectRatio));
    }

    public void setAspectRatio(boolean race, int id, float ratio) {
        if (!Float.isFinite(ratio)) return;
        Placement before = get(race, id);
        put(race, id, new Placement(before.x, before.y, before.size, before.hidden, before.shape,
                clamp(ratio, MIN_ASPECT_RATIO, MAX_ASPECT_RATIO)));
    }

    public void reset(boolean race) {
        java.util.Arrays.fill(profiles[race ? 1 : 0], null);
    }

    void reset(boolean race, int id) { put(race, id, null); }

    void resetPosition(boolean race, int id) {
        Placement before = get(race, id);
        if (Float.isNaN(before.x)) return;
        put(race, id, new Placement(Float.NaN, Float.NaN, before.size, before.hidden,
                before.shape, before.aspectRatio));
    }

    public ControlCustomization copy() {
        ControlCustomization result = new ControlCustomization(flatOutUp);
        for (int i = 0; i < profiles.length; i++)
            System.arraycopy(profiles[i], 0, result.profiles[i], 0, ControlsLayout.COUNT);
        return result;
    }

    public String encode() {
        StringBuilder result = new StringBuilder("2");
        for (int category = 0; category < profiles.length; category++) {
            for (int id = 0; id < ControlsLayout.COUNT; id++) {
                Placement item = profiles[category][id];
                if (item == null) continue;
                result.append(';').append(category).append(',').append(id).append(',')
                        .append(item.x).append(',').append(item.y).append(',').append(item.size)
                        .append(',').append(item.hidden ? 1 : 0).append(',')
                        .append(item.shape.name()).append(',').append(item.aspectRatio);
            }
        }
        return result.toString();
    }

    public static ControlCustomization decode(String encoded) {
        return decode(encoded, false);
    }

    static ControlCustomization decode(String encoded, boolean flatOutUp) {
        ControlCustomization result = new ControlCustomization(flatOutUp);
        if (encoded == null || encoded.length() > 4096) return result;
        String[] rows = encoded.split(";");
        if (rows.length == 0 || (!rows[0].equals("1") && !rows[0].equals("2"))) return result;
        boolean hasShapes = rows[0].equals("2");
        for (int i = 1; i < rows.length; i++) {
            String[] fields = rows[i].split(",", -1);
            if (fields.length != (hasShapes ? 8 : 6)) continue;
            try {
                int category = Integer.parseInt(fields[0]);
                int id = Integer.parseInt(fields[1]);
                boolean race = category == 1;
                if ((category != 0 && !race) || !result.editable(id, race)) continue;
                float x = Float.parseFloat(fields[2]);
                float y = Float.parseFloat(fields[3]);
                float size = Float.parseFloat(fields[4]);
                if (!Float.isFinite(size) || (!fields[5].equals("0") && !fields[5].equals("1"))) continue;
                if (!Float.isFinite(x) || !Float.isFinite(y)) x = y = Float.NaN;
                ButtonShape shape = ButtonShape.DEFAULT;
                float ratio = DEFAULT_ASPECT_RATIO;
                if (hasShapes) {
                    try { shape = ButtonShape.valueOf(fields[6]); }
                    catch (IllegalArgumentException ignored) { }
                    try {
                        float storedRatio = Float.parseFloat(fields[7]);
                        if (Float.isFinite(storedRatio)) ratio = clamp(storedRatio, MIN_ASPECT_RATIO, MAX_ASPECT_RATIO);
                    } catch (NumberFormatException ignored) { }
                }
                result.put(race, id, new Placement(clamp(x, 0, 1), clamp(y, 0, 1),
                        clamp(size, MIN_SIZE, MAX_SIZE), fields[5].equals("1"), shape, ratio));
            } catch (NumberFormatException ignored) {
                // A corrupt row does not affect the rest of the saved layout.
            }
        }
        return result;
    }

    private static float clamp(float value, float low, float high) {
        return Math.max(low, Math.min(high, value));
    }
}
