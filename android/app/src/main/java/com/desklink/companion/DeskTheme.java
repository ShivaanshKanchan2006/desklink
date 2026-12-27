package com.desklink.companion;

/** Shared native palette, including the optional true-black display mode. */
final class DeskTheme {
    static final int INK=0xff0b111b, SURFACE=0xff141e2d, ELEVATED=0xff1b2b3d, OUTLINE=0xff27384a;
    static final int TEXT=0xfff0f3f8, MUTED=0xff9aafc2, MINT=0xff7ce9ba, BLUE=0xff79b9f6,
        VIOLET=0xffc6a8f6, ORANGE=0xffffca87, RED=0xffffa7b5, SELECTED=0xff173b36, ON_MINT=0xff09271f;
    final int bg, card, panel, border;
    DeskTheme(boolean amoled) {
        bg=amoled?0xff000000:INK;
        card=amoled?0xff121920:SURFACE;
        panel=amoled?0xff1b252d:ELEVATED;
        border=amoled?0xff202d37:OUTLINE;
    }
    /** Automatic layout follows the Home mockup; explicit density remains configurable. */
    static int shortcutColumns(int widthDp,int preference) {
        if(preference>=1&&preference<=4)return Math.min(preference+1,widthDp<400?4:5);
        return widthDp>=720?4:widthDp>=540?3:2;
    }
}
