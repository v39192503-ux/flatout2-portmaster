package flatout.com;

/** The menu layout and the separate amber layout for driving events. */
final class ControlPresets {
    private final ControlCustomization menu;
    private final ControlCustomization flatOutUp;

    private ControlPresets(ControlCustomization menu, ControlCustomization flatOutUp) {
        this.menu = menu;
        this.flatOutUp = flatOutUp;
    }

    static ControlPresets restore(String menu, String flatOutUp) {
        ControlCustomization menuLayout = ControlCustomization.decode(menu);
        menuLayout.reset(true);
        return new ControlPresets(menuLayout, ControlCustomization.decode(flatOutUp, true));
    }

    static ControlPresets restorePriorDrivingLayout(String menu, String flatOutUp) {
        ControlPresets presets = restore(menu, flatOutUp);
        presets.flatOutUp.reset(true, ControlsLayout.PAUSE);
        presets.flatOutUp.reset(true, ControlsLayout.RESET);
        return presets;
    }

    static ControlPresets restoreBeforeCornerControls(String menu, String original, String previous) {
        ControlPresets presets = previous == null ? restorePriorDrivingLayout(menu, original) : restore(menu, previous);
        if (previous != null) presets.flatOutUp.resetPosition(true, ControlsLayout.RESET);
        presets.flatOutUp.reset(true, ControlsLayout.CAMERA);
        return presets;
    }

    ControlCustomization forMode(boolean race) { return race ? flatOutUp : menu; }
    ControlCustomization menu() { return menu; }
    ControlCustomization flatOutUp() { return flatOutUp; }

    ControlPresets copy() { return new ControlPresets(menu.copy(), flatOutUp.copy()); }
}
