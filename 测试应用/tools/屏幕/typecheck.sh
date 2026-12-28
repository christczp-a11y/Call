#!/bin/bash
# Lets a compiler read the parts of the app that need an iPhone: the action, the page that opens itself, the self-closing card, the app's start, the lists for Apple's call banner.
# Usage: SWIFTC=…/swiftc ./typecheck.sh BUILD   (BUILD: the folder build.sh has filled)
set -e; here=$(cd "$(dirname "$0")" && pwd); app=$here/../../App; cd "$1"; rm -rf check; mkdir check
"$SWIFTC" -swift-version 5 -emit-module -module-name AppIntents "$here/typecheck/AppIntents.swift" -I . -parse-as-library -o check/AppIntents.swiftmodule
"$SWIFTC" -swift-version 5 -emit-module -module-name Rest "$here/typecheck/Rest.swift" -I . -parse-as-library -o check/Rest.swiftmodule
for f in "$app"/*.swift "$app"/../Banner/*.swift; do { echo "import Rest"; grep -vE '^import (CallKit|OSLog|BackgroundTasks|UserNotifications|Contacts)$' "$f"; } > "check/$(basename "$f")"; done
"$SWIFTC" -typecheck -swift-version 5 -parse-as-library check/*.swift "$here"/../../Facts/*.swift -I . -I check && echo "every file reads well"
