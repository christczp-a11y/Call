for s in CA TF US; do (python fin.py $s > fin_$s.txt 2>&1) & done; wait
