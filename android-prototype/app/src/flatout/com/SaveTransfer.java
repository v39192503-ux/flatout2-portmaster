package flatout.com;

import android.content.ContentResolver;
import android.database.Cursor;
import android.net.Uri;
import android.os.Bundle;
import android.provider.DocumentsContract;
import java.io.*;
import java.nio.file.Files;
import java.security.MessageDigest;
import java.util.*;
import java.util.concurrent.atomic.AtomicBoolean;

/** Transfers selected files and directories without overwriting existing saves. */
final class SaveTransfer {
    private final ContentResolver resolver;
    private final File root;
    private final AtomicBoolean cancel;
    SaveTransfer(ContentResolver resolver, File root, AtomicBoolean cancel) throws IOException {
        this.resolver=resolver; this.cancel=cancel;
        if(!root.getName().equals("Savegame") || Files.isSymbolicLink(root.toPath()) || !root.isDirectory() ||
           !root.getCanonicalFile().getParentFile().equals(root.getParentFile().getCanonicalFile())) throw new IOException("Недоступна безопасная папка сохранений.");
        this.root=root.getCanonicalFile();
    }
    private void check() throws IOException { if(cancel.get()) throw new IOException("Операция отменена."); }
    private static void name(String s) throws IOException {
        if(s==null||s.length()==0||s.equals(".")||s.equals("..")||s.indexOf('/')>=0||s.indexOf('\\')>=0||s.indexOf('\0')>=0)
            throw new IOException("Недопустимое имя файла.");
    }
    private File local(File parent,String n) throws IOException {
        name(n); File f=new File(parent,n);
        if(Files.isSymbolicLink(f.toPath()) || !f.getCanonicalPath().startsWith(root.getCanonicalPath()+File.separator))
            throw new IOException("Недопустимый путь в сохранениях: "+n);
        return f;
    }
    private static final class Doc {
        final String id,name,mime;
        final long flags,size;
        Doc(String id,String name,String mime,long flags,long size){
            this.id=id;this.name=name;this.mime=mime;this.flags=flags;this.size=size;
        }
    }
    private Uri uri(Uri tree,String id){return DocumentsContract.buildDocumentUriUsingTree(tree,id);}
    static void checkListing(boolean loading,boolean error) throws IOException {
        if(loading||error)throw new IOException("Поставщик вернул неполный список файлов. Повторите операцию позже.");
    }
    private static void checkExtras(Cursor cursor) throws IOException {
        Bundle extras=cursor.getExtras();
        if(extras!=null)checkListing(extras.getBoolean(DocumentsContract.EXTRA_LOADING,false),extras.containsKey(DocumentsContract.EXTRA_ERROR));
    }
    private List<Doc> children(Uri tree,String id) throws IOException {
        ArrayList<Doc> out=new ArrayList<>(); HashSet<String> names=new HashSet<>();
        Uri u=DocumentsContract.buildChildDocumentsUriUsingTree(tree,id);
        String[] p={DocumentsContract.Document.COLUMN_DOCUMENT_ID,DocumentsContract.Document.COLUMN_DISPLAY_NAME,DocumentsContract.Document.COLUMN_MIME_TYPE,DocumentsContract.Document.COLUMN_FLAGS,DocumentsContract.Document.COLUMN_SIZE};
        try(Cursor c=resolver.query(u,p,null,null,null)){
            if(c==null)throw new IOException("Не удалось прочитать выбранную папку.");
            checkExtras(c);
            while(c.moveToNext()) {String i=c.getString(0),n=c.getString(1),m=c.getString(2);if(!c.isNull(3)&&(c.getLong(3)&DocumentsContract.Document.FLAG_PARTIAL)!=0)throw new IOException("Поставщик вернул неполный файл: "+n);name(n);if(i==null||m==null||!names.add(n))throw new IOException("Некорректное или повторное имя в выбранной папке: "+n);out.add(new Doc(i,n,m,c.isNull(3)?0:c.getLong(3),c.isNull(4)?-1:c.getLong(4)));}
            checkExtras(c);
        } catch(SecurityException e){throw new IOException("Нет доступа к выбранной папке.",e);} return out;
    }
    String[] listNames(Uri tree) throws IOException {List<Doc> docs=children(tree,DocumentsContract.getTreeDocumentId(tree));String[] names=new String[docs.size()];for(int i=0;i<names.length;i++)names[i]=docs.get(i).name;Arrays.sort(names,String.CASE_INSENSITIVE_ORDER);return names;}
    private static boolean dir(Doc d){return DocumentsContract.Document.MIME_TYPE_DIR.equals(d.mime);}
    private static void checkSize(File file,long size) throws IOException {
        if(size>=0&&file.length()!=size)throw new IOException("Поставщик вернул файл другого размера: "+file.getName());
    }
    private byte[] digest(InputStream in) throws Exception { if(in==null)throw new IOException("Не удалось прочитать файл."); try(InputStream input=in){MessageDigest md=MessageDigest.getInstance("SHA-256");byte[] b=new byte[65536];int n;while((n=input.read(b))!=-1){check();md.update(b,0,n);}return md.digest();} }
    private byte[] copy(InputStream in,OutputStream out) throws Exception {
        if(in==null||out==null)throw new IOException("Не удалось открыть файл.");
        try(InputStream a=in;OutputStream b=out){MessageDigest md=MessageDigest.getInstance("SHA-256");byte[] buf=new byte[65536];int n;while((n=a.read(buf))!=-1){check();b.write(buf,0,n);md.update(buf,0,n);}b.flush();return md.digest();}
    }
    private byte[] copyToLocal(InputStream input,File file) throws Exception {
        if(input==null)throw new IOException("Не удалось открыть исходный файл.");
        try(InputStream in=input;FileOutputStream out=new FileOutputStream(file)){MessageDigest md=MessageDigest.getInstance("SHA-256");byte[] buf=new byte[65536];int n;while((n=in.read(buf))!=-1){check();out.write(buf,0,n);md.update(buf,0,n);}out.flush();out.getFD().sync();return md.digest();}
    }
    private void exportDir(File src,Uri tree,String id,int depth,Set<String> selected) throws Exception {
        check();if(depth>64)throw new IOException("Слишком глубокая структура папок.");File[] files=src.listFiles();if(files==null)throw new IOException("Не удалось прочитать сохранения.");
        for(File f:files){if(depth==0&&!selected.contains(f.getName()))continue;check();File checked=local(src,f.getName());if(!checked.equals(f)||Files.isSymbolicLink(f.toPath()))throw new IOException("Ссылка в папке сохранений запрещена.");
            String mime=f.isDirectory()?DocumentsContract.Document.MIME_TYPE_DIR:"application/octet-stream";
            if(!f.isDirectory()&&!f.isFile())throw new IOException("Неподдерживаемый файл: "+f.getName());
            Uri dest=DocumentsContract.createDocument(resolver,uri(tree,id),mime,f.getName());if(dest==null)throw new IOException("Не удалось создать: "+f.getName());
            String child=DocumentsContract.getDocumentId(dest);
            if(f.isDirectory())exportDir(f,tree,child,depth+1,selected);else {byte[] hash=copy(new FileInputStream(f),resolver.openOutputStream(dest,"w"));if(!Arrays.equals(hash,digest(resolver.openInputStream(dest))))throw new IOException("Ошибка проверки: "+f.getName());}
        }
    }
    private void verify(Uri tree,String id,File folder,Set<String> ancestors,int depth,Set<String> selected,boolean filterDocs) throws Exception {
        check();if(depth>64||!ancestors.add(id))throw new IOException("Цикл или слишком глубокая структура папок.");
        try {List<Doc> docs=children(tree,id);File[] localFiles=folder.listFiles();if(localFiles==null)throw new IOException("Содержимое изменилось во время проверки.");int expected=depth==0?selected.size():localFiles.length;int actual=0;for(Doc d:docs)if(depth!=0||!filterDocs||selected.contains(d.name))actual++;if(actual!=expected)throw new IOException("Содержимое изменилось во время проверки.");
            for(Doc d:docs){if(depth==0&&filterDocs&&!selected.contains(d.name))continue;if(depth==0&&!selected.contains(d.name))throw new IOException("Неожиданное имя в копии: "+d.name);check();File f=new File(folder,d.name);name(d.name);if(Files.isSymbolicLink(f.toPath()))throw new IOException("Ссылка запрещена: "+d.name);
                if(dir(d)){if(!f.isDirectory())throw new IOException("Структура изменилась: "+d.name);verify(tree,d.id,f,ancestors,depth+1,selected,false);}
                else {checkSize(f,d.size);if(!f.isFile()||!Arrays.equals(digest(resolver.openInputStream(uri(tree,d.id))),digest(new FileInputStream(f))))throw new IOException("Файл изменился или не прошёл проверку: "+d.name);}
            }
        }finally{ancestors.remove(id);}
    }
    private static final String JOURNAL=".flatout-save-journal";
    private static void syncDir(File directory) throws IOException {
        java.io.FileDescriptor fd=null;
        try {fd=android.system.Os.open(directory.getPath(),android.system.OsConstants.O_RDONLY,0);android.system.Os.fsync(fd);}
        catch(android.system.ErrnoException e){throw new IOException("Не удалось надёжно сохранить состояние копирования.",e);}
        finally {if(fd!=null)try{android.system.Os.close(fd);}catch(android.system.ErrnoException ignored){}}
    }
    /** Caller must hold SavegameLock. Roll back only entries from an interrupted import. */
    static void recoverInterruptedImport(File saveRoot) throws IOException {
        if(!saveRoot.isDirectory())return;
        SaveTransfer transfer=new SaveTransfer(null,saveRoot,new AtomicBoolean());File parent=transfer.root.getParentFile();
        File[] stages=parent.listFiles((dir,n)->n.matches("save-import-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"));
        if(stages==null)throw new IOException("Не удалось проверить незавершённые операции сохранений.");
        for(File stage:stages){
            if(Files.isSymbolicLink(stage.toPath())||!stage.isDirectory()||!stage.getCanonicalFile().getParentFile().equals(parent))throw new IOException("Недопустимая временная папка сохранений.");
            File journal=new File(stage,JOURNAL),payload=new File(stage,"payload");
            if(!journal.exists()){
                if(Files.isSymbolicLink(journal.toPath()))throw new IOException("Недопустимый журнал сохранений.");
                File[] abandoned=stage.listFiles();if(abandoned==null)throw new IOException("Не удалось проверить временную папку.");
                boolean known=true;for(File f:abandoned)if((!f.getName().equals("payload")&&!f.getName().equals(JOURNAL+".part"))||Files.isSymbolicLink(f.toPath()))known=false;
                if(known){deleteStage(stage);syncDir(parent);}continue;
            }
            if(Files.isSymbolicLink(payload.toPath())||!payload.isDirectory())throw new IOException("Недопустимая папка копирования сохранений.");
            if(Files.isSymbolicLink(journal.toPath())||!journal.isFile())throw new IOException("Недопустимый журнал сохранений.");
            ArrayList<String> names=new ArrayList<>();HashSet<String> unique=new HashSet<>();
            try(DataInputStream in=new DataInputStream(new FileInputStream(journal))){if(in.readInt()!=0x53415631)throw new IOException("Неверный журнал сохранений.");int count=in.readInt();if(count<1||count>10000)throw new IOException("Неверный размер журнала сохранений.");for(int i=0;i<count;i++){String n=in.readUTF();name(n);if(!unique.add(n))throw new IOException("Неверное имя в журнале сохранений.");names.add(n);}if(in.read()!=-1)throw new IOException("Неверный журнал сохранений.");}
            for(String n:names){File staged=new File(payload,n),target=transfer.local(transfer.root,n);if(Files.isSymbolicLink(staged.toPath()))throw new IOException("Недопустимая ссылка во временной папке.");if(staged.exists()&&target.exists())throw new IOException("Конфликт восстановления сохранений: "+n);}
            for(String n:names){File staged=new File(payload,n),target=transfer.local(transfer.root,n);if(!staged.exists()&&target.exists())transfer.deleteLocal(target);}
            syncDir(transfer.root);deleteStage(stage);syncDir(parent);
        }
    }
    private static final class Deletion { final String id,parent; final File local; final long flags; Deletion(String id,String parent,File local,long flags){this.id=id;this.parent=parent;this.local=local;this.flags=flags;} }
    private boolean collectVerifiedFiles(Uri tree,String id,File folder,Set<String> selected,int depth,Set<String> ancestors,Set<String> seen,List<Deletion> files) throws Exception {
        check();if(depth>64||!ancestors.add(id))throw new IOException("Цикл или слишком глубокая структура папок.");
        boolean hasDirectories=false;
        try {
            List<Doc> docs=children(tree,id);File[] contents=folder.listFiles();if(contents==null)throw new IOException("Не удалось проверить копию.");
            int expected=depth==0?selected.size():contents.length,actual=0;
            for(Doc d:docs)if(depth!=0||selected.contains(d.name))actual++;
            if(actual!=expected)throw new IOException("Исходные файлы изменились после копирования.");
            for(Doc d:docs){if(depth==0&&!selected.contains(d.name))continue;check();File f=local(folder,d.name);
                if(dir(d)) {if(!f.isDirectory())throw new IOException("Структура изменилась: "+d.name);hasDirectories=true;collectVerifiedFiles(tree,d.id,f,selected,depth+1,ancestors,seen,files);}
                else {checkSize(f,d.size);if(!seen.add(d.id))throw new IOException("Один исходный файл указан несколько раз.");if(!f.isFile()||!Arrays.equals(digest(resolver.openInputStream(uri(tree,d.id))),digest(new FileInputStream(f))))throw new IOException("Исходный файл изменился: "+d.name);files.add(new Deletion(d.id,id,f,d.flags));}
            }
        } finally {ancestors.remove(id);}
        return hasDirectories;
    }
    // Imported files are staged beside Savegame, then committed only after a full verification.
    boolean importSet(Uri tree,boolean move,Set<String> selected) throws Exception {
        String id=DocumentsContract.getTreeDocumentId(tree);List<Doc> sources=children(tree,id);sources.removeIf(d->!selected.contains(d.name));if(sources.size()!=selected.size())throw new IOException("Выбранные элементы изменились.");if(sources.isEmpty())throw new IOException("Выбранная папка пуста.");
        File stage=new File(root.getParentFile(),"save-import-"+UUID.randomUUID());if(!stage.mkdir())throw new IOException("Не удалось создать временную папку.");File payload=new File(stage,"payload");if(!payload.mkdir())throw new IOException("Не удалось создать временную папку копирования.");
        ArrayList<File> committed=new ArrayList<>();boolean complete=false,hasDirectories=false;
        try {
            // Use a separate transfer rooted at the staging directory through an explicit staging name.
            importStage(tree,id,payload,new HashSet<String>(),0,selected);
            verify(tree,id,payload,new HashSet<String>(),0,selected,true);
            File[] staged=payload.listFiles();if(staged==null||staged.length==0||staged.length>10000)throw new IOException("Не удалось прочитать временную папку.");
            for(File f:staged){File target=local(root,f.getName());if(target.exists())throw new IOException("Файл уже существует: "+f.getName()+". Существующие сохранения не заменены.");}
            check();File journal=new File(stage,JOURNAL),journalPart=new File(stage,JOURNAL+".part");
            try(FileOutputStream raw=new FileOutputStream(journalPart);DataOutputStream out=new DataOutputStream(raw)){out.writeInt(0x53415631);out.writeInt(staged.length);for(File f:staged)out.writeUTF(f.getName());out.flush();raw.getFD().sync();}
            if(!journalPart.renameTo(journal))throw new IOException("Не удалось сохранить журнал копирования.");syncDir(stage);syncDir(stage.getParentFile());
            for(File f:staged){check();File target=local(root,f.getName());if(target.exists()||!f.renameTo(target))throw new IOException("Не удалось завершить копирование: "+f.getName());committed.add(target);}
            syncDir(root);syncDir(payload);if(!journal.delete())throw new IOException("Не удалось завершить журнал копирования.");complete=true;syncDir(stage);
            if(move){
                ArrayList<Deletion> files=new ArrayList<>();
                hasDirectories=collectVerifiedFiles(tree,id,root,selected,0,new HashSet<String>(),new HashSet<String>(),files);
                for(Deletion file:files)if((file.flags&(DocumentsContract.Document.FLAG_SUPPORTS_REMOVE|DocumentsContract.Document.FLAG_SUPPORTS_DELETE))==0)throw new IOException("Копия сохранена, но поставщик не разрешает удаление исходного файла: "+file.local.getName());
                for(Deletion file:files){check();if(!Arrays.equals(digest(resolver.openInputStream(uri(tree,file.id))),digest(new FileInputStream(file.local))))throw new IOException("Копия сохранена, исходный файл изменился: "+file.local.getName());
                    boolean removed=(file.flags&DocumentsContract.Document.FLAG_SUPPORTS_REMOVE)!=0?DocumentsContract.removeDocument(resolver,uri(tree,file.id),uri(tree,file.parent)):DocumentsContract.deleteDocument(resolver,uri(tree,file.id));if(!removed)throw new IOException("Копия проверена, но не удалось удалить исходный файл: "+file.local.getName());}
            }
        } finally {if(!complete){for(File f:committed)deleteLocal(f);if(!committed.isEmpty())syncDir(root);}deleteStage(stage);}
        return hasDirectories;
    }
    private void importStage(Uri tree,String id,File dst,Set<String> ancestors,int depth,Set<String> selected) throws Exception {
        check();if(depth>64||!ancestors.add(id))throw new IOException("Цикл или слишком глубокая структура папок.");
        try{for(Doc d:children(tree,id)){if(depth==0&&!selected.contains(d.name))continue;check();File f=new File(dst,d.name);name(d.name);if(f.exists()||Files.isSymbolicLink(f.toPath()))throw new IOException("Повторное имя: "+d.name);
            if(dir(d)){if(!f.mkdir())throw new IOException("Не удалось создать папку: "+d.name);importStage(tree,d.id,f,ancestors,depth+1,selected);}
            else {byte[] h=copyToLocal(resolver.openInputStream(uri(tree,d.id)),f);checkSize(f,d.size);if(!Arrays.equals(h,digest(new FileInputStream(f))))throw new IOException("Ошибка проверки: "+d.name);}
        }syncDir(dst);}finally{ancestors.remove(id);}
    }

