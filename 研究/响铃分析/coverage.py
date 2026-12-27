# What would the card have said, for calls after the training date? Model learnt before, tables as of the first of each month.
import sys,time,collections; from mold import *; from tables import tables; from card import *
t0=time.time(); c=duckdb.connect('num.db',read_only=True); X=lambda s:c.execute(s).fetchall()
asof=sys.argv[1]; end=sys.argv[2]; t=tables(asof,'fin_test_{}.json'); print('tables',round(time.time()-t0,1))
seg=sys.argv[3]
G={}
for g in ('spam','biz','ppl'): 
    r=X(f"select n,ty from ff where seg='{seg}' and g='{g}' and d>=date '{asof}' and d<date '{end}' order by hash(n) limit 20000")
    if r: G[g]=r
for x in ('geds','rbq','list','npi1','npi2'):      # real office lines published by governments
    r=X(f"select n,ty from fo where seg='{seg}' and src='{x}'"+(f" and d>=date '{asof}'" if seg=='CA' else '')+" order by hash(n) limit 15000")
    if len(r)>300: G['org '+x]=r
MIXW={'M':.8,'L':.17,'V':.03}
for g,rs in G.items():
    w=[1.0]*len(rs)
    if g=='ppl':
        cnt=collections.Counter(ty for _,ty in rs); w=[MIXW.get(ty,0)/cnt[ty] for _,ty in rs]
    tot=sum(w); H=collections.Counter(); 
    for (n,_),wi in zip(rs,w):
        f=facts(n,t); f['nz']=max(f['nz']-(0 if g!='biz' else 1 if seg=='CA' else 6),0); p,x,_=mix(f,t); b=tenths(p); m=max(range(3),key=lambda i:p[i])
        H['spam %d+'%(7 if b[0]>=7 else 5) if p[0]>=.5 and m==0 else 'unsure' if b[m]<5 or m==0 else ('shop' if m==1 else 'person')]+=wi/tot
    print(seg,g,len(rs),{k:f'{v:.1%}' for k,v in H.most_common()})
print(round(time.time()-t0,1))
