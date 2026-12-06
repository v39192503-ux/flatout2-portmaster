package flatout.com;

import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.util.UUID;

public final class GameSessionTest {
    public static void main(String[] args) throws Exception {
        if(args.length==2){
            boolean acquired;
            try(SavegameLock lock=SavegameLock.acquire(new File(args[0]))){
                acquired=true;
            } catch(IOException busy){
                acquired=false;
            }
            if(acquired!=Boolean.parseBoolean(args[1]))throw new AssertionError("Unexpected interprocess lock state");
            return;
        }
        File directory=Files.createTempDirectory("flatout-session-test").toFile();
        try {
            String active=UUID.randomUUID().toString(),other=UUID.randomUUID().toString();
            if(GameExitRequest.consume(directory,active))throw new AssertionError("Cancel must not record an exit");
            GameExitRequest.confirm(directory,active);
            if(!GameExitRequest.isConfirmed(directory,active))throw new AssertionError("A restored game must know its exit was confirmed");
            if(GameExitRequest.consume(directory,other))throw new AssertionError("A different session must not close");
            if(!GameExitRequest.consume(directory,active)||GameExitRequest.consume(directory,active))throw new AssertionError("A confirmation must be consumed exactly once");
            try(SavegameLock lock=SavegameLock.acquire(directory)){
                try(SavegameLock duplicate=SavegameLock.acquire(directory)){
                    throw new AssertionError("Same-process write acquired the lock twice");
                } catch(IOException expected) {}
                checkChild(directory,false);
            }
            checkChild(directory,true);
            System.out.println("PASS: exit session isolation and save lock across processes");
        } finally {
            for(File child:directory.listFiles())Files.delete(child.toPath());
            Files.delete(directory.toPath());
        }
    }

    private static void checkChild(File directory, boolean available) throws Exception {
        String java=new File(System.getProperty("java.home"),"bin/java").getPath();
        Process probe=new ProcessBuilder(java,"-cp",System.getProperty("java.class.path"),
                GameSessionTest.class.getName(),directory.getPath(),Boolean.toString(available)).inheritIO().start();
        if(probe.waitFor()!=0)throw new AssertionError("Child lock probe failed");
    }
}
