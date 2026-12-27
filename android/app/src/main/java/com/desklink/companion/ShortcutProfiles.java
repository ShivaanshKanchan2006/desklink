package com.desklink.companion;

import java.util.Arrays;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;

/** Profile preferences affect only pinned actions, never the shared action catalog. */
final class ShortcutProfiles {
    static final String[] NAMES={"General","Coding","Gaming","Study"};
    static String normalize(String value){return Arrays.asList(NAMES).contains(value)?value:"General";}
    static Set<String> pins(String profile,String saved,Set<String> legacy){
        LinkedHashSet<String> result=new LinkedHashSet<>();
        if(saved!=null){for(String s:saved.split(","))if(!s.isEmpty())result.add(s);return result;}
        if("General".equals(profile)&&legacy!=null){result.addAll(legacy);return result;}
        String[] defaults;
        switch(normalize(profile)){
            case "Gaming":defaults=new String[]{"taskmgr","playpause","mute","lock","settings"};break;
            case "Coding":defaults=new String[]{"vscode","terminal","files","zen","taskmgr","lock"};break;
            case "Study":defaults=new String[]{"zen","files","vscode","mute","lock"};break;
            default:defaults=new String[]{"zen","vscode","terminal","files","playpause","mute","lock","taskmgr"};
        }
        result.addAll(Arrays.asList(defaults));return result;
    }
    static Set<String> reorder(Set<String> saved,List<String> visible){
        LinkedHashSet<String> result=new LinkedHashSet<>(visible);
        result.addAll(saved);return result;
    }
    static boolean matches(String query,String name,String type){
        String text=(name+" "+type).toLowerCase(Locale.ROOT);
        for(String term:query.trim().toLowerCase(Locale.ROOT).split("\\s+"))if(!text.contains(term))return false;
        return true;
    }
}
