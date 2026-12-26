set -eu
umask 077
python make_aliases.py
javac --release 8 -cp android.jar -d classes *.java
d8 --min-api 31 --lib android.jar --output . classes/nl/lokaal/aiknop/*.class
aapt package -f -M AndroidManifest.xml -S res -I android.jar -F temp.apk
aapt add temp.apk classes.dex
zipalign -f 4 temp.apk aligned.apk
if [ ! -e local.p12 ]; then
 python -c 'import secrets; print(secrets.token_hex(24))' > .pass
 keytool -genkeypair -keystore local.p12 -storepass:file .pass -alias local -keyalg RSA -keysize 2048 -validity 10000 -dname CN=AI-knop
fi
apksigner sign --ks local.p12 --ks-pass file:.pass --out AI-knop.apk aligned.apk
apksigner verify --verbose AI-knop.apk
