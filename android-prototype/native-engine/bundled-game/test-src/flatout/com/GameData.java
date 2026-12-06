package flatout.com;
import android.content.Context;import java.io.*;
final class GameData {
 static final String[] REQUIRED={"FlatOut2.exe","d3dx9_30.dll","fo2a.bfs","fo2b.bfs","fo2c.bfs","patch1.bfs","filesystem","patch"};
 static final long EXE_SIZE=10,DLL_SIZE=10;static final String EXE_MD5="fixture",DLL_SHA="fixture";
 static File game(Context c){return new File(c.getFilesDir(),"game");}
 static void identity(File f,long size,String algorithm,String hash)throws Exception{if(!f.isFile()||f.length()!=10)throw new IOException("fixture identity");}
 static void check(Context c)throws Exception{for(String n:REQUIRED)identity(new File(game(c),n),10,"","");if(!new File(game(c),"Savegame").isDirectory())throw new IOException("missing saves");}
 static void log(Context c,String msg){}
}
