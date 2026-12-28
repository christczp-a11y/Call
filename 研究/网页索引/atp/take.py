# The chains' own store finders (AllThePlaces, CC0, run of December 2026) -> lines for book.py. Every chain's list first sits an exam: does it name the same owner as the open map and the registers for the numbers both know?
#   Taken: lists with at least five numbers to compare and 85 in 100 the same, and a few more, looked at by hand, whose names differ from the map only in the spelling ("DQ Grill & Chill") or say more than the map (the brokerage behind an agent, the health authority's own list of homes).
#   Left out: brands sold in somebody else's shop (propane cages, cosmetics counters, U-Haul dealers), because the telephone is the shop's.
#   usage: take.py BOOK OUT.tsv OUT_US.npy
import sys,re,collections; sys.path[:0]=['.','idx','soc','atp']; from chains import label,key,nice; from book import Book; from quality import same; from lent import lent
from tidy import personal
CA=set(open('idx/npaca.txt').read().split()); TF={'800','888','877','866','855','844','833'}; B=Book(sys.argv[1])
HAND={'dairy_queen','pharma_choice_ca','royal_lepage','fraser_health','interior_health_ca','novus_glass','clean_harbors','city_electric_supply','usps','credit_union_us','apple','ernst_young','nces_public_schools','department_veterans_affairs'}
DEALER={'u_haul','mighty_flame','ppg_paints','western_union','fedex','ups','usps_collection_boxes'}
rows=[]; S=collections.defaultdict(lambda:[0,0,0]); seen=set()
for l in open('atp/na2.tsv',encoding='utf8',newline='\n'):
    a=l.rstrip('\n').split('\t')
    if len(a)!=7 or not re.fullmatch(r'[2-9]\d\d[2-9]\d{6}',a[0]) or (a[0],a[6]) in seen: continue
    seen.add((a[0],a[6])); n,nm,br,web,cc,st,sp=a; rows.append((n,nm,br,web,sp)); s=S[sp]; s[0]+=1
    if n[:3] in CA|TF:
        b=B.get(n); t=label(nm,br,web)
        if b and b[0] and b[1] in (0,1,2) and t: s[1]+=1; s[2]+=bool(same(t,b[0]) or same(b[0],t) or key(b[0])[:8] in key(t) or key(t)[:8] in key(b[0]) or key(br)[:6] and key(br)[:6] in key(b[0]))
good={k for k,(n,c,o) in S.items() if (c>=5 and o>=.85*c or k in HAND) and k not in DEALER}; print(len(good),'chains taken of',len(S))
N=collections.defaultdict(collections.Counter)
for n,nm,br,web,sp in rows:
    if sp in good and n[:3] in CA|TF:
        t=label(nm,br,web)
        if t and not personal(t): N[n][(t,nice(br) or t,web if '.' in web and ':' not in web else '')]+=1
out={}; st=collections.Counter()
for n,c in N.items():
    if len(c)>1:      # one number for several shops: the brand, when one brand has most of them
        br=collections.Counter(); [br.update({b:k}) for (t,b,w),k in c.items()]; b,k=br.most_common(1)[0]
        if k*2<sum(br.values()): st['several brands']+=1; continue
        T={t for (t,b0,_) in c if b0==b}; w=collections.Counter(); [w.update({w0:k0}) for (t,b0,w0),k0 in c.items() if b0==b]; t,w=(next(iter(T)) if len(T)==1 else b),w.most_common(1)[0][0]
    else: t,b,w=next(iter(c))
    t=re.sub(r'\s+',' ',t)[:80].strip(); z=lent(t,w or 'none.invalid') if True else None; host=re.sub(r'^www\.','',w); known=B.get(n)
    own=bool(host) and len(host)<=40
    kind=1 if z is not None else 4 if own else 0; out[n]=(t,kind,host if kind==4 else ''); st['Canada' if n[:3] in CA else 'toll-free',{0:'as a map entry',1:'often copied',4:'with its own page'}[kind]]+=1
    st['new to the book' if not known else 'had no name' if not known[0] else 'known already']+=1
print(dict(st)); open(sys.argv[2],'w',encoding='utf8').write(''.join(f'{n}\t{t}\t{k}\t{h}\t0\n' for n,(t,k,h) in sorted(out.items())))
import numpy as np; us=sorted({int(n) for n,nm,br,web,sp in rows if n[:3] not in CA|TF and (sp in good or S[sp][1]<5)}); np.save(sys.argv[3],np.array(us,np.int64)); print('American shop numbers',len(us))
import random; random.seed(6); K=[(n[:6],)+out[n] for n in out if not B.get(n)]; print(*random.sample(K,45),sep='\n')
