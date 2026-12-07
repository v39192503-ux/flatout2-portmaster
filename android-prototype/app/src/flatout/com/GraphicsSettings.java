package flatout.com;

import java.util.Arrays;

/** Presets and editable values for the startup graphics dialog. */
final class GraphicsSettings {
    static final String[] TITLES={L.s(R.string.graphics_settings_01), L.s(R.string.graphics_settings_02), L.s(R.string.graphics_settings_03), L.s(R.string.graphics_settings_04), L.s(R.string.graphics_settings_05), L.s(R.string.graphics_settings_06), L.s(R.string.graphics_settings_07)};
    static final String[][] LABELS={{L.s(R.string.graphics_settings_08),"FXAA"},{L.s(R.string.graphics_settings_09),"2×","4×","8×","16×"},{L.s(R.string.graphics_settings_10),L.s(R.string.graphics_settings_11),L.s(R.string.graphics_settings_12),L.s(R.string.graphics_settings_13),L.s(R.string.graphics_settings_14),L.s(R.string.graphics_settings_15)},distanceLabels(),{L.s(R.string.graphics_settings_08),L.s(R.string.graphics_settings_16)},{L.s(R.string.graphics_settings_10),L.s(R.string.graphics_settings_17),L.s(R.string.graphics_settings_18),L.s(R.string.graphics_settings_19)},{L.s(R.string.graphics_settings_08),L.s(R.string.graphics_settings_16)}};
    private static final int[][] VALUES={{0,1},{1,2,4,8,16},{-1,0,1,2,3,4},distanceValues(),{0,1},{-1,0,1,2},{0,1}};
    private static String[] distanceLabels(){String[] labels=new String[102];labels[0]=L.s(R.string.graphics_settings_10);for(int i=0;i<=100;i++)labels[i+1]=Integer.toString(i);return labels;}
    private static int[] distanceValues(){int[] values=new int[102];values[0]=-1;for(int i=0;i<=100;i++)values[i+1]=i;return values;}
    enum Preset {
        PERFORMANCE(L.s(R.string.graphics_settings_20),new int[]{0,1,1,50,0,0,1}), BALANCE(L.s(R.string.graphics_settings_21),new int[]{0,4,2,80,0,1,1}),
        ULTRA("Default",new int[]{0,1,-1,-1,0,-1,1}), LOWEST(L.s(R.string.graphics_settings_22),new int[]{0,1,0,0,0,0,0}),
        CUSTOM(L.s(R.string.graphics_settings_23),null);
        final String title; final int[] values;
        Preset(String title,int[] values){this.title=title;this.values=values;}
    }
    static boolean valid(int i,int v){for(int n:VALUES[i])if(n==v)return true;return false;}
    static int position(int i,int value){for(int n=0;n<VALUES[i].length;n++)if(VALUES[i][n]==value)return n;throw new IllegalArgumentException("Invalid graphics value");}
    static int value(int i,int position){return VALUES[i][position];}
    private static boolean matchesPreset(Preset preset,int[] settings,boolean legacy,boolean named){
        int[] expected=legacy?Arrays.copyOf(preset.values,5):preset.values;
        if(Arrays.equals(expected,settings))return true;
        if(!named || (preset!=Preset.PERFORMANCE&&preset!=Preset.BALANCE))return false;
        int[] previous=expected.clone();
        previous[3]=preset==Preset.PERFORMANCE?35:65;
        return Arrays.equals(previous,settings);
    }
    static final class Selection {
        private int[] values; private Preset preset;
        Selection(int[] values,String savedPreset){
            if(values==null||(values.length!=4&&values.length!=5&&values.length!=7))throw new IllegalArgumentException("Invalid graphics settings");
            this.values=Arrays.copyOf(values,7);
            boolean legacy=values.length<7;
            if(legacy){this.values[5]=-1;this.values[6]=1;}
            for(int i=0;i<7;i++)if(!valid(i,this.values[i]))throw new IllegalArgumentException("Invalid graphics value");
            int[] savedValues=legacy?Arrays.copyOf(this.values,5):this.values;
            preset=Preset.CUSTOM;
            if(Preset.CUSTOM.name().equals(savedPreset))return;
            for(Preset p:Preset.values()){
                if(p.values==null||(savedPreset!=null&&!p.name().equals(savedPreset)))continue;
                if(!matchesPreset(p,savedValues,legacy,savedPreset!=null))continue;
                choose(p);
                break;
            }
        }
        int value(int i){return values[i];} int[] values(){return values.clone();} Preset preset(){return preset;}
        void choose(Preset p){if(p.values!=null)values=p.values.clone();preset=p;}
        boolean edit(int i,int v){if(!valid(i,v))throw new IllegalArgumentException("Invalid graphics value");if(values[i]==v)return false;values[i]=v;preset=Preset.CUSTOM;return true;}
    }
    private GraphicsSettings(){}
}
