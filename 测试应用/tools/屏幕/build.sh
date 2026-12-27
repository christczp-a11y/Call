#!/bin/bash
# Builds the app's code for Linux with the home-made SwiftUI. Usage: SWIFTC=…/swiftc ./build.sh OUT
set -e
here=$(cd "$(dirname "$0")" && pwd); out=$1; mkdir -p "$out/src"; cd "$out"
python3 "$here/prep.py" src
lib() { "$SWIFTC" -swift-version 5 -O -emit-library -emit-module -module-name "$1" "$here/$1.swift" -I . -L . "${@:2}" -Xlinker -rpath -Xlinker '$ORIGIN'; }
lib UIKit
lib SwiftUI -lUIKit -enable-experimental-feature Lifetimes -parse-as-library & lib MapKit -lUIKit & wait %1 && wait %2
"$SWIFTC" -swift-version 5 -O -parse-as-library src/*.swift "$here/main.swift" "$here"/../../Facts/*.swift -I . -L . -lUIKit -lSwiftUI -lMapKit -Xlinker -rpath -Xlinker '$ORIGIN' -o screen
