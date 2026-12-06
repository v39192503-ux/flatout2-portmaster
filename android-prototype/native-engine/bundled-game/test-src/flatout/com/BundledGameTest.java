package flatout.com;
import android.content.Context;import org.json.*;import java.io.*;import java.nio.file.*;import java.security.*;import java.util.*;import java.util.zip.*;
public class BundledGameTest {
 static int passed=0;static File base;
 static String sha(byte[] bytes)throws Exception{StringBuilder s=new StringBuilder();for(byte b:MessageDigest.getInstance("SHA-256").digest(bytes))s.append(String.format("%02x",b&255));return s.toString();}
 static void check(boolean ok,String label){if(!ok)throw new AssertionError(label);passed++;}
 interface Work{void run()throws Exception;}
 static void fails(Work w,String label)throws Exception{try{w.run();throw new AssertionError("accepted: "+label);}catch(IOException ok){passed++;}}
 static Context ctx(String name){return new Context(new File(base,name));}
 static JSONObject bundle(Context c)throws Exception {
  JSONArray files=new JSONArray();
  for(int i=0;i<GameData.REQUIRED.length;i++){
   byte[] raw=("fixture00"+i).getBytes("UTF-8");byte[] compressed=raw;
   String encoding="stored";if(i%2==0){Deflater d=new Deflater(6,true);d.setInput(raw);d.finish();byte[] b=new byte[128];int n=d.deflate(b);d.end();compressed=Arrays.copyOf(b,n);encoding="deflate-raw";}
   String asset="bundled-game/"+i+".bin";c.assets.data.put(asset,compressed);
   JSONObject chunk=new JSONObject().put("asset",asset).put("encoding",encoding).put("size",raw.length).put("sha256",sha(raw)).put("compressed_size",compressed.length).put("compressed_sha256",sha(compressed));
   files.put(new JSONObject().put("name",GameData.REQUIRED[i]).put("size",raw.length).put("sha256",sha(raw)).put("chunks",new JSONArray().put(chunk)));
  }
  JSONObject manifest=new JSONObject().put("version",1).put("files",files);save(c,manifest);return manifest;
 }
 static void save(Context c,JSONObject j)throws Exception{c.assets.data.put(BundledGame.MANIFEST,j.toString().getBytes("UTF-8"));}
 static JSONObject chunk(JSONObject j)throws Exception{return j.getJSONArray("files").getJSONObject(0).getJSONArray("chunks").getJSONObject(0);}
 public static void main(String[] args)throws Exception {
  base=new File(args[0]);base.mkdirs();
  Context absent=ctx("absent");check(BundledGame.inspect(absent)==null,"absent manifest");
  Context fresh=ctx("fresh");bundle(fresh);BundledGame.prepare(fresh,null,null);GameData.check(fresh);check(!new File(fresh.root,"bundled-game-v1").exists(),"atomic stage rename");
  File save=new File(GameData.game(fresh),"Savegame/profile.sav");Files.write(save.toPath(),new byte[]{7,8,9});int opened=fresh.assets.opens;fresh.assets.data.clear();BundledGame.prepare(fresh,null,()->true);check(fresh.assets.opens==opened,"existing valid game skips ALL assets even cancelled");check(Arrays.equals(Files.readAllBytes(save.toPath()),new byte[]{7,8,9}),"existing saves intact");
  Context badExisting=ctx("bad-existing");GameData.game(badExisting).mkdir();File keep=new File(GameData.game(badExisting),"keep");Files.write(keep.toPath(),new byte[]{42});bundle(badExisting);int before=badExisting.assets.opens;fails(()->BundledGame.prepare(badExisting,null,null),"invalid existing never replace");check(keep.isFile()&&badExisting.assets.opens==before,"invalid existing untouched/no assets");
  Context cancelled=ctx("cancel");bundle(cancelled);long[] progress={0};fails(()->BundledGame.prepare(cancelled,(n,a,b)->progress[0]=a,()->progress[0]>10),"cancel second file");check(!GameData.game(cancelled).exists(),"cancel no ready game");check(new File(cancelled.root,"bundled-game-v1/FlatOut2.exe").isFile(),"completed file retained");cancelled.assets.data.remove("bundled-game/0.bin");BundledGame.prepare(cancelled,null,null);GameData.check(cancelled);check(GameData.game(cancelled).isDirectory(),"resume skips verified completed asset");
  Context corrupt=ctx("corrupt");JSONObject j=bundle(corrupt);chunk(j).put("compressed_sha256",String.join("",Collections.nCopies(64,"0")));save(corrupt,j);fails(()->BundledGame.prepare(corrupt,null,null),"compressed checksum");check(!GameData.game(corrupt).exists(),"corruption no ready");
  Context rawHash=ctx("rawhash");j=bundle(rawHash);chunk(j).put("sha256",String.join("",Collections.nCopies(64,"0")));save(rawHash,j);fails(()->BundledGame.prepare(rawHash,null,null),"raw checksum");
  Context fileHash=ctx("filehash");j=bundle(fileHash);j.getJSONArray("files").getJSONObject(0).put("sha256",String.join("",Collections.nCopies(64,"0")));save(fileHash,j);fails(()->BundledGame.prepare(fileHash,null,null),"whole file checksum");
  Context missing=ctx("missing");bundle(missing);missing.assets.data.remove("bundled-game/0.bin");fails(()->BundledGame.prepare(missing,null,null),"missing asset");
  Context trailing=ctx("trailing");bundle(trailing);byte[] original=trailing.assets.data.get("bundled-game/0.bin");trailing.assets.data.put("bundled-game/0.bin",Arrays.copyOf(original,original.length+1));fails(()->BundledGame.prepare(trailing,null,null),"trailing compressed byte");
  Context truncated=ctx("truncated");bundle(truncated);original=truncated.assets.data.get("bundled-game/0.bin");truncated.assets.data.put("bundled-game/0.bin",Arrays.copyOf(original,original.length-1));fails(()->BundledGame.prepare(truncated,null,null),"truncated compressed asset");
  Context traversal=ctx("traversal");j=bundle(traversal);j.getJSONArray("files").getJSONObject(0).put("name","../Savegame");save(traversal,j);fails(()->BundledGame.inspect(traversal),"path traversal");
  Context saveBundle=ctx("savebundle");j=bundle(saveBundle);j.getJSONArray("files").getJSONObject(0).put("name","Savegame");save(saveBundle,j);fails(()->BundledGame.inspect(saveBundle),"saves forbidden");
  Context tooLarge=ctx("large");j=bundle(tooLarge);chunk(j).put("size",(64L<<20)+1);save(tooLarge,j);fails(()->BundledGame.inspect(tooLarge),"chunk64MiB cap");
  Context hugeManifest=ctx("huge-manifest");hugeManifest.assets.data.put(BundledGame.MANIFEST,new byte[1048577]);fails(()->BundledGame.inspect(hugeManifest),"manifest1MiB cap");
  Context badManifest=ctx("bad-manifest");badManifest.assets.data.put(BundledGame.MANIFEST,"{bad".getBytes("UTF-8"));fails(()->BundledGame.inspect(badManifest),"malformed manifest no nullfallback");
  Context numeric=ctx("numeric");j=bundle(numeric);chunk(j).put("size",10.5);save(numeric,j);fails(()->BundledGame.inspect(numeric),"noninteger length");
  System.out.println("BundledGame JVM fixture checks passed="+passed+"; Android Context/AssetManager and executable identity are test stubs; no APK/device extraction claim");
 }
}
