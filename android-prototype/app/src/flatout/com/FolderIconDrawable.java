package flatout.com;

import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.ColorFilter;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.PixelFormat;
import android.graphics.Rect;
import android.graphics.drawable.Drawable;

/** Resource-free vector folder icon. */
public final class FolderIconDrawable extends Drawable {
    private final Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path path=new Path();
    public FolderIconDrawable(){paint.setColor(Color.WHITE);paint.setStyle(Paint.Style.STROKE);paint.setStrokeWidth(1.6f);paint.setStrokeJoin(Paint.Join.ROUND);}
    @Override public void draw(Canvas canvas){Rect b=getBounds();canvas.save();canvas.translate(b.left,b.top);canvas.scale(b.width()/24f,b.height()/24f);path.reset();path.moveTo(2,7);path.lineTo(2,5);path.quadTo(2,4,3,4);path.lineTo(9,4);path.lineTo(12,7);path.lineTo(21,7);path.quadTo(22,7,22,8);path.lineTo(22,19);path.quadTo(22,20,21,20);path.lineTo(3,20);path.quadTo(2,20,2,19);path.close();canvas.drawPath(path,paint);path.reset();path.moveTo(2,9);path.lineTo(22,9);canvas.drawPath(path,paint);canvas.restore();}
    @Override public void setAlpha(int alpha){paint.setAlpha(alpha);invalidateSelf();}
    @Override public void setColorFilter(ColorFilter filter){paint.setColorFilter(filter);invalidateSelf();}
    @Override public int getOpacity(){return PixelFormat.TRANSLUCENT;}
}
