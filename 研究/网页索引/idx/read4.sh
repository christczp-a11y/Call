#!/bin/bash
# One turn of the new reader: files the old one has not read come first, then all others. Starts when the old one has ended.
cd "$(dirname "$0")"      # idx/ of the data folder
began=$SECONDS; while pgrep -x bothscan >/dev/null; do sleep 3; done
[ -s order4.txt ] || { cat fresh2/*.done run/*.done run2/*.done | sort -u > done_all.txt; grep -vxFf done_all.txt order.txt > order4.txt; grep -xFf done_all.txt order.txt >> order4.txt; echo "new order: $(wc -l < order4.txt) files, read before by the old reader $(wc -l < done_all.txt)" >> read4.log; }
[ $(df --output=avail -k . | tail -1) -lt 6000000 ] && { echo "disk tight" >> read4.log; exit 1; }
echo "turn from $(date -u +%H:%M), read so far $(cat read4/*.done 2>/dev/null | wc -l)" >> read4.log
./scan4/target/release/scan4 order4.txt dead/all.txt read4 3 6 $(( ${1:-6900} - SECONDS + began )) >> read4.log 2>&1
tail -1 read4.log
