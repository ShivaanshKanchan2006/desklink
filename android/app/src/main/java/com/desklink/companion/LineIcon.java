package com.desklink.companion;

import android.content.Context;
import android.widget.ImageView;

/** Native vector assets converted from the Lucide outline icon collection.
 * No icon library or font dependency is required at runtime. */
final class LineIcon extends ImageView {
    LineIcon(Context context,String name,int color){
        super(context);setImageResource(resource(name));setColorFilter(color);
        setScaleType(ScaleType.FIT_CENTER);setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
    }
    private static int resource(String name){
        switch(name==null?"app":name){
            case "home":return R.drawable.dl_home;
            case "system":return R.drawable.dl_system;
            case "ram":return R.drawable.dl_ram;
            case "gpu":return R.drawable.dl_gpu;
            case "laptop":return R.drawable.dl_laptop;
            case "battery":return R.drawable.dl_battery;
            case "network":return R.drawable.dl_network;
            case "shortcuts":return R.drawable.dl_shortcuts;
            case "control":return R.drawable.dl_control;
            case "inbox":return R.drawable.dl_inbox;
            case "terminal":return R.drawable.dl_terminal;
            case "folder":return R.drawable.dl_folder;
            case "code":return R.drawable.dl_code;
            case "leaf":return R.drawable.dl_leaf;
            case "activity":return R.drawable.dl_activity;
            case "settings":return R.drawable.dl_settings;
            case "edit":return R.drawable.dl_edit;
            case "volume":return R.drawable.dl_volume;
            case "play":return R.drawable.dl_play;
            case "lock":return R.drawable.dl_lock;
            case "chevron":return R.drawable.dl_chevron;
            case "back":return R.drawable.dl_back;
            case "list":return R.drawable.dl_list;
            case "temperature":return R.drawable.dl_temperature;
            case "music":return R.drawable.dl_music;
            case "pointer":return R.drawable.dl_pointer;
            case "clipboard":return R.drawable.dl_clipboard;
            case "upload":return R.drawable.dl_upload;
            case "download":return R.drawable.dl_download;
            case "file":return R.drawable.dl_file;
            case "refresh":return R.drawable.dl_refresh;
            case "app":return R.drawable.dl_app;
            case "disk":return R.drawable.dl_disk;
            case "bell":return R.drawable.dl_bell;
            case "check":return R.drawable.dl_check;
            case "warning":return R.drawable.dl_warning;
            case "error":return R.drawable.dl_error;
            case "up":return R.drawable.dl_up;
            case "down":return R.drawable.dl_down;
            case "previous":return R.drawable.dl_previous;
            case "next":return R.drawable.dl_next;
            case "pause":return R.drawable.dl_pause;
            case "keyboard":return R.drawable.dl_keyboard;
            case "send":return R.drawable.dl_send;
            case "image":return R.drawable.dl_image;
            case "document":return R.drawable.dl_document;
            case "logout":return R.drawable.dl_logout;
            case "user":return R.drawable.dl_user;
            case "more":return R.drawable.dl_more;
            case "plus":return R.drawable.dl_plus;
            case "bolt":return R.drawable.dl_bolt;
            case "globe":return R.drawable.dl_globe;
            case "star":return R.drawable.dl_star;
            case "mouse":return R.drawable.dl_mouse;
            case "scroll":return R.drawable.dl_scroll;
            case "wifi":return R.drawable.dl_network;
            case "close":return R.drawable.dl_close;
            default:return R.drawable.dl_app;
        }
    }
}
