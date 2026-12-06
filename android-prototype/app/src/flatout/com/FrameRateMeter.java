package flatout.com;

/** Measures completed game renderer swaps, independent of Android View redraws. */
final class FrameRateMeter {
    private long frames=-1, nanos;
    private float fps=-1;
    void reset(){frames=-1;nanos=0;fps=-1;}
    float sample(long completed,long timeNanos){
        if(completed<0){reset();return fps;}
        if(frames<0||timeNanos<nanos||completed<frames){frames=completed;nanos=timeNanos;fps=-1;return fps;}
        long elapsed=timeNanos-nanos;
        if(elapsed>=500_000_000L){fps=(float)((completed-frames)*1_000_000_000.0/elapsed);frames=completed;nanos=timeNanos;}
        return fps;
    }
}
