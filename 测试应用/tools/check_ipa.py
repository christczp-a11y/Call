"""Stops the upload unless the exported app is signed for distribution and carries its number tables.

Usage: check_ipa.py EXPORT_FOLDER TEAM_ID
"""
import pathlib, plistlib, subprocess, sys, tempfile

folder, team = pathlib.Path(sys.argv[1]), sys.argv[2]
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(["ditto", "-x", "-k", next(folder.glob("*.ipa")), tmp], check=True)
    app = next(pathlib.Path(tmp, "Payload").glob("*.app"))
    subprocess.run(["codesign", "--verify", "--strict", app], check=True)
    signer = subprocess.run(["codesign", "-dvv", app], capture_output=True, text=True, check=True).stderr
    assert "Apple Distribution" in signer or "iPhone Distribution" in signer, "not signed for distribution"
    ents = plistlib.loads(subprocess.run(["codesign", "-d", "--entitlements", "-", "--xml", app], capture_output=True, check=True).stdout)
    assert ents["application-identifier"].startswith(team + "."), "wrong team"
    assert not ents.get("get-task-allow"), "development build"
    names = ["blocks.bin", "combos.bin", "shops.bin", "us.bin", "complaints.bin", "names.bin", "model.json", "official.tsv", "centres.tsv", "holders.txt", "cities.txt", "areas.txt", "prefixes.txt", "world/world.json", "world/places.bin"]
    missing = [n for n in names if not (app / "Data" / n).is_file()]
    assert not missing, f"tables missing: {missing}"
    assert (app / "Metadata.appintents").is_dir(), "the shortcut action is missing"
    print("IPA ok", app.name, next(folder.glob("*.ipa")).stat().st_size // 1_000_000, "MB")
