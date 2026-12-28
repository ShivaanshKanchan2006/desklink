package com.desklink.companion;
import android.animation.ValueAnimator;
import android.content.Context;
import android.graphics.*;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.content.res.ColorStateList;
import android.view.View;
import android.view.animation.PathInterpolator;

/** Static, GPU-rendered acrylic look: no bitmap wallpaper, no live blur or per-frame allocation. */
final class Glass {
    private Glass(){}
    static Drawable wallpaper(boolean black){
        return new Drawable(){
            private final Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG);
            private Shader base,blue,violet,lower;
            @Override protected void onBoundsChange(Rect b){
                float w=b.width(),h=b.height();if(w<=0||h<=0)return;
                base=new LinearGradient(0,0,w,h,0xff172b42,0xff0b192d,Shader.TileMode.CLAMP);
                blue=new RadialGradient(w*.03f,h*.35f,w*.46f,0x993b6b9e,0x003b6b9e,Shader.TileMode.CLAMP);
                violet=new RadialGradient(w*.56f,0,w*.53f,0xbb7459c6,0x007459c6,Shader.TileMode.CLAMP);
                lower=new RadialGradient(w*.45f,h*.85f,w*.48f,0x553f3b90,0x003f3b90,Shader.TileMode.CLAMP);
            }
            public void draw(Canvas c){Rect b=getBounds();if(black){c.drawColor(Color.BLACK);return;}if(base==null)return;c.save();c.translate(b.left,b.top);paint.setShader(base);c.drawRect(0,0,b.width(),b.height(),paint);paint.setShader(blue);c.drawRect(0,0,b.width(),b.height(),paint);paint.setShader(violet);c.drawRect(0,0,b.width(),b.height(),paint);paint.setShader(lower);c.drawRect(0,0,b.width(),b.height(),paint);c.restore();}
            public void setAlpha(int a){paint.setAlpha(a);}
            public void setColorFilter(ColorFilter f){paint.setColorFilter(f);}
            public int getOpacity(){return PixelFormat.OPAQUE;}
        };
    }
    static GradientDrawable surface(Context c,int color,int radius,int border){
        float density=c.getResources().getDisplayMetrics().density;
        GradientDrawable d=new GradientDrawable();d.setCornerRadius(radius*density);
        if(color==DeskTheme.SURFACE||color==DeskTheme.ELEVATED||color==DeskTheme.SELECTED){
            int top=color==DeskTheme.SELECTED?0x99406e63:0x526b819f;
            int bottom=color==DeskTheme.SELECTED?0x70407f72:color;
            d.setOrientation(GradientDrawable.Orientation.TOP_BOTTOM);d.setColors(new int[]{top,bottom});
        }else d.setColor(color);
        d.setStroke(Math.max(1,Math.round(density*.75f)),color==DeskTheme.SELECTED?0xff6ae4af:border);return d;
    }
    static RippleDrawable press(Context c,int color,int radius,int border){
        GradientDrawable mask=new GradientDrawable();mask.setColor(Color.WHITE);mask.setCornerRadius(radius*c.getResources().getDisplayMetrics().density);
        return new RippleDrawable(ColorStateList.valueOf(0x337ce9ba),surface(c,color,radius,border),mask);
    }
    static boolean motion(Context c){return ValueAnimator.areAnimatorsEnabled()&&!Connection.prefs(c).getBoolean("reduceMotion",false);}
    static void enter(View v){v.animate().cancel();v.setAlpha(1f);if(!motion(v.getContext()))return;v.setAlpha(.72f);v.animate().alpha(1f).setDuration(150).setInterpolator(new PathInterpolator(.23f,1f,.32f,1f)).start();}
}
