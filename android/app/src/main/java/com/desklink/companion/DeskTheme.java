package com.desklink.companion;

/** Shared native palette, including the optional true-black display mode. */
final class DeskTheme {
    static final int INK=0xff101d33, SURFACE=0x283d536e, ELEVATED=0x354b6080, OUTLINE=0x668da8c5;
    static final int TEXT=0xfff0f3f8, MUTED=0xffbccde0, MINT=0xff80f3b0, BLUE=0xff73d2ff,
        VIOLET=0xffd8a4ff, ORANGE=0xffffca87, RED=0xffffa7b5, SELECTED=0x7054b494, ON_MINT=0xff09271f;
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
