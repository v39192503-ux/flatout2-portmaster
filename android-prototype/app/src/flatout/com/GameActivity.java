package flatout.com;

import android.os.Bundle;
import android.os.SystemClock;
import android.view.*;
import android.graphics.*;
import android.graphics.drawable.BitmapDrawable;
import android.graphics.drawable.Drawable;
import android.widget.ImageView;
import android.widget.RelativeLayout;
import org.libsdl.app.SDLActivity;
import java.io.File;
import java.io.InputStream;
import java.io.IOException;
import java.util.*;

public final class GameActivity extends SDLActivity {
    private android.app.AlertDialog exitDialog;
    private boolean exitRequested, quitSent;
    private SavegameLock savegameLock;
    private MinimalControlsView controls;
    private android.hardware.input.InputManager inputManager;
    private final android.hardware.input.InputManager.InputDeviceListener gamepadListener=new android.hardware.input.InputManager.InputDeviceListener(){
        @Override public void onInputDeviceAdded(int id){refreshGamepads();}
        @Override public void onInputDeviceRemoved(int id){refreshGamepads();}
        @Override public void onInputDeviceChanged(int id){refreshGamepads();}
    };
    private void refreshGamepads(){
        if(controls==null)return;
        boolean connected=false;
        for(int id:InputDevice.getDeviceIds()){
            InputDevice device=InputDevice.getDevice(id);
            if(device==null||device.isVirtual()||!device.isEnabled())continue;
            int sources=device.getSources();
            if((sources&InputDevice.SOURCE_GAMEPAD)==InputDevice.SOURCE_GAMEPAD||
               (sources&InputDevice.SOURCE_JOYSTICK)==InputDevice.SOURCE_JOYSTICK){connected=true;break;}
        }
        controls.setGamepadConnected(connected);
    }
    private ImageView startupCover;
    private boolean activityResumed, windowFocused;
    private final android.os.Handler controlsHandler=new android.os.Handler(android.os.Looper.getMainLooper());
    private static native int nativeControlSnapshot();
    private static native long nativeRenderedFrames();
    private static native void nativeProfileDeleteKey(boolean down);
    private final FrameRateMeter frameRate=new FrameRateMeter();
    private boolean nativeStateFailed;
    private int previousControlMode=-1;
    private static final int DRIVING=1, FRONT_END=2, IN_GAME_MENU=3;
    private static final int CONTROL_MODE_MASK=3;
    private static final int PROFILE_DELETE_FLAG=8;
    private static final long EDITOR_PAUSE_TIMEOUT_MS=400;
    private long editorPauseDeadline, editorResumeDeadline;
    private boolean resumeRaceAfterEditor, awaitingRaceAfterResume, editorEscapeHeld;
    private final Runnable releaseEditorEscape=this::endEditorEscape;
    private final Runnable controlsPoll=new Runnable(){
        @Override public void run(){
            if(!activityResumed||!windowFocused||controls==null||mBrokenLibraries)return;
            int snapshot=0;
            if(!nativeStateFailed)try{
                snapshot=nativeControlSnapshot();
                long frames=nativeRenderedFrames();
                controls.setFrameRate(frameRate.sample(frames,android.os.SystemClock.elapsedRealtimeNanos()));
                // This counter advances only after a successful native renderer swap.
                // Keep the artwork over SDL's initial black surface until then.
                if(startupCover!=null&&frames>0){
                    mLayout.removeView(startupCover);startupCover=null;
                    controls.setVisibility(View.VISIBLE);controls.resume();
                    GameData.log(GameActivity.this,"Startup artwork released after native rendered frame: "+frames);
                }
            }catch(LinkageError e){
                nativeStateFailed=true;GameData.log(GameActivity.this,"Control state bridge unavailable: "+e.getClass().getSimpleName());
            }
            int mode=snapshot&CONTROL_MODE_MASK;
            if(previousControlMode!=mode){GameData.log(GameActivity.this,"Touch control mode="+mode+"; pause visible="+(mode!=FRONT_END));previousControlMode=mode;}
            controls.setControlMode(mode==DRIVING,mode==IN_GAME_MENU,(snapshot&PROFILE_DELETE_FLAG)!=0);
            controls.setPauseVisible(mode!=FRONT_END);
            controls.setExitVisible(mode==FRONT_END||mode==IN_GAME_MENU);
            updateEditorTransition(mode);
            sendQuitWhenForeground();
            if(!quitSent)controlsHandler.postDelayed(this,50);
        }
    };
    private void updateControlLifecycle(){
        controlsHandler.removeCallbacks(controlsPoll);
        if(controls==null)return;
        if(quitSent){controls.suspend();return;}
        if(activityResumed&&windowFocused&&!mBrokenLibraries){
            if(startupCover==null&&!editorTransitionPending()&&exitDialog==null&&!exitRequested)controls.resume();else controls.suspend();
            // Polling must continue even while touch controls are hidden/suspended.
            controlsPoll.run();
        }
        else {
            if(!activityResumed)editorPauseDeadline=0;
            endEditorEscape();
            controls.suspend();frameRate.reset();controls.setFrameRate(-1);
        }
    }
    private boolean editorTransitionPending(){
        return editorPauseDeadline!=0 || resumeRaceAfterEditor || awaitingRaceAfterResume;
    }
    private void requestEditor(){
        if(!activityResumed||!windowFocused||startupCover!=null||controls.isEditorOpen()||editorTransitionPending())return;
        int mode=nativeStateFailed?0:nativeControlSnapshot()&CONTROL_MODE_MASK;
        if(mode==DRIVING){
            editorPauseDeadline=SystemClock.uptimeMillis()+EDITOR_PAUSE_TIMEOUT_MS;
            controls.suspend();
            pulseEditorEscape();
        }else{
            controls.showEditor(mode==IN_GAME_MENU,mode!=FRONT_END&&mode!=IN_GAME_MENU,this::editorClosed);
        }
    }
    private void updateEditorTransition(int mode){
        long now=SystemClock.uptimeMillis();
        if(editorPauseDeadline!=0 && (mode==IN_GAME_MENU||now>=editorPauseDeadline)){
            editorPauseDeadline=0;
            endEditorEscape();
            // Keep the original app pause as a fallback when the guest cannot confirm its own pause.
            boolean pausedInGame=mode==IN_GAME_MENU;
            resumeRaceAfterEditor=pausedInGame && activityResumed;
            editorResumeDeadline=0;
            if(!controls.showEditor(mode!=FRONT_END,!pausedInGame&&mode!=FRONT_END,this::editorClosed)){
                resumeRaceAfterEditor=false;
                if(activityResumed&&windowFocused)controls.resume();
            }
        }else if(resumeRaceAfterEditor&&!controls.isEditorOpen()){
            if(editorResumeDeadline==0)editorResumeDeadline=now+EDITOR_PAUSE_TIMEOUT_MS;
            if(mode==0&&now<editorResumeDeadline)return;
            resumeRaceAfterEditor=false;
            if(mode==IN_GAME_MENU){
                awaitingRaceAfterResume=true;
                editorResumeDeadline=now+EDITOR_PAUSE_TIMEOUT_MS;
                pulseEditorEscape();
            }else controls.resume();
        }else if(awaitingRaceAfterResume&&!editorEscapeHeld
                &&(mode==DRIVING||mode==FRONT_END||now>=editorResumeDeadline)){
            awaitingRaceAfterResume=false;
            controls.resume();
        }
    }
    private void editorClosed(){
        if(activityResumed&&windowFocused)updateControlLifecycle();
    }
    private void sendOverlayKey(int code,boolean down){
        if(mBrokenLibraries)return;
        if(code==KeyEvent.KEYCODE_FORWARD_DEL)nativeProfileDeleteKey(down);
        else if(down)onNativeKeyDown(code);
        else onNativeKeyUp(code);
    }
    private void pulseEditorEscape(){
        if(editorEscapeHeld)return;
        editorEscapeHeld=true;
        onNativeKeyDown(KeyEvent.KEYCODE_ESCAPE);
        controlsHandler.postDelayed(releaseEditorEscape,65);
    }
    private void endEditorEscape(){
        if(!editorEscapeHeld)return;
        controlsHandler.removeCallbacks(releaseEditorEscape);
        editorEscapeHeld=false;
        if(!mBrokenLibraries)onNativeKeyUp(KeyEvent.KEYCODE_ESCAPE);
    }
    private boolean preflightPassed;
    private String careerArchivePath = "";
    private LaunchSettings launchSettings = LaunchSettings.defaults();
    @Override public void loadLibraries() {
        // SDLActivity catches this before JNI setup, surface creation or SDLMain.
        if (!preflightPassed) throw new IllegalStateException(L.s(R.string.game_activity_01));
        GameData.log(this, "SDL native libraries: begin");
        super.loadLibraries();
        GameData.log(this, "SDL native libraries: loaded");
    }
    @Override protected String[] getLibraries() { return new String[]{"SDL2", "SDLhidcompat", "avutil", "avcodec", "main"}; }
    @Override protected boolean shouldStartNative() { return preflightPassed; }
    @Override protected String[] getArguments() {
        // The guest HUD converts a requested Android dp margin through the actual
        // SDL drawable/presentation size; never substitute virtual units for dp.
        SDLActivity.nativeSetenv("FO2_UI_DENSITY",Float.toString(getResources().getDisplayMetrics().density));
        SDLActivity.nativeSetenv("FO2_CAREER_ARCHIVE",careerArchivePath);
        // The original effects use a shader-link fallback and copies of the backbuffer.
        SDLActivity.nativeSetenv("FO2_FIX_VARYINGS",launchSettings.postProcessing?"1":"0");
        SDLActivity.nativeSetenv("FO2_SKIP_STRETCH",launchSettings.postProcessing?"0":"1");
        File logs=new File(getFilesDir(),"logs"); // CLI compatibility only: release native host never creates or opens it.
        return CpuSettings.appendArguments(getIntent(),launchSettings.arguments(GameData.game(this).getAbsolutePath(), logs.getAbsolutePath()));
    }
    @Override protected void onCreate(Bundle saved) {
        overridePendingTransition(0,0);
        if(GameExitRequest.isConfirmed(getNoBackupFilesDir(),getIntent().getStringExtra(GameExitRequest.SESSION))){
            super.onCreate(saved);
            finish();
            return;
        }
        Drawable artwork=null;
        try(InputStream input=getAssets().open("loading-background.png")){
            artwork=Drawable.createFromStream(input,"loading-background");
            if(artwork instanceof BitmapDrawable)((BitmapDrawable)artwork).setGravity(Gravity.FILL);
        }catch(IOException error){GameData.log(this,"Startup background unavailable: "+error.getMessage());}
        // The theme disables the system preview; this matches the launcher before
        // SDL creates its content view, including the library/preflight error path.
        if(artwork!=null)getWindow().setBackgroundDrawable(artwork);
        configureFullscreen();
        launchSettings = LaunchSettings.fromIntent(getIntent());
        GameData.log(this, "GameActivity.onCreate: entered before SDL; " + launchSettings.summary());
        String failure=null;
        try {
            savegameLock=SavegameLock.acquire(getNoBackupFilesDir());
            SaveTransfer.recoverInterruptedImport(new java.io.File(GameData.game(this),"Savegame"));
            GameData.check(this);
            CpuSettings.fromIntent(getIntent());
            careerArchivePath = CareerArchive.prepare(this);
        } catch (Exception error) {
            failure = error.getMessage();
            if (failure == null) failure = error.getClass().getSimpleName();
        }
        preflightPassed = failure == null;
        GameData.log(this, "GameActivity: input check completed; entering SDL.onCreate");
        super.onCreate(saved);
        GameData.log(this, "GameActivity: SDL.onCreate returned");
        if(failure!=null) {GameData.log(this,"Game preflight rejected: "+failure);setResult(RESULT_CANCELED,new android.content.Intent().putExtra("startup_error",failure));finish();return;}
        if(mBrokenLibraries || mLayout==null) {GameData.log(this,"SDL engine library loading failed; see SDL error dialog.");return;}
        controls=new MinimalControlsView(this,new MinimalControlsView.KeySink(){
            @Override public void keyDown(int code){sendOverlayKey(code,true);}
            @Override public void keyUp(int code){sendOverlayKey(code,false);}
        },this::requestEditor,this::requestExit);
        inputManager=(android.hardware.input.InputManager)getSystemService(INPUT_SERVICE);
        if(inputManager!=null)inputManager.registerInputDeviceListener(gamepadListener,controlsHandler);
        refreshGamepads();
        controls.setVisibility(View.INVISIBLE);
        controls.suspend();
        mLayout.addView(controls,new RelativeLayout.LayoutParams(-1,-1));
        startupCover=new ImageView(this);
        startupCover.setBackgroundColor(Color.BLACK);
        startupCover.setImageDrawable(artwork);
        startupCover.setScaleType(ImageView.ScaleType.FIT_XY);
        startupCover.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        // Consume startup touches without affecting system Back or SDL dialogs.
        startupCover.setOnTouchListener((view,event)->true);
        mLayout.addView(startupCover,new RelativeLayout.LayoutParams(-1,-1));
        updateControlLifecycle();
        configureFullscreen();
        // SDL.onCreate queues windowed style by default. Follow it with the
        // fullscreen style this landscape game and the launcher both require.
        SDLActivity.setWindowStyle(true);
        GameData.log(this,"Starting genuine SDL native entry; private game and log paths supplied.");
    }
    private void configureFullscreen(){
        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_FORCE_NOT_FULLSCREEN);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON | WindowManager.LayoutParams.FLAG_FULLSCREEN);
        WindowManager.LayoutParams attributes=getWindow().getAttributes();
        attributes.layoutInDisplayCutoutMode=WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
        getWindow().setAttributes(attributes);
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
    }
    private void requestExit(){
        if(exitDialog!=null||exitRequested||!activityResumed||!windowFocused||startupCover!=null
                ||controls.isEditorOpen()||editorTransitionPending()||nativeStateFailed)return;
        int mode=nativeControlSnapshot()&CONTROL_MODE_MASK;
        if(mode!=FRONT_END&&mode!=IN_GAME_MENU)return;
        controls.suspend();
        android.app.AlertDialog dialog=new android.app.AlertDialog.Builder(this)
                .setTitle(L.s(R.string.game_activity_02)).create();
        android.widget.LinearLayout buttons=new android.widget.LinearLayout(this);
        buttons.setOrientation(android.widget.LinearLayout.HORIZONTAL);
        buttons.setLayoutDirection(View.LAYOUT_DIRECTION_LTR);
        android.widget.Button yes=new android.widget.Button(this);
        yes.setText(L.s(R.string.game_activity_03));
        android.widget.Button no=new android.widget.Button(this);
        no.setText(L.s(R.string.game_activity_04));
        buttons.addView(yes,new android.widget.LinearLayout.LayoutParams(0,-2,1));
        buttons.addView(no,new android.widget.LinearLayout.LayoutParams(0,-2,1));
        dialog.setView(buttons);
        exitDialog=dialog;
        yes.setOnClickListener(v->{
            if(exitRequested)return;
            try {
                // The guest can terminate its process without returning a result.
                GameExitRequest.confirm(getNoBackupFilesDir(),getIntent().getStringExtra(GameExitRequest.SESSION));
            } catch (IOException error) {
                android.widget.Toast.makeText(this,L.s(R.string.game_activity_05),android.widget.Toast.LENGTH_SHORT).show();
                return;
            }
            exitRequested=true;
            dialog.dismiss();
        });
        no.setOnClickListener(v->dialog.cancel());
        dialog.setOnDismissListener(d->{
            exitDialog=null;
            if(exitRequested)sendQuitWhenForeground();
            else updateControlLifecycle();
        });
        dialog.show();
    }
    private void sendQuitWhenForeground(){
        // SDL's Android event pump may be paused while a dialog owns focus. Send
        // quit only after SDL has resumed, so the render worker can drain safely.
        if(!exitRequested||quitSent||exitDialog!=null||!activityResumed||!windowFocused||mBrokenLibraries||!isNativeThreadResumed())return;
        quitSent=true;
        nativeSendQuit();
    }
    private void release(){if(controls!=null)controls.releaseAll();}
    @Override protected void onResume(){super.onResume();refreshGamepads();activityResumed=true;updateControlLifecycle();sendQuitWhenForeground();}
    @Override protected void onPause(){activityResumed=false;resumeRaceAfterEditor=false;awaitingRaceAfterResume=false;updateControlLifecycle();super.onPause();}
    @Override protected void onDestroy(){
        if(inputManager!=null)inputManager.unregisterInputDeviceListener(gamepadListener);
        activityResumed=false;
        editorPauseDeadline=0;
        controlsHandler.removeCallbacks(controlsPoll);
        endEditorEscape();
        release();
        try { super.onDestroy(); }
        finally {
            if(savegameLock!=null)try { savegameLock.close(); } catch(IOException ignored) {}
        }
    }
    @Override protected boolean pauseOnWindowFocusLoss(){
        return super.pauseOnWindowFocusLoss() || (controls!=null && controls.needsPauseForEditor());
    }
    @Override public void onWindowFocusChanged(boolean focus){windowFocused=focus;super.onWindowFocusChanged(focus);updateControlLifecycle();sendQuitWhenForeground();}
    @Override public void onBackPressed(){release();super.onBackPressed();}
    @Override public void finish(){super.finish();overridePendingTransition(0,0);}
}
