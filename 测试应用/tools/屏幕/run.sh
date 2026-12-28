#!/bin/bash
# All in one: builds the app for this computer, lets it check itself, uses its home page and takes pictures. About a minute.
# Usage: SWIFTC=…/usr/bin/swiftc FONTS=…/noto-sans-sc/wght.css ./run.sh OUT [ANSWERS.jsonl …]
set -e -o pipefail; here=$(cd "$(dirname "$0")" && pwd); app=$here/../..; mkdir -p "$1"; out=$(cd "$1" && pwd); shift
"$here/build.sh" "$out/build"
export PACK=$app/Generated/Data WIDTHS=$here/widths.txt SERVICE=http://127.0.0.1:8790/ HOMEDIR=$out/home; rm -rf "$HOMEDIR"; mkdir -p "$HOMEDIR/cards"; export HOME=$HOMEDIR
xz -dc "$here/../cases.tsv.xz" > "$HOMEDIR/cases.tsv"
python3 "$here/fake.py" "$@" & fake=$!; trap 'kill $fake' EXIT; sleep 1
"$out/build/screen" check > "$out/check.txt"; grep -v "^CARD" "$out/check.txt" | cut -c1-160
"$out/build/screen" home picture=home-english "press=Reported number, Canada" wait=1 picture=home-typed press=Language picture=home
"$out/build/screen" home "call=(236) 709-0043" "call=(604) 875-4188" "press=Compare with my contacts" "press=(236) 709-0043" wait=1 press=Normal wait=1 picture=home-marked press=Language "press=(604) 875-4188" wait=1 picture=home-near
CONTACTS=1 "$out/build/screen" page "(604) 875-4188" "(236) 709-0043" 2>&1 | cut -c1-300
cut=$(grep -ho "cut: [^>]*" "$HOMEDIR"/cards/*.png | sort | uniq -c || true); echo "text that does not fit: ${cut:-none}"
node "$here/photo.cjs" "$HOMEDIR/cards" "$out/pictures"
