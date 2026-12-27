#!/bin/bash
# Builds the app on a rented Apple computer, signs it and sends it to TestFlight. Used by .circleci/config.yml.
# Needs ASC_KEY_ID, ASC_ISSUER_ID and ASC_KEY_P8 (the text of the .p8 file, however it was pasted), and BUILD, the build number.
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
export ASC_KEY_PATH="$tmp/asc.p8" GITHUB_OUTPUT="$tmp/out"
python3 tools/key_file.py "$ASC_KEY_PATH"
python3 -m venv "$tmp/v" && "$tmp/v/bin/pip" -q install "pyjwt[crypto]"
"$tmp/v/bin/python" tools/asc_setup.py
TEAM_ID=$(sed -n 's/^TEAM_ID=//p' "$tmp/out"); READY=$(sed -n 's/^APP_EXISTS=//p' "$tmp/out")
[ "$READY" = yes ] || { echo "The app record is missing."; exit 1; }
python3 tools/unpack.py
command -v xcodegen >/dev/null || HOMEBREW_NO_AUTO_UPDATE=1 brew install xcodegen >/dev/null
xcodegen generate
archive="$tmp/CallerTest.xcarchive"
xcodebuild archive -project CallerTest.xcodeproj -scheme CallerTest -configuration Release \
  -destination 'generic/platform=iOS' -archivePath "$archive" CODE_SIGNING_ALLOWED=NO \
  DEVELOPMENT_TEAM="$TEAM_ID" AppIdentifierPrefix="$TEAM_ID." CURRENT_PROJECT_VERSION="$BUILD" > "$tmp/archive.log" 2>&1 \
  || { grep -E "error:|ARCHIVE" "$tmp/archive.log" || tail -40 "$tmp/archive.log"; exit 1; }
python3 tools/sign_archive.py "$archive" "$TEAM_ID"
export_app() {
  python3 -c 'import plistlib,sys; plistlib.dump({"method": "app-store-connect", "destination": sys.argv[1], "testFlightInternalTestingOnly": True, "teamID": sys.argv[2], "signingStyle": "automatic", "manageAppVersionAndBuildNumber": False}, open(sys.argv[3], "wb"))' "$1" "$TEAM_ID" "$tmp/export.plist"
  xcodebuild -exportArchive -archivePath "$archive" -exportOptionsPlist "$tmp/export.plist" -exportPath "$tmp/$1" -allowProvisioningUpdates \
    -authenticationKeyPath "$ASC_KEY_PATH" -authenticationKeyID "$ASC_KEY_ID" -authenticationKeyIssuerID "$ASC_ISSUER_ID" 2>&1 | tail -25
}
export_app export
python3 tools/check_ipa.py "$tmp/export" "$TEAM_ID"
export_app upload
"$tmp/v/bin/python" tools/asc_testers.py | grep -v add-mask
echo "UPLOADED build $BUILD"
