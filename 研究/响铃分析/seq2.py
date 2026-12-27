# Same independent check, with every FTC row collected so far.
import json,glob; a=json.load(open('ftc2/rows.json')); seen={r.get('id') for r in a}; n0=len(a)
for p in sorted(glob.glob('ftc2/m*.json')):
    try: d=json.load(open(p)).get('data',[])
    except Exception as e: print(p,e); continue
    for r in d:
        if r['id'] not in seen: seen.add(r['id']); a.append({**r['attributes'],'id':r['id']} if 'attributes' in r else r)
print(n0,'->',len(a)); json.dump(a,open('ftc2/rows_all.json','w'))
