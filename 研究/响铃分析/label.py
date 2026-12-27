# Fallback without any shortcut: Apple's own caller label can hold a fixed list of numbers. How many new spam numbers fall inside the most suspicious blocks?
import duckdb,time,collections; from tables import tables; from card import *
t0=time.time(); t=tables('2026-12-01','fin_test_{}.json'); c=duckdb.connect('num.db',read_only=True); X=lambda s:c.execute(s).fetchall()
keys=set(t['h365'])|set(t['h30']); R=[]
for k in keys:
    if len(k)!=7 or k[0]<'2' or k[3]<'2': continue
    n=k+'457'; f=facts(n,t); p,_,_=mix(f,t); R.append((p[0],f['a30'],f['a365'],k,f['seg']))
print('blocks with a complaint in a year',len(R),'at 70%+',sum(r[0]>=.7 for r in R),'at 80%+',sum(r[0]>=.8 for r in R),collections.Counter(r[4] for r in R if r[0]>=.7))
new=X("select distinct n from ff where g='spam' and d>=date '2026-12-01' and d<date '2026-12-28'"); new=[n for n,in new]; tot=len(new); print('new spam numbers in Dec',tot)
order=sorted(R,key=lambda r:(-r[1]*r[0],-r[2]*r[0]))
for N in (1000,1900,5700,19000,38000):
    s={r[3] for r in order[:N] if r[0]>=.7}; print(N,'blocks:',f"{sum(n[:7] in s for n in new)/tot:.1%}",'CA',f"{sum(n[:7] in s for n in new if n[:3] in t['npaca'])}/{sum(n[:3] in t['npaca'] for n in new)}")
print(round(time.time()-t0,1))
