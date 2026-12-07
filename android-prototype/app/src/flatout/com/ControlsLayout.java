package flatout.com;

import flatout.com.ControlCustomization.ButtonShape;

/** Reference geometry is 932 x 421. All controls preserve shape under uniform scaling. */
public final class ControlsLayout {
    // Reserve retired IDs so existing saved button placements still match.
    public static final int LEFT=0, RIGHT=1, GAS=2, BRAKE=3, HANDBRAKE=4,
            NITRO=5, RESET=6, CAMERA=7, PAUSE=8, UP=9, DOWN=10, TOGGLE=11, RIVALS=12,
            EDITOR=13, SHIFT_UP=14, SHIFT_DOWN=15, PAGE_DOWN=16, DELETE_PROFILE=17, EXIT=18, COUNT=19;
    /** Overlay dimensions in View pixels, independent of the native render target. */
    static final class Viewport {
        final int width, height, safeLeft, safeTop, safeWidth, safeHeight;

        Viewport(int width,int height,int insetLeft,int insetTop,int insetRight,int insetBottom){
            this.width=Math.max(0,width);
            this.height=Math.max(0,height);
            safeLeft=Math.min(this.width,Math.max(0,insetLeft));
            safeTop=Math.min(this.height,Math.max(0,insetTop));
            safeWidth=Math.max(0,this.width-safeLeft-Math.max(0,insetRight));
            safeHeight=Math.max(0,this.height-safeTop-Math.max(0,insetBottom));
        }

