# "The number belongs to another province than you": what does that add in Canada? The phone knows the province from its clock setting, nothing is asked and nothing is sent.
# Exam, model and web look-up as in accounts2.py. Spam numbers are the real complained ones with their real provinces. Assumed: how often honest callers are from the own province.
import collections,sys; from mold import *; from tables import tables; from card import *
c=duckdb.connect('num.db',read_only=True); X=lambda s:c.execute(s).fetchall(); t=tables('2026-11-01','fin_test_{}.json')
prov=dict(X("select k,prov from b8 where ctry<>'US'"))
WEB={'spam':.033,'biz':.70,'ppl':.02}; PS,PB,PH=.05,.50,.02
def score(rs): return [(prov.get(n[:7]),ty,mix(facts(n,t),t)[0]) for n,ty in rs]
spam=score(X("select n,ty from ff where seg='CA' and g='spam' and d>=date '2026-11-01' order by hash(n)"))
q=load(c,'CA'); te=(q.d>=T('2026-11-01')).values; w=weights(q,[te])
def group(m,lim=None):
    z=q[m]; r=dict(zip(z.n,w[m])); ns=list(r)[:lim]; ty=dict(zip(z.n,z.ty)); S_=score([(n,ty[n]) for n in ns]); s=sum(r[n] for n in ns); return S_,[r[n]/s for n in ns]
ppl,Wp=group(te&(q.g=='ppl').values,20000); desk,Wd=group(te&(q.src=='hidden').values,8000); shop,Wb=group(te&(q.g=='biz').values&(q.src=='map').values,8000)
print('spam',len(spam),'private',len(ppl),'offices on no list',len(desk),'shops',len(shop)); print('provinces of the spam',collections.Counter(p for p,*_ in spam).most_common(8))
def web(p,f): a=(PS,PB,PH) if f else (1-PS,1-PB,1-PH); z=[x*y for x,y in zip(p,a)]; s=sum(z); return [x/s for x in z]
def pour(ws,rs,home,share):      # weigh the group so that `share` of its calls come from the home province; None: leave it as it is
    if share is None: return ws
    a=sum(w for w,(p,*_) in zip(ws,rs) if p in home); return [w*(share/a if p in home else (1-share)/(1-a)) for w,(p,*_) in zip(ws,rs)]
def run(home,truth,believe,g_people=.88,g_biz=.70,only=None,quiet=False):
    one=[1/len(spam)]*len(spam); G={'spam':(spam,pour(one,spam,home,truth),'spam'),'private':(ppl,pour(Wp,ppl,home,g_people),'ppl'),'offices':(desk,pour(Wd,desk,home,g_biz),'biz'),'shops':(shop,pour(Wb,shop,home,g_biz),'biz')}
    out={}
    for clue in (0,1):
        r={}
        for g,(rs,ws,kind) in G.items():
            L=[]
            for (p,ty,x),wt in zip(rs,ws):
                for f,pf in ((1,WEB[kind] if g!='offices' else .49),(0,1-(WEB[kind] if g!='offices' else .49))):
                    v=web(x,f)
                    if clue:
                        h=p in home; l=(believe if h else 1-believe,g_biz if h else 1-g_biz,g_people if h else 1-g_people); z=[a*b for a,b in zip(v,l)]; v=[a/sum(z) for a in z]
                    L.append((v[0],wt*pf))
            r[g]=L
        out[clue]=r
    hit=lambda L,th:sum(w for p,w in L if p>=th); b=out[0]; n=out[1]; th=next(x/1000 for x in range(1,1000) if hit(n['private'],x/1000)<=hit(b['private'],.5))
    if quiet: return hit(b['spam'],.5),hit(b['private'],.5),hit(n['spam'],.5),hit(n['private'],.5),hit(n['offices'],.5),hit(n['shops'],.5),hit(n['spam'],th),hit(b['offices'],.5),hit(b['shops'],.5)
    print(f"{home} | {truth if truth is None else round(truth,2)!s:>5} | now: spam {hit(b['spam'],.5):.1%} private {hit(b['private'],.5):.1%} offices {hit(b['offices'],.5):.1%} shops {hit(b['shops'],.5):.1%} | with: {hit(n['spam'],.5):.1%} / {hit(n['private'],.5):.1%} / {hit(n['offices'],.5):.1%} / {hit(n['shops'],.5):.1%} | same private blame: {hit(n['spam'],th):.1%}")


import sys
truths=(None,.25,.54,.74); print('belief .50 | columns: spammers show the own province at random / 25% / 54% / 74% | spam now -> with, private now -> with, unlisted offices now -> with [change at the same private blame]')
for h in (sys.argv[1].split(';')):
    H=set(h.split(',')); own=sum(p in H for p,*_ in spam)/len(spam)
    print(f'{h:6} random = {own:.0%}: '+' | '.join(f"{100*r[0]:.1f}->{100*r[2]:.1f} {100*r[1]:.1f}->{100*r[3]:.1f} {100*r[7]:.1f}->{100*r[4]:.1f} [{100*(r[6]-r[0]):+.1f}]" for r in (run(H,x,.5,.84,.70,quiet=True) for x in truths)),flush=True)
