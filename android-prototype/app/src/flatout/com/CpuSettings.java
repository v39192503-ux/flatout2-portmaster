package flatout.com;

import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.widget.CheckBox;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;
import java.io.BufferedReader;
import java.io.FileReader;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.TreeSet;

/** CPU IDs are discovered, never inferred from availableProcessors() or assumed contiguous. */
public final class CpuSettings {
    private static final String EXTRA="flatout.cpus", PREF="cpus";
    private static final int LIMIT=128; // UI bound; the native parser separately enforces CPU_SETSIZE.
    private CpuSettings() {}
    static TreeSet<Integer> parse(String text) {
        if(text==null || text.length()==0 || text.length()>2048) throw new IllegalArgumentException("Invalid CPU selection");
        TreeSet<Integer> set=new TreeSet<>();
        for(String token:text.split(",",-1)) {
            if(!token.matches("[0-9]+(-[0-9]+)?")) throw new IllegalArgumentException("Invalid CPU selection");
            String[] range=token.split("-");
            int first,last;
            try { first=Integer.parseInt(range[0]);last=range.length==2?Integer.parseInt(range[1]):first; }
            catch(NumberFormatException e) {throw new IllegalArgumentException("CPU number out of range",e);}
            if(first<0 || last<first || last>=LIMIT) throw new IllegalArgumentException("CPU number out of range");
            for(int id=first;id<=last;id++) if(!set.add(id)) throw new IllegalArgumentException("Repeated CPU");
        }
        return set;
    }
    private static String read(String path) {
        try(BufferedReader in=new BufferedReader(new FileReader(path))) {return in.readLine();} catch(Exception e) {return null;}
    }
    static TreeSet<Integer> available() {
        String allowed=null;
        try(BufferedReader in=new BufferedReader(new FileReader("/proc/self/status"))) {
            String line;while((line=in.readLine())!=null) if(line.startsWith("Cpus_allowed_list:")) {allowed=line.substring(line.indexOf(':')+1).trim();break;}
        } catch(Exception ignored) {}
        if(allowed==null) throw new IllegalArgumentException("Cannot read available CPU cores");
        TreeSet<Integer> result=parse(allowed);
        String online=read("/sys/devices/system/cpu/online");
        if(online!=null) result.retainAll(parse(online.trim()));
        if(result.isEmpty()) throw new IllegalArgumentException("No available CPU cores");
        return result;
    }
    private static String list(TreeSet<Integer> ids) {
        StringBuilder value=new StringBuilder();for(int id:ids) {if(value.length()>0)value.append(',');value.append(id);}return value.toString();
    }
    static String normalize(String value) {return value==null || value.equals("auto")?"auto":list(parse(value));}
    private static void validate(String value) {
        if(!value.equals("auto") && !available().containsAll(parse(value))) throw new IllegalArgumentException("Selected CPU cores are unavailable. Select Auto or available cores.");
    }
    private static String saved(Context context) {
        try {
            String raw=context.getSharedPreferences("launch_settings",Context.MODE_PRIVATE).getString(PREF,"auto");
            String value=normalize(raw);validate(value);return value;
        } catch(IllegalArgumentException | ClassCastException e) {return "auto";}
    }
    public static String fromIntent(Intent intent) {String value=normalize(intent==null?null:intent.getStringExtra(EXTRA));validate(value);return value;}
    public static void putInto(Context context,Intent intent) {intent.putExtra(EXTRA,saved(context));}
    public static String[] appendArguments(Intent intent,String[] args) {
        ArrayList<String> result=new ArrayList<>(Arrays.asList(args));result.add("--cpus");result.add(fromIntent(intent));return result.toArray(new String[0]);
    }
    public static Selection addTo(Context context,LinearLayout parent) {return new Selection(context,parent);}
    public static final class Selection {
        private final Context context;
        private final CheckBox auto;
        private final ArrayList<CheckBox> boxes=new ArrayList<>();
        private final ArrayList<Integer> ids=new ArrayList<>();
        private boolean updating;
        private Selection(Context context,LinearLayout parent) {
            this.context=context;
            TextView title=new TextView(context);title.setText(L.s(R.string.cpu_settings_01));parent.addView(title);
            auto=new CheckBox(context);auto.setText(L.s(R.string.cpu_settings_02));parent.addView(auto);
            String restored=saved(context);TreeSet<Integer> chosen=restored.equals("auto")?new TreeSet<Integer>():parse(restored);
            TreeSet<Integer> detected;
            try {detected=available();} catch(IllegalArgumentException e) {
                detected=new TreeSet<>();TextView error=new TextView(context);error.setText(L.s(R.string.cpu_settings_03));parent.addView(error);
            }
            boolean oryon=Build.VERSION.SDK_INT>=31 && Build.SOC_MODEL.toUpperCase(java.util.Locale.ROOT).startsWith("SM8750");
            long maxCapacity=0,minCapacity=Long.MAX_VALUE;
            for(int id:detected) {long cap=number("/sys/devices/system/cpu/cpu"+id+"/cpu_capacity");if(cap>0){maxCapacity=Math.max(maxCapacity,cap);minCapacity=Math.min(minCapacity,cap);}}
            for(int id:detected) {
                CheckBox box=new CheckBox(context);String root="/sys/devices/system/cpu/cpu"+id;
                long capacity=number(root+"/cpu_capacity"),freq=number(root+"/cpufreq/cpuinfo_max_freq");
                String label="CPU "+id;
                if(oryon && capacity>0 && minCapacity<maxCapacity) label+=capacity==maxCapacity?" · Prime (Oryon)":" · Performance (Oryon)";
                else if(capacity>0) label+=" · capacity "+capacity;
                else label+=L.s(R.string.cpu_settings_04);
                if(freq>0) label+=String.format(java.util.Locale.ROOT," · %.2f GHz",freq/1000000.0);
                box.setText(label);box.setChecked(chosen.contains(id));ids.add(id);boxes.add(box);parent.addView(box);
                box.setOnCheckedChangeListener((button,checked)->{if(updating)return;updating=true;if(checked)auto.setChecked(false);else if(!anyChecked())auto.setChecked(true);updating=false;});
            }
            auto.setChecked(restored.equals("auto") || boxes.isEmpty());
            auto.setOnCheckedChangeListener((button,checked)->{if(updating)return;updating=true;if(checked)for(CheckBox box:boxes)box.setChecked(false);else if(!anyChecked())auto.setChecked(true);updating=false;});
        }
        private boolean anyChecked(){for(CheckBox box:boxes)if(box.isChecked())return true;return false;}
        private String value(){if(auto.isChecked())return "auto";TreeSet<Integer> chosen=new TreeSet<>();for(int i=0;i<boxes.size();i++)if(boxes.get(i).isChecked())chosen.add(ids.get(i));if(chosen.isEmpty())return "auto";return list(chosen);}
        public boolean save() {
            String value=value();try{validate(value);}catch(IllegalArgumentException e){Toast.makeText(context,e.getMessage(),Toast.LENGTH_LONG).show();return false;}
            return context.getSharedPreferences("launch_settings",Context.MODE_PRIVATE).edit().putString(PREF,value).commit();
        }
        public void putInto(Intent intent){intent.putExtra(EXTRA,value());}
    }
    private static long number(String path) {try{return Long.parseLong(read(path));}catch(Exception e){return -1;}}
}
