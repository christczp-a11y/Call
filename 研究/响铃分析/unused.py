# Canada: of the complained numbers the card did not flag, how many would turn out to be numbers nobody holds?
# Known: 38.07 M mobile subscribers (end of 2025) on 90.95 M mobile numbers handed out. Per block, usage is estimated from how many of its numbers have a listed owner.
import collections; from mold import *; from tables import tables; from card import *
c=duckdb.connect('num.db',read_only=True); X=lambda s:c.execute(s).fetchall(); t=tables('2026-11-01','fin_test_{}.json')
ca=[k for k,v in t['blk'].items() if k[:3] in t['npaca']]; mob=[k for k in ca if t['blk'][k][0]=='M']; print('Canadian blocks',len(ca),'mobile',len(mob))
s=t['shops0']; L={k:s.get(k,0) for k in mob}; tot=sum(L.values()); print('listed owners in mobile blocks',round(tot),'per block',round(tot/len(mob),2),'blocks with none',round(sum(v==0 for v in L.values())/len(mob),3))
old=lambda k: (t['blk'][k][4] or 0)
def usage(shrink):
    # usage proportional to listed owners, shrunk to the average of blocks of the same age; the total is fixed by the number of subscribers
    lo,hi=0,50
    age=lambda k: 0 if old(k)<2012 else 1 if old(k)<2020 else 2
    m=collections.defaultdict(list); [m[age(k)].append(L[k]) for k in mob]; m={a:sum(v)/len(v) for a,v in m.items()}
    raw={k:(L[k]+shrink*m[age(k)])/(1+shrink) for k in mob}; target=38.07e6/90.95e6*len(mob)
    for _ in range(60):
        x=(lo+hi)/2
        if sum(min(.95,x*v) for v in raw.values())<target: lo=x
        else: hi=x
    return {k:min(.95,x*v) for k,v in raw.items()}
rows=X("select n,ty from ff where seg='CA' and g='spam' and d>=date '2026-11-01' order by hash(n)"); res=[]
for n,ty in rows:
    f=facts(n,t); p,x,_=mix(f,t); res.append((n,ty,p[0]))
N=len(res); un=[r for r in res if r[2]<.5]; print('exam',N,'flagged',round(1-len(un)/N,3),'not flagged',len(un),collections.Counter(r[1] for r in un))
for sh in (.05,.2,1):
    u=usage(sh); mu=[r for r in un if r[1]=='M' and r[0][:7] in u]; free=sum(1-u[r[0][:7]] for r in mu)
    allf=[r for r in res if r[1]=='M' and r[0][:7] in u]; print('shrink',sh,'mobile numbers not flagged',len(mu),'of them expected without an owner',round(free,1),f'{free/len(mu):.0%}','-> caught at most',f'{(N-len(un)+free*.9)/N:.1%}','| average over all mobile blocks',round(1-sum(u.values())/len(u),2))
