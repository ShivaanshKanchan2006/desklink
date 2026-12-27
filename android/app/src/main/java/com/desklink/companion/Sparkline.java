package com.desklink.companion;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.view.View;
import java.util.List;

/** Small native chart; one sample is a dot, no samples draw nothing. */
final class Sparkline extends View {
    private final Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path line=new Path(),fill=new Path();
    private final List<Double> series;
    private final int color;
    private final float density;
    Sparkline(Context context,List<Double> series,int color){
        super(context);this.series=series;this.color=color;density=getResources().getDisplayMetrics().density;
        setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
    }
    private float y(double value,float top,float bottom){
        return bottom-(float)Math.max(0,Math.min(100,value))*(bottom-top)/100;
    }
    @Override protected void onDraw(Canvas c){
        super.onDraw(c);
        float w=getWidth(),h=getHeight(),inset=density*1.5f;
        int count=series.size();
        if(count==0||w<=2*inset||h<=2*inset)return;
        float bottom=h-inset;
        paint.setColor(color);paint.setStyle(Paint.Style.FILL);
        if(count==1){
            if(Double.isFinite(series.get(0)))c.drawCircle(w-inset,y(series.get(0),inset,bottom),inset,paint);
            return;
        }
        line.rewind();fill.rewind();
        for(int i=0;i<count;i++){
            float x=inset+i*(w-2*inset)/(count-1),y=y(series.get(i),inset,bottom);
            if(i==0)line.moveTo(x,y);else line.lineTo(x,y);
        }
        fill.addPath(line);fill.lineTo(w-inset,h);fill.lineTo(inset,h);fill.close();
        paint.setColor((color&0x00ffffff)|0x16000000);c.drawPath(fill,paint);
        paint.setColor(color);paint.setStyle(Paint.Style.STROKE);paint.setStrokeWidth(density*1.5f);
        paint.setStrokeCap(Paint.Cap.ROUND);paint.setStrokeJoin(Paint.Join.ROUND);c.drawPath(line,paint);
    }
}
