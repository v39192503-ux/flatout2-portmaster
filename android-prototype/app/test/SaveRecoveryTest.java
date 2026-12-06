package flatout.com;
import java.io.*;
import java.nio.file.Files;
public final class SaveRecoveryTest {
    static void check(boolean b,String s){if(!b)throw new AssertionError(s);}
    public static void main(String[] args) throws Exception {
        File base=Files.createTempDirectory("save-recovery-test-").toFile();File root=new File(base,"Savegame");check(root.mkdir(),"root");
        File existing=new File(root,"existing");Files.write(existing.toPath(),new byte[]{9});
        File stage=new File(base,"save-import-00000000-0000-0000-0000-000000000001");check(stage.mkdir(),"stage");
        File payload=new File(stage,"payload");check(payload.mkdir(),"payload");Files.write(new File(payload,"pending").toPath(),new byte[]{1});File moved=new File(root,"moved");Files.write(moved.toPath(),new byte[]{2});
        try(DataOutputStream out=new DataOutputStream(new FileOutputStream(new File(stage,".flatout-save-journal")))){out.writeInt(0x53415631);out.writeInt(2);out.writeUTF("pending");out.writeUTF("moved");}
        SaveTransfer.recoverInterruptedImport(root);
        check(!moved.exists(),"committed entry remained");check(!stage.exists(),"stage remained");check(existing.isFile(),"existing save removed");
        SaveTransfer.recoverInterruptedImport(root);
        File abandoned=new File(base,"save-import-00000000-0000-0000-0000-000000000002");check(abandoned.mkdir(),"abandoned");File abandonedPayload=new File(abandoned,"payload");check(abandonedPayload.mkdir(),"abandoned payload");
        try(DataOutputStream out=new DataOutputStream(new FileOutputStream(new File(abandonedPayload,".flatout-save-journal")))){out.writeInt(0x53415631);out.writeInt(1);out.writeUTF("existing");}
        SaveTransfer.recoverInterruptedImport(root);
        check(existing.isFile(),"provider payload impersonated trusted journal");check(!abandoned.exists(),"abandoned stage retained");
        Files.delete(existing.toPath());Files.delete(root.toPath());Files.delete(base.toPath());
        System.out.println("SaveRecovery synthetic journal rollback passed (directory fsync mocked)");
    }
}
