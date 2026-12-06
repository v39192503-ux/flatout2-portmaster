package flatout.com;

import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.view.Display;
import android.view.WindowManager;
import java.util.Locale;

/** Validated immutable choices. render is the effective numeric native backbuffer. */
final class LaunchSettings {
    static final String PREFS="launch-settings", KEY_RENDER="render_size", KEY_FPS="fps_cap",
            KEY_VIDEOS="videos_enabled", KEY_AF="anisotropy";
    static final String EXTRA_RENDER="flatout.com.render_size", EXTRA_FPS="flatout.com.fps_cap",
            EXTRA_AF="flatout.com.anisotropy", EXTRA_VIDEOS="flatout.com.videos_enabled";
    private static final String KEY_CHOICE="render_choice",KEY_WIDTH="custom_width",KEY_HEIGHT="custom_height",KEY_ASPECT="aspect";
    private static final String EXTRA_CHOICE="flatout.com.render_choice",EXTRA_WIDTH="flatout.com.custom_width",
            EXTRA_HEIGHT="flatout.com.custom_height",EXTRA_ASPECT="flatout.com.aspect",
            EXTRA_DEVICE_WIDTH="flatout.com.device_width",EXTRA_DEVICE_HEIGHT="flatout.com.device_height";
    static final int[] AF_LEVELS={1,2,4,8,16};
    private static final String[] FIXED_RENDERS={"640x480","720x480","960x540","1280x720","1600x720"};
    private static final String[] FIXED_LABELS={"640 × 480 (4:3)","720 × 480 (3:2)","960 × 540 (16:9)","1280 × 720 (16:9)","1600 × 720 (20:9)"};
    static final String[] ASPECTS={"Auto","4:3","5:4","16:9","16:10","20:9","21:9"};
    static String[] RENDERS,RENDER_LABELS;
    private static int deviceWidth,deviceHeight;
    static { rebuildChoices(null,null); }
    final String render, renderChoice, aspect;
    final int customWidth,customHeight,fps,anisotropy;
    final boolean videos;
    final boolean postProcessing;
    final String antialiasing;
    final int textureQuality,viewDistance,trackDetail;
    final boolean carReflections;
    final String graphicsPreset;
    private static final String KEY_TEXTURE="texture_quality", KEY_DISTANCE="view_distance", KEY_GRAPHICS_PRESET="graphics_preset", KEY_POST_PROCESSING="post_processing", KEY_TRACK_DETAIL="track_detail", KEY_CAR_REFLECTIONS="car_reflections";
    private static final String EXTRA_TEXTURE="flatout.com.texture_quality", EXTRA_DISTANCE="flatout.com.view_distance", EXTRA_GRAPHICS_PRESET="flatout.com.graphics_preset", EXTRA_POST_PROCESSING="flatout.com.post_processing", EXTRA_TRACK_DETAIL="flatout.com.track_detail", EXTRA_CAR_REFLECTIONS="flatout.com.car_reflections";
    static final String KEY_AA="antialiasing", EXTRA_AA="flatout.com.antialiasing";
    static final String[] AA_VALUES={"off","fxaa"}, AA_LABELS={"Выкл.","FXAA"};