        float relativeX(float x,boolean fullScreen){return fullScreen?x/width:(x-safeLeft)/safeWidth;}
        float relativeY(float y,boolean fullScreen){return fullScreen?y/height:(y-safeTop)/safeHeight;}
    }
    public static final class Shape {
        public final float left, top, right, bottom, radius;
        public final boolean circle, ellipse;
        Shape(float l,float t,float r,float b,float radius,boolean circle,boolean ellipse) {
            left=l;top=t;right=r;bottom=b;this.radius=radius;this.circle=circle;this.ellipse=ellipse;
        }
        public float cx(){return (left+right)/2;}
        public float cy(){return (top+bottom)/2;}
        public boolean contains(float x,float y) {
            if(x<left || x>right || y<top || y>bottom)return false;
            if(ellipse){
                float rx=(right-left)/2,ry=(bottom-top)/2;
                if(rx<=0||ry<=0)return false;
                float nx=(x-cx())/rx,ny=(y-cy())/ry;
                return nx*nx+ny*ny<=1;
            }
            float dx=Math.max(Math.max(left+radius-x,x-(right-radius)),0);
            float dy=Math.max(Math.max(top+radius-y,y-(bottom-radius)),0);
            return dx*dx+dy*dy<=radius*radius;
        }
    }
    private final Shape[] shapes=new Shape[COUNT];
    private final Shape[] raceBase;
    private final Shape[] raceShapes, menuShapes;
    private final ControlCustomization raceCustom, menuCustom;
    private final Viewport viewport;
    private final boolean inGameMenu, profileDelete;
    public final float scale;
    private final float fullScreenScale;
    public ControlsLayout(int width,int height) { this(width,height,0); }
    public ControlsLayout(int width,int height,float resetNudgePixels) {
        this(width,height,resetNudgePixels,new ControlCustomization());
    }
    public ControlsLayout(int width,int height,float resetNudgePixels,ControlCustomization custom) {
        this(new Viewport(width,height,0,0,0,0),resetNudgePixels,custom,custom,false,false);
    }
    ControlsLayout(int width,int height,float resetNudgePixels,ControlPresets presets) {
        this(new Viewport(width,height,0,0,0,0),resetNudgePixels,presets);
    }
    ControlsLayout(Viewport viewport,float resetNudgePixels,ControlPresets presets) {
        this(viewport,resetNudgePixels,presets,false);
    }
    ControlsLayout(Viewport viewport,float resetNudgePixels,ControlPresets presets,boolean inGameMenu) {
        this(viewport,resetNudgePixels,presets,inGameMenu,false);
    }
    ControlsLayout(Viewport viewport,float resetNudgePixels,ControlPresets presets,
                   boolean inGameMenu,boolean profileDelete) {
        this(viewport,resetNudgePixels,presets.menu(),presets.flatOutUp(),inGameMenu,profileDelete);
    }
    private ControlsLayout(Viewport viewport,float resetNudgePixels,
                           ControlCustomization menu,ControlCustomization race,boolean inGameMenu,
                           boolean profileDelete) {
        this.viewport=viewport;
        this.inGameMenu=inGameMenu;
        this.profileDelete=profileDelete;
        menuCustom=menu.copy();
        raceCustom=menu==race?menuCustom:race.copy();
        int width=viewport.safeWidth, height=viewport.safeHeight;
        scale=Math.min(width/932f,height/421f);
        fullScreenScale=Math.min(viewport.width/932f,viewport.height/421f);
        // Right controls follow the right edge, bottom controls follow the bottom edge.
        circle(LEFT,68,352,44,false,false,width,height);
        circle(RIGHT,168,352,44,false,false,width,height);
        rect(GAS,816,256,903,397,42,width,height);
        rect(DELETE_PROFILE,754,193,903,237,20,width,height);
        rect(BRAKE,711,318,804,396,26,width,height);
        circle(HANDBRAKE,764,274,25,true,false,width,height);
        ellipse(NITRO,118,274,48,24,width,height);
        circle(UP,118,274,30,false,false,width,height);
        circle(DOWN,757.5f,274,30,true,false,width,height);
        circle(RESET,270+(scale>0?resetNudgePixels/scale:0),29,15,false,true,width,height);
        circle(CAMERA,32,29,15,false,true,width,height);
        circle(EDITOR,900,29,15,true,true,width,height);
        circle(PAUSE,704,29,15,true,true,width,height);
        circle(TOGGLE,664,29,15,true,true,width,height);
        circle(EXIT,704,29,15,true,true,width,height);
        raceBase=isFlatOutUp(true)?flatOutUpShapes(viewport.width,viewport.height):shapes;
        raceShapes=customize(true);
        menuShapes=customize(false);
    }
    private Shape[] flatOutUpShapes(int width,int height){
        Shape[] result=shapes.clone();
        for(int id=0;id<COUNT;id++){
            FlatOutUpControls.Button button=FlatOutUpControls.button(id);
            if(button!=null){
                result[id]=referenceShape(width,height,button.left,button.top,button.width,button.height,button.radius);
            }
        }
        // Keep the local overlay controls to the left of Pause.
        int gearSize=FlatOutUpControls.GEAR_SIZE;
        result[EDITOR]=referenceShape(width,height,2380,29,gearSize,gearSize,(gearSize+1)/2);
        result[TOGGLE]=referenceShape(width,height,2240,29,99,99,50);
        return result;
    }
    private static Shape referenceShape(int width,int height,int left,int top,int w,int h,int radius){
        float factor=Math.min(width/(float)FlatOutUpControls.WIDTH,height/(float)FlatOutUpControls.HEIGHT);
        float hw=w*factor/2, hh=h*factor/2;
        float cx=(left+w/2f)*width/FlatOutUpControls.WIDTH;
        float cy=(top+h/2f)*height/FlatOutUpControls.HEIGHT;
        boolean circle=w==h&&radius*2>=w;
        return new Shape(cx-hw,cy-hh,cx+hw,cy+hh,Math.min(Math.min(hw,hh),radius*factor),circle,false);
    }
    boolean isFlatOutUp(boolean race){return race&&raceCustom.isFlatOutUp();}
    private boolean usesDrivingGeometry(int id,boolean race){
        return race||(inGameMenu&&(id==PAUSE||id==EDITOR));
    }
    boolean usesFlatOutUpGeometry(int id,boolean race){return isFlatOutUp(usesDrivingGeometry(id,race));}
    private float scale(boolean race){return isFlatOutUp(race)?fullScreenScale:scale;}
    private ControlCustomization custom(boolean race){return race?raceCustom:menuCustom;}
    boolean canEdit(int id,boolean race){return custom(race).editable(id,race);}
    private Shape[] customize(boolean race) {
        Shape[] baseShapes=race?raceBase:shapes;
        Shape[] result=baseShapes.clone();
        ControlCustomization custom=custom(race);
        boolean fullScreen=isFlatOutUp(race);
        int width=fullScreen?viewport.width:viewport.safeWidth;
        int height=fullScreen?viewport.height:viewport.safeHeight;
        int left=fullScreen?0:viewport.safeLeft;
        int top=fullScreen?0:viewport.safeTop;
        for(int id=0;id<COUNT;id++) {
            if(!custom.editable(id,race))continue;
            Shape base=baseShapes[id];
            float size=custom.size(race,id);
            float x=custom.x(race,id), y=custom.y(race,id);
            ButtonShape style=custom.shape(race,id);
            if(size==1 && Float.isNaN(x) && style==ButtonShape.DEFAULT)continue;
            float halfWidth=(base.right-base.left)*size/2;
            float halfHeight=(base.bottom-base.top)*size/2;
            float radius=base.radius*size;
            boolean circle=base.circle, ellipse=base.ellipse;
            if(style!=ButtonShape.DEFAULT){
                // Change proportions around the same area so the size slider remains independent.
                float aspect=style.hasAspectRatio()?custom.aspectRatio(race,id):1;
                float area=halfWidth*halfHeight;
                halfWidth=(float)Math.sqrt(area*aspect);
                halfHeight=(float)Math.sqrt(area/aspect);
                circle=style==ButtonShape.CIRCLE;
                ellipse=style==ButtonShape.OVAL;
                radius=circle?halfWidth:0;
            }
            float cx=Float.isNaN(x)?base.cx():left+x*width;
            float cy=Float.isNaN(y)?base.cy():top+y*height;
            cx=Math.max(left+halfWidth,Math.min(left+width-halfWidth,cx));
            cy=Math.max(top+halfHeight,Math.min(top+height-halfHeight,cy));
            // Leave the fixed gear and gamepad toggle accessible in every layout.
            cx=clearFixedControl(cx,cy,halfWidth,halfHeight,baseShapes[EDITOR],scale(race));
            cx=clearFixedControl(cx,cy,halfWidth,halfHeight,baseShapes[TOGGLE],scale(race));
            result[id]=new Shape(cx-halfWidth,cy-halfHeight,cx+halfWidth,cy+halfHeight,
                    radius,circle,ellipse);
        }
        return result;
    }
    private static float clearFixedControl(float x,float y,float halfWidth,float halfHeight,Shape fixed,float margin){
        if (x+halfWidth<fixed.left || x-halfWidth>fixed.right
                || y+halfHeight<fixed.top || y-halfHeight>fixed.bottom) return x;
        return fixed.left-halfWidth-margin;
    }
    private void circle(int id,float x,float y,float r,boolean right,boolean top,int w,int h) {
        x=viewport.safeLeft+(right?w-(932-x)*scale:x*scale);
        y=viewport.safeTop+(top?y*scale:h-(421-y)*scale);
        shapes[id]=new Shape(x-r*scale,y-r*scale,x+r*scale,y+r*scale,r*scale,true,false);
    }
    private void rect(int id,float l,float t,float r,float b,float rad,int w,int h) {
        shapes[id]=new Shape(viewport.safeLeft+w-(932-l)*scale,viewport.safeTop+h-(421-t)*scale,
                viewport.safeLeft+w-(932-r)*scale,viewport.safeTop+h-(421-b)*scale,rad*scale,false,false);
    }
    private void ellipse(int id,float x,float y,float rx,float ry,int w,int h) {
        x=viewport.safeLeft+x*scale;y=viewport.safeTop+h-(421-y)*scale;
        shapes[id]=new Shape(x-rx*scale,y-ry*scale,x+rx*scale,y+ry*scale,0,false,true);
    }
    private static Shape offset(Shape shape,float dx,float dy){
        return new Shape(shape.left+dx,shape.top+dy,shape.right+dx,shape.bottom+dy,
                shape.radius,shape.circle,shape.ellipse);
    }
    private static boolean overlaps(Shape a,Shape b){
        return a.left<b.right&&a.right>b.left&&a.top<b.bottom&&a.bottom>b.top;
    }
    private boolean inBounds(Shape s){
        boolean full=isFlatOutUp(true);
        float l=full?0:viewport.safeLeft,t=full?0:viewport.safeTop;
        float r=full?viewport.width:viewport.safeLeft+viewport.safeWidth;
        float b=full?viewport.height:viewport.safeTop+viewport.safeHeight;
        return s.left>=l&&s.top>=t&&s.right<=r&&s.bottom<=b;
    }
    private Shape exitShape(){
        Shape pause=raceShapes[PAUSE];
        if(!inGameMenu)return pause;
        float gap=4*scale, w=pause.right-pause.left, h=pause.bottom-pause.top;
        Shape[] candidates={offset(pause,0,h+gap),offset(pause,0,-h-gap),
                offset(pause,-w-gap,0),offset(pause,w+gap,0)};
        // Below is the normal placement. On a bottom edge, try the other
        // adjacent positions and avoid the gear and pad toggle where possible.
        Shape fallback=null;
        for(Shape candidate:candidates)if(inBounds(candidate)){
            if(fallback==null)fallback=candidate;
            if(!overlaps(candidate,raceShapes[EDITOR])&&!overlaps(candidate,raceShapes[TOGGLE]))return candidate;
        }
        if(fallback!=null)return fallback;
        // Extremely narrow viewports: retain a complete target within the viewport.
        float l=isFlatOutUp(true)?0:viewport.safeLeft,t=isFlatOutUp(true)?0:viewport.safeTop;
        float r=isFlatOutUp(true)?viewport.width:viewport.safeLeft+viewport.safeWidth;
        float b=isFlatOutUp(true)?viewport.height:viewport.safeTop+viewport.safeHeight;
        Shape candidate=candidates[0];
        float dx=Math.max(l-candidate.left,Math.min(0,r-candidate.right));
        float dy=Math.max(t-candidate.top,Math.min(0,b-candidate.bottom));
        return offset(candidate,dx,dy);
    }
    public Shape shape(int id){return shape(id,true);}
    public Shape shape(int id,boolean race){
        if(id==EXIT)return exitShape();
        Shape base=(usesDrivingGeometry(id,race)?raceShapes:menuShapes)[id];
        if(race||(id!=EDITOR&&id!=TOGGLE))return base;
        Shape exit=exitShape();
        if(!overlaps(base,exit))return base;
        // Keep the other fixed controls reachable when a custom Pause places
        // Exit over a frontend target. Prefer the established racing position.
        Shape other=id==EDITOR?menuShapes[TOGGLE]:shape(EDITOR,false);
        Shape driving=raceShapes[id];
        if(inBounds(driving)&&!overlaps(driving,exit)&&!overlaps(driving,other))return driving;
        float gap=4*scale, w=base.right-base.left, h=base.bottom-base.top;
        Shape[] candidates={offset(base,-w-gap,0),offset(base,w+gap,0),
                offset(base,0,h+gap),offset(base,0,-h-gap)};
        for(Shape candidate:candidates)
            if(inBounds(candidate)&&!overlaps(candidate,exit)&&!overlaps(candidate,other)
                    &&(!inGameMenu||!overlaps(candidate,raceShapes[PAUSE])))return candidate;
        // Search the viewport when the preferred slots are occupied by a
        // customized Pause. Keep the gear away from both reserved targets.
        float l=isFlatOutUp(true)?0:viewport.safeLeft,t=isFlatOutUp(true)?0:viewport.safeTop;
        float r=isFlatOutUp(true)?viewport.width:viewport.safeLeft+viewport.safeWidth;
        float b=isFlatOutUp(true)?viewport.height:viewport.safeTop+viewport.safeHeight;
        for(float y=t;y+h<=b;y+=Math.max(1,h+gap))
            for(float x=l;x+w<=r;x+=Math.max(1,w+gap)){
                Shape candidate=offset(base,x-base.left,y-base.top);
                if(!overlaps(candidate,exit)&&!overlaps(candidate,other)
                        &&(!inGameMenu||!overlaps(candidate,raceShapes[PAUSE])))return candidate;
            }
        return base;
    }
    public float controlScale(int id,boolean race){
        if(id==EXIT)return controlScale(PAUSE,true);
        boolean drivingGeometry=usesDrivingGeometry(id,race);
        return scale(drivingGeometry)*custom(drivingGeometry).size(drivingGeometry,id);
    }
    public float iconScale(int id,boolean race){
        if(id==EXIT)return iconScale(PAUSE,true);
        race=usesDrivingGeometry(id,race);
        float scale=scale(race);
        if(scale<=0||custom(race).shape(race,id)==ButtonShape.DEFAULT)return controlScale(id,race);
        Shape base=(race?raceBase:shapes)[id], customized=shape(id,race);
        float fit=Math.min((customized.right-customized.left)/(base.right-base.left),
                (customized.bottom-customized.top)/(base.bottom-base.top));
        if(customized.circle||customized.ellipse)fit*=0.8f;
        return scale*fit;
    }
    public static boolean visible(int id,boolean race){if(id<0||id>EDITOR||id==TOGGLE||id==RIVALS)return false;return id==EDITOR || (race ? id!=UP&&id!=DOWN : id==UP || id==DOWN || id==LEFT || id==RIGHT || id==GAS || id==BRAKE || id==PAUSE);}
    public static boolean editable(int id,boolean race){return id!=EDITOR&&visible(id,race);}
    public static boolean visible(int id,boolean race,boolean pauseVisible){return visible(id,race)&&(id!=PAUSE||pauseVisible);}
    public static boolean visible(int id,boolean race,boolean pauseVisible,boolean gamepad,boolean touchShown){
        if(id==EDITOR)return true;
        if(id==TOGGLE)return gamepad;
        return visible(id,race,pauseVisible)&&(!gamepad||touchShown||id==PAUSE);
    }
    public boolean isVisible(int id,boolean race,boolean pauseVisible,boolean gamepad,boolean touchShown){
        if(id==EDITOR)return true;
        if(id==TOGGLE)return gamepad;
        if(id==DELETE_PROFILE)return profileDelete&&!race&&!inGameMenu&&(!gamepad||touchShown);
        boolean available=isFlatOutUp(race)
                ? FlatOutUpControls.button(id)!=null&&(id!=PAUSE||pauseVisible)&&(!gamepad||touchShown||id==PAUSE)
                : visible(id,race,pauseVisible,gamepad,touchShown);
        boolean drivingGeometry=usesDrivingGeometry(id,race);
        return available&&!custom(drivingGeometry).isHidden(drivingGeometry,id);
    }
    public int hit(float x,float y,boolean race,boolean pauseVisible,boolean gamepad,boolean touchShown){
        if(scale(race)<=0)return -1;
        if(shape(EDITOR,race).contains(x,y))return EDITOR;
        if(gamepad&&shape(TOGGLE,race).contains(x,y))return TOGGLE;
        boolean menuFirst=inGameMenu&&!race;
        for(int i=COUNT-1;i>=0;i--){
            if(i==DELETE_PROFILE||(menuFirst&&i==PAUSE))continue;
            if(isVisible(i,race,pauseVisible,gamepad,touchShown)&&shape(i,race).contains(x,y))return i;
        }
        if(menuFirst&&isVisible(PAUSE,false,pauseVisible,gamepad,touchShown)&&shape(PAUSE,false).contains(x,y))return PAUSE;
        if(isVisible(DELETE_PROFILE,race,pauseVisible,gamepad,touchShown)
                && shape(DELETE_PROFILE,race).contains(x,y))return DELETE_PROFILE;
        return -1;
    }
    public int previewHit(float x,float y,boolean race,int selected,float selectionRadius){
        if(scale(race)<=0)return -1;
        ControlCustomization custom=custom(race);
        Shape selection=custom.editable(selected,race)?shape(selected,race):null;
        if(selection!=null&&selection.contains(x,y))return selected;
        int hidden=-1;
        for(int id=COUNT-1;id>=0;id--){
            if(!custom.editable(id,race)||!shape(id,race).contains(x,y))continue;
            if(!custom.isHidden(race,id))return id;
            if(hidden<0)hidden=id;
        }
        // Give a tiny selected control room to drag over unselected hidden controls.
        if(selection!=null&&Math.hypot(x-selection.cx(),y-selection.cy())<=selectionRadius)return selected;
        return hidden;
    }
    public int hit(float x,float y,boolean race){return hit(x,y,race,true);}
    public int hit(float x,float y,boolean race,boolean pauseVisible) {
        return hit(x,y,race,pauseVisible,false,true);
    }
    /** Android KeyEvent values, kept dependency-free for host-side state tests. */
    int keyFor(int id,boolean race){
        if(!isFlatOutUp(race))return key(id,race);
        FlatOutUpControls.Button button=FlatOutUpControls.button(id);
        return button==null?0:button.key;
    }
    String descriptionFor(int id,boolean race){return descriptionFor(id,race,isFlatOutUp(race));}
    static String descriptionFor(int id,boolean race,boolean flatOutUp){
        FlatOutUpControls.Button button=flatOutUp?FlatOutUpControls.button(id):null;
        return button!=null?button.label:description(id,race);
    }
    public static int key(int id,boolean race) {
        switch(id){case UP:return 19;case DOWN:return 20;case LEFT:return 21;case RIGHT:return 22;case GAS:return race?19:66;
            case BRAKE:return race?20:111;case HANDBRAKE:return 62;case NITRO:return 113;
            case RESET:return 46;case CAMERA:return 31;case PAUSE:return 111;
            case DELETE_PROFILE:return race?0:112;default:return 0;}
    }
    public static String description(int id,boolean race) {
        switch(id){case UP:return L.s(R.string.controls_layout_01);case DOWN:return L.s(R.string.controls_layout_02);case LEFT:return L.s(R.string.controls_layout_03);case RIGHT:return L.s(R.string.controls_layout_04);case GAS:return race?L.s(R.string.controls_layout_05):L.s(R.string.controls_layout_06);
            case BRAKE:return race?L.s(R.string.controls_layout_07):L.s(R.string.controls_layout_08);case HANDBRAKE:return L.s(R.string.controls_layout_09);
            case NITRO:return L.s(R.string.controls_layout_10);case RESET:return L.s(R.string.controls_layout_11);case CAMERA:return L.s(R.string.controls_layout_12);
            case PAUSE:return L.s(R.string.controls_layout_13);case TOGGLE:return L.s(R.string.controls_layout_14);
            case EXIT:return L.s(R.string.controls_layout_15);case EDITOR:return L.s(R.string.controls_layout_16);case DELETE_PROFILE:return L.s(R.string.controls_layout_17);
            default:return "";}
    }
}
