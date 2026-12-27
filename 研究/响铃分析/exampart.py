# Score the exam once and keep the parts, so that new clues can be tried quickly.
import pickle; from mold import *; from tables import tables; from card import *
c=duckdb.connect('num.db',read_only=True); X=lambda s:c.execute(s).fetchall(); t=tables('2026-11-01','fin_test_{}.json'); M=t['model']['CA']; s0=t['shops0']
def part(rs):
    r=[]
    for n,ty in rs:
        f=facts(n,t); p,x,_=mix(f,t); b=t['blk'].get(n[:7]); r.append((n,ty,p,M['biz']['w']['shops'].get(x['shops'],0),M['ppl']['w']['shops'].get(x['shops'],0),s0.get(n[:7],0),(b[4] or 0) if b else 0))
    return r
spam=part(X("select n,ty from ff where seg='CA' and g='spam' and d>=date '2026-11-01' order by hash(n)"))
q=load(c,'CA'); w=weights(q,[(q.d>=T('2026-11-01')).values]); m=(q.g=='ppl').values&(q.d>=T('2026-11-01')).values; W=dict(zip(q.n[m],w[m]))
ppl=part(X("select n,ty from ff where seg='CA' and g='ppl' and d>=date '2026-11-01' order by hash(n) limit 20000")); W=np.array([W.get(r[0],0) for r in ppl]); W/=W.sum()
own=part(X("select n,ty from fo where seg='CA' and src='rbq' and d>=date '2026-11-01' order by hash(n) limit 4000"))      # contractors, many with a mobile
pickle.dump(dict(spam=spam,ppl=ppl,W=W,own=own),open('exam.pkl','wb')); print(len(spam),len(ppl),len(own),sum(r[1]=='M' for r in own))
# every mobile block: how many listed owners, and when it was opened
s0=t['shops0']; mob=[k for k,v in t['blk'].items() if k[:3] in t['npaca'] and v[0]=='M']
v=np.array([s0.get(k,0) for k in mob]); y=np.array([t['blk'][k][4] or 0 for k in mob]); print('blocks',len(mob),'mean',v.mean().round(2),'var',v.var().round(1),'none',(v==0).mean().round(3),'even spread would give none',np.exp(-v.mean()).round(3))
for a,b in ((0,2000),(2000,2005),(2005,2010),(2010,2015),(2015,2020),(2020,2023),(2023,2027)):
    q=(y>=a)&(y<b)
    if q.any(): print(a,b,q.sum(),'mean',v[q].mean().round(2),'none',(v[q]==0).mean().round(2),'quartiles',np.percentile(v[q],[10,25,50,75,90]))
np.save('mobL.npy',v); np.save('mobY.npy',y)