    void importFile(Uri source) throws Exception {
        String[] columns={DocumentsContract.Document.COLUMN_DISPLAY_NAME,
                DocumentsContract.Document.COLUMN_MIME_TYPE,DocumentsContract.Document.COLUMN_FLAGS,DocumentsContract.Document.COLUMN_SIZE};
        String filename;
        long size;
        try(Cursor cursor=resolver.query(source,columns,null,null,null)){
            if(cursor==null)throw new IOException("Не удалось прочитать выбранный файл.");
            checkExtras(cursor);
            if(!cursor.moveToFirst())throw new IOException("Выбранный файл недоступен.");
            filename=cursor.getString(0);
            size=cursor.isNull(3)?-1:cursor.getLong(3);
            if(DocumentsContract.Document.MIME_TYPE_DIR.equals(cursor.getString(1))
                    ||(!cursor.isNull(2)&&(cursor.getLong(2)&DocumentsContract.Document.FLAG_PARTIAL)!=0)){
                throw new IOException("Поставщик не вернул целый файл.");
            }
            checkExtras(cursor);
        }
        File target=local(root,filename);
        if(target.exists())throw new IOException("Файл уже существует. Сохранение оставлено без изменений.");
        File stage=new File(root.getParentFile(),"save-import-"+UUID.randomUUID());
        if(!stage.mkdir())throw new IOException("Не удалось создать временную папку.");
        try {
            File payload=new File(stage,"payload");
            if(!payload.mkdir())throw new IOException("Не удалось подготовить временную копию.");
            File incoming=new File(payload,filename);
            byte[] hash=copyToLocal(resolver.openInputStream(source),incoming);
            checkSize(incoming,size);
            if(!Arrays.equals(hash,digest(new FileInputStream(incoming))))throw new IOException("Копия файла не прошла проверку.");
            check();
            if(target.exists()||!incoming.renameTo(target))throw new IOException("Не удалось сохранить проверенную копию.");
            syncDir(root);
        } finally { deleteStage(stage); }
    }

