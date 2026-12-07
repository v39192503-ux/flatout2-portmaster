package flatout.com;

import static flatout.com.ControlsLayout.*;

/** Button bounds in the user's 2688 x 1216 reference viewport. */
final class FlatOutUpControls {
    static final int WIDTH = 2688;
    static final int HEIGHT = 1216;
    private static final int BUTTON_EDGE_INSET = 35;
    private static final int TOP_BUTTON_SIZE = 111;
    static final int GEAR_SIZE = 99;

    static final class Button {
        final String label;
        final int key, left, top, width, height, radius;

        Button(String label, int key, int left, int top, int width, int height, int radius) {
            this.label = label;
            this.key = key;
            this.left = left;
            this.top = top;
            this.width = width;
            this.height = height;
            this.radius = radius;
        }
    }

    private static final Button[] BUTTONS = new Button[COUNT];
    static {
        add(PAUSE, L.s(R.string.controls_layout_13), 111, WIDTH - BUTTON_EDGE_INSET - TOP_BUTTON_SIZE, 23,
                TOP_BUTTON_SIZE, TOP_BUTTON_SIZE, 40);
        add(RESET, L.s(R.string.flat_out_up_controls_01), 46, BUTTON_EDGE_INSET, 23,
                TOP_BUTTON_SIZE, TOP_BUTTON_SIZE, 56);
        add(PAGE_DOWN, L.s(R.string.flat_out_up_controls_02), 93, 2472, 584, 133, 111, 15);
        add(NITRO, "NITRO", 113, 252, 532, 290, 138, 69);
        add(LEFT, L.s(R.string.controls_layout_03), 21, 183, 727, 207, 207, 104);
        add(RIGHT, L.s(R.string.controls_layout_04), 22, 404, 727, 207, 207, 104);
        add(BRAKE, L.s(R.string.controls_layout_07), 20, 2078, 727, 207, 207, 104);
        add(GAS, "Up", 19, 2299, 727, 207, 207, 104);
        add(HANDBRAKE, L.s(R.string.flat_out_up_controls_03), 62, 2072, 1011, 290, 138, 69);
        add(CAMERA, L.s(R.string.flat_out_up_controls_04), 31, BUTTON_EDGE_INSET, HEIGHT - 18 - GEAR_SIZE,
                GEAR_SIZE, GEAR_SIZE, (GEAR_SIZE + 1) / 2);
    }

    private FlatOutUpControls() { }

    private static void add(int id, String label, int key, int x, int y, int w, int h, int r) {
        BUTTONS[id] = new Button(label, key, x, y, w, h, r);
    }

    static Button button(int id) { return id >= 0 && id < COUNT ? BUTTONS[id] : null; }
}
