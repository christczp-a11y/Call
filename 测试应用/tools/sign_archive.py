"""Puts the entitlements into an unsigned archive, so that the export can sign it for distribution.

Archiving with automatic signing would need a registered iPhone, because Xcode signs archives for development first.
Usage: sign_archive.py ARCHIVE TEAM_ID
"""
import pathlib, plistlib, subprocess, sys, tempfile

archive, team = pathlib.Path(sys.argv[1]), sys.argv[2]
app = next((archive / "Products/Applications").glob("*.app"))
group = team + ".ca.callertest.shared"
for bundle in [*app.glob("PlugIns/*.appex"), app]:
    info = plistlib.loads((bundle / "Info.plist").read_bytes())
    if info["SharedKeychainGroup"] != group:
        sys.exit(f"{bundle.name}: wrong keychain group in Info.plist")
    with tempfile.NamedTemporaryFile(suffix=".plist") as f:
        plistlib.dump({"application-identifier": f"{team}.{info['CFBundleIdentifier']}",
                       "com.apple.developer.team-identifier": team, "keychain-access-groups": [group]}, f)
        f.flush()
        subprocess.run(["codesign", "-f", "-s", "-", "--generate-entitlement-der", "--entitlements", f.name, bundle], check=True)
