package nl.lokaal.aiknop;

final class PhysicalFixtureAdmissionTest {
    private static int checked;
    private static final String BUILD="a".repeat(64),CERT="b".repeat(64),OTHER="c".repeat(64);
    private static void check(boolean yes){checked++;if(!yes)throw new AssertionError("case "+checked);}
    public static void main(String[] args){
        check(PhysicalFixtureAdmission.digest("abc".getBytes(java.nio.charset.StandardCharsets.UTF_8)).equals(
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"));
        check(PhysicalFixtureAdmission.digest(null)==null);
        check(PhysicalFixtureAdmission.digest(new byte[0])==null);
        check(PhysicalFixtureAdmission.digest(new byte[65537])==null);
        check(PhysicalFixtureAdmission.buildDigest(null)==null);
        check(PhysicalFixtureAdmission.buildDigest("")==null);
        check(!PhysicalFixtureAdmission.digestPin("0".repeat(64)));
        check(!PhysicalFixtureAdmission.digestPin("A".repeat(64)));
        check(!PhysicalFixtureAdmission.digestPin("b".repeat(63)));
        check(!PhysicalFixtureAdmission.digestPin("b".repeat(65)));
        for(int api:new int[]{0,34,35,36,37})for(int observed:new int[]{0,34,35,36,37})
        for(String pin:new String[]{null,"","0".repeat(64),BUILD})for(String cert:new String[]{null,"",CERT})
        for(String hardware:new String[]{null,"","ranchu","GOLDFISH","qemu64","vbox","qcom"})
        for(String product:new String[]{null,"","sdk_gphone64","other_emulator","s24_fixture"})
        for(String build:new String[]{null,OTHER,BUILD}){
            boolean expected=(api==35||api==36)&&api==observed&&BUILD.equals(pin)&&CERT.equals(cert)&&
                "qcom".equals(hardware)&&"s24_fixture".equals(product)&&BUILD.equals(build);
            check(PhysicalFixtureAdmission.environment(api,pin,cert,observed,hardware,product,build)==expected);
        }
        for(String pin:new String[]{null,"",CERT,OTHER})for(String actual:new String[]{null,CERT,OTHER})
        for(int signers:new int[]{0,1,2})for(int history:new int[]{0,1,2})for(boolean multiple:new boolean[]{false,true}){
            boolean expected=(CERT.equals(pin)||OTHER.equals(pin))&&pin.equals(actual)&&signers==1&&history==1&&!multiple;
            check(PhysicalFixtureAdmission.signer(pin,actual,signers,history,multiple)==expected);
        }
        System.out.println("physical-fixture admission controls passed: "+checked);
    }
}
