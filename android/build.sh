#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
SDK="${PLANNER_ANDROID_SDK:-${ANDROID_HOME:-$HOME/Android/Sdk}}"
BT="$SDK/build-tools/36.0.0"
PLATFORM="$SDK/platforms/android-36/android.jar"
VERSION=$(python3 -c 'import json; print(json.load(open("version.json"))["version"])')
VERSION_CODE=$(python3 -c 'import json; print(json.load(open("version.json"))["code"])')
MODE="${1:---debug}"
if [ "$MODE" != '--debug' ] && [ "$MODE" != '--release' ]; then
 printf 'Uso: bash android/build.sh [--debug|--release]\n' >&2
 exit 2
fi
mkdir -p ../artifacts/android/release ../artifacts/android/debug
mkdir -p build/classes build/dex build/generated/com/tasksplanner/app
BUILD_TYPE='development'
if [ "$MODE" = '--release' ]; then
 : "${PLANNER_ANDROID_KEYSTORE:?Usa python3 scripts/android-release.py}"
 : "${PLANNER_ANDROID_STORE_PASSWORD:?Falta la configuración de firma privada}"
 BUILD_TYPE='release'
fi
cat > build/generated/com/tasksplanner/app/BuildConfig.java <<JAVA
package com.tasksplanner.app;
final class BuildConfig {
 static final String VERSION = "$VERSION";
 static final String BUILD_TYPE = "$BUILD_TYPE";
}
JAVA
"$BT/aapt2" compile --dir res -o build/resources.zip
"$BT/aapt2" link build/resources.zip -o build/base.apk --manifest AndroidManifest.xml -I "$PLATFORM" --min-sdk-version 27 --target-sdk-version 35 --version-code "$VERSION_CODE" --version-name "$VERSION"
javac --release 8 -classpath "$PLATFORM" -d build/classes src/com/tasksplanner/app/*.java build/generated/com/tasksplanner/app/BuildConfig.java
"$BT/d8" --lib "$PLATFORM" --min-api 27 --output build/dex build/classes/com/tasksplanner/app/*.class
cp build/base.apk build/unsigned.apk
(cd build/dex && zip -q ../unsigned.apk classes.dex)
"$BT/zipalign" -f 4 build/unsigned.apk build/aligned.apk
if [ "$MODE" = '--release' ]; then
 "$BT/apksigner" sign --ks "$PLANNER_ANDROID_KEYSTORE" --ks-key-alias tasksplanner-release --ks-pass env:PLANNER_ANDROID_STORE_PASSWORD --out ../artifacts/android/release/Tasks-Planner-release.apk build/aligned.apk
 "$BT/apksigner" verify ../artifacts/android/release/Tasks-Planner-release.apk
 printf 'APK release generado: artifacts/android/release/Tasks-Planner-release.apk\n'
else
 if [ ! -f build/debug.keystore ]; then
  keytool -genkeypair -keystore build/debug.keystore -storepass android -keypass android -alias androiddebugkey -dname "CN=Tasks Planner Development" -keyalg RSA -keysize 2048 -validity 10000 -noprompt
 fi
 "$BT/apksigner" sign --ks build/debug.keystore --ks-pass pass:android --out ../artifacts/android/debug/Tasks-Planner.apk build/aligned.apk
 "$BT/apksigner" verify ../artifacts/android/debug/Tasks-Planner.apk
 printf 'APK de desarrollo generado: artifacts/android/debug/Tasks-Planner.apk\n'
fi

if [ "$MODE" = "--debug" ]; then
 (cd ../artifacts/android/debug && sha256sum Tasks-Planner.apk > Tasks-Planner.apk.sha256)
fi
