package com.desklink.companion;
import android.content.Context;
import android.graphics.*;
import android.view.View;
import android.widget.ImageView;
import org.json.JSONObject;
import java.util.Locale;

/** App launcher artwork from the approved DeskLink mockup; generic actions use native vectors. */
final class LauncherIcon extends View {
    private final String id;
    private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
    private LauncherIcon(Context c,String id){super(c);this.id=id;setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);}
    static View create(Context c,JSONObject action,String glyph,int accent,int size){
        String id=action.optString("id"),name=action.optString("name").toLowerCase(Locale.ROOT);
        boolean named=!action.optBoolean("custom")||ShortcutIcons.automatic(action);int res=0;
        if(id.equals("zen")||named&&name.contains("zen browser"))res=R.drawable.launcher_zen;
        else if(id.equals("terminal")||named&&name.equals("terminal"))res=R.drawable.launcher_terminal;
        else if(id.equals("taskmgr"))res=R.drawable.launcher_taskmgr;
        else if(named&&name.equals("steam"))res=R.drawable.launcher_steam;
        else if(named&&name.equals("spotify"))res=R.drawable.launcher_spotify;
        if(res!=0){ImageView v=new ImageView(c);v.setImageResource(res);v.setScaleType(ImageView.ScaleType.FIT_CENTER);v.setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);return v;}
        if(id.equals("vscode")||named&&name.equals("vs code"))return new LauncherIcon(c,"code");
        if(id.equals("files")||glyph.equals("folder"))return new LauncherIcon(c,"folder");
        if(id.equals("lock"))return new LauncherIcon(c,"lock");
        android.widget.FrameLayout circle=new android.widget.FrameLayout(c);
        circle.setBackground(Glass.surface(c,0x7048788f,Math.max(16,size/2),0x50569cb9));
        LineIcon line=new LineIcon(c,glyph,accent);android.widget.FrameLayout.LayoutParams lp=new android.widget.FrameLayout.LayoutParams(Math.round(size*.55f*c.getResources().getDisplayMetrics().density),Math.round(size*.55f*c.getResources().getDisplayMetrics().density),android.view.Gravity.CENTER);circle.addView(line,lp);return circle;
    }
    private void fill(int a,int b){p.setStyle(Paint.Style.FILL);p.setShader(new LinearGradient(0,4,0,96,a,b,Shader.TileMode.CLAMP));}
    @Override protected void onDraw(Canvas c){super.onDraw(c);c.save();c.scale(getWidth()/100f,getHeight()/100f);
        if(id.equals("folder")){Path path=new Path();path.moveTo(3,23);path.quadTo(3,12,16,12);path.lineTo(38,12);path.quadTo(43,12,50,21);path.lineTo(84,21);path.quadTo(97,21,97,34);path.lineTo(97,87);path.lineTo(3,87);path.close();fill(0xffffd12d,0xffefa808);c.drawPath(path,p);
            fill(0xfffffcf0,0xffffd58a);c.drawRoundRect(14,32,86,67,9,9,p);fill(0xffffdf42,0xffffb600);c.drawRoundRect(3,43,97,94,12,12,p);
        }else if(id.equals("lock")){p.setShader(null);p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(10);p.setColor(0xff67c7ff);c.drawRoundRect(29,9,71,65,24,24,p);fill(0xff74caff,0xff166ad3);c.drawRoundRect(17,40,83,94,13,13,p);p.setShader(null);p.setColor(0xff103555);c.drawCircle(50,62,7,p);c.drawRoundRect(47,63,53,78,3,3,p);
        }else { // VS Code: separate ribbon faces, rather than an intersecting polygon
            Path left=new Path();left.moveTo(5,32);left.lineTo(17,23);left.lineTo(78,70);left.lineTo(78,91);left.close();fill(0xff1a9eea,0xff087abe);c.drawPath(left,p);
            Path upper=new Path();upper.moveTo(5,68);upper.lineTo(17,77);upper.lineTo(78,30);upper.lineTo(78,9);upper.close();fill(0xff36bdff,0xff0586d1);c.drawPath(upper,p);
            Path right=new Path();right.moveTo(77,6);right.lineTo(95,15);right.lineTo(95,85);right.lineTo(77,94);right.lineTo(77,6);right.close();fill(0xff2eb7ff,0xff006cb8);c.drawPath(right,p);
        }
        p.setShader(null);c.restore();}
}
