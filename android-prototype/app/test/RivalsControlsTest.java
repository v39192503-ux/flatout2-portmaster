package flatout.com;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

import static flatout.com.ControlsLayout.*;

public final class RivalsControlsTest {
    private static int checks;

    private static void check(boolean condition, String message) {
        checks++;
        if (!condition) throw new AssertionError(message);
    }

    public static void main(String[] args) {
        String oldMenu = "2;0,3,0.7,0.8,0.9,0,DEFAULT,1.5";
        String oldDriving = "2;1,8,0.2,0.4,0.8,1,SQUARE,1.5;1,6,0.3,0.7,0.7,0,OVAL,1.8"
                + ";1,5,0.3,0.5,0.9,0,DEFAULT,1.5;1,12,0.7,0.1,0.9,0,DEFAULT,1.5";
        ControlPresets upgraded = ControlPresets.restorePriorDrivingLayout(oldMenu, oldDriving);
        ControlCustomization driving = upgraded.flatOutUp();
        check(Float.isNaN(driving.x(true, PAUSE)) && !driving.isHidden(true, PAUSE), "prior Pause adopts new defaults");
        check(Float.isNaN(driving.x(true, RESET)) && driving.shape(true, RESET) == ControlCustomization.ButtonShape.DEFAULT,
                "prior Reset adopts new circle and position");
        check(driving.x(true, NITRO) == 0.3f && driving.y(true, NITRO) == 0.5f, "other saved driving control kept");
        check(upgraded.menu().x(false, BRAKE) == 0.7f, "saved menu kept");
        check(!driving.encode().contains(";1,12,"), "retired button removed from preferences");

        ControlsLayout layout = new ControlsLayout(2688, 1216, 0, upgraded);
        Shape pause = layout.shape(PAUSE, true);
        Shape reset = layout.shape(RESET, true);
        check(pause.left == 2542 && pause.top == 23 && pause.right == 2653 && pause.bottom == 134,
                "Pause occupies the former standings button bounds");
        check(reset.circle && reset.right - reset.left == 111 && reset.left == 2688-pause.right && reset.cy() == pause.cy(),
                "circular Reset mirrors Pause's screen-edge margin");
        Shape camera = layout.shape(CAMERA,true), gear = layout.shape(EDITOR,true);
        check(camera.circle && camera.left == reset.left && camera.bottom == 1198,
                "camera is in the lower-left corner");
        check(camera.right-camera.left == gear.right-gear.left && camera.bottom-camera.top == gear.bottom-gear.top,
                "camera matches the gear's size");
        check(layout.hit(camera.cx(),camera.cy(),true) == CAMERA && layout.keyFor(CAMERA,true) == 31,
                "camera input follows the relocated control");
        check(layout.keyFor(PAUSE, true) == 111 && layout.keyFor(RESET, true) == 46,
                "Escape and R remain the underlying keys");
        check(!layout.canEdit(RIVALS, true) && !layout.canEdit(RIVALS, false), "editor excludes retired button");
        check(!layout.isVisible(RIVALS, false, true, false, true), "menu excludes retired button");
        check(layout.hit(pause.cx(), pause.cy(), true) == PAUSE, "new Pause hit target");
        check(layout.hit(reset.cx(), reset.cy(), true) == RESET, "new Reset hit target");

        for (int[] size : new int[][]{{932, 421}, {1600, 720}, {1024, 768}}) {
            ControlsLayout scaled = new ControlsLayout(size[0], size[1], 0, upgraded);
            Shape scaledPause = scaled.shape(PAUSE, true), scaledReset = scaled.shape(RESET, true);
            check(Math.abs(scaledPause.cx() / size[0] - 2597.5f / 2688) < 0.0001f,
                    "Pause tracks the same viewport position");
            check(scaledReset.circle && Math.abs(scaledReset.left - (size[0]-scaledPause.right)) < 0.001f,
                    "Reset stays round and positioned on different viewports");
            check(scaled.hit(scaledReset.cx(), scaledReset.cy(), true) == RESET &&
                    scaled.hit(scaledPause.cx(), scaledPause.cy(), true) == PAUSE, "scaled input targets");
        }

        List<Integer> events = new ArrayList<>();
        TouchControlsState input = new TouchControlsState(new TouchControlsState.KeySink() {
            @Override public void keyDown(int code) { events.add(code); }
            @Override public void keyUp(int code) { events.add(-code); }
        });
        input.setLayout(layout);
        input.setRaceMode(true);
        input.click(PAUSE);
        input.click(RESET);
        input.click(RIVALS);
        check(events.equals(Arrays.asList(111,-111,46,-46)), "only Pause and Reset can generate input");
        input.setGamepadConnected(true);
        check(input.visible(PAUSE) && !input.visible(RESET), "controller keeps Pause accessible");
        input.click(TOGGLE);
        check(input.visible(RESET) && !input.visible(RIVALS), "controller touch toggle does not restore retired control");

        ControlsLayout.Viewport viewport = new ControlsLayout.Viewport(1600,720,30,0,55,0);
        driving.setSize(true,PAUSE,1.2f);
        ControlsLayout paused = new ControlsLayout(viewport,0,upgraded,true);
        ControlsLayout frontEnd = new ControlsLayout(viewport,0,upgraded,false);
        for(int id:new int[]{PAUSE,EDITOR}){
            Shape drivingShape=paused.shape(id,true), pausedShape=paused.shape(id,false);
            check(drivingShape == pausedShape, "in-game menu preserves driving bounds for " + id);
            check(paused.iconScale(id,true)==paused.iconScale(id,false), "in-game menu preserves glyph scale for " + id);
            check(paused.hit(pausedShape.cx(),pausedShape.cy(),false)==id, "in-game menu target for " + id);
            if(id==PAUSE)check(frontEnd.shape(id,false).cx()!=pausedShape.cx(), "front-end keeps its own Pause geometry");
        }
        check(paused.hit(paused.shape(UP,false).cx(),paused.shape(UP,false).cy(),false)==UP,
                "pause menu keeps navigation controls");
        check(!paused.isVisible(RESET,false,true,false,true) && !paused.isVisible(CAMERA,false,true,false,true),
                "driving-only controls stay out of the pause menu");
        upgraded.menu().setHidden(false,PAUSE,true);
        ControlsLayout drivingVisibility = new ControlsLayout(viewport,0,upgraded,true);
        check(drivingVisibility.isVisible(PAUSE,false,true,false,true), "pause uses driving visibility");
        driving.setHidden(true,PAUSE,true);
        ControlsLayout hiddenPause = new ControlsLayout(viewport,0,upgraded,true);
        check(!hiddenPause.isVisible(PAUSE,false,true,false,true), "hidden driving Pause stays hidden in its menu");
        driving.setHidden(true,PAUSE,false);
        Shape enter=paused.shape(GAS,false);
        driving.setPosition(true,PAUSE,enter.cx()/viewport.width,enter.cy()/viewport.height);
        ControlsLayout overlap = new ControlsLayout(viewport,0,upgraded,true);
        check(overlap.shape(PAUSE,false).contains(enter.cx(),enter.cy()), "fixture overlaps a customized Pause and Enter");
        check(overlap.hit(enter.cx(),enter.cy(),false)==GAS,"menu navigation has priority over a moved Pause");

        ControlsLayout profile = new ControlsLayout(viewport,0,upgraded,false,true);
        Shape delete = profile.shape(DELETE_PROFILE,false);
        check(delete.bottom<enter.top && delete.bottom<profile.shape(DOWN,false).top && delete.right==enter.right,
                "profile Delete sits above Enter and Down");
        check(!frontEnd.isVisible(DELETE_PROFILE,false,false,false,true)
                && !profile.isVisible(DELETE_PROFILE,true,true,false,true),
                "other menus and races do not show Delete");
        check(!new ControlsLayout(viewport,0,upgraded,true,true).isVisible(DELETE_PROFILE,false,true,false,true),
                "a stale marker cannot show Delete during pause");
        check(!profile.isVisible(DELETE_PROFILE,false,false,true,false)
                && profile.isVisible(DELETE_PROFILE,false,false,true,true),
                "Delete follows the standard gamepad touch visibility");
        check(profile.hit(delete.cx(),delete.cy(),false,false)==DELETE_PROFILE
                && profile.keyFor(DELETE_PROFILE,false)==112 && !profile.canEdit(DELETE_PROFILE,false),
                "context action sends Android forward Delete and stays out of the layout editor");
        events.clear();
        input.setGamepadConnected(false);
        input.setRaceMode(false);
        input.setLayout(profile);
        input.down(1,delete.cx(),delete.cy());input.commit();
        input.setLayout(frontEnd);
        input.up(1);input.commit();
        check(events.equals(Arrays.asList(112,-112)), "leaving profile picker releases Delete");
        upgraded.menu().setPosition(false,GAS,(delete.cx()-viewport.safeLeft)/viewport.safeWidth,
                (delete.cy()-viewport.safeTop)/viewport.safeHeight);
        ControlsLayout customPicker = new ControlsLayout(viewport,0,upgraded,false,true);
        Shape movedEnter = customPicker.shape(GAS,false), movedDelete=customPicker.shape(DELETE_PROFILE,false);
        check(movedDelete.top==delete.top && movedDelete.left==delete.left
                && movedEnter.contains(delete.cx(),delete.cy())
                && customPicker.hit(delete.cx(),delete.cy(),false,false)==GAS,
                "Delete stays fixed without intercepting customized menu controls");

        driving.setPosition(true, RESET, 0.24f, 0.19f);
        driving.setPosition(true, PAUSE, 0.85f, 0.17f);
        ControlPresets edited = ControlPresets.restore(upgraded.menu().encode(), driving.encode());
        check(edited.flatOutUp().x(true, RESET) == 0.24f && edited.flatOutUp().x(true, PAUSE) == 0.85f,
                "subsequent edits persist after the one-time migration");
        driving.setPosition(true,CAMERA,.8f,.92f);
        driving.setSize(true,RESET,.8f);
        driving.setSize(true,CAMERA,.7f);
        ControlCustomization migrated = ControlPresets.restoreBeforeCornerControls(oldMenu,null,driving.encode()).flatOutUp();
        check(Float.isNaN(migrated.x(true,RESET)) && migrated.size(true,RESET)==.8f, "new Reset anchor keeps its saved size");
        check(Float.isNaN(migrated.x(true,CAMERA)) && migrated.size(true,CAMERA)==1f, "camera adopts new bounds on update");
        check(migrated.x(true,PAUSE)==.85f, "update keeps a custom driving Pause position");
        System.out.println("PASS " + checks + " driving control geometry, input and migration checks");
    }
}
