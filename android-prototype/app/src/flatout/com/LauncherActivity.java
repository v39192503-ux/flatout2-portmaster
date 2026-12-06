package flatout.com;

import android.app.*;
import android.os.*;
import android.content.*;
import android.database.Cursor;
import android.net.Uri;
import android.provider.DocumentsContract;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.ColorDrawable;
import android.graphics.drawable.RippleDrawable;
import android.graphics.drawable.StateListDrawable;
import android.graphics.drawable.Drawable;
import android.view.*;
import android.widget.*;
import java.io.*;
import java.util.*;
import java.util.concurrent.atomic.AtomicBoolean;

/** Loading-art settings screen. The importer below remains separate from presentation. */
public final class LauncherActivity extends Activity {
    private TextView status,folderField; private Button play,cancel; private ProgressBar progress;
    private Spinner resolution,fps,aspect;
    private GraphicsSettings.Selection graphics, graphicsDraft;
    private Spinner[] graphicsControls;
    private SeekBar distanceSlider;
    private TextView distanceValue;
    private Button distanceGame;
    private AlertDialog graphicsDialog;
    private final EnumMap<GraphicsSettings.Preset,Button> presetButtons=new EnumMap<>(GraphicsSettings.Preset.class);
    private final EnumMap<GraphicsSettings.Preset,TextView> presetChecks=new EnumMap<>(GraphicsSettings.Preset.class);
    private CpuSettings.Selection cpuSelection;
    private EditText customWidth,customHeight; private LinearLayout customFields;
    private AlertDialog folderDialog;
    private boolean validating,pickerPending,bundleAvailable,launching;
    private FrameLayout preparation;
    private View settingsPanel,saveButtonView;
    private TextView unpackStatus;
    private ProgressBar unpackProgress;
    private Button unpackCancel,unpackRetry;
    private static volatile BundleWorker bundleWorker;
    private String notice, gameSession;
    private static volatile Worker worker;
    private static java.lang.ref.WeakReference<LauncherActivity> screen = new java.lang.ref.WeakReference<>(null);
    private static final int PICK = 10, GAME = 12, SAVE_PICK = 13;
    private String saveMode;
    private static volatile boolean saveBusy;
    private static boolean saveListing;
    private static volatile String saveResult;
    private static volatile AtomicBoolean saveCancel;
    private int dp(float n){return Math.round(n*getResources().getDisplayMetrics().density);}
    private TextView label(String text,int size){TextView v=new TextView(this);v.setText(text);v.setTextColor(Color.WHITE);v.setTextSize(size);return v;}
    private GradientDrawable outline(int background){GradientDrawable d=new GradientDrawable();d.setColor(background);d.setCornerRadius(dp(12));d.setStroke(dp(1),0xFFAAAAAA);return d;}
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);screen=new java.lang.ref.WeakReference<>(this);
        pickerPending=state!=null&&state.getBoolean("picker_pending");
        gameSession=state==null?null:state.getString(GameExitRequest.SESSION);
        launching=gameSession!=null;
        if(state!=null){notice=state.getString("notice");saveMode=state.getString("save_mode");}
        getWindow().setStatusBarColor(Color.BLACK);getWindow().setNavigationBarColor(Color.BLACK);
        FrameLayout root=new FrameLayout(this);root.setBackgroundColor(Color.BLACK);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_FULLSCREEN);
        getWindow().getAttributes().layoutInDisplayCutoutMode=WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_FULLSCREEN|View.SYSTEM_UI_FLAG_HIDE_NAVIGATION|View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY|View.SYSTEM_UI_FLAG_LAYOUT_STABLE|View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN|View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        ImageView artwork=new ImageView(this);
        try(InputStream input=getAssets().open("loading-background.png")){artwork.setImageDrawable(android.graphics.drawable.Drawable.createFromStream(input,"loading-background"));}catch(IOException error){GameData.log(this,"Loading background unavailable: "+error.getMessage());}
        artwork.setScaleType(ImageView.ScaleType.FIT_XY);root.addView(artwork,new FrameLayout.LayoutParams(-1,-1));
        try{bundleAvailable=BundledGame.inspect(this)!=null;}catch(Exception error){bundleAvailable=true;notice="Не удалось прочитать комплект игры: "+error.getMessage();}

        root.setOnApplyWindowInsetsListener((view,insets)->{
            if(settingsPanel!=null)settingsPanel.setPadding(insets.getSystemWindowInsetLeft(),insets.getSystemWindowInsetTop(),insets.getSystemWindowInsetRight(),insets.getSystemWindowInsetBottom());
            if(preparation!=null)preparation.setPadding(insets.getSystemWindowInsetLeft(),insets.getSystemWindowInsetTop(),insets.getSystemWindowInsetRight(),insets.getSystemWindowInsetBottom());
            if(saveButtonView!=null){FrameLayout.LayoutParams p=(FrameLayout.LayoutParams)saveButtonView.getLayoutParams();p.topMargin=dp(14)+insets.getSystemWindowInsetTop();p.rightMargin=dp(16)+insets.getSystemWindowInsetRight();saveButtonView.setLayoutParams(p);}
            return insets;
        });
        LinearLayout content=new LinearLayout(this);content.setOrientation(LinearLayout.VERTICAL);content.setPadding(dp(20),dp(14),dp(20),dp(90));content.setBackgroundColor(0xBB080808);
        LinearLayout saveButton=new LinearLayout(this);saveButton.setOrientation(LinearLayout.HORIZONTAL);saveButton.setGravity(Gravity.CENTER_VERTICAL);saveButton.setPadding(dp(12),0,dp(12),0);saveButton.setBackground(ripple(outline(Color.BLACK)));saveButton.setContentDescription("Папка сохранений");saveButton.setClickable(true);saveButton.setFocusable(true);saveButton.setOnClickListener(v->showSaves());
        TextView saveLabel=label("Папка сохранений",15);saveButton.addView(saveLabel);ImageView saveIcon=new ImageView(this);saveIcon.setImageDrawable(new FolderIconDrawable());LinearLayout.LayoutParams iconParams=new LinearLayout.LayoutParams(dp(24),dp(24));iconParams.leftMargin=dp(8);saveButton.addView(saveIcon,iconParams);saveButtonView=saveButton;
        LinearLayout heading=new LinearLayout(this);heading.setGravity(Gravity.CENTER_VERTICAL);
        TextView title=label("FlatOut 2",26);heading.addView(title,new LinearLayout.LayoutParams(0,-2,1));
        ImageButton folder=new ImageButton(this);folder.setImageDrawable(new FolderIconDrawable());folder.setBackground(outline(Color.BLACK));folder.setPadding(dp(12),dp(12),dp(12),dp(12));folder.setContentDescription("Папка игры / продолжить импорт");folder.setOnClickListener(v->showFolderDialog());if(!bundleAvailable)heading.addView(folder,new LinearLayout.LayoutParams(dp(48),dp(48)));content.addView(heading);
        TextView subtitle=label("Настройки",18);subtitle.setPadding(0,dp(14),0,dp(14));content.addView(subtitle);
        LaunchSettings current=LaunchSettings.load(this);
        int[] savedGraphics=state==null?null:state.getIntArray("graphics_values");
        try{graphics=new GraphicsSettings.Selection(savedGraphics==null?current.graphicsValues():savedGraphics,state==null?current.graphicsPreset:state.getString("graphics_preset"));}catch(IllegalArgumentException error){graphics=new GraphicsSettings.Selection(current.graphicsValues(),current.graphicsPreset);}
        resolution=setting(content,"Разрешение рендеринга",LaunchSettings.RENDER_LABELS,current.renderIndex());
        customFields=new LinearLayout(this);customFields.setOrientation(LinearLayout.VERTICAL);
        TextView dimensionsLabel=label("Ширина × высота, пиксели",13);dimensionsLabel.setPadding(0,dp(8),0,dp(4));customFields.addView(dimensionsLabel);
        LinearLayout numbers=new LinearLayout(this);numbers.setGravity(Gravity.CENTER_VERTICAL);
        customWidth=numericField("Ширина",current.customWidth);customHeight=numericField("Высота",current.customHeight);
        numbers.addView(customWidth,new LinearLayout.LayoutParams(0,dp(52),1));TextView times=label(" × ",20);numbers.addView(times);numbers.addView(customHeight,new LinearLayout.LayoutParams(0,dp(52),1));customFields.addView(numbers);content.addView(customFields);
        customFields.setVisibility(resolution.getSelectedItemPosition()==0?View.VISIBLE:View.GONE);
        resolution.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener(){public void onNothingSelected(AdapterView<?> p){}public void onItemSelected(AdapterView<?> p,View v,int position,long id){customFields.setVisibility(position==0?View.VISIBLE:View.GONE);}});
        aspect=setting(content,"Формат кадра",LaunchSettings.ASPECTS,current.aspectIndex());
        fps=setting(content,"Ограничение частоты кадров",new String[]{"30 FPS","60 FPS","100 FPS"},current.fps==100?2:current.fps==60?1:0);
        Button graphicsButton=action("Настройки графики",v->showGraphics(graphics.values(),graphics.preset().name()));graphicsButton.setBackground(ripple(outline(Color.BLACK)));content.addView(graphicsButton,new LinearLayout.LayoutParams(-1,dp(50)));
        cpuSelection=CpuSettings.addTo(this,content);
        TextView help=label("Меньшее разрешение снижает нагрузку. Формат кадра вписывает точное соотношение в выбранное разрешение без растяжения. Auto сохраняет размеры.",13);help.setTextColor(0xFFAAAAAA);help.setPadding(0,dp(8),0,dp(8));content.addView(help);
        if(state!=null){customWidth.setText(state.getString("custom_width",Integer.toString(current.customWidth)));customHeight.setText(state.getString("custom_height",Integer.toString(current.customHeight)));aspect.setSelection(Math.max(0,Math.min(LaunchSettings.ASPECTS.length-1,state.getInt("aspect",current.aspectIndex()))));resolution.setSelection(Math.max(0,Math.min(LaunchSettings.RENDERS.length-1,state.getInt("render",current.renderIndex()))));fps.setSelection(Math.max(0,Math.min(2,state.getInt("fps",current.fps==100?2:current.fps==60?1:0))));}
        status=label("",14);status.setPadding(0,dp(12),0,dp(8));status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);content.addView(status);
        progress=new ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal);progress.setMax(1000);content.addView(progress);
        cancel=action("Отменить копирование",v->{Worker w=worker;if(w!=null&&w.running){w.cancel.set(true);show("Останавливаем копирование…",w.permille);}});content.addView(cancel);
        ScrollView scroll=new ScrollView(this);scroll.setFillViewport(true);scroll.addView(content);FrameLayout.LayoutParams settingsParams=new FrameLayout.LayoutParams(Math.max(dp(320),getResources().getDisplayMetrics().widthPixels*52/100),-1,Gravity.LEFT);root.addView(scroll,settingsParams);settingsPanel=scroll;FrameLayout.LayoutParams saveButtonParams=new FrameLayout.LayoutParams(-2,dp(48),Gravity.TOP|Gravity.RIGHT);saveButtonParams.setMargins(0,dp(14),dp(16),0);root.addView(saveButton,saveButtonParams);
        play=action("Играть",v->saveAndPlay());play.setTextSize(20);play.setBackground(outline(Color.BLACK));
        FrameLayout.LayoutParams playParams=new FrameLayout.LayoutParams(dp(160),dp(60),Gravity.BOTTOM|Gravity.RIGHT);playParams.setMargins(0,0,dp(16),dp(16));root.addView(play,playParams);
        preparation=new FrameLayout(this);preparation.setBackgroundColor(0x22000000);
        LinearLayout unpackBox=new LinearLayout(this);unpackBox.setOrientation(LinearLayout.VERTICAL);unpackBox.setPadding(dp(32),dp(16),dp(32),dp(20));unpackBox.setBackgroundColor(0xBB080808);
        unpackStatus=label("Подготовка игры…",18);unpackStatus.setTextColor(0xFFFFD23C);unpackStatus.setGravity(Gravity.CENTER);unpackBox.addView(unpackStatus);
        unpackProgress=new ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal);unpackProgress.setMax(1000);unpackProgress.setProgressTintList(android.content.res.ColorStateList.valueOf(0xFFFFAF16));unpackBox.addView(unpackProgress);
        LinearLayout unpackActions=new LinearLayout(this);unpackActions.setGravity(Gravity.CENTER);
        unpackCancel=action("Отменить",v->{BundleWorker work=bundleWorker;if(work!=null)work.cancel.set(true);});unpackActions.addView(unpackCancel);
        unpackRetry=action("Продолжить распаковку",v->startBundlePreparation());unpackActions.addView(unpackRetry);unpackBox.addView(unpackActions);
        FrameLayout.LayoutParams unpackParams=new FrameLayout.LayoutParams(-1,-2,Gravity.BOTTOM);unpackParams.setMargins(dp(48),0,dp(48),dp(32));preparation.addView(unpackBox,unpackParams);root.addView(preparation,new FrameLayout.LayoutParams(-1,-1));
        setContentView(root);root.requestApplyInsets();refresh();
        if(state!=null&&state.getBoolean("graphics_open",false)){int[] edit=state.getIntArray("graphics_edit");if(edit!=null)try{showGraphics(edit,state.getString("graphics_edit_preset"));}catch(IllegalArgumentException ignored){}}
        if(bundleAvailable&&!GameData.game(this).exists()&&bundleWorker==null&&notice==null)root.post(()->startBundlePreparation());
        if(!bundleAvailable&&!GameData.game(this).exists()&&!pickerPending&&(worker==null||!worker.running))root.post(()->{if(!isFinishing()&&!isDestroyed())showFolderDialog();});
    }
    private EditText numericField(String name,int value){EditText field=new EditText(this);field.setText(Integer.toString(value));field.setTextColor(Color.WHITE);field.setSingleLine(true);field.setInputType(android.text.InputType.TYPE_CLASS_NUMBER);field.setContentDescription(name+" своего разрешения, пиксели");field.setHint(name);field.setHintTextColor(0xFF999999);field.setPadding(dp(12),0,dp(12),0);field.setBackground(outline(Color.BLACK));return field;}
    private Button action(String text,View.OnClickListener click){Button b=new Button(this);b.setText(text);b.setTextColor(Color.WHITE);b.setBackgroundColor(Color.TRANSPARENT);b.setAllCaps(false);b.setMinHeight(dp(48));b.setOnClickListener(click);return b;}
    private Spinner setting(LinearLayout parent,String title,String[] choices,int selected){
        return setting(parent,title,choices,selected,false);
    }
    private Spinner setting(LinearLayout parent,String title,String[] choices,int selected,boolean feedback){
        TextView name=label(title,14);
        name.setTextColor(0xFFBBBBBB);
        name.setPadding(0,dp(10),0,dp(2));
        parent.addView(name);
        Spinner spinner=new Spinner(this,Spinner.MODE_DROPDOWN);
        spinner.setContentDescription(title);
        ArrayAdapter<String> adapter=new ArrayAdapter<String>(this,android.R.layout.simple_spinner_item,choices){
            private TextView style(View view){
                TextView text=(TextView)view;
                text.setTextColor(Color.WHITE);
                text.setTextSize(17);
                text.setGravity(Gravity.CENTER_VERTICAL);
                text.setMinHeight(dp(52));
                text.setPadding(dp(12),0,dp(12),0);
                text.setBackgroundColor(Color.TRANSPARENT);
                return text;
            }
            @Override public View getView(int position,View view,ViewGroup group){
                return style(super.getView(position,view,group));
            }
            @Override public View getDropDownView(int position,View view,ViewGroup group){
                TextView text=style(super.getDropDownView(position,view,group));
                if(feedback){
                    boolean current=position==spinner.getSelectedItemPosition();
                    text.setTextColor(current?0xFFFFE32B:Color.WHITE);
                    text.setBackground(ripple(new ColorDrawable(current?0xFF27210B:Color.BLACK)));
                }
                return text;
            }
        };
        adapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        spinner.setAdapter(adapter);
        spinner.setSelection(selected);
        spinner.setBackground(feedback?ripple(outline(Color.BLACK)):outline(Color.BLACK));
        spinner.setPopupBackgroundDrawable(outline(Color.BLACK));
        spinner.setDropDownHorizontalOffset(0);
        spinner.addOnLayoutChangeListener((v,l,t,r,b,ol,ot,or,ob)->{if(r>l)spinner.setDropDownWidth(r-l);});
        parent.addView(spinner,new LinearLayout.LayoutParams(-1,dp(52)));
        return spinner;
    }
    @Override protected void onSaveInstanceState(Bundle state){super.onSaveInstanceState(state);state.putBoolean("picker_pending",pickerPending);state.putString(GameExitRequest.SESSION,gameSession);state.putString("save_mode",saveMode);state.putString("notice",notice);state.putInt("render",resolution.getSelectedItemPosition());state.putInt("fps",fps.getSelectedItemPosition());state.putString("custom_width",customWidth.getText().toString());state.putString("custom_height",customHeight.getText().toString());state.putInt("aspect",aspect.getSelectedItemPosition());state.putIntArray("graphics_values",graphics.values());state.putString("graphics_preset",graphics.preset().name());if(graphicsDialog!=null&&graphicsDialog.isShowing()){readGraphicsControls();state.putBoolean("graphics_open",true);state.putIntArray("graphics_edit",graphicsDraft.values());state.putString("graphics_edit_preset",graphicsDraft.preset().name());}}
    private Drawable ripple(Drawable base){return new RippleDrawable(android.content.res.ColorStateList.valueOf(0xFFFFAF16),base,null);}
    private Drawable presetBackground(){GradientDrawable selected=outline(0xFF27210B);selected.setStroke(dp(1),0xFFFFE32B);StateListDrawable states=new StateListDrawable();states.addState(new int[]{android.R.attr.state_selected},selected);states.addState(new int[0],outline(Color.BLACK));return ripple(states);}
    private void showSelectedPreset(){
        for(GraphicsSettings.Preset p:GraphicsSettings.Preset.values()){
            boolean selected=graphicsDraft.preset()==p;
            presetButtons.get(p).setSelected(selected);
            presetChecks.get(p).setVisibility(selected?View.VISIBLE:View.INVISIBLE);
        }
    }
    private void updateDistanceControls(){
        int value=graphicsDraft.value(3);
        distanceValue.setText(value<0?"По игре":Integer.toString(value));
        distanceGame.setSelected(value<0);
        distanceGame.setTextColor(value<0?0xFFFFE32B:Color.WHITE);
        // Keep a usable handle when the game controls this setting.
        distanceSlider.setProgress(value<0?100:value);
    }
    private void readGraphicsControls(){
        for(int i=0;i<graphicsControls.length;i++){
            if(graphicsControls[i]==null)continue;
            int pos=graphicsControls[i].getSelectedItemPosition();
            if(pos>=0)graphicsDraft.edit(i,GraphicsSettings.value(i,pos));
        }
    }
    private void chooseGraphicsPreset(GraphicsSettings.Preset p){
        if(p==GraphicsSettings.Preset.CUSTOM)readGraphicsControls();
        graphicsDraft.choose(p);
        for(int i=0;i<graphicsControls.length;i++){
            if(graphicsControls[i]!=null)graphicsControls[i].setSelection(GraphicsSettings.position(i,graphicsDraft.value(i)));
        }
        updateDistanceControls();
        showSelectedPreset();
    }
    private void addDistanceControl(LinearLayout box,GraphicsSettings.Selection draft){
        TextView name=label(GraphicsSettings.TITLES[3],14);
        name.setTextColor(0xFFBBBBBB);
        name.setPadding(0,dp(10),0,dp(2));
        box.addView(name);
        LinearLayout row=new LinearLayout(this);
        row.setGravity(Gravity.CENTER_VERTICAL);
        distanceSlider=new SeekBar(this);
        distanceSlider.setMax(100);
        distanceSlider.setContentDescription(GraphicsSettings.TITLES[3]);
        distanceSlider.setProgressTintList(android.content.res.ColorStateList.valueOf(0xFFFFAF16));
        distanceSlider.setThumbTintList(android.content.res.ColorStateList.valueOf(0xFFFFD23C));
        row.addView(distanceSlider,new LinearLayout.LayoutParams(0,dp(52),1));
        distanceValue=label("",16);
        distanceValue.setGravity(Gravity.CENTER);
        row.addView(distanceValue,new LinearLayout.LayoutParams(dp(70),dp(52)));
        box.addView(row);
        distanceGame=action("По игре",v->{
            if(graphicsDraft==draft&&draft.edit(3,-1)){
                updateDistanceControls();
                showSelectedPreset();
            }
        });
        distanceGame.setBackground(presetBackground());
        box.addView(distanceGame,new LinearLayout.LayoutParams(-1,dp(48)));
        distanceSlider.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){
            private void edit(int value){
                if(graphicsDraft==draft&&draft.edit(3,value)){
                    updateDistanceControls();
                    showSelectedPreset();
                }
            }
            public void onProgressChanged(SeekBar bar,int progress,boolean fromUser){if(fromUser)edit(progress);}
            public void onStartTrackingTouch(SeekBar bar){if(draft.value(3)<0)edit(bar.getProgress());}
            public void onStopTrackingTouch(SeekBar bar){}
        });
        updateDistanceControls();
    }
    private void addGraphicsControl(LinearLayout box,GraphicsSettings.Selection draft,int option){
        Spinner control=setting(box,GraphicsSettings.TITLES[option],GraphicsSettings.LABELS[option],GraphicsSettings.position(option,draft.value(option)),true);
        graphicsControls[option]=control;
        control.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener(){
            public void onNothingSelected(AdapterView<?> parent){}
            public void onItemSelected(AdapterView<?> parent,View view,int pos,long id){
                if(graphicsDraft==draft&&pos==control.getSelectedItemPosition()&&draft.edit(option,GraphicsSettings.value(option,pos)))showSelectedPreset();
            }
        });
    }
    private void showGraphics(int[] initial,String presetName){
        GraphicsSettings.Selection draft=new GraphicsSettings.Selection(initial,presetName);
        graphicsDraft=draft;
        LinearLayout panel=new LinearLayout(this);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setBackgroundColor(Color.BLACK);
        LinearLayout box=new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(18),dp(8),dp(18),dp(12));
        box.addView(label("Настройки графики",21));
        for(GraphicsSettings.Preset p:GraphicsSettings.Preset.values()){
            FrameLayout row=new FrameLayout(this);
            Button button=action(p.title,v->chooseGraphicsPreset(p));
            button.setPadding(dp(38),0,dp(38),0);
            button.setBackground(presetBackground());
            row.addView(button,new FrameLayout.LayoutParams(-1,-1));
            TextView check=label("✓",20);
            check.setTextColor(0xFFFFE32B);
            check.setGravity(Gravity.CENTER);
            check.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
            row.addView(check,new FrameLayout.LayoutParams(dp(38),-1,Gravity.RIGHT));
            presetButtons.put(p,button);
            presetChecks.put(p,check);
            LinearLayout.LayoutParams size=new LinearLayout.LayoutParams(-1,dp(48));
            size.topMargin=dp(4);
            box.addView(row,size);
        }
        graphicsControls=new Spinner[7];
        for(int i=0;i<3;i++)addGraphicsControl(box,draft,i);
        addDistanceControl(box,draft);
        addGraphicsControl(box,draft,4);
        addGraphicsControl(box,draft,5);
        addGraphicsControl(box,draft,6);
        TextView help=label("FXAA сглаживает готовый кадр, включая игровые надписи. AF повышает чёткость текстур под углом; доступный уровень зависит от GPU.",13);
        help.setTextColor(0xFFAAAAAA);
        help.setPadding(0,dp(12),0,0);
        box.addView(help);
        showSelectedPreset();
        ScrollView scroll=new ScrollView(this);
        scroll.addView(box);
        panel.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        AlertDialog dialog=new AlertDialog.Builder(this).setView(panel).create();
        LinearLayout footer=new LinearLayout(this);
        footer.setBackgroundColor(Color.BLACK);
        footer.setPadding(dp(18),dp(8),dp(18),dp(8));
        Button cancel=action("Отмена",v->dialog.dismiss());
        Button apply=action("Применить",v->{
            readGraphicsControls();
            graphics=new GraphicsSettings.Selection(draft.values(),draft.preset().name());
            dialog.dismiss();
        });
        cancel.setBackground(ripple(outline(Color.BLACK)));
        apply.setBackground(ripple(outline(0xFF27210B)));
        apply.setTextColor(0xFFFFE32B);
        footer.addView(cancel,new LinearLayout.LayoutParams(0,dp(48),1));
        LinearLayout.LayoutParams applySize=new LinearLayout.LayoutParams(0,dp(48),1);
        applySize.leftMargin=dp(12);
        footer.addView(apply,applySize);
        panel.addView(footer);
        graphicsDialog=dialog;
        dialog.setOnDismissListener(d->{
            if(graphicsDialog==dialog){
                graphicsDialog=null;
                graphicsDraft=null;
                graphicsControls=null;
                distanceSlider=null;
                distanceValue=null;
                distanceGame=null;
                presetButtons.clear();
                presetChecks.clear();
            }
            if(!isDestroyed()&&!isFinishing())getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_FULLSCREEN|View.SYSTEM_UI_FLAG_HIDE_NAVIGATION|View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY|View.SYSTEM_UI_FLAG_LAYOUT_STABLE|View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN|View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        });
        dialog.show();
        Window window=dialog.getWindow();
        if(window!=null){
            window.setBackgroundDrawable(new ColorDrawable(Color.BLACK));
            int h=getWindow().getDecorView().getHeight();
            if(h<=0)h=getResources().getDisplayMetrics().heightPixels;
            window.setLayout(window.getAttributes().width,Math.min(dp(620),Math.max(dp(180),h-dp(24))));
        }
    }
    private void refresh(){Worker w=worker;boolean active=w!=null&&w.running,ready=GameData.game(this).exists();play.setEnabled(ready&&!active&&!validating&&!launching&&!saveBusy&&saveMode==null);cancel.setVisibility(active?View.VISIBLE:View.GONE);progress.setVisibility(active?View.VISIBLE:View.GONE);
        if(w!=null&&notice==null)show(w.message,w.permille);else show(notice!=null?notice:ready?"":"Выберите папку Files с игрой.",w==null?0:w.permille);
        if(ready&&folderDialog!=null)folderDialog.dismiss();
        if(preparation!=null){boolean unpack=bundleAvailable&&!ready;preparation.setVisibility(unpack?View.VISIBLE:View.GONE);settingsPanel.setVisibility(unpack||launching?View.GONE:View.VISIBLE);play.setVisibility(unpack||launching?View.GONE:View.VISIBLE);if(saveButtonView!=null)saveButtonView.setVisibility(unpack||launching?View.GONE:View.VISIBLE);
            if(unpack){BundleWorker work=bundleWorker;boolean running=work!=null&&work.running;unpackStatus.setText(notice!=null?notice:work==null?"Подготовка игры…":work.message);unpackProgress.setProgress(work==null?0:work.permille);unpackCancel.setVisibility(running?View.VISIBLE:View.GONE);unpackRetry.setVisibility(running?View.GONE:View.VISIBLE);}
        }
    }
    private void show(String text,int value){status.setText(text);progress.setProgress(value);}
    private static void update(){LauncherActivity a=screen.get();if(a!=null)a.runOnUiThread(()->{a.notice=null;a.refresh();});}
    private void showFolderDialog(){
        if(folderDialog!=null&&folderDialog.isShowing())return;
        boolean ready=GameData.game(this).exists();Worker w=worker;
        LinearLayout panel=new LinearLayout(this);panel.setOrientation(LinearLayout.VERTICAL);panel.setPadding(dp(20),dp(16),dp(20),dp(12));
        TextView info=label(ready?"Игра уже импортирована. Используется отдельная копия приложения; исходные файлы и сохранения не изменяются.":"Выберите папку Files с игрой. Проверенные файлы будут скопированы в приложение. Исходная игра и её сохранения останутся без изменений.",15);panel.addView(info);
        LinearLayout row=new LinearLayout(this);row.setGravity(Gravity.CENTER_VERTICAL);row.setPadding(0,dp(18),0,dp(12));
        folderField=label(ready?GameData.game(this).getAbsolutePath():getSharedPreferences("import",0).getString("source","Папка не выбрана"),13);folderField.setTextIsSelectable(true);folderField.setPadding(dp(12),dp(10),dp(8),dp(10));folderField.setBackground(outline(0xFF111111));folderField.setContentDescription("Папка игры");row.addView(folderField,new LinearLayout.LayoutParams(0,-2,1));
        ImageButton choose=new ImageButton(this);choose.setImageDrawable(new FolderIconDrawable());choose.setPadding(dp(12),dp(12),dp(12),dp(12));choose.setBackground(outline(0xFF111111));choose.setContentDescription("Выбрать папку Files / продолжить копирование");choose.setEnabled(!ready&&(w==null||!w.running));choose.setAlpha(choose.isEnabled()?1f:.4f);choose.setOnClickListener(v->pickFolder());row.addView(choose,new LinearLayout.LayoutParams(dp(48),dp(48)));panel.addView(row);
        if(ready){TextView note=label("Замена готовой копии недоступна: приложение сохраняет импортированные данные и отдельную папку Savegame.",13);note.setTextColor(0xFFAAAAAA);panel.addView(note);}
        if(w!=null&&!ready){TextView message=label(w.message,13);panel.addView(message);}
        folderDialog=new AlertDialog.Builder(this).setTitle(ready?"Папка игры":"Нужны файлы игры").setView(panel).setNegativeButton("Закрыть",null).create();folderDialog.show();if(folderDialog.getWindow()!=null)folderDialog.getWindow().setBackgroundDrawable(outline(0xFF101010));folderDialog.getButton(AlertDialog.BUTTON_NEGATIVE).setTextColor(Color.WHITE);
    }
    private void pickFolder(){pickerPending=true;if(folderDialog!=null)folderDialog.dismiss();Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE);i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);try{startActivityForResult(i,PICK);}catch(ActivityNotFoundException e){pickerPending=false;notice="Системный выбор папки недоступен.";refresh();}}
    @Override protected void onResume(){super.onResume();refresh();showSaveResult();}
    private void showSaveResult(){
        if(saveResult==null||isFinishing()||isDestroyed())return;
        String message=saveResult;
        saveResult=null;
        new AlertDialog.Builder(this).setTitle("Сохранения").setMessage(message).setPositiveButton("OK",null).show();
    }
    @Override protected void onDestroy(){if(screen.get()==this)screen.clear();if(folderDialog!=null)folderDialog.dismiss();if(graphicsDialog!=null)graphicsDialog.dismiss();super.onDestroy();}
    @Override protected void onActivityResult(int request,int result,Intent data){
        super.onActivityResult(request,result,data);
        if(request==GAME){
            launching=false;
            boolean close=GameExitRequest.consume(getNoBackupFilesDir(),gameSession);
            gameSession=null;
            if(close){
                finishAndRemoveTask();
                return;
            }
            if(data!=null&&data.hasExtra("startup_error"))notice="Не удалось запустить игру: "+data.getStringExtra("startup_error");
            refresh();
            return;
        }
        if(request==SAVE_PICK){
            String mode=saveMode;
            saveMode=null;
            refresh();
            if(result==RESULT_OK&&data!=null&&data.getData()!=null&&mode!=null){
                if(mode.equals("import_file"))startSaveTransfer(mode,data.getData(),null,Collections.emptySet());
                else chooseSaveEntries(mode,data.getData());
            }
            return;
        }
        if(request==PICK)pickerPending=false;
        if(result!=RESULT_OK||data==null||data.getData()==null){if(request==PICK){notice="Папка не выбрана. Нажмите значок папки, чтобы продолжить.";refresh();}return;}
        Uri uri=data.getData();
        if(request==PICK){try{getContentResolver().takePersistableUriPermission(uri,Intent.FLAG_GRANT_READ_URI_PERMISSION);}catch(SecurityException ignored){}if(worker==null||!worker.running){notice=null;worker=new Worker(getApplicationContext(),uri);new Thread(worker,"game-import").start();refresh();}}
    }
    private void saveAndPlay(){
        if(saveBusy||saveMode!=null)return;
        final LaunchSettings settings;
        try{
            settings=LaunchSettings.fromDraft(LaunchSettings.RENDERS[resolution.getSelectedItemPosition()],customWidth.getText().toString(),customHeight.getText().toString(),LaunchSettings.ASPECTS[aspect.getSelectedItemPosition()],fps.getSelectedItemPosition()==2?100:fps.getSelectedItemPosition()==1?60:30,graphics.value(1),true,LaunchSettings.load(this)).withGraphics(graphics.values(),graphics.preset().name());
        }catch(IllegalArgumentException e){notice=e.getMessage();refresh();Toast.makeText(this,notice,Toast.LENGTH_LONG).show();return;}
        if(!settings.save(this)){notice="Не удалось сохранить настройки. Освободите место и повторите.";refresh();return;}if(!cpuSelection.save()){notice="Не удалось сохранить выбор ядер. Выберите Авто или доступные ядра.";refresh();return;}GameData.log(this,"Launch settings saved: "+settings.summary());startValidation(settings);
    }
    private void startValidation(LaunchSettings settings){
        if(validating||launching)return;validating=true;launching=true;notice="Проверяем игру перед запуском…";refresh();GameData.log(this,"Launcher: validating game before Activity launch");
        new Thread(()->{String error=null;try{GameData.check(this);File lib=new File(getApplicationInfo().nativeLibraryDir,"libmain.so");if(!lib.isFile())throw new IOException("В сборке отсутствует игровой движок libmain.so. Запуск невозможен.");}catch(Exception e){error=e.getMessage();}final String result=error;
            runOnUiThread(()->{if(isFinishing()||isDestroyed())return;validating=false;if(result!=null){launching=false;notice="Не удалось запустить игру: "+result;refresh();}else{notice=null;refresh();GameData.log(this,"Launcher: starting GameActivity with "+settings.summary());try{Intent gameIntent=settings.putInto(new Intent(this,GameActivity.class).addFlags(Intent.FLAG_ACTIVITY_NO_ANIMATION));CpuSettings.putInto(this,gameIntent);gameSession=UUID.randomUUID().toString();gameIntent.putExtra(GameExitRequest.SESSION,gameSession);startActivityForResult(gameIntent,GAME);overridePendingTransition(0,0);}catch(RuntimeException launchFailure){gameSession=null;launching=false;notice="Не удалось открыть игру: "+launchFailure.getMessage();refresh();}}});
        },"preflight").start();
    }
    private File saveRoot(){return new File(GameData.game(this),"Savegame");}
    private void showSaves(){
        if(launching||validating){Toast.makeText(this,"Дождитесь завершения игры.",Toast.LENGTH_LONG).show();return;}
        if(saveBusy){
            String message=saveListing?"Читаем выбранную папку…":saveCancel==null?"Удаление выполняется.":"Копирование выполняется.";
            AlertDialog.Builder busy=new AlertDialog.Builder(this).setTitle("Сохранения").setMessage(message).setPositiveButton("OK",null);
            if(saveCancel!=null)busy.setNegativeButton("Отменить операцию",(d,w)->{AtomicBoolean c=saveCancel;if(c!=null)c.set(true);});
            busy.show();
            return;
        }
        if(saveMode!=null)return;
        File root=saveRoot();
        try{new SaveTransfer(getContentResolver(),root,new AtomicBoolean());}catch(Exception e){new AlertDialog.Builder(this).setTitle("Сохранения").setMessage("Папка сохранений пока недоступна: "+e.getMessage()).setPositiveButton("OK",null).show();return;}
        File[] entries=root.listFiles();if(entries==null){Toast.makeText(this,"Не удалось прочитать папку сохранений.",Toast.LENGTH_LONG).show();return;}
        Arrays.sort(entries,Comparator.comparing(File::getName,String.CASE_INSENSITIVE_ORDER));
        StringBuilder list=new StringBuilder();for(File f:entries)list.append(f.getName()).append(f.isDirectory()?"/":"").append("\n");
        String message=entries.length==0?"Папка сохранений пуста.":"В папке Savegame:\n"+list;
        LinearLayout panel=new LinearLayout(this);panel.setOrientation(LinearLayout.VERTICAL);panel.setPadding(dp(16),dp(8),dp(16),dp(8));
        TextView fileList=label(message,14);panel.addView(fileList);String[] choices={"Копировать в игру", "Переместить в игру", "Копировать из игры", "Переместить из игры", "Удалить элемент"};
        ScrollView scroll=new ScrollView(this);scroll.addView(panel);AlertDialog dialog=new AlertDialog.Builder(this).setTitle("Папка сохранений").setView(scroll).setNegativeButton("Закрыть",null).create();
        for(int i=0;i<choices.length;i++){final int which=i;Button button=action(choices[i],v->{dialog.dismiss();
            if(which==4){deleteSave(entries);return;}
            String[] modes={"import_copy","import_move","export_copy","export_move"};String mode=modes[which];
            String help=which<2?"Выберите папку с содержимым Savegame. Совпадающие имена не заменяются.":"Выберите папку назначения. В ней будет создана папка Savegame.";
            if(which==1||which==3)help+=" После проверки копии исходные файлы будут удалены.";
            AlertDialog.Builder picker=new AlertDialog.Builder(this).setTitle("Сохранения").setMessage(help)
                    .setNegativeButton("Отмена",null).setPositiveButton("Выбрать папку",(d,w)->pickSaveSource(mode));
            if(which==0)picker.setNeutralButton("Выбрать файл",(d,w)->pickSaveSource("import_file"));
            picker.show();
        });panel.addView(button);}
        dialog.show();
    }
    private void deleteSave(File[] entries){if(entries.length==0)return;String[] names=new String[entries.length];for(int i=0;i<entries.length;i++)names[i]=entries[i].getName();new AlertDialog.Builder(this).setTitle("Удалить элемент").setItems(names,(d,i)->new AlertDialog.Builder(this).setTitle("Удалить?").setMessage("Удалить «"+names[i]+"» и всё его содержимое?").setNegativeButton("Отмена",null).setPositiveButton("Удалить",(x,y)->startSaveTransfer("delete",null,names[i],Collections.<String>emptySet())).show()).setNegativeButton("Отмена",null).show();}
    private void pickSaveSource(String mode){
        saveMode=mode;
        refresh();
        boolean file=mode.equals("import_file");
        Intent intent=new Intent(file?Intent.ACTION_OPEN_DOCUMENT:Intent.ACTION_OPEN_DOCUMENT_TREE)
                .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        if(file)intent.setType("*/*").addCategory(Intent.CATEGORY_OPENABLE);
        else if(!mode.equals("import_copy"))intent.addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION);
        try { startActivityForResult(intent,SAVE_PICK); }
        catch(ActivityNotFoundException error){
            saveMode=null;
            refresh();
            Toast.makeText(this,"Системный выбор файлов недоступен.",Toast.LENGTH_LONG).show();
        }
    }
    private void chooseSaveEntries(String mode,Uri tree){
        if(saveBusy||launching||validating)return;
        saveBusy=true;
        saveListing=true;
        refresh();
        Context context=getApplicationContext();
        File root=saveRoot();
        new Thread(()->{
            String[] names=null;
            String error=null;
            try {
                SaveTransfer transfer=new SaveTransfer(context.getContentResolver(),root,new AtomicBoolean());
                names=mode.startsWith("import")?transfer.listNames(tree):root.list();
                if(names==null)throw new IOException("Не удалось прочитать сохранения.");
                if(names.length==0)throw new IOException("Папка пуста.");
                Arrays.sort(names,String.CASE_INSENSITIVE_ORDER);
            } catch(Exception failure){ error=failure.getMessage(); }
            final String[] entries=names;
            final String problem=error;
            new Handler(Looper.getMainLooper()).post(()->{
                saveBusy=false;
                saveListing=false;
                LauncherActivity activity=screen.get();
                if(activity==null||activity.isFinishing()||activity.isDestroyed())return;
                activity.refresh();
                if(problem!=null||entries==null){
                    new AlertDialog.Builder(activity).setTitle("Сохранения").setMessage(problem==null?"Не удалось прочитать папку.":problem).setPositiveButton("OK",null).show();
                }else activity.showSaveChoices(mode,tree,entries);
            });
        },"save-listing").start();
    }
    private void showSaveChoices(String mode,Uri tree,String[] names){
        boolean[] checked=new boolean[names.length];
        new AlertDialog.Builder(this).setTitle("Выберите элементы")
                .setMultiChoiceItems(names,checked,(d,i,value)->checked[i]=value)
                .setNegativeButton("Отмена",null).setPositiveButton("Продолжить",(d,w)->{
            Set<String> selected=new HashSet<>();
            for(int i=0;i<names.length;i++)if(checked[i])selected.add(names[i]);
            if(selected.isEmpty()){
                Toast.makeText(this,"Выберите хотя бы один элемент.",Toast.LENGTH_LONG).show();
                return;
            }
            if(mode.endsWith("move")){
                String message=mode.startsWith("import")
                        ?"После проверки копии исходные файлы будут удалены, а папки останутся."
                        :"После проверки копии исходные элементы и их содержимое будут удалены.";
                new AlertDialog.Builder(this).setTitle("Переместить выбранные элементы?")
                        .setMessage(message+" Выбрано: "+selected.size()).setNegativeButton("Отмена",null)
                        .setPositiveButton("Переместить",(a,b)->startSaveTransfer(mode,tree,null,selected)).show();
            }else startSaveTransfer(mode,tree,null,selected);
        }).show();
    }
    private void startSaveTransfer(String mode,Uri tree,String entry,Set<String> selected){
        if(saveBusy||launching||validating)return;saveBusy=true;AtomicBoolean cancellation=new AtomicBoolean();saveCancel=mode.equals("delete")?null:cancellation;Context context=getApplicationContext();refresh();
        new Thread(()->{
            String result;
            try(SavegameLock lock=SavegameLock.acquire(context.getNoBackupFilesDir())){
                File root=new File(GameData.game(context),"Savegame");
                SaveTransfer.recoverInterruptedImport(root);
                SaveTransfer transfer=new SaveTransfer(context.getContentResolver(),root,cancellation);
                boolean leftDirectories=false;
                boolean move=mode.endsWith("move");
                if(mode.equals("delete"))transfer.deleteEntry(entry);
                else if(mode.equals("import_file"))transfer.importFile(tree);
                else if(mode.startsWith("import"))leftDirectories=transfer.importSet(tree,move,selected);
                else transfer.exportSet(tree,move,selected);
                result=leftDirectories?"Файлы перемещены. Исходные папки оставлены на месте.":"Операция завершена.";
            }catch(Exception error){
                result="Операция остановлена. "+(error.getMessage()==null?error.getClass().getSimpleName():error.getMessage());
                if(mode.endsWith("move"))result+="\nПроверьте обе папки: копия или часть исходных элементов могут остаться.";
            }
            final String message=result;
            new Handler(Looper.getMainLooper()).post(()->{
                saveResult=message;
                saveBusy=false;
                saveCancel=null;
                LauncherActivity activity=screen.get();
                if(activity!=null&&!activity.isFinishing()&&!activity.isDestroyed()){
                    activity.refresh();
                    activity.showSaveResult();
                }
            });
        },"save-transfer").start();
    }
    private void startBundlePreparation(){
        if(GameData.game(this).exists()||(bundleWorker!=null&&bundleWorker.running))return;
        notice=null;bundleWorker=new BundleWorker(getApplicationContext());new Thread(bundleWorker,"bundled-game-unpack").start();refresh();
    }
    private static final class BundleWorker implements Runnable {
        final Context context;final AtomicBoolean cancel=new AtomicBoolean();volatile boolean running=true;volatile int permille;volatile String message="Подготовка распаковки…";long lastProgress;
        BundleWorker(Context context){this.context=context;}
        @Override public void run(){try{
            File root=context.getFilesDir();GameData.log(context,"Bundle paths: files="+root.getAbsolutePath()+"; canonical="+root.getCanonicalPath()+"; stage="+new File(root,"bundled-game-v1").getCanonicalPath());
            BundledGame.prepare(context,(name,done,total)->{long now=android.os.SystemClock.uptimeMillis();if(now-lastProgress<100&&done!=total)return;lastProgress=now;permille=total==0?0:(int)(done*1000/total);message="Распаковка игры — "+permille/10+"%\n"+name+" · "+done/1048576+" / "+total/1048576+" МиБ";update();},()->cancel.get());
            message="Игра подготовлена.";permille=1000;
        }catch(Exception error){message="Распаковка остановлена: "+error.getMessage();GameData.log(context,message);}finally{running=false;update();}}
    }
    private static final class Entry { String name,id; long size,modified; Entry(String n,String i,long s,long m){name=n;id=i;size=s;modified=m;} }
    private static final class Worker implements Runnable {
        final Context context; final Uri tree; final AtomicBoolean cancel=new AtomicBoolean(); volatile boolean running=true; volatile String message="Подготовка копирования…"; volatile int permille;
        Worker(Context c,Uri u){context=c;tree=u;}
        void report(String s,int p){message=s;permille=p;update();}
        void cancelled() throws IOException { if(cancel.get())throw new IOException("Копирование отменено. Готовые файлы сохранены. Выберите ту же папку, чтобы продолжить."); }
        InputStream open(Entry e) throws IOException { InputStream in=context.getContentResolver().openInputStream(DocumentsContract.buildDocumentUriUsingTree(tree,e.id)); if(in==null)throw new IOException("Не удалось прочитать "+e.name); return in; }
        @Override public void run() { try { importData(); report("Игра скопирована. Нажмите «Играть».",1000); }catch(Exception e){report("Подготовка игры остановлена: "+(e.getMessage()==null?e.getClass().getSimpleName():e.getMessage()),permille);GameData.log(context,"Import: "+message);}finally{running=false;update();} }
        void importData() throws Exception {
            if(GameData.game(context).exists())throw new IOException("Игра уже скопирована. Существующая копия сохранена.");
            Map<String,Entry> entries=new LinkedHashMap<>();
            Uri children=DocumentsContract.buildChildDocumentsUriUsingTree(tree,DocumentsContract.getTreeDocumentId(tree));
            String[] projection={DocumentsContract.Document.COLUMN_DISPLAY_NAME,DocumentsContract.Document.COLUMN_DOCUMENT_ID,DocumentsContract.Document.COLUMN_SIZE,DocumentsContract.Document.COLUMN_MIME_TYPE,DocumentsContract.Document.COLUMN_LAST_MODIFIED};
            try(Cursor c=context.getContentResolver().query(children,projection,null,null,null)){if(c==null)throw new IOException("Не удалось открыть список файлов выбранной папки.");while(c.moveToNext()){String name=c.getString(0);if(name==null || name.contains("/") || name.contains("\\") || DocumentsContract.Document.MIME_TYPE_DIR.equals(c.getString(3)))continue;String key=name.toLowerCase(Locale.ROOT);boolean safe=key.endsWith(".bfs") || key.equals("flatout2.exe") || key.equals("d3dx9_30.dll") || key.equals("filesystem") || key.equals("patch");if(!safe)continue;if(c.isNull(2)||c.getLong(2)<=0)throw new IOException("Файл пуст или его размер неизвестен: "+name);if(entries.containsKey(key))throw new IOException("Найдено несколько файлов с одинаковым именем: "+name);entries.put(key,new Entry(name,c.getString(1),c.getLong(2),c.getLong(4)));}}
            for(String name:GameData.REQUIRED)if(!entries.containsKey(name.toLowerCase(Locale.ROOT)))throw new IOException("В выбранной папке отсутствует обязательный файл: "+name);
            report("Проверяем FlatOut2.exe и d3dx9_30.dll перед копированием…",0);
            Entry exe=entries.get("flatout2.exe"),dll=entries.get("d3dx9_30.dll");
            if(exe.size!=GameData.EXE_SIZE || !GameData.EXE_MD5.equals(GameData.digest(open(exe),"MD5")))throw new IOException("Неподдерживаемый FlatOut2.exe. Нужен ваш текущий файл: 2 990 080 байт, MD5 40078c35de1366488d7c3dc761008cd4.");
            cancelled();
            if(dll.size!=GameData.DLL_SIZE || !GameData.DLL_SHA.equals(GameData.digest(open(dll),"SHA-256")))throw new IOException("Неподдерживаемый d3dx9_30.dll. Нужен официальный x86-файл: 2 388 176 байт, SHA-256 5edeed79f2359527a55b8189cfa8b9b121cd608d44eead905a0f3436938ad532.");
            android.content.SharedPreferences prefs=context.getSharedPreferences("import",0);String source=prefs.getString("source","");String stageName=prefs.getString("stage","");
            if(!source.equals(tree.toString()) || !stageName.matches("import-[a-f0-9-]+")){stageName="import-"+UUID.randomUUID();if(!prefs.edit().putString("source",tree.toString()).putString("stage",stageName).commit())throw new IOException("Не удалось сохранить состояние копирования.");}
            File stage=new File(context.getFilesDir(),stageName);if(!stage.isDirectory()&&!stage.mkdir())throw new IOException("Не удалось создать папку для копирования.");
            long total=0,done=0,remaining=0;for(Entry e:entries.values()){if(Long.MAX_VALUE-total<e.size)throw new IOException("Суммарный размер выбранных файлов слишком велик.");total+=e.size;File f=new File(stage,canonical(e));if(complete(f,e,prefs))done+=e.size;else remaining+=e.size;}
            if(context.getFilesDir().getUsableSpace()<remaining+64L*1024*1024)throw new IOException("Недостаточно места для приложения. Нужно свободно "+(remaining/(1024*1024)+64)+" МиБ. Готовые файлы сохранены, копирование можно продолжить.");
            for(Entry e:entries.values()){cancelled();String name=canonical(e);File dest=new File(stage,name);if(complete(dest,e,prefs))continue;File part=new File(stage,name+".part");long count=0;report("Копирование "+name,(int)(done*1000/total));
                try(InputStream in=open(e);FileOutputStream out=new FileOutputStream(part,false)){byte[] b=new byte[262144];int n;long last=0;while((n=in.read(b))!=-1){cancelled();if(count+n>e.size)throw new IOException("Исходный файл изменился во время копирования: "+name);if(stage.getUsableSpace()<n+16L*1024*1024)throw new IOException("Закончилось место для приложения. Освободите место и продолжите копирование.");out.write(b,0,n);count+=n;long now=android.os.SystemClock.uptimeMillis();if(now-last>250){report("Копирование "+name+" — "+(done+count)/1048576+" / "+total/1048576+" МиБ",(int)((done+count)*1000/total));last=now;}}out.getFD().sync();}
                if(count!=e.size)throw new IOException("Не удалось прочитать файл полностью: "+name);if(!part.renameTo(dest))throw new IOException("Не удалось сохранить скопированный файл: "+name);
                if(!prefs.edit().putString("file:"+name,e.id+":"+e.size+":"+e.modified).commit())throw new IOException("Не удалось сохранить состояние скопированного файла.");done+=count;
            }
            cancelled();GameData.identity(new File(stage,"FlatOut2.exe"),GameData.EXE_SIZE,"MD5",GameData.EXE_MD5);GameData.identity(new File(stage,"d3dx9_30.dll"),GameData.DLL_SIZE,"SHA-256",GameData.DLL_SHA);
            File saves=new File(stage,"Savegame");if(!saves.isDirectory()&&!saves.mkdir())throw new IOException("Не удалось создать папку для новых сохранений.");
            if(!stage.renameTo(GameData.game(context)))throw new IOException("Не удалось завершить подготовку игры. Скопированные файлы сохранены.");GameData.log(context,"Validated private game copy committed; fresh saves only.");
        }
        String canonical(Entry e){for(String n:GameData.REQUIRED)if(n.equalsIgnoreCase(e.name))return n;return e.name;}
        boolean complete(File f,Entry e,android.content.SharedPreferences p){return f.isFile()&&f.length()==e.size&&(e.id+":"+e.size+":"+e.modified).equals(p.getString("file:"+canonical(e),""));}
    }
}
