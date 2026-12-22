#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
: "${ANDROID_HOME:?Set ANDROID_HOME to your SDK root}"
tools="$ANDROID_HOME/build-tools/35.0.1"
jar="$ANDROID_HOME/platforms/android-35/android.jar"
type=${1:-app}
case "$type" in app) dir=.;name=DeepFocus;; fixture) dir=fixture;name=FeedLab;; *) exit 2;; esac
out="out/$type"
mkdir -p "$out"/{classes,assets}
rm -rf "$out/classes"
mkdir "$out/classes"
if [[ $type == app ]];then
 python3 - "$out/assets/attention.json" <<'PY'
import json,sys,pathlib
a=json.loads(pathlib.Path('../extension/bundle.js').read_text().split('=',1)[1].strip().rstrip(';'))
del a['specs']['halaman']
json.dump(a,open(sys.argv[1],'w'),separators=(',',':'))
PY
fi
"$tools/aapt2" compile --dir "$dir/res" -o "$out/res.zip"
"$tools/aapt2" link -I "$jar" --manifest "$dir/AndroidManifest.xml" -A "$out/assets" -o "$out/resources.apk" "$out/res.zip"
java com.sun.tools.javac.Main -encoding UTF-8 -source 8 -target 8 -Xlint:-options -bootclasspath "$jar:$tools/core-lambda-stubs.jar" -d "$out/classes" "$dir"/src/*.java
"$tools/d8" --lib "$jar" --min-api 28 --output "$out" $(find "$out/classes" -name '*.class')
python3 - "$out" <<'PY'
import sys,zipfile
with zipfile.ZipFile(sys.argv[1]+'/resources.apk','a') as z:z.write(sys.argv[1]+'/classes.dex','classes.dex')
PY
"$tools/zipalign" -f -p 4 "$out/resources.apk" "$out/aligned.apk"
key="${DF_KEY:-$HOME/.android/deepfocus-beta.jks}"
mkdir -p "$(dirname "$key")"
if [ ! -e "$key" ];then
 umask 077
 keytool -genkeypair -keystore "$key" -alias focus -keyalg RSA -keysize 3072 -validity 8000 -dname 'CN=DeepFocus Beta' -storepass:env DF_PASS
fi
"$tools/apksigner" sign --ks "$key" --ks-pass env:DF_PASS --out "out/$name.apk" "$out/aligned.apk"
"$tools/apksigner" verify --verbose "out/$name.apk"
