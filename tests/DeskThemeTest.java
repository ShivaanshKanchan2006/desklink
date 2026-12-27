package com.desklink.companion;

public final class DeskThemeTest {
    private static void check(boolean condition,String message){if(!condition)throw new AssertionError(message);}
    private static double channel(int value){double c=value/255.0;return c<=.04045?c/12.92:Math.pow((c+.055)/1.055,2.4);}
    private static double luminance(int color){return .2126*channel((color>>16)&255)+.7152*channel((color>>8)&255)+.0722*channel(color&255);}
    private static double contrast(int first,int second){double a=luminance(first),b=luminance(second);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);}
    public static void main(String[] args){
        DeskTheme normal=new DeskTheme(false),oled=new DeskTheme(true);
        check(normal.bg==0xff0b111b && normal.card==0xff141e2d && normal.panel==0xff1b2b3d && normal.border==0xff27384a,"approved palette");
        check(oled.bg==0xff000000 && oled.card!=oled.bg && oled.panel!=oled.card,"AMOLED surfaces remain distinct");
        for(int surface:new int[]{normal.bg,normal.card,normal.panel,oled.bg,oled.card,oled.panel}){
            for(int fg:new int[]{DeskTheme.TEXT,DeskTheme.MUTED,DeskTheme.MINT,DeskTheme.BLUE,DeskTheme.VIOLET,DeskTheme.ORANGE,DeskTheme.RED})
                check(contrast(fg,surface)>=4.5,"text contrast");
        }
        check(contrast(DeskTheme.MINT,DeskTheme.SELECTED)>=4.5,"selected tab contrast");
        for(int width:new int[]{320,360,390,430,539})check(DeskTheme.shortcutColumns(width,0)==2,"phone uses horizontal two-column tiles");
        check(DeskTheme.shortcutColumns(540,0)==3 && DeskTheme.shortcutColumns(720,0)==4,"wide display adapts");
        for(int preference=1;preference<=4;preference++)check(DeskTheme.shortcutColumns(430,preference)==preference+1,"explicit density retained");
        check(DeskTheme.shortcutColumns(320,4)==4,"small-width cap");
        System.out.println("DeskTheme tests passed");
    }
}
