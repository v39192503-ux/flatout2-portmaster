package flatout.com;

import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;

/** UI-thread-only pointer state. Keys are aggregated before any callback is emitted. */
public final class TouchControlsState {
    public interface KeySink { void keyDown(int androidKeyCode); void keyUp(int androidKeyCode); }
    private static final class Finger {
        float x,y;
        boolean suppressed;
        final int local;
        Finger(float x,float y,boolean suppressed,int local) {
            this.x=x;this.y=y;this.suppressed=suppressed;this.local=local;
        }
    }
    private final Map<Integer,Finger> fingers=new HashMap<>();
    private final Set<Integer> held=new HashSet<>();
    private final KeySink sink;
    private final Runnable openEditor, openExit;
    private ControlsLayout layout=new ControlsLayout(0,0);
    private boolean race, suspended, gamepad, touchShown;
    private boolean pauseVisible=true, exitVisible;
    public TouchControlsState(KeySink sink){this(sink,()->{},()->{});}
    public TouchControlsState(KeySink sink,Runnable openEditor){
        this(sink,openEditor,()->{});
    }
    public TouchControlsState(KeySink sink,Runnable openEditor,Runnable openExit){
        this.sink=java.util.Objects.requireNonNull(sink);
        this.openEditor=java.util.Objects.requireNonNull(openEditor);
        this.openExit=java.util.Objects.requireNonNull(openExit);
    }
    public boolean isGamepadConnected(){return gamepad;}
    public boolean isTouchShown(){return touchShown;}
    public boolean visible(int id){return id==ControlsLayout.EXIT?exitVisible&&!race:layout.isVisible(id,race,pauseVisible,gamepad,touchShown);}
    public int hit(float x,float y){if(visible(ControlsLayout.EXIT)&&layout.shape(ControlsLayout.EXIT,race).contains(x,y))return ControlsLayout.EXIT;return layout.hit(x,y,race,pauseVisible,gamepad,touchShown);}
    public void setGamepadConnected(boolean next){if(gamepad!=next){releaseAll();gamepad=next;touchShown=false;}}
    private static boolean isLocal(int id){return id==ControlsLayout.TOGGLE||id==ControlsLayout.EDITOR||id==ControlsLayout.EXIT;}
    private void runLocal(int id){
        releaseAll();
        if(id==ControlsLayout.TOGGLE)touchShown=!touchShown;
        else if(id==ControlsLayout.EDITOR)openEditor.run();
        else openExit.run();
    }
    public boolean isRaceMode(){return race;}
    public void setExitVisible(boolean next){if(exitVisible!=next){releaseAll();exitVisible=next;}}
    public boolean isPauseVisible(){return pauseVisible;}
    public void setPauseVisible(boolean next){if(pauseVisible!=next){releaseAll();pauseVisible=next;}}
    public void setLayout(ControlsLayout next){releaseAll();layout=next;}
    public boolean setRaceMode(boolean nextRace){
        if(race==nextRace)return false;
        releaseAll();race=nextRace;
        return true;
    }
    public void down(int id,float x,float y){
        int target=hit(x,y);
        fingers.put(id,new Finger(x,y,suspended,isLocal(target)?target:-1));
    }
    public void move(int id,float x,float y){
        Finger f=fingers.get(id);
        if(f!=null){f.x=x;f.y=y;if(f.local>=0&&hit(x,y)!=f.local)f.suppressed=true;}
    }
    public void up(int id){
        Finger f=fingers.remove(id);
        if(f!=null&&!suspended&&!f.suppressed&&f.local>=0&&hit(f.x,f.y)==f.local)runLocal(f.local);
    }
    /** Apply once after updating all pointers in a MotionEvent, avoiding transient releases. */
    public void commit(){
        Set<Integer> next=new HashSet<>();
        if(!suspended)for(Finger f:fingers.values())if(!f.suppressed&&f.local<0){
            int key=layout.keyFor(hit(f.x,f.y),race);
            if(key!=0)next.add(key);
        }
        for(int key:new HashSet<>(held))if(!next.contains(key)){held.remove(key);sink.keyUp(key);}
        for(int key:next)if(held.add(key))sink.keyDown(key);
    }
    public boolean pressed(int id){
        if(suspended || !visible(id))return false;
        for(Finger f:fingers.values())if(!f.suppressed&&hit(f.x,f.y)==id)return true;
        return false;
    }
    /** Release keys and quarantine every still-down finger until its UP/CANCEL. */
    public void releaseAll(){for(Finger f:fingers.values())f.suppressed=true;commit();}
    public void cancel(){fingers.clear();commit();}
    public void suspend(){suspended=true;releaseAll();}
    /** Resume accepts new DOWN only; old fingers remain quarantined. */
    public void resume(){suspended=false;}
    public void click(int id){
        if(suspended||!visible(id))return;
        if(isLocal(id)){runLocal(id);return;}
        int key=layout.keyFor(id,race);
        if(key!=0&&!held.contains(key)){sink.keyDown(key);sink.keyUp(key);}
    }
}
