package flatout.com;
import java.util.Arrays;
public final class GraphicsSettingsTest {
    static void check(boolean ok,String why){if(!ok)throw new AssertionError(why);}
    public static void main(String[] args){
        for(GraphicsSettings.Preset p:GraphicsSettings.Preset.values()){
            GraphicsSettings.Selection s=new GraphicsSettings.Selection(new int[]{0,1,-1,-1},null);s.choose(p);
            GraphicsSettings.Selection restored=new GraphicsSettings.Selection(s.values(),p.name());check(restored.preset()==p,"preset restore "+p);
            if(p!=GraphicsSettings.Preset.CUSTOM){int original=s.value(0);check(s.edit(0,1-original),"edit");check(s.preset()==GraphicsSettings.Preset.CUSTOM,"edit marks custom");s.edit(0,original);check(new GraphicsSettings.Selection(s.values(),s.preset().name()).preset()==GraphicsSettings.Preset.CUSTOM,"custom identity persists even on preset values");}
        }
        GraphicsSettings.Selection migrated=new GraphicsSettings.Selection(new int[]{0,1,-1,-1},"ULTRA");
        check(migrated.value(4)==0&&migrated.preset()==GraphicsSettings.Preset.ULTRA,"legacy draft migrates with preset and effect off");
        check(migrated.edit(4,1)&&migrated.preset()==GraphicsSettings.Preset.CUSTOM,"effect edit marks custom");
        check(new GraphicsSettings.Selection(migrated.values(),"CUSTOM").value(4)==1,"effect restored");
        for(GraphicsSettings.Preset p:GraphicsSettings.Preset.values()){
            if(p==GraphicsSettings.Preset.CUSTOM)continue;
            GraphicsSettings.Selection selected=new GraphicsSettings.Selection(new int[]{0,1,-1,-1},null);
            selected.choose(p);
            int[] old=Arrays.copyOf(selected.values(),5);
            GraphicsSettings.Selection legacy=new GraphicsSettings.Selection(old,p.name());
            check(Arrays.equals(legacy.values(),selected.values())&&legacy.preset()==p,"legacy preset inherits new options "+p);
            check(new GraphicsSettings.Selection(legacy.values(),p.name()).preset()==p,"legacy preset survives save "+p);
            legacy.edit(5,2);legacy.edit(6,0);
            check(legacy.preset()==GraphicsSettings.Preset.CUSTOM,"new edits mark custom");
        }
        check(new GraphicsSettings.Selection(new int[]{0,1,0,0,0},"CUSTOM").value(6)==1,"legacy Custom keeps reflections on");
        check(new GraphicsSettings.Selection(new int[]{0,1,1,35,0,-1,1},"CUSTOM").preset()==GraphicsSettings.Preset.CUSTOM,"custom identity preserved on migration");
        int[] oldPerformance={0,1,1,35,0,0,1},oldBalance={0,4,2,65,0,1,1};
        check(new GraphicsSettings.Selection(oldPerformance,"PERFORMANCE").value(3)==50,"saved Performance distance migrates");
        check(new GraphicsSettings.Selection(Arrays.copyOf(oldBalance,5),"BALANCE").value(3)==80,"legacy Balance distance migrates");
        check(new GraphicsSettings.Selection(oldPerformance,"CUSTOM").value(3)==35,"custom distance stays selected");
        for(int i=0;i<=100;i++)check(GraphicsSettings.value(3,GraphicsSettings.position(3,i))==i,"distance "+i);
        check(new GraphicsSettings.Selection(new int[]{1,8,-1,-1},null).preset()==GraphicsSettings.Preset.CUSTOM,"old AA and AF migrate");
        LaunchSettings base=LaunchSettings.defaults().withGraphics(new int[]{1,8,-1,-1},"CUSTOM");
        check(!Arrays.asList(base.arguments("game","logs")).contains("--texture-quality"),"follow game omits texture");
        check(!Arrays.asList(base.arguments("game","logs")).contains("--view-distance"),"follow game omits distance");
        LaunchSettings explicit=base.withGraphics(new int[]{1,8,4,73},"CUSTOM");
        check(Arrays.asList(explicit.arguments("game","logs")).containsAll(Arrays.asList("--texture-quality","4","--view-distance","73")),"explicit arguments");
        check(base.withGraphics(new int[]{0,1,-1,-1,1},"CUSTOM").postProcessing,"effect passed to launch settings");
        check(!base.postProcessing,"legacy effect defaults off");
        LaunchSettings nativeOptions=base.withGraphics(new int[]{0,1,-1,-1,0,2,0},"CUSTOM");
        check(Arrays.asList(nativeOptions.arguments("game","logs")).containsAll(Arrays.asList("--track-detail","2","--car-reflections","0")),"new native arguments");
        check(!Arrays.asList(base.arguments("game","logs")).contains("--track-detail")&&!Arrays.asList(base.arguments("game","logs")).contains("--car-reflections"),"new legacy defaults omit flags");
        for(int[] invalid:new int[][]{{2,1,-1,-1},{0,3,-1,-1},{0,1,5,-1},{0,1,-1,101},{0,1,-1,-1,2},{0,1,-1,-1,0,3,1},{0,1,-1,-1,0,-1,2}}){try{base.withGraphics(invalid,"CUSTOM");throw new AssertionError("invalid accepted");}catch(IllegalArgumentException expected){}}
        System.out.println("PASS: preset identity, migration, 101 distances, launch arguments and validation");
    }
}
