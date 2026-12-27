package com.desklink.companion;

import java.util.*;

public class ShortcutProfilesTest {
    private static void check(boolean condition,String message){if(!condition)throw new AssertionError(message);}
    public static void main(String[] args){
        check(ShortcutProfiles.normalize("missing").equals("General"),"Invalid profile must recover");
        Set<String> gaming=ShortcutProfiles.pins("Gaming",null,null);
        Set<String> coding=ShortcutProfiles.pins("Coding",null,null);
        check(gaming.contains("playpause")&&!gaming.contains("vscode"),"Gaming defaults");
        check(coding.contains("vscode")&&!coding.contains("playpause"),"Coding defaults");
        check(!ShortcutProfiles.pins("Study",null,null).isEmpty(),"Study defaults");
        check(ShortcutProfiles.pins("General","",null).isEmpty(),"Explicit empty pins remain empty");
        check(ShortcutProfiles.pins("General",null,Set.of("custom-a")).contains("custom-a"),"Legacy migration");
        for(String profile:ShortcutProfiles.NAMES){
            check(ShortcutProfiles.pins(profile,"custom-a,files,custom-a",null).equals(Set.of("custom-a","files")),"Saved pins per profile");
            check(ShortcutProfiles.matches("task manager","Task Manager","System app"),"Shared search works regardless of profile");
        }
        check(new ArrayList<>(ShortcutProfiles.reorder(new LinkedHashSet<>(Arrays.asList("a","missing","b")),Arrays.asList("b","a"))).equals(Arrays.asList("b","a","missing")),"Reorder preserves missing pins");
        check(ShortcutProfiles.matches("  APP   task  ","Task Manager","System app"),"Multiword case-insensitive search");
        check(!ShortcutProfiles.matches("music","Files","System app"),"No unrelated matches");
        System.out.println("ShortcutProfiles regression checks passed");
    }
}
