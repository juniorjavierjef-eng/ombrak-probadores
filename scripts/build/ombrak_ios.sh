#!/usr/bin/env bash
# Compila OMBRAK nativa (XcodeGen) para el simulador, con los mismos ajustes que ya funcionaban en su repo.
set -euo pipefail
export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer
T=${RUNNER_TEMP:-/tmp}
curl -fsSL --retry 3 -o "$T/xcodegen.zip" https://github.com/yonaskolb/XcodeGen/releases/download/2.49.1/xcodegen.zip
echo "85a9fc411a8d0c1679093b9cd56f6cc4d6b360758eb8a0819cc730e10730f63b  $T/xcodegen.zip" | shasum -a 256 -c -
unzip -q "$T/xcodegen.zip" -d "$T"
"$T/xcodegen/bin/xcodegen" generate
xcodebuild build -project OMBRAKSimple.xcodeproj -scheme OMBRAKSimple -configuration Debug \
  -destination "generic/platform=iOS Simulator" -derivedDataPath salida \
  ARCHS=arm64 ONLY_ACTIVE_ARCH=NO CODE_SIGNING_ALLOWED=NO COMPILER_INDEX_STORE_ENABLE=NO \
  DEBUG_INFORMATION_FORMAT= GCC_GENERATE_DEBUGGING_SYMBOLS=NO ENABLE_DEBUG_DYLIB=NO ENABLE_PREVIEWS=NO
