#!/bin/bash
# From the open web to the phone. Run in the data folder, with idx/ and soc/ of this folder copied into it. About three minutes.
# REPO = this repository, PY = a Python with duckdb, pandas and scikit-learn, SWIFTC = the Swift compiler.
# Before it, once a month, reading the archive itself (hours; can be stopped and started again, it goes on where it was):
#   idx/wetscan/target/release/wetscan idx/order.txt idx/prefixes.txt idx/run 8 6 7000
set -e; export REPO PYTHONDONTWRITEBYTECODE=1
cp "$REPO"/研究/响铃分析/*.py .; cp "$REPO"/研究/响铃分析/对照/cases.swift swiftcases/main.swift
$PY soc/tfnames.py > soc/tfnames.txt & $PY idx/prep.py | cut -c1-200 & wait; $PY soc/inputs.py; $PY idx/sites.py; $PY idx/webnames.py | cut -c1-400 | tail -3
$PY book.py pack2 soc/in_ca.tsv soc/in_tf.tsv soc/in_web.tsv
cp pack2/names.bin pack2/us.bin pack/; cp pack2/names.bin pack2/us.bin "$REPO/测试应用/Generated/Data/"
$PY cases.py 600 swiftcases/new.tsv & $SWIFTC -O -swift-version 5 -o swiftcases/r swiftcases/main.swift "$REPO"/测试应用/Facts/*.swift 2>/dev/null & wait
swiftcases/r pack packworld swiftcases/new.tsv | tail -1
xz -9 -c swiftcases/new.tsv > "$REPO/测试应用/tools/cases.tsv.xz"; for f in names us; do nice xz -9e -T1 -c pack2/$f.bin > "$REPO/测试应用/Tables/$f.bin.xz" & done; wait
