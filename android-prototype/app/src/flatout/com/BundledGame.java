package flatout.com;

import android.content.Context;
import java.io.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.zip.DataFormatException;
import java.util.zip.Inflater;
import org.json.JSONArray;
import org.json.JSONObject;

/** Personal-bundle installer. Never reads or replaces an existing valid game's saves. */
final class BundledGame {
    static final String MANIFEST = "bundled-game/manifest.json";
    static final long MAX_CHUNK = 64L << 20, MAX_ASSET = 256L << 20, MAX_TOTAL = 4L << 30;
    interface Progress { void update(String name, long completedBytes, long totalBytes); }
    interface Cancel { boolean cancelled(); }
    static final class Chunk {
        final String asset, encoding, sha256, compressedSha256;
        final long size, compressedSize;
        Chunk(JSONObject j) throws Exception {
            asset=j.getString("asset"); encoding=j.getString("encoding");
            sha256=hash(j.getString("sha256")); compressedSha256=hash(j.getString("compressed_sha256"));
            size=number(j,"size",MAX_CHUNK); compressedSize=number(j,"compressed_size",MAX_ASSET);
            if (!asset.matches("bundled-game/[A-Za-z0-9_-][A-Za-z0-9._-]*\\.bin") || asset.contains(".."))
                throw error("Недопустимое имя встроенного блока: " + asset);
            if (!encoding.equals("stored") && !encoding.equals("deflate-raw")) throw error("Неизвестное сжатие встроенных данных.");
            if (encoding.equals("stored") && size!=compressedSize) throw error("Неверная длина несжатого блока.");
        }
    }
    static final class Entry {
        final String name,sha256; final long size; final List<Chunk> chunks;
        Entry(JSONObject j) throws Exception {
            name=j.getString("name"); sha256=hash(j.getString("sha256")); size=number(j,"size",MAX_TOTAL);
            if (!allowed(name)) throw error("Недопустимый файл встроенной игры: " + name);
            JSONArray a=j.getJSONArray("chunks"); List<Chunk> list=new ArrayList<>(); long sum=0;
            if (a.length()==0 || a.length()>10000) throw error("Неверное число встроенных блоков.");
            for(int i=0;i<a.length();i++){ Chunk c=new Chunk(a.getJSONObject(i));sum+=c.size;list.add(c); }
            if(sum!=size) throw error("Длины блоков не совпадают с размером файла: "+name);
            chunks=Collections.unmodifiableList(list);
        }
    }
    static final class Manifest {
        final List<Entry> files; final long totalBytes;
        Manifest(JSONObject j) throws Exception {
            if (number(j,"version",1)!=1) throw error("Версия встроенной игры не поддерживается.");
            JSONArray a=j.getJSONArray("files");Set<String> names=new HashSet<>(),assets=new HashSet<>();List<Entry> list=new ArrayList<>();long total=0;int count=0;
            if(a.length()!=GameData.REQUIRED.length && a.length()!=GameData.REQUIRED.length+1) throw error("Неполный список файлов встроенной игры.");
            for(int i=0;i<a.length();i++){
                Entry f=new Entry(a.getJSONObject(i));if(!names.add(f.name))throw error("Повтор файла: "+f.name);
                total+=f.size;if(total>MAX_TOTAL)throw error("Встроенные данные превышают 4 ГиБ.");
                for(Chunk c:f.chunks){if(!assets.add(c.asset) || ++count>10000)throw error("Повтор блока или слишком много встроенных блоков.");}
                list.add(f);
            }
            for(String name:GameData.REQUIRED)if(!names.contains(name))throw error("Нет встроенного файла: "+name);
            files=Collections.unmodifiableList(list);totalBytes=total;
        }
    }
    private static IOException error(String message){return new IOException(message);}
    private static String hash(String h)throws IOException{if(!h.matches("[0-9a-f]{64}"))throw error("Неверная SHA-256 во встроенном манифесте.");return h;}
    private static long number(JSONObject j,String key,long max)throws Exception {
        Object value=j.get(key);
        // JSON integer tokens only: do not silently truncate floats or accept numeric strings.
        if(!(value instanceof Integer) && !(value instanceof Long))throw error("Неверное целое поле: "+key);
        long n=((Number)value).longValue();if(n<=0||n>max)throw error("Размер вне допустимых пределов: "+key);return n;
    }
    private static boolean allowed(String name){if(name.equals("extra.bfs"))return true;for(String n:GameData.REQUIRED)if(n.equals(name))return true;return false;}
    private static void cancelled(Cancel c)throws IOException{if(c!=null&&c.cancelled())throw error("Подготовка игры отменена. Повторный запуск продолжит проверенные файлы.");}
    private static String hex(byte[] value){StringBuilder s=new StringBuilder();for(byte b:value)s.append(String.format(Locale.ROOT,"%02x",b&255));return s.toString();}
    private static File exact(File root,String name)throws IOException {
        // Context may supply a legitimate alias of its private files directory.
        // Normalize that trusted parent before checking the untrusted child.
        if(name==null || !name.matches("[A-Za-z0-9][A-Za-z0-9._-]*"))
            throw error("Недопустимое имя файла подготовки игры.");
        File parent=root.getCanonicalFile();
        File f=new File(parent,name);
        if(!f.getCanonicalFile().equals(f))throw error("Небезопасный путь подготовки игры: "+name);
        return f;
    }
    /** Missing manifest means ordinary importer; malformed manifest must never mean fallback. */
    static Manifest inspect(Context context)throws Exception {
        InputStream opened;
        try{opened=context.getAssets().open(MANIFEST);}catch(FileNotFoundException absent){return null;}
        try(InputStream in=opened;ByteArrayOutputStream bytes=new ByteArrayOutputStream()){
            byte[] b=new byte[16384];int n;while((n=in.read(b))!=-1){if(bytes.size()+n>1048576)throw error("Встроенный манифест превышает 1 МиБ.");bytes.write(b,0,n);}
            try{return new Manifest(new JSONObject(new String(bytes.toByteArray(),"UTF-8")));}
            catch(Exception bad){throw new IOException("Повреждён манифест встроенной игры. Установите APK заново: "+bad.getMessage(),bad);}
        }
    }
    private static boolean verified(File f,Entry entry,Cancel cancel)throws Exception {
        if(!f.isFile()||f.length()!=entry.size)return false;
        MessageDigest hash=MessageDigest.getInstance("SHA-256");
        try(InputStream in=new FileInputStream(f)){byte[] b=new byte[262144];int n;while((n=in.read(b))!=-1){cancelled(cancel);hash.update(b,0,n);}}
        return entry.sha256.equals(hex(hash.digest()));
    }
    private static final class Counter { long completed; }
    private static void tick(Progress p,Counter count,Manifest manifest,String name,long n){count.completed+=n;if(p!=null)p.update(name,count.completed,manifest.totalBytes);}
    private static void copyChunk(Context context,Chunk chunk,OutputStream output,MessageDigest fileHash,Cancel cancel,Progress progress,Counter count,Manifest manifest,String name)throws Exception {
        MessageDigest compressed=MessageDigest.getInstance("SHA-256"),plain=MessageDigest.getInstance("SHA-256");
        long compressedRead=0,plainWritten=0;Inflater inflater=chunk.encoding.equals("deflate-raw")?new Inflater(true):null;
        byte[] input=new byte[65536],buffer=new byte[65536];
        try(InputStream asset=context.getAssets().open(chunk.asset)) {
            if(inflater==null){
                int n;while((n=asset.read(input))!=-1){cancelled(cancel);compressedRead+=n;plainWritten+=n;
                    if(compressedRead>chunk.compressedSize||plainWritten>chunk.size)throw error("Блок длиннее манифеста: "+chunk.asset);
                    compressed.update(input,0,n);plain.update(input,0,n);fileHash.update(input,0,n);output.write(input,0,n);tick(progress,count,manifest,name,n);
                }
            }else{
                while(!inflater.finished()) {
                    cancelled(cancel);
                    if(inflater.needsInput()){
                        int n=asset.read(input);if(n<0)throw error("Оборван сжатый блок: "+chunk.asset);
                        if(n==0)continue;compressedRead+=n;if(compressedRead>chunk.compressedSize)throw error("Сжатый блок длиннее манифеста: "+chunk.asset);
                        compressed.update(input,0,n);inflater.setInput(input,0,n);
                    }
                    int n=inflater.inflate(buffer);
                    if(n>0){plainWritten+=n;if(plainWritten>chunk.size)throw error("Распакованный блок длиннее манифеста: "+chunk.asset);
                        plain.update(buffer,0,n);fileHash.update(buffer,0,n);output.write(buffer,0,n);tick(progress,count,manifest,name,n);
                    }else if(inflater.needsDictionary()||(!inflater.finished()&&!inflater.needsInput()))throw error("Повреждён сжатый блок: "+chunk.asset);
                }
                if(inflater.getRemaining()!=0||asset.read()!=-1)throw error("Лишние байты после сжатого блока: "+chunk.asset);
            }
            if(compressedRead!=chunk.compressedSize||plainWritten!=chunk.size||!chunk.compressedSha256.equals(hex(compressed.digest()))||!chunk.sha256.equals(hex(plain.digest())))
                throw error("Повреждён встроенный блок: "+chunk.asset+". Установите APK заново.");
        }catch(FileNotFoundException missing){throw new IOException("В APK отсутствует блок "+chunk.asset+". Установите полный APK заново.",missing);}
        catch(DataFormatException bad){throw new IOException("Повреждено сжатие блока: "+chunk.asset,bad);}
        finally{if(inflater!=null)inflater.end();}
    }
    /** Returns only after all files pass hashes and GameData.check succeeds. */
    static synchronized void prepare(Context context,Progress progress,Cancel cancel)throws Exception {
        File game=GameData.game(context);
        if(game.exists()){
            try{GameData.check(context);}catch(Exception invalid){throw new IOException("Существующая копия игры повреждена. Её файлы и сохранения оставлены без изменений: "+invalid.getMessage(),invalid);}
            return;
        }
        cancelled(cancel);Manifest manifest=inspect(context);if(manifest==null)throw error("В APK нет встроенной игры. Используйте импорт папки.");
        File stage=exact(context.getFilesDir(),"bundled-game-v1");
        if(!stage.isDirectory()&&!stage.mkdir())throw error("Не удалось создать папку подготовки игры.");
        // Do not adopt unrelated data or saves into a new installation.
        Set<String> expected=new HashSet<>();for(Entry f:manifest.files){expected.add(f.name);expected.add(f.name+".part");}expected.add("Savegame");
        File[] children=stage.listFiles();if(children==null)throw error("Не удалось проверить папку подготовки.");
        for(File f:children)if(!expected.contains(f.getName()))throw error("В папке подготовки есть неизвестный файл: "+f.getName());
        Map<String,Boolean> ready=new HashMap<>();long remaining=0;
        for(Entry f:manifest.files){cancelled(cancel);boolean valid=verified(exact(stage,f.name),f,cancel);ready.put(f.name,valid);if(!valid)remaining+=f.size;}
        // Keep spare room for saves/logs and filesystem metadata; resumed valid files cost no extra space.
        long usable=stage.getUsableSpace(),reserve=64L<<20;
        if(usable<remaining+reserve)throw error("Недостаточно места для подготовки игры. Освободите ещё "+((remaining+reserve-usable+(1L<<20)-1)>>20)+" МиБ.");
        Counter count=new Counter();
        for(Entry f:manifest.files){
            cancelled(cancel);File finalFile=exact(stage,f.name),part=exact(stage,f.name+".part");
            if(ready.get(f.name)){if(part.exists()&&!part.delete())throw error("Не удалось убрать неполный подготовленный файл: "+f.name);tick(progress,count,manifest,f.name,f.size);continue;}
            if(finalFile.exists()&&!finalFile.delete())throw error("Не удалось заменить повреждённый подготовленный файл: "+f.name);
            if(part.exists()&&!part.delete())throw error("Не удалось перезапустить неполный файл: "+f.name);
            MessageDigest hash=MessageDigest.getInstance("SHA-256");
            try(FileOutputStream output=new FileOutputStream(part)){
                for(Chunk c:f.chunks){cancelled(cancel);copyChunk(context,c,output,hash,cancel,progress,count,manifest,f.name);}
                output.getFD().sync();
            }
            if(part.length()!=f.size||!f.sha256.equals(hex(hash.digest())))throw error("Не совпала контрольная сумма файла: "+f.name);
            cancelled(cancel);if(!part.renameTo(finalFile))throw error("Не удалось сохранить подготовленный файл: "+f.name);
        }
        cancelled(cancel);
        File saves=exact(stage,"Savegame");
        if(saves.exists()){
            String[] saved=saves.list();if(!saves.isDirectory()||saved==null||saved.length!=0)throw error("В папке подготовки найдены сохранения. Они оставлены без изменений.");
        }else if(!saves.mkdir())throw error("Не удалось создать папку сохранений.");
        // Check supported executable/DLL identity before committing the staging directory.
        GameData.identity(new File(stage,"FlatOut2.exe"),GameData.EXE_SIZE,"MD5",GameData.EXE_MD5);
        GameData.identity(new File(stage,"d3dx9_30.dll"),GameData.DLL_SIZE,"SHA-256",GameData.DLL_SHA);
        cancelled(cancel);if(game.exists()||!stage.renameTo(game))throw error("Не удалось завершить подготовку игры. Повторите запуск.");
        GameData.check(context);GameData.log(context,"bundled-game ready; verified files="+manifest.files.size());
    }
}
