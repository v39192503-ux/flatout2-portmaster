package android.content;
import java.io.File;
import android.content.res.AssetManager;
public class Context {
 public final File root; public final AssetManager assets=new AssetManager();
 public Context(File root){this.root=root;root.mkdirs();}
 public File getFilesDir(){return root;}
 public AssetManager getAssets(){return assets;}
}
