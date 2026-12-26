package nl.lokaal.aiknop;

/** Ask the selected browser to run a web search with the user's search
 * engine. Do not write to an address bar or construct a navigation URL. */
final class BrowserSearch {
    static String action(String pkg,String normal){
        switch(pkg){
            case "com.android.chrome":
            case "com.sec.android.app.sbrowser":
            case "org.mozilla.firefox":
            case "com.microsoft.emmx":
                return "android.intent.action.WEB_SEARCH";
            default:return normal;
        }
    }
}
