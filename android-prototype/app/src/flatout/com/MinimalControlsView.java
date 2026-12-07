package flatout.com;

import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Matrix;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.Rect;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.os.Bundle;
import android.view.MotionEvent;
import android.view.DisplayCutout;
import android.view.WindowInsets;
import android.view.View;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityManager;
import android.view.accessibility.AccessibilityNodeInfo;
import android.view.accessibility.AccessibilityNodeProvider;

/** Canvas-only controls: no game HUD is drawn or repositioned here.
 * Update the controls from the actual engine state on the UI thread. Initial mode is menu.
 * Activity lifecycle must suspend on pause and resume on return. releaseAll releases keys
 * and suppresses existing fingers until UP. A resize/focus loss does the same.
 */
public final class MinimalControlsView extends View {
    private static final int AMBER_NITRO_ACCENT=0xFFFFF16B;
    private static final String DRIVING_LAYOUT="flatout_up_layout_v3";
    public interface KeySink extends TouchControlsState.KeySink {}
    private final TouchControlsState input;
    private final SharedPreferences preferences;
    private ControlPresets presets;
    private ControlsEditor.Editor editor;
    private boolean openingEditor;
    private boolean pauseForEditor;
    private boolean inGameMenu, exitVisible;
    private int insetLeft,insetTop,insetRight,insetBottom;
    private ControlsLayout layout=new ControlsLayout(0,0);
    private final Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path path=new Path();
    private final Typeface italic=Typeface.create("sans-serif",Typeface.BOLD_ITALIC);
    private final Matrix gradientMatrix=new Matrix();
    private final LinearGradient amberFace=new LinearGradient(0,0,0,1,0x8A905515,0x9C38270E,Shader.TileMode.CLAMP);
    private final LinearGradient amberNitro=new LinearGradient(0,0,0,1,0xB8695220,0xC23A2B0C,Shader.TileMode.CLAMP);
    private final LinearGradient amberEdge=new LinearGradient(0,0,0,1,
            new int[]{0xFFFFF0A1,0xFFF7C259,0xFFC4872E},new float[]{0,.52f,1},Shader.TileMode.CLAMP);
    private final ControlsAccessibility accessibility=new ControlsAccessibility();
    private int accessibilityFocus=-1,hover=-1;
    private String frameRateLabel="— FPS";
    public void setFrameRate(float fps){
        String next=fps<0?"— FPS":Math.round(fps)+" FPS";
        if(!next.equals(frameRateLabel)){frameRateLabel=next;invalidate();}
    }
    public MinimalControlsView(Context context,KeySink sink,Runnable requestEditor,Runnable requestExit){
        super(context);
        preferences=context.getSharedPreferences("touch-controls",Context.MODE_PRIVATE);
        String menuLayout=preferences.getString("layouts",null);
        String drivingLayout=preferences.getString(DRIVING_LAYOUT,null);
        if(drivingLayout==null){
            presets=ControlPresets.restoreBeforeCornerControls(menuLayout,
                    preferences.getString("flatout_up_layout",null),preferences.getString("flatout_up_layout_v2",null));
            preferences.edit().putString(DRIVING_LAYOUT,presets.flatOutUp().encode()).apply();
        }else presets=ControlPresets.restore(menuLayout,drivingLayout);
        input=new TouchControlsState(sink,requestEditor,requestExit);
        setFocusable(false);
        setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_YES);
        setContentDescription(L.s(R.string.minimal_controls_view_01));
        paint.setStrokeCap(Paint.Cap.ROUND);paint.setStrokeJoin(Paint.Join.ROUND);
    }
    private boolean profileDelete;
    public void setControlMode(boolean race,boolean inGameMenu,boolean profileDelete){
        boolean raceChanged=input.setRaceMode(race);
        if(this.inGameMenu!=inGameMenu||this.profileDelete!=profileDelete){
            this.inGameMenu=inGameMenu;
            this.profileDelete=profileDelete;
            updateLayout();
        }else if(raceChanged)controlsChanged();
    }
    public void setExitVisible(boolean show){if(exitVisible==show)return;exitVisible=show;input.setExitVisible(show);controlsChanged();}
    public void setPauseVisible(boolean show){
        if(show==input.isPauseVisible())return;
        input.setPauseVisible(show);
        if(!show){if(hover==ControlsLayout.PAUSE)hover=-1;if(accessibilityFocus==ControlsLayout.PAUSE)accessibilityFocus=-1;}
        invalidate();sendAccessibilityEvent(AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED);
    }
    public void setGamepadConnected(boolean connected){
        if(connected==input.isGamepadConnected())return;
        input.setGamepadConnected(connected);controlsChanged();
    }
    private void controlsChanged(){
        if(hover>=0&&!input.visible(hover))hover=-1;
        if(accessibilityFocus>=0&&!input.visible(accessibilityFocus))accessibilityFocus=-1;
        invalidate();sendAccessibilityEvent(AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED);
    }
    public boolean isRaceMode(){return input.isRaceMode();}
    public void releaseAll(){input.releaseAll();invalidate();}
    public void suspend(){input.suspend();invalidate();}
    public void resume(){input.resume();}
    private ControlsLayout.Viewport viewport(){
        return new ControlsLayout.Viewport(getWidth(),getHeight(),insetLeft,insetTop,insetRight,insetBottom);
    }
    private void updateLayout(){
        ControlsLayout.Viewport viewport=viewport();
        layout=new ControlsLayout(viewport,2*getResources().getDisplayMetrics().density,
                presets,inGameMenu,profileDelete);
        input.setLayout(layout);
        if(editor!=null)editor.setViewport(viewport);
        controlsChanged();
    }
    boolean isEditorOpen(){return openingEditor || editor!=null;}
    boolean needsPauseForEditor(){return pauseForEditor && isEditorOpen();}
    boolean showEditor(boolean race,boolean needsPause,Runnable closed){
        if(isEditorOpen()||!isAttachedToWindow()||!hasWindowFocus()||getWidth()==0||getHeight()==0)return false;
        openingEditor=true;
        pauseForEditor=needsPause;
        try {
            ControlsEditor.Editor opened=ControlsEditor.show(getContext(),viewport(),race,
                    presets.copy(),this::drawPreview,updated->{
                        presets=updated.copy();
                        preferences.edit().putString("layouts",presets.menu().encode())
                                .putString(DRIVING_LAYOUT,presets.flatOutUp().encode()).apply();
                        updateLayout();
                    });
            editor=opened;
            opened.setViewport(viewport());
            opened.dialog.setOnDismissListener(dialog->{
                if(editor==opened){
                    editor=null;
                    closed.run();
                }
            });
            return true;
        } finally {
            openingEditor=false;
        }
    }
    @Override protected void onSizeChanged(int w,int h,int ow,int oh){
        super.onSizeChanged(w,h,ow,oh);updateLayout();
    }
    @Override protected void onAttachedToWindow(){
        super.onAttachedToWindow();requestApplyInsets();
    }
    @Override public WindowInsets onApplyWindowInsets(WindowInsets insets){
        WindowInsets root=getRootWindowInsets();
        DisplayCutout cutout=(root==null?insets:root).getDisplayCutout();
        int left=cutout==null?0:cutout.getSafeInsetLeft(), top=cutout==null?0:cutout.getSafeInsetTop();
        int right=cutout==null?0:cutout.getSafeInsetRight(), bottom=cutout==null?0:cutout.getSafeInsetBottom();
        if(left!=insetLeft||top!=insetTop||right!=insetRight||bottom!=insetBottom){
            insetLeft=left;insetTop=top;insetRight=right;insetBottom=bottom;
            updateLayout();
        }
        return super.onApplyWindowInsets(insets);
    }
    @Override public void onWindowFocusChanged(boolean focus){super.onWindowFocusChanged(focus);if(!focus)releaseAll();}
    @Override protected void onDetachedFromWindow(){
        suspend();
        if(editor!=null){editor.dialog.dismiss();editor=null;}
        super.onDetachedFromWindow();
    }
    @Override public boolean onTouchEvent(MotionEvent event){
        boolean wasShown=input.isTouchShown();
        int action=event.getActionMasked(), index=event.getActionIndex();
        if(action==MotionEvent.ACTION_CANCEL){input.cancel();invalidate();return true;}
        if(action==MotionEvent.ACTION_DOWN){input.cancel();getParent().requestDisallowInterceptTouchEvent(true);}
        if(action==MotionEvent.ACTION_DOWN||action==MotionEvent.ACTION_POINTER_DOWN)
            input.down(event.getPointerId(index),event.getX(index),event.getY(index));
        for(int p=0;p<event.getPointerCount();p++)input.move(event.getPointerId(p),event.getX(p),event.getY(p));
        if(action==MotionEvent.ACTION_UP||action==MotionEvent.ACTION_POINTER_UP)input.up(event.getPointerId(index));
        input.commit();if(wasShown!=input.isTouchShown())controlsChanged();else invalidate();return true;
    }
    @Override protected void onDraw(Canvas canvas){
        super.onDraw(canvas);boolean race=input.isRaceMode();
        boolean menuFirst=inGameMenu&&!race;
        if(input.visible(ControlsLayout.DELETE_PROFILE))
            drawControl(canvas,layout,ControlsLayout.DELETE_PROFILE,false,input.pressed(ControlsLayout.DELETE_PROFILE),false);
        if(menuFirst&&input.visible(ControlsLayout.PAUSE))
            drawControl(canvas,layout,ControlsLayout.PAUSE,false,input.pressed(ControlsLayout.PAUSE),false);
        for(int id=0;id<ControlsLayout.COUNT;id++)
            if(id!=ControlsLayout.TOGGLE&&id!=ControlsLayout.EDITOR&&id!=ControlsLayout.DELETE_PROFILE
                    &&(!menuFirst||id!=ControlsLayout.PAUSE)&&input.visible(id))
                drawControl(canvas,layout,id,race,input.pressed(id),false);
        if(input.visible(ControlsLayout.TOGGLE))
            drawControl(canvas,layout,ControlsLayout.TOGGLE,race,input.pressed(ControlsLayout.TOGGLE),false);
        if(input.visible(ControlsLayout.EDITOR))
            drawControl(canvas,layout,ControlsLayout.EDITOR,race,input.pressed(ControlsLayout.EDITOR),false);
        paint.setStyle(Paint.Style.FILL);paint.setColor(Color.WHITE);
        paint.setTypeface(Typeface.MONOSPACE);paint.setTextAlign(Paint.Align.CENTER);
        paint.setTextSize(12*layout.scale);
        paint.setShadowLayer(1.5f*layout.scale,0,0,0xCC000000);
        canvas.drawText(frameRateLabel,getWidth()/2f,getHeight()-8*layout.scale,paint);
        paint.clearShadowLayer();
    }
    void drawPreview(Canvas canvas,ControlsLayout preview,boolean race,int selected){
        for(int pass=0;pass<2;pass++){
            boolean hidden=pass==0;
            for(int id=0;id<ControlsLayout.COUNT;id++){
                if(preview.canEdit(id,race)&&hidden!=preview.isVisible(id,race,true,false,true))
                    drawControl(canvas,preview,id,race,id==selected,hidden);
            }
        }
        drawControl(canvas,preview,ControlsLayout.TOGGLE,race,false,!input.isGamepadConnected());
        drawControl(canvas,preview,ControlsLayout.EDITOR,race,false,false);
    }
    private void drawControl(Canvas canvas,ControlsLayout geometry,int id,boolean race,
                             boolean pressed,boolean hidden){
        ControlsLayout.Shape s=geometry.shape(id,race);
        if(s.right<=s.left||s.bottom<=s.top)return;
        int color=drawAmberBody(canvas,s,id,geometry.controlScale(id,race),pressed,hidden);
        if(geometry.usesFlatOutUpGeometry(id,race)){
            drawFlatOutUpGlyph(canvas,geometry,s,id,race,color);
            return;
        }
        float iconSize=geometry.iconScale(id,race);
        canvas.save();canvas.translate(s.cx(),s.cy());canvas.scale(iconSize,iconSize);
        paint.setColor(color);paint.setStrokeWidth(2);paint.setStyle(Paint.Style.STROKE);
        if(drawSharedGlyph(canvas,id,color)){
            canvas.restore();
            return;
        }
        switch(id){
            case ControlsLayout.UP:case ControlsLayout.DOWN:
                paint.setStrokeCap(Paint.Cap.SQUARE);paint.setStrokeWidth(3.5f);
                float v=id==ControlsLayout.UP?-1:1;
                line(canvas,-14,-v*6,0,v*10,14,-v*6);paint.setStrokeCap(Paint.Cap.ROUND);break;
            case ControlsLayout.GAS:
                if(race){pedal(canvas);text(canvas,L.s(R.string.minimal_controls_view_02),0,35,17,color);}else{text(canvas,"↵",0,7,34,color);}break;
            case ControlsLayout.BRAKE:
                if(race){brake(canvas);text(canvas,L.s(R.string.minimal_controls_view_03),0,22,15,color);}else{text(canvas,L.s(R.string.controls_layout_08),0,6,16,color);}break;
            case ControlsLayout.DELETE_PROFILE:text(canvas,L.s(R.string.launcher_activity_62),0,6,17,color);break;
            case ControlsLayout.NITRO:text(canvas,"N₂O",0,6,17,color);break;
            case ControlsLayout.RESET:
                paint.setStrokeWidth(1.8f);arc(canvas,-7,-7,7,7,205,140);arc(canvas,-7,-7,7,7,25,140);
                line(canvas,4,-2,8,0,8,-5);line(canvas,-4,2,-8,0,-8,5);break;
        }
        canvas.restore();
    }
    private boolean drawSharedGlyph(Canvas canvas,int id,int color){
        switch(id){
            case ControlsLayout.LEFT:case ControlsLayout.RIGHT:
                paint.setStrokeCap(Paint.Cap.SQUARE);paint.setStrokeWidth(3.5f);
                float d=id==ControlsLayout.LEFT?-1:1;
                line(canvas,-d*8,-18,d*10,0,-d*8,18);paint.setStrokeCap(Paint.Cap.ROUND);break;
            case ControlsLayout.HANDBRAKE:
                canvas.drawCircle(0,0,10,paint);arc(canvas,-15,-14,15,14,135,90);arc(canvas,-15,-14,15,14,-45,90);
                text(canvas,"P",0,6,20,color);break;
            case ControlsLayout.CAMERA:
                paint.setStyle(Paint.Style.FILL);canvas.drawRoundRect(new RectF(-7,-3,4,6),1,1,paint);
                path.reset();path.moveTo(5,-1);path.lineTo(9,-3);path.lineTo(9,5);path.lineTo(5,3);path.close();canvas.drawPath(path,paint);
                paint.setStyle(Paint.Style.STROKE);paint.setStrokeWidth(1.1f);canvas.drawCircle(-5,-5,2,paint);canvas.drawCircle(0,-5,2,paint);break;
            case ControlsLayout.EDITOR:
                paint.setStrokeWidth(1.6f);
                canvas.drawCircle(0,0,3,paint);
                path.reset();
                for(int point=0;point<32;point++){
                    double angle=point*Math.PI/16;
                    float radius=(point%4==0||point%4==3)?7.5f:10;
                    float x=(float)Math.cos(angle)*radius,y=(float)Math.sin(angle)*radius;
                    if(point==0)path.moveTo(x,y);else path.lineTo(x,y);
                }
                path.close();canvas.drawPath(path,paint);break;
            case ControlsLayout.TOGGLE:
                // Compact vector control-pad icon, matching the existing white outline.
                canvas.drawRoundRect(new RectF(-10,-6,10,6),3,3,paint);
                line(canvas,-7,0,-1,0);line(canvas,-4,-3,-4,3);
                canvas.drawCircle(4,-2,0.8f,paint);canvas.drawCircle(7,2,0.8f,paint);
                if(!input.isTouchShown())line(canvas,-10,10,10,-10);
                break;
            case ControlsLayout.EXIT:
                paint.setStrokeWidth(2);line(canvas,-7,-8,-7,8,0,8);line(canvas,0,-8,-7,-8);
                line(canvas,-2,0,8,0);line(canvas,5,-3,8,0,5,3);break;
            case ControlsLayout.PAUSE:
                paint.setStyle(Paint.Style.FILL);canvas.drawRect(-5,-7,-2,7,paint);canvas.drawRect(2,-7,5,7,paint);break;
            default:return false;
        }
        return true;
    }
    private int drawAmberBody(Canvas canvas,ControlsLayout.Shape s,int id,float size,
                              boolean pressed,boolean hidden){
        float width=s.right-s.left,height=s.bottom-s.top;
        gradientMatrix.setScale(1,height);gradientMatrix.postTranslate(0,s.top);
        boolean nitro=id==ControlsLayout.NITRO;
        int color=nitro?AMBER_NITRO_ACCENT:0xFFFFF3D4;
        if(hidden)color=(color&0x00FFFFFF)|0x66000000;

        paint.setStyle(Paint.Style.FILL);
        if(pressed){paint.setShader(null);paint.setColor(hidden?0x701D1005:0xE01D1005);}
        else {
            LinearGradient face=nitro?amberNitro:amberFace;
            face.setLocalMatrix(gradientMatrix);
            paint.setShader(face);paint.setColor(Color.WHITE);paint.setAlpha(hidden?100:255);
        }
        shape(canvas,s);
        paint.setShader(null);paint.setAlpha(255);
        paint.setStyle(Paint.Style.STROKE);
        float outlineWidth=Math.min(1.7f*size,Math.min(width,height)*.08f);
        paint.setStrokeWidth(outlineWidth);
        if(nitro)paint.setColor(color);
        else {
            amberEdge.setLocalMatrix(gradientMatrix);
            paint.setShader(amberEdge);paint.setColor(Color.WHITE);paint.setAlpha(hidden?100:255);
        }
        shape(canvas,s,outlineWidth/2);paint.setShader(null);paint.setAlpha(255);
        return color;
    }
    private void drawFlatOutUpGlyph(Canvas canvas,ControlsLayout geometry,ControlsLayout.Shape s,int id,
                                    boolean race,int color){
        float width=s.right-s.left,height=s.bottom-s.top;
        paint.setColor(color);paint.setStrokeWidth(2);paint.setStyle(Paint.Style.STROKE);
        // Compact glyphs fit without being scaled like the steering arrows.
        float glyphExtent;
        switch(id){
            case ControlsLayout.CAMERA:case ControlsLayout.PAUSE:case ControlsLayout.RESET:
            case ControlsLayout.EDITOR:case ControlsLayout.TOGGLE:
                glyphExtent=22;break;
            case ControlsLayout.BRAKE:glyphExtent=54;break;
            default:glyphExtent=45;
        }
        float scale=Math.min(geometry.iconScale(id,race),Math.min(width,height)*.88f/glyphExtent);
        if(scale<=0)return;
        canvas.save();canvas.translate(s.cx(),s.cy());canvas.scale(scale,scale);
        if(drawSharedGlyph(canvas,id,color)){
            canvas.restore();
            return;
        }
        switch(id){
            case ControlsLayout.BRAKE:
                paint.setStrokeWidth(2.4f);line(canvas,-24,-5,-17,4,-10,-5);
                paint.setStrokeWidth(1.4f);line(canvas,-5,10,3,-10);
                path.reset();path.moveTo(11,9);path.lineTo(8,3);path.quadTo(7,0,9,-1);
                path.lineTo(11,2);path.lineTo(11,-8);path.quadTo(11,-11,13,-11);
                path.quadTo(15,-11,15,-8);path.lineTo(15,-3);path.lineTo(15,-12);
                path.quadTo(15,-14,17,-14);path.quadTo(19,-14,19,-12);path.lineTo(19,-3);
                path.lineTo(19,-10);path.quadTo(19,-12,21,-12);path.quadTo(23,-12,23,-10);
                path.lineTo(23,-2);path.lineTo(23,-6);path.quadTo(23,-8,25,-8);
                path.quadTo(27,-8,27,-6);path.lineTo(27,2);path.quadTo(27,7,24,9);
                path.close();canvas.drawPath(path,paint);break;
            case ControlsLayout.PAGE_DOWN:
                paint.setStrokeWidth(1.7f);line(canvas,-16,-7,16,-7,14,6,11,8,-11,8,-14,6,-16,-7);
                line(canvas,0,-7,0,-12);line(canvas,-5,-12,5,-12);
                line(canvas,-10,2,-6,-2);line(canvas,-5,4,1,-2);break;
            case ControlsLayout.RESET:
                paint.setStrokeWidth(2);
                path.reset();path.moveTo(-5,8);path.lineTo(-5,-8);path.lineTo(0,-8);
                path.cubicTo(7,-8,7,0,0,0);path.lineTo(-5,0);
                path.moveTo(0,0);path.lineTo(6,8);canvas.drawPath(path,paint);break;
            case ControlsLayout.NITRO:case ControlsLayout.GAS:
                String label=FlatOutUpControls.button(id).label;
                paint.setStyle(Paint.Style.FILL);paint.setTypeface(italic);paint.setTextAlign(Paint.Align.CENTER);
                float textSize=Math.min(17,height*.55f/scale);
                paint.setTextSize(textSize);float usable=width*.8f/scale;
                float measured=paint.measureText(label);if(measured>usable)paint.setTextSize(textSize*usable/measured);
                canvas.drawText(label,0,-(paint.ascent()+paint.descent())/2,paint);break;
        }
        canvas.restore();
    }
    private void shape(Canvas c,ControlsLayout.Shape s){shape(c,s,0);}
    private void shape(Canvas c,ControlsLayout.Shape s,float inset){
        float radius=Math.max(0,s.radius-inset);
        if(s.ellipse)c.drawOval(s.left+inset,s.top+inset,s.right-inset,s.bottom-inset,paint);
        else if(s.circle)c.drawCircle(s.cx(),s.cy(),radius,paint);
        else c.drawRoundRect(s.left+inset,s.top+inset,s.right-inset,s.bottom-inset,radius,radius,paint);
    }
    private void text(Canvas c,String text,float x,float y,float size,int color){paint.setColor(color);paint.setStyle(Paint.Style.FILL);paint.setTypeface(italic);paint.setTextAlign(Paint.Align.CENTER);paint.setTextSize(size);c.drawText(text,x,y,paint);paint.setStyle(Paint.Style.STROKE);}
    private void line(Canvas c,float... xy){path.reset();path.moveTo(xy[0],xy[1]);for(int i=2;i<xy.length;i+=2)path.lineTo(xy[i],xy[i+1]);c.drawPath(path,paint);}
    private void arc(Canvas c,float l,float t,float r,float b,float start,float sweep){c.drawArc(new RectF(l,t,r,b),start,sweep,false,paint);}
    private void pedal(Canvas c){
        path.reset();path.moveTo(-15,9);path.lineTo(2,-22);path.quadTo(3,-26,7,-26);path.lineTo(17,-26);path.quadTo(21,-26,19,-20);path.lineTo(9,11);path.quadTo(8,14,4,14);path.lineTo(-12,14);path.quadTo(-17,14,-15,9);c.drawPath(path,paint);
        for(int i=0;i<5;i++){float y=-16+i*5;float x=1-i*2;line(c,x,y,x+9,y);}
    }
    private void brake(Canvas c){
        c.drawCircle(0,-13,15,paint);c.drawCircle(0,-13,5.5f,paint);
        for(int i=0;i<8;i++){double a=i*Math.PI/4; c.drawCircle((float)Math.cos(a)*10.5f,-13+(float)Math.sin(a)*10.5f,.8f,paint);}
    }
    @Override public AccessibilityNodeProvider getAccessibilityNodeProvider(){return accessibility;}
    @Override public boolean dispatchHoverEvent(MotionEvent e){
        AccessibilityManager manager=(AccessibilityManager)getContext().getSystemService(Context.ACCESSIBILITY_SERVICE);
        if(manager!=null&&manager.isTouchExplorationEnabled()){
            int next=e.getActionMasked()==MotionEvent.ACTION_HOVER_EXIT?-1:input.hit(e.getX(),e.getY());
            if(next!=hover){if(hover>=0)accessibility.event(hover,AccessibilityEvent.TYPE_VIEW_HOVER_EXIT);hover=next;if(hover>=0)accessibility.event(hover,AccessibilityEvent.TYPE_VIEW_HOVER_ENTER);}
            return next>=0;
        }return super.dispatchHoverEvent(e);
    }
    private final class ControlsAccessibility extends AccessibilityNodeProvider {
        @Override public AccessibilityNodeInfo createAccessibilityNodeInfo(int id){
            if(id==View.NO_ID){AccessibilityNodeInfo root=AccessibilityNodeInfo.obtain(MinimalControlsView.this);onInitializeAccessibilityNodeInfo(root);for(int i=0;i<ControlsLayout.COUNT;i++)if(input.visible(i))root.addChild(MinimalControlsView.this,i);return root;}
            if(id<0||id>=ControlsLayout.COUNT||!input.visible(id))return null;
            AccessibilityNodeInfo node=AccessibilityNodeInfo.obtain();node.setSource(MinimalControlsView.this,id);node.setParent(MinimalControlsView.this);
            node.setPackageName(getContext().getPackageName());node.setClassName("android.widget.Button");node.setContentDescription(layout.descriptionFor(id,input.isRaceMode()));
            node.setEnabled(isEnabled());node.setVisibleToUser(isShown());node.setClickable(true);node.setFocusable(true);node.setAccessibilityFocused(accessibilityFocus==id);
            ControlsLayout.Shape s=layout.shape(id,input.isRaceMode());Rect bounds=new Rect((int)s.left,(int)s.top,(int)Math.ceil(s.right),(int)Math.ceil(s.bottom));node.setBoundsInParent(bounds);
            int[] pos=new int[2];getLocationOnScreen(pos);bounds.offset(pos[0],pos[1]);node.setBoundsInScreen(bounds);
            node.addAction(AccessibilityNodeInfo.ACTION_CLICK);node.addAction(accessibilityFocus==id?AccessibilityNodeInfo.ACTION_CLEAR_ACCESSIBILITY_FOCUS:AccessibilityNodeInfo.ACTION_ACCESSIBILITY_FOCUS);return node;
        }
        @Override public boolean performAction(int id,int action,Bundle args){
            if(id<0||id>=ControlsLayout.COUNT||!input.visible(id))return false;
            if(action==AccessibilityNodeInfo.ACTION_CLICK){input.click(id);controlsChanged();event(id,AccessibilityEvent.TYPE_VIEW_CLICKED);return true;}
            if(action==AccessibilityNodeInfo.ACTION_ACCESSIBILITY_FOCUS){if(accessibilityFocus>=0)event(accessibilityFocus,AccessibilityEvent.TYPE_VIEW_ACCESSIBILITY_FOCUS_CLEARED);accessibilityFocus=id;event(id,AccessibilityEvent.TYPE_VIEW_ACCESSIBILITY_FOCUSED);return true;}
            if(action==AccessibilityNodeInfo.ACTION_CLEAR_ACCESSIBILITY_FOCUS&&accessibilityFocus==id){accessibilityFocus=-1;event(id,AccessibilityEvent.TYPE_VIEW_ACCESSIBILITY_FOCUS_CLEARED);return true;}return false;
        }
        void event(int id,int type){if(getParent()==null)return;AccessibilityEvent e=AccessibilityEvent.obtain(type);e.setPackageName(getContext().getPackageName());e.setClassName("android.widget.Button");e.setSource(MinimalControlsView.this,id);e.setContentDescription(layout.descriptionFor(id,input.isRaceMode()));getParent().requestSendAccessibilityEvent(MinimalControlsView.this,e);}
    }
}
