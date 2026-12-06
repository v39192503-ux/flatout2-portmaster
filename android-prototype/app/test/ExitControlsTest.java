package flatout.com;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import static flatout.com.ControlsLayout.*;

public final class ExitControlsTest {
    private static void check(boolean value,String message){if(!value)throw new AssertionError(message);}
    public static void main(String[] args){
        ControlPresets presets=ControlPresets.restore(null,null);
        ControlsLayout menu=new ControlsLayout(new ControlsLayout.Viewport(2688,1216,0,0,0,0),0,presets,false);
        ControlsLayout paused=new ControlsLayout(new ControlsLayout.Viewport(2688,1216,0,0,0,0),0,presets,true);
        Shape pause=menu.shape(PAUSE,true), exit=menu.shape(EXIT,false), below=paused.shape(EXIT,false);
        check(pause.left==exit.left&&pause.top==exit.top&&pause.right==exit.right&&pause.bottom==exit.bottom,"frontend exit matches driving pause");
        check(below.left==pause.left&&below.top>pause.bottom,"paused exit is below pause");
        List<Integer> keys=new ArrayList<>();
        int[] requests={0};
        TouchControlsState input=new TouchControlsState(new TouchControlsState.KeySink(){
            public void keyDown(int k){keys.add(k);} public void keyUp(int k){keys.add(-k);}
        },()->{},()->requests[0]++);
        input.setLayout(menu);input.setExitVisible(true);
        check(input.hit(exit.cx(),exit.cy())==EXIT,"frontend exit is hit");
        Shape gear=menu.shape(EDITOR,false);
        check(input.hit(gear.cx(),gear.cy())==EDITOR,"frontend gear remains reachable");
        check(gear.right<=exit.left||gear.left>=exit.right||gear.bottom<=exit.top||gear.top>=exit.bottom,
                "frontend gear and exit do not overlap");
        Shape enter=menu.shape(GAS,false);
        input.down(1,enter.cx(),enter.cy());input.commit();
        input.down(2,exit.cx(),exit.cy());input.up(2);input.commit();
        check(keys.equals(Arrays.asList(66,-66))&&requests[0]==1,"exit releases held game input");
        input.up(1);input.commit();check(keys.size()==2,"old finger stays suppressed");
        input.setGamepadConnected(true);check(input.visible(EXIT),"exit available with gamepad");
        input.setLayout(paused);check(input.hit(below.cx(),below.cy())==EXIT,"paused exit is hit");
        input.setRaceMode(true);check(!input.visible(EXIT),"exit hidden while driving");
        ControlPresets moved=ControlPresets.restore(null,null);
        moved.flatOutUp().setPosition(true,PAUSE,.5f,.99f);
        ControlsLayout bottom=new ControlsLayout(new ControlsLayout.Viewport(2688,1216,0,0,0,0),0,moved,true);
        Shape bottomPause=bottom.shape(PAUSE,false), bottomExit=bottom.shape(EXIT,false);
        input.setRaceMode(false);input.setLayout(bottom);
        check(bottomExit.left>=0&&bottomExit.top>=0&&bottomExit.right<=2688&&bottomExit.bottom<=1216,
                "bottom pause keeps exit in viewport");
        check(bottomExit.bottom<bottomPause.top,"bottom pause places exit above");
        check(input.hit(bottomExit.cx(),bottomExit.cy())==EXIT,"bottom exit remains reachable");
        Shape bottomGear=bottom.shape(EDITOR,false);
        check(input.hit(bottomGear.cx(),bottomGear.cy())==EDITOR,"bottom layout gear remains reachable");
        ControlPresets toggleOverlap=ControlPresets.restore(null,null);
        Shape originalToggle=menu.shape(TOGGLE,false);
        toggleOverlap.flatOutUp().setPosition(true,PAUSE,originalToggle.cx()/2688,originalToggle.cy()/1216);
        ControlsLayout movedMenu=new ControlsLayout(new ControlsLayout.Viewport(2688,1216,0,0,0,0),0,toggleOverlap,false);
        input.setLayout(movedMenu);
        Shape newToggle=movedMenu.shape(TOGGLE,false);
        check(input.hit(newToggle.cx(),newToggle.cy())==TOGGLE,"custom frontend exit preserves the gamepad toggle");
        System.out.println("ExitControlsTest passed");
    }
}
