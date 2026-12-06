package flatout.com;

import java.io.File;
import java.nio.file.Files;
import java.util.concurrent.atomic.AtomicBoolean;

/** Synthetic filesystem only; never touches a game's save directory. */
public final class SaveTransferTest {
    private static void check(boolean v,String message){if(!v)throw new AssertionError(message);}
    public static void main(String[] args) throws Exception {
        SaveTransfer.checkListing(false,false);
        try{SaveTransfer.checkListing(true,false);throw new AssertionError("loading provider listing accepted");}catch(java.io.IOException expected){}
        try{SaveTransfer.checkListing(false,true);throw new AssertionError("provider error listing accepted");}catch(java.io.IOException expected){}
        File base=Files.createTempDirectory("save-transfer-test-").toFile();
        File root=new File(base,"Savegame");check(root.mkdir(),"mkdir");
        File outside=new File(base,"outside");check(outside.mkdir(),"outside");
        File important=new File(outside,"keep");Files.write(important.toPath(),new byte[]{1,2});
        File profile=new File(root,"Profile");check(profile.mkdir(),"profile");
        Files.write(new File(profile,"a.dat").toPath(),new byte[]{3});
        SaveTransfer transfer=new SaveTransfer(null,root,new AtomicBoolean());
        try{transfer.deleteEntry("../outside");throw new AssertionError("traversal accepted");}catch(java.io.IOException expected){}
        Files.createSymbolicLink(new File(root,"link").toPath(),outside.toPath());
        try{transfer.deleteEntry("link");throw new AssertionError("symlink accepted");}catch(java.io.IOException expected){}
        check(important.isFile(),"outside data was changed");
        transfer.deleteEntry("Profile");check(!profile.exists(),"profile remains");check(important.isFile(),"outside data removed");
        Files.delete(new File(root,"link").toPath());Files.delete(root.toPath());Files.delete(important.toPath());Files.delete(outside.toPath());Files.delete(base.toPath());
        System.out.println("SaveTransfer synthetic path checks passed");
    }
}