    private static void rebuildChoices(String device,String label){
        int n=FIXED_RENDERS.length+1+(device==null?0:1);RENDERS=new String[n];RENDER_LABELS=new String[n];
        RENDERS[0]="custom";RENDER_LABELS[0]="Custom";
        System.arraycopy(FIXED_RENDERS,0,RENDERS,1,FIXED_RENDERS.length);System.arraycopy(FIXED_LABELS,0,RENDER_LABELS,1,FIXED_LABELS.length);
        if(device!=null){RENDERS[n-1]=device;RENDER_LABELS[n-1]=label;}
    }
    static void configureDevice(int width,int height){
        int w=Math.max(width,height),h=Math.min(width,height);if(!validDimensions(w,h))return;
        deviceWidth=w;deviceHeight=h;String numeric=w+"x"+h;
        for(String fixed:FIXED_RENDERS)if(fixed.equals(numeric)){rebuildChoices(null,null);return;}
        rebuildChoices(numeric,String.format(Locale.ROOT,"Экран устройства: %d × %d (≈%.1f:9)",w,h,9.0*w/h));
    }
    static void configureDevice(Context context){WindowManager manager=(WindowManager)context.getSystemService(Context.WINDOW_SERVICE);if(manager!=null){Display display=manager.getDefaultDisplay();if(display!=null){Display.Mode mode=display.getMode();configureDevice(mode.getPhysicalWidth(),mode.getPhysicalHeight());}}}
    static boolean validDimensions(int width,int height){return width>=320&&width<=4096&&height>=240&&height<=2160&&width>=height&&(long)width*height<=8388608;}
    private static boolean allowedChoice(String choice){for(String value:RENDERS)if(value.equals(choice))return true;return false;}
    private static boolean allowedAspect(String value){for(String a:ASPECTS)if(a.equals(value))return true;return false;}
    private static int safeFps(int fps){return fps==100?100:fps==60?60:30;}
    private static int safeAf(int candidate){for(int a:AF_LEVELS)if(a==candidate)return a;return 1;}
    private static int[] dimensions(String numeric){if(numeric==null||!numeric.matches("[0-9]{3,4}x[0-9]{3,4}"))throw new IllegalArgumentException("Неверный формат разрешения.");String[] p=numeric.split("x");return new int[]{Integer.parseInt(p[0]),Integer.parseInt(p[1])};}
    private static int gcd(int a,int b){while(b!=0){int r=a%b;a=b;b=r;}return a;}
    /** UI factory rejects invalid choices; it never silently launches fallback resolution. */
    static LaunchSettings selected(String choice,int customWidth,int customHeight,String aspect,int fps,int af,boolean videos){
        if(!allowedChoice(choice))throw new IllegalArgumentException("Выберите доступное разрешение.");
        if(!allowedAspect(aspect))throw new IllegalArgumentException("Выберите формат кадра.");
        if(!validDimensions(customWidth,customHeight))throw new IllegalArgumentException("Своё разрешение: ширина 320–4096, высота 240–2160, горизонтальный кадр, до 8 Мп.");
        int[] bounds="custom".equals(choice)?new int[]{customWidth,customHeight}:dimensions(choice);
        if(!validDimensions(bounds[0],bounds[1]))throw new IllegalArgumentException("Разрешение выходит за допустимые границы.");
        int w=bounds[0],h=bounds[1];
        if(!"Auto".equals(aspect)){String[] parts=aspect.split(":");int n=Integer.parseInt(parts[0]),d=Integer.parseInt(parts[1]),g=gcd(n,d);n/=g;d/=g;int k=Math.min(w/n,h/d);w=k*n;h=k*d;}
        if(!validDimensions(w,h))throw new IllegalArgumentException("Выбранный формат даёт слишком маленький кадр. Увеличьте разрешение.");
        return new LaunchSettings(w+"x"+h,choice,customWidth,customHeight,aspect,safeFps(fps),safeAf(af),videos);
    }
    static LaunchSettings fromDraft(String choice,String width,String height,String aspect,int fps,int af,boolean videos,LaunchSettings previous){
        width=width==null?"":width.trim();height=height==null?"":height.trim();
        int w=-1,h=-1;
        if(width.matches("[0-9]{3,4}")&&height.matches("[0-9]{3,4}")){w=Integer.parseInt(width);h=Integer.parseInt(height);}
        if(!validDimensions(w,h)){
            if("custom".equals(choice))throw new IllegalArgumentException("Введите ширину 320–4096 и высоту 240–2160: горизонтальный кадр, до 8 Мп.");
            LaunchSettings saved=previous==null?defaults():previous;w=saved.customWidth;h=saved.customHeight;
        }
        return selected(choice,w,h,aspect,fps,af,videos);
    }
    private LaunchSettings(String render,String choice,int width,int height,String aspect,int fps,int af,boolean videos){this.render=render;renderChoice=choice;customWidth=width;customHeight=height;this.aspect=aspect;this.fps=fps;anisotropy=af;this.videos=videos;antialiasing="off";textureQuality=-1;viewDistance=-1;graphicsPreset=null;postProcessing=false;trackDetail=-1;carReflections=true;}
    LaunchSettings(String render,int fps){this(render,fps,1,true);}
    LaunchSettings(String candidate,int fps,int af,boolean videos){
        String choice=allowedChoice(candidate)&&!"custom".equals(candidate)?candidate:"640x480";
        render=choice;renderChoice=choice;customWidth=1600;customHeight=700;aspect="Auto";this.fps=safeFps(fps);anisotropy=safeAf(af);this.videos=videos;antialiasing="off";textureQuality=-1;viewDistance=-1;graphicsPreset=null;postProcessing=false;trackDetail=-1;carReflections=true;
    }
    private LaunchSettings(LaunchSettings value,int[] graphics,String preset){
        GraphicsSettings.Selection checked=new GraphicsSettings.Selection(graphics,preset);
        render=value.render;renderChoice=value.renderChoice;customWidth=value.customWidth;customHeight=value.customHeight;aspect=value.aspect;fps=value.fps;anisotropy=checked.value(1);videos=value.videos;
        antialiasing=checked.value(0)==1?"fxaa":"off";textureQuality=checked.value(2);viewDistance=checked.value(3);graphicsPreset=checked.preset().name();postProcessing=checked.value(4)==1;trackDetail=checked.value(5);carReflections=checked.value(6)==1;
    }
    LaunchSettings withGraphics(int[] graphics,String preset){return new LaunchSettings(this,graphics,preset);}
    LaunchSettings withAntialiasing(String aa){if(!"off".equals(aa)&&!"fxaa".equals(aa))throw new IllegalArgumentException("Выберите доступное сглаживание.");return withGraphics(new int[]{"fxaa".equals(aa)?1:0,anisotropy,textureQuality,viewDistance,postProcessing?1:0,trackDetail,carReflections?1:0},graphicsPreset);}
    int[] graphicsValues(){return new int[]{aaIndex(),anisotropy,textureQuality,viewDistance,postProcessing?1:0,trackDetail,carReflections?1:0};}
    int aaIndex(){return "fxaa".equals(antialiasing)?1:0;}
    private static int[] readGraphics(String aa,int af,int texture,int distance,boolean effects,
                                      int trackDetail,boolean carReflections,boolean hasNewOptions){
        int[] values={"fxaa".equals(aa)?1:0,af,texture,distance,effects?1:0,trackDetail,carReflections?1:0};
        return hasNewOptions?values:java.util.Arrays.copyOf(values,5);
    }
    static LaunchSettings defaults(){return selected("1600x720",1600,700,"20:9",60,1,true);}
    static LaunchSettings load(Context context){
        configureDevice(context);SharedPreferences prefs=context.getSharedPreferences(PREFS,Context.MODE_PRIVATE);
        try{
            String legacy=prefs.getString(KEY_RENDER,null),choice=prefs.getString(KEY_CHOICE,legacy);
            boolean fresh=choice==null;LaunchSettings baseline=defaults();
            LaunchSettings value=selected(fresh?baseline.renderChoice:choice,prefs.getInt(KEY_WIDTH,1600),prefs.getInt(KEY_HEIGHT,700),prefs.getString(KEY_ASPECT,fresh?baseline.aspect:"Auto"),prefs.getInt(KEY_FPS,baseline.fps),prefs.getInt(KEY_AF,1),prefs.getBoolean(KEY_VIDEOS,true));
            int[] graphics=readGraphics(prefs.getString(KEY_AA,"off"),value.anisotropy,prefs.getInt(KEY_TEXTURE,-1),
                    prefs.getInt(KEY_DISTANCE,-1),prefs.getBoolean(KEY_POST_PROCESSING,false),prefs.getInt(KEY_TRACK_DETAIL,-1),
                    prefs.getBoolean(KEY_CAR_REFLECTIONS,true),prefs.contains(KEY_TRACK_DETAIL)||prefs.contains(KEY_CAR_REFLECTIONS));
            return value.withGraphics(graphics,prefs.getString(KEY_GRAPHICS_PRESET,null));
        }
        catch(ClassCastException|IllegalArgumentException error){GameData.log(context,"Invalid launch preferences; using safe defaults");return defaults();}
    }
    boolean save(Context context){return context.getSharedPreferences(PREFS,Context.MODE_PRIVATE).edit().putString(KEY_RENDER,render).putString(KEY_CHOICE,renderChoice).putInt(KEY_WIDTH,customWidth).putInt(KEY_HEIGHT,customHeight).putString(KEY_ASPECT,aspect).putInt(KEY_FPS,fps).putInt(KEY_AF,anisotropy).putBoolean(KEY_VIDEOS,videos).putString(KEY_AA,antialiasing).putInt(KEY_TEXTURE,textureQuality).putInt(KEY_DISTANCE,viewDistance).putString(KEY_GRAPHICS_PRESET,graphicsPreset).putBoolean(KEY_POST_PROCESSING,postProcessing).putInt(KEY_TRACK_DETAIL,trackDetail).putBoolean(KEY_CAR_REFLECTIONS,carReflections).commit();}
    Intent putInto(Intent intent){return intent.putExtra(EXTRA_DEVICE_WIDTH,deviceWidth).putExtra(EXTRA_DEVICE_HEIGHT,deviceHeight).putExtra(EXTRA_RENDER,render).putExtra(EXTRA_CHOICE,renderChoice).putExtra(EXTRA_WIDTH,customWidth).putExtra(EXTRA_HEIGHT,customHeight).putExtra(EXTRA_ASPECT,aspect).putExtra(EXTRA_FPS,fps).putExtra(EXTRA_AF,anisotropy).putExtra(EXTRA_VIDEOS,videos).putExtra(EXTRA_AA,antialiasing).putExtra(EXTRA_TEXTURE,textureQuality).putExtra(EXTRA_DISTANCE,viewDistance).putExtra(EXTRA_GRAPHICS_PRESET,graphicsPreset).putExtra(EXTRA_POST_PROCESSING,postProcessing).putExtra(EXTRA_TRACK_DETAIL,trackDetail).putExtra(EXTRA_CAR_REFLECTIONS,carReflections);}
    static LaunchSettings fromIntent(Intent intent){
        if(intent==null)return defaults();configureDevice(intent.getIntExtra(EXTRA_DEVICE_WIDTH,0),intent.getIntExtra(EXTRA_DEVICE_HEIGHT,0));
        try{String choice=intent.getStringExtra(EXTRA_CHOICE);if(choice==null){
                String legacy=intent.getStringExtra(EXTRA_RENDER);
                if(legacy==null||!allowedChoice(legacy)||"custom".equals(legacy))return defaults();
                return new LaunchSettings(legacy,intent.getIntExtra(EXTRA_FPS,60),intent.getIntExtra(EXTRA_AF,1),intent.getBooleanExtra(EXTRA_VIDEOS,true));
            }
            LaunchSettings value=selected(choice,intent.getIntExtra(EXTRA_WIDTH,1600),intent.getIntExtra(EXTRA_HEIGHT,700),intent.getStringExtra(EXTRA_ASPECT),intent.getIntExtra(EXTRA_FPS,60),intent.getIntExtra(EXTRA_AF,1),intent.getBooleanExtra(EXTRA_VIDEOS,true));
            if(!value.render.equals(intent.getStringExtra(EXTRA_RENDER)))return defaults();
            int[] graphics=readGraphics(intent.getStringExtra(EXTRA_AA),value.anisotropy,intent.getIntExtra(EXTRA_TEXTURE,-1),
                    intent.getIntExtra(EXTRA_DISTANCE,-1),intent.getBooleanExtra(EXTRA_POST_PROCESSING,false),intent.getIntExtra(EXTRA_TRACK_DETAIL,-1),
                    intent.getBooleanExtra(EXTRA_CAR_REFLECTIONS,true),intent.hasExtra(EXTRA_TRACK_DETAIL)||intent.hasExtra(EXTRA_CAR_REFLECTIONS));
            return value.withGraphics(graphics,intent.getStringExtra(EXTRA_GRAPHICS_PRESET));
        }catch(ClassCastException|IllegalArgumentException error){return defaults();}
    }
    int renderIndex(){for(int i=0;i<RENDERS.length;i++)if(RENDERS[i].equals(renderChoice))return i;return 1;}
    int aspectIndex(){for(int i=0;i<ASPECTS.length;i++)if(ASPECTS[i].equals(aspect))return i;return 0;}
    int afIndex(){for(int i=0;i<AF_LEVELS.length;i++)if(AF_LEVELS[i]==anisotropy)return i;return 0;}
    String summary(){return render+", "+fps+" FPS, AF="+anisotropy+", videos="+(videos?1:0)+", aspect="+aspect+", AA="+antialiasing;}
    String[] arguments(String game,String logs){java.util.ArrayList<String> args=new java.util.ArrayList<>(java.util.Arrays.asList(game,"--log-dir",logs,"--render",render,"--cap"+fps,"--videos="+(videos?1:0),"--af",Integer.toString(anisotropy),"--aa",antialiasing));if(textureQuality>=0){args.add("--texture-quality");args.add(Integer.toString(textureQuality));}if(viewDistance>=0){args.add("--view-distance");args.add(Integer.toString(viewDistance));}if(trackDetail>=0){args.add("--track-detail");args.add(Integer.toString(trackDetail));}if(!carReflections){args.add("--car-reflections");args.add("0");}return args.toArray(new String[0]);}
}
