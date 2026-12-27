"""Unpacks the number tables of Tables/ into Generated/Data, where the app is built from."""
import lzma, pathlib, shutil

here = pathlib.Path(__file__).resolve().parent.parent
source, target = here / "Tables", here / "Generated" / "Data"
shutil.rmtree(target, ignore_errors=True)
for file in sorted(source.rglob("*")):
    if file.is_dir():
        continue
    out = target / file.relative_to(source)
    out.parent.mkdir(parents=True, exist_ok=True)
    if file.suffix == ".xz":
        out.with_suffix("").write_bytes(lzma.decompress(file.read_bytes()))
    else:
        shutil.copy(file, out)
print(sum(f.stat().st_size for f in target.rglob("*") if f.is_file()) // 1_000_000, "MB in", target)
