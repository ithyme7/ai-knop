package nl.lokaal.aiknop;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Locale;

/** Additional scope for a separate offline, operator-enrolled fixture pilot.
 * Environment checks are not device attestation. The normal app and owned-AVD
 * study are unchanged. No identifier, raw build data or certificate is stored. */
final class PhysicalFixtureAdmission {
    private PhysicalFixtureAdmission(){}
    static boolean digestPin(String s){
        return s!=null&&s.matches("[0-9a-f]{64}")&&!s.matches("0{64}");
    }
    static String digest(byte[] raw){
        if(raw==null||raw.length==0||raw.length>65536)return null;
        try{
            byte[] d=MessageDigest.getInstance("SHA-256").digest(raw);
            final char[] chars="0123456789abcdef".toCharArray();
            char[] hex=new char[d.length*2];
            for(int i=0;i<d.length;i++){int b=d[i]&255;hex[2*i]=chars[b>>>4];hex[2*i+1]=chars[b&15];}
            return new String(hex);
        }catch(Exception|LinkageError refused){return null;}
    }
    static String buildDigest(String fingerprint){
        if(fingerprint==null||fingerprint.isEmpty()||fingerprint.length()>4096)return null;
        return digest(fingerprint.getBytes(StandardCharsets.UTF_8));
    }
    static boolean enrolled(int api,String expectedBuild,String expectedCertificate){
        return (api==35||api==36)&&digestPin(expectedBuild)&&digestPin(expectedCertificate);
    }
    static boolean environment(int enrolledApi,String expectedBuild,String expectedCertificate,
                               int observedApi,String hardware,String product,String observedBuild){
        if(!enrolled(enrolledApi,expectedBuild,expectedCertificate)||observedApi!=enrolledApi||
                hardware==null||hardware.trim().isEmpty()||product==null||product.trim().isEmpty()||
                !expectedBuild.equals(observedBuild))return false;
        String h=hardware.toLowerCase(Locale.ROOT),p=product.toLowerCase(Locale.ROOT);
        // Reject known AVD product/hardware markers. This cannot establish
        // physical provenance; the independent reviewer must witness it.
        return !h.contains("ranchu")&&!h.contains("goldfish")&&!h.contains("qemu")&&!h.contains("vbox")&&
            !p.startsWith("sdk")&&!p.contains("emulator");
    }
    static boolean signer(String expected,String observed,int apkSigners,int historySigners,boolean multiple){
        return digestPin(expected)&&expected.equals(observed)&&apkSigners==1&&historySigners==1&&!multiple;
    }
}
