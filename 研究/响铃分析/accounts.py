# Canada: would it help to know whether a number has social media accounts? The clue is simulated, the exam and the model are the real ones.
# Known: 21.98 M Canadian WhatsApp accounts (Gegenhuber et al., NDSS 2026), 38.07 M mobile subscribers, 90.95 M mobile numbers handed out.
import collections; from mold import *; from tables import tables; from card import *
c=duckdb.connect('num.db',read_only=True); X=lambda s:c.execute(s).fetchall(); t=tables('2026-11-01','fin_test_{}.json')
mob=[k for k,v in t['blk'].items() if k[:3] in t['npaca'] and v[0]=='M']; s0=t['shops0']; L={k:s0.get(k,0) for k in mob}; old=lambda k:(t['blk'][k][4] or 0); age3=lambda k:0 if old(k)<2012 else 1 if old(k)<2020 else 2
def usage(shrink):      # as in unused.py: which part of each block is in use
    m=collections.defaultdict(list); [m[age3(k)].append(L[k]) for k in mob]; m={a:sum(v)/len(v) for a,v in m.items()}
    raw={k:(L[k]+shrink*m[age3(k)])/(1+shrink) for k in mob}; target=38.07e6/90.95e6*len(mob); lo,hi=0,50
    for _ in range(60):
        x=(lo+hi)/2
        if sum(min(.95,x*v) for v in raw.values())<target: lo=x
        else: hi=x
    return {k:min(.95,x*v) for k,v in raw.items()}
def score(rs): 
    r=[]
    for n,ty in rs: p,_,_=mix(facts(n,t),t); r.append((n,ty,p[0]))
    return r
spam=score(X("select n,ty from ff where seg='CA' and g='spam' and d>=date '2026-11-01' order by hash(n)"))
q=load(c,'CA'); w=weights(q,[(q.d>=T('2026-11-01')).values]); m=(q.g=='ppl').values&(q.d>=T('2026-11-01')).values; W=dict(zip(q.n[m],w[m]))
ppl=score(X("select n,ty from ff where seg='CA' and g='ppl' and d>=date '2026-11-01' order by hash(n) limit 20000")); W=[W.get(n,0) for n,_,_ in ppl]; tot=sum(W); W=[x/tot for x in W]
N=len(spam); print('exam',N,'of them mobile',sum(ty=='M' for _,ty,_ in spam),'| private',len(ppl),'mobile share',round(sum(w for w,(_,ty,_) in zip(W,ppl) if ty=='M'),2))
base=(sum(p>=.5 for *_,p in spam)/N, sum(w for w,(*_,p) in zip(W,ppl) if p>=.5)); print(f'without the clue: spam caught {base[0]:.1%}, private people wrongly {base[1]:.1%}')
up=lambda p,l:p*l/(p*l+1-p)
def run(name,have,stale,u):     # have: share of numbers in use with an account; stale: share of numbers nobody holds that still show one
    yes=lambda n:u[n[:7]]*have+(1-u[n[:7]])*stale
    ms=[r for r in spam if r[1]=='M' and r[0][:7] in u]; y=sum(yes(n) for n,*_ in ms)/len(ms); no_l,yes_l=(1-y)/(1-have),y/have
    A=[(p,1/N) for n,ty,p in spam if not(ty=='M' and n[:7] in u)]; [A.extend([(up(p,yes_l),yes(n)/N),(up(p,no_l),(1-yes(n))/N)]) for n,ty,p in ms]
    B=[]
    for w,(n,ty,p) in zip(W,ppl): B+=[(up(p,yes_l),w*have),(up(p,no_l),w*(1-have))] if ty=='M' else [(p,w)]
    hit=lambda S,th:sum(w for p,w in S if p>=th)
    th=next(x/1000 for x in range(1,1000) if hit(B,x/1000)<=base[1])
    print(f'{name:34s} none: {no_l:5.1f} times more common in spam, some: {1/yes_l:4.1f} times rarer | spam {hit(A,.5):.1%}, private wrongly {hit(B,.5):.1%} | at the same wrongly {base[1]:.1%}: spam {hit(A,th):.1%} | spam mobiles showing an account {y:.0%}')
for sh in (.2,1):
    u=usage(sh); print('--- usage spread',sh)
    run('WhatsApp alone',21.98/38.07,0,u)
    for h in (.8,.9,.95):
        for st in (0,.2): run(f'many sites, {h:.0%} have, {st:.0%} left over',h,st,u)
    run('is the number in use',.99,0,u)