    void exportSet(Uri tree,boolean move,Set<String> selected) throws Exception {
        if(selected.isEmpty())throw new IOException("Выберите хотя бы один элемент.");
        for(String name:selected)if(!local(root,name).exists())throw new IOException("Выбранный элемент исчез: "+name);
        String parent=DocumentsContract.getTreeDocumentId(tree);
        String destination=null;
        for(Doc doc:children(tree,parent)){
            if(!doc.name.equals("Savegame"))continue;
            if(!dir(doc))throw new IOException("Имя Savegame уже занято файлом.");
            destination=doc.id;
        }
        if(destination==null){
            check();
            Uri created=DocumentsContract.createDocument(resolver,uri(tree,parent),DocumentsContract.Document.MIME_TYPE_DIR,"Savegame");
            if(created==null)throw new IOException("Не удалось создать папку Savegame.");
            String id=DocumentsContract.getDocumentId(created);
            for(Doc doc:children(tree,parent))if(doc.id.equals(id)&&doc.name.equals("Savegame")&&dir(doc))destination=id;
            if(destination==null)throw new IOException("Поставщик изменил имя папки. Созданная папка оставлена в месте назначения.");
        }
        for(Doc doc:children(tree,destination)){
            if(selected.contains(doc.name))throw new IOException("Элемент с таким именем уже существует: "+doc.name);
        }
        try {
            exportDir(root,tree,destination,0,selected);
            verify(tree,destination,root,new HashSet<String>(),0,selected,true);
        }catch(Exception error){
            throw new IOException("Копирование не завершено. Созданные элементы оставлены в выбранной папке. "+error.getMessage(),error);
        }
        if(move)for(String name:selected){check();deleteLocal(local(root,name));}
    }
    void deleteEntry(String n) throws Exception {check();deleteLocal(local(root,n));}
    private void deleteLocal(File f) throws IOException {if(Files.isSymbolicLink(f.toPath()))throw new IOException("Удаление ссылки запрещено.");if(f.isDirectory()){File[] a=f.listFiles();if(a==null)throw new IOException("Не удалось прочитать: "+f.getName());for(File c:a)deleteLocal(local(f,c.getName()));}if(!f.delete())throw new IOException("Не удалось удалить: "+f.getName());}
    private static void deleteStage(File f) throws IOException {if(Files.isSymbolicLink(f.toPath()))throw new IOException("Ссылка во временной папке.");if(f.isDirectory()){File[] a=f.listFiles();if(a==null)throw new IOException("Не удалось очистить временную папку.");for(File c:a)deleteStage(c);}if(!f.delete())throw new IOException("Не удалось очистить временную папку: "+f.getName());}
}
