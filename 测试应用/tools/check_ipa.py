"""Stops the upload unless the exported app and its extension are signed for distribution with the shared keychain group.

Usage: check_ipa.py EXPORT_FOLDER TEAM_ID
"""
import pathlib, plistlib, subprocess, sys, tempfile

folder, team = pathlib.Path(sys.argv[1]), sys.argv[2]
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(["ditto", "-x", "-k", next(folder.glob("*.ipa")), tmp], check=True)
    app = next(pathlib.Path(tmp, "Payload").glob("*.app"))
    bundles = [app, *app.glob("PlugIns/*.appex")]
    assert len(bundles) == 2, "the caller ID extension is missing"
    for bundle in bundles:
        subprocess.run(["codesign", "--verify", "--strict", bundle], check=True)
        signer = subprocess.run(["codesign", "-dvv", bundle], capture_output=True, text=True, check=True).stderr
        assert "Apple Distribution" in signer or "iPhone Distribution" in signer, "not signed for distribution"
        ents = plistlib.loads(subprocess.run(["codesign", "-d", "--entitlements", "-", "--xml", bundle],
                                             capture_output=True, check=True).stdout)
        assert team + ".ca.callertest.shared" in ents.get("keychain-access-groups", []), "shared keychain group is missing"
        assert not ents.get("get-task-allow"), "development build"
        print("IPA ok", bundle.name)
