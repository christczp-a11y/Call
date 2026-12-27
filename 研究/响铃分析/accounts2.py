# Canada: what would knowing about accounts add to the app as it is now, with its web look-up? Two pictures of spam: made-up numbers (some hit a real person, who has accounts) and rented ones (few accounts).
# The clues are simulated, the exam and the model are the real ones.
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
WEB={'spam':.033,'biz':.70,'ppl':.02}; PS,PB,PH=.05,.50,.02      # how often a web page names the owner: measured, and what the app believes
def score(rs): return [(n,ty,mix(facts(n,t),t)[0]) for n,ty in rs]
spam=score(X("select n,ty from ff where seg='CA' and g='spam' and d>=date '2026-11-01' order by hash(n)"))
q=load(c,'CA'); w=weights(q,[(q.d>=T('2026-11-01')).values]); m=(q.g=='ppl').values&(q.d>=T('2026-11-01')).values; W=dict(zip(q.n[m],w[m]))
ppl=score(X("select n,ty from ff where seg='CA' and g='ppl' and d>=date '2026-11-01' order by hash(n) limit 20000")); W=[W.get(n,0) for n,*_ in ppl]; tot=sum(W); W=[x/tot for x in W]
print('exam',len(spam),'spam, of them mobile',sum(ty=='M' for _,ty,_ in spam),'| private',len(ppl))
def web(p,found): a=(PS,PB,PH) if found else (1-PS,1-PB,1-PH); z=[x*y for x,y in zip(p,a)]; return z[0]/sum(z)
up=lambda p,l:p*l/(p*l+1-p)
def cases(rs,ws,g,yes,yl,nl,kinds):      # every number four times: found on the web or not, account or not
    out=[]
    for (n,ty,p),w in zip(rs,ws):
        for f,pf in ((1,WEB[g]),(0,1-WEB[g])):
            v=web(p,f)
            if ty in kinds: a=yes(n); out+=[(up(v,yl),w*pf*a),(up(v,nl),w*pf*(1-a))]
            else: out.append((v,w*pf))
    return out
hit=lambda S,th:sum(w for p,w in S if p>=th); one=[1/len(spam)]*len(spam)
A0,B0=cases(spam,one,'spam',None,1,1,()),cases(ppl,W,'ppl',None,1,1,()); b0=hit(A0,.5),hit(B0,.5); print(f'the app now, with web: spam caught {b0[0]:.1%}, private people wrongly {b0[1]:.1%}')
def run(name,have,share,kinds=('M',)):      # have: share of real people with an account; share: of the spam numbers of that kind (a number, or a function of the number)
    f=share if callable(share) else (lambda n:share); ms=[n for n,ty,_ in spam if ty in kinds]; y=sum(map(f,ms))/len(ms); yl,nl=y/have,(1-y)/(1-have)
    A=cases(spam,one,'spam',f,yl,nl,kinds); B=cases(ppl,W,'ppl',lambda n:have,yl,nl,kinds); th=next(x/1000 for x in range(1,1000) if hit(B,x/1000)<=b0[1])
    print(f'{name:58s} spam with account {y:4.0%} | none: {nl:5.1f} times as common in spam, some: {1/yl:4.1f} times rarer | caught {hit(A,.5):.1%}, private wrongly {hit(B,.5):.1%} | at the same wrongly: {hit(A,th):.1%}')
u=usage(1); made=lambda have:(lambda n:u.get(n[:7],38.07/90.95)*have)
for have,what in ((21.98/38.07,'WhatsApp'),(.9,'dozens of sites')):
    run(what+', numbers made up',have,made(have))
    for y in (.2,.1,.05): run(what+f', numbers rented, {y:.0%} have one',have,y)
run('somebody uses the number, mobiles only, made up',.99,made(.99)); run('somebody uses the number, landlines too, made up',.99,made(.99),('M','L','V'))
