"""Stops the upload unless the exported app and its two lists are signed for distribution and the app carries its number tables.

Usage: check_ipa.py EXPORT_FOLDER TEAM_ID
"""
import pathlib, plistlib, subprocess, sys, tempfile

folder, team = pathlib.Path(sys.argv[1]), sys.argv[2]
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(["ditto", "-x", "-k", next(folder.glob("*.ipa")), tmp], check=True)
    app = next(pathlib.Path(tmp, "Payload").glob("*.app"))
    lists = sorted(app.glob("PlugIns/*.appex"))
    for bundle in [app, *lists]:
        subprocess.run(["codesign", "--verify", "--strict", bundle], check=True)
        signer = subprocess.run(["codesign", "-dvv", bundle], capture_output=True, text=True, check=True).stderr
        assert "Apple Distribution" in signer or "iPhone Distribution" in signer, f"{bundle.name}: not signed for distribution"
        ents = plistlib.loads(subprocess.run(["codesign", "-d", "--entitlements", "-", "--xml", bundle], capture_output=True, check=True).stdout)
        info = plistlib.loads((bundle / "Info.plist").read_bytes())
        assert ents["application-identifier"] == f"{team}.{info['CFBundleIdentifier']}", f"{bundle.name}: wrong team or name"
        assert not ents.get("get-task-allow"), f"{bundle.name}: development build"
    parts = {plistlib.loads((b / "Info.plist").read_bytes()).get("BannerPart") for b in lists}
    assert parts == {"canada", "tollFree"}, f"lists for the call banner: {parts}"
    names = ["blocks.bin", "combos.bin", "shops.bin", "us.bin", "med.bin", "complaints.bin", "names.bin", "model.json", "official.tsv", "centres.tsv", "holders.txt", "cities.txt", "areas.txt", "prefixes.txt", "world/world.json", "world/places.bin"]
    missing = [n for n in names if not (app / "Data" / n).is_file()]
    assert not missing, f"tables missing: {missing}"
    assert (app / "Metadata.appintents").is_dir(), "the shortcut action is missing"
    print("IPA ok", app.name, next(folder.glob("*.ipa")).stat().st_size // 1_000_000, "MB")
