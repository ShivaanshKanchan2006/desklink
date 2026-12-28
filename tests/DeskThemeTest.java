package com.desklink.companion;

public final class DeskThemeTest {
    private static void check(boolean condition,String message){if(!condition)throw new AssertionError(message);}
    private static double channel(int value){double c=value/255.0;return c<=.04045?c/12.92:Math.pow((c+.055)/1.055,2.4);}
    private static double luminance(int color){return .2126*channel((color>>16)&255)+.7152*channel((color>>8)&255)+.0722*channel(color&255);}
    private static double contrast(int first,int second){double a=luminance(first),b=luminance(second);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);}
    private static int composite(int color,int background){int a=color>>>24,r=0xff000000;for(int shift:new int[]{0,8,16})r|=((((color>>shift)&255)*a+((background>>shift)&255)*(255-a)+127)/255)<<shift;return r;}
    public static void main(String[] args){
        DeskTheme normal=new DeskTheme(false),oled=new DeskTheme(true);
        check(normal.bg==0xff101d33 && normal.card==0x283d536e && normal.panel==0x354b6080 && normal.border==0x668da8c5,"approved palette");
        check(oled.bg==0xff000000 && oled.card!=oled.bg && oled.panel!=oled.card,"AMOLED surfaces remain distinct");
        for(int surface:new int[]{normal.bg,composite(normal.card,normal.bg),composite(normal.panel,normal.bg),oled.bg,oled.card,oled.panel}){
            for(int fg:new int[]{DeskTheme.TEXT,DeskTheme.MUTED,DeskTheme.MINT,DeskTheme.BLUE,DeskTheme.VIOLET,DeskTheme.ORANGE,DeskTheme.RED})
                check(contrast(fg,surface)>=4.5,"text contrast");
        }
        check(contrast(DeskTheme.MINT,composite(DeskTheme.SELECTED,normal.bg))>=4.5,"selected tab contrast");
        for(int width:new int[]{320,360,390,430,539})check(DeskTheme.shortcutColumns(width,0)==2,"phone uses horizontal two-column tiles");
        check(DeskTheme.shortcutColumns(540,0)==3 && DeskTheme.shortcutColumns(720,0)==4,"wide display adapts");
        for(int preference=1;preference<=4;preference++)check(DeskTheme.shortcutColumns(430,preference)==preference+1,"explicit density retained");
        check(DeskTheme.shortcutColumns(320,4)==4,"small-width cap");
        System.out.println("DeskTheme tests passed");
    }
}
