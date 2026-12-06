package android.content.res;
import java.io.*;
import java.util.*;
public class AssetManager {
 public final Map<String,byte[]> data=new HashMap<>();public int opens=0;
 public InputStream open(String name)throws IOException{opens++;byte[] b=data.get(name);if(b==null)throw new FileNotFoundException(name);return new ByteArrayInputStream(b);}
}
