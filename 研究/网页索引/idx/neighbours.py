# Canada: count numbers that stand on ordinary web pages among "numbers with a known owner next door"? Same exam and dates as fin.py; only the neighbour count changes.
# usage: webden2.py VARIANT  0 as now | 1 web numbers added to the count | 2 an empty block with a web number is a kind of its own | 3 = 1, web numbers counted x3 (the index holds only a part)
import sys,time,mold; from mold import *
t0=time.time(); v=int(sys.argv[1]); K=float(sys.argv[2]) if len(sys.argv)>2 else 1
c=duckdb.connect('num.db',read_only=True); c.execute("attach 'idx/idx.db' as i (read_only)"); c.execute("set threads=2"); f=load(c,'CA')
SITES="and h in (select h from i.hs where k<=50)"
wn=dict(c.execute(f"select n[1:7],count(distinct n) from i.p where n not in (select n from ca) and n not in (select n from fo where seg='CA') and c<=12 {SITES} group by 1").fetchall())
me=set(n for n, in c.execute(f"select distinct n from i.p where c<=12 {SITES} and n not in (select n from ca) and n not in (select n from fo where seg='CA') and n in (select n from ff where seg='CA')").fetchall())
f['wn']=[wn.get(n[:7],0)-(n in me) for n in f.n]; f['wa']=(f.wn>0).astype(int)
a=(f.d<T(SPLIT['CA'])).values; te=~a
def seats(f,p):
    C=pd.Series([age(y) for y in pd.to_datetime(f.da).dt.year.fillna(0)],index=f.index)+'|'+pd.Series(cut(f.nz0.round(),'shops'),index=f.index).astype(str)+('|'+f.wa.astype(str) if v else ''); r={}
    for ty,src in (('M',('rbq','list','geds')),('L',('rbq','list')),('V',('rbq','list'))):
        q=[C[p&(f.src==s).values&(f.ty==ty).values].value_counts(normalize=True) for s in src]; r[ty]={k:sum(x.get(k,0) for x in q)/len(q) for k in set().union(*[x.index for x in q])}
    return r,C
mold.seats=seats; w=weights(f,[a,~a])
if v in (1,3): f['nz']=f.nz+f.wn*(3 if v==3 else 1)
old=mold.features
def feat(f2,seg,H=None):
    X=old(f2,seg,H)
    if v==2: X['shops']=np.where(X['shops'].str.contains(' 0 ')&(f2.wa>0).values,X['shops']+' web',X['shops'])
    return X
mold.features=feat; X,S,M=fit(f,'CA',a,w); P,B,H=share(S,'CA'); srcs=[x for x in f.src.unique() if x!='map']
G={'spam':(f.g=='spam').values,'ppl':(f.g=='ppl').values,'map':((f.g=='biz')&(f.src=='map')).values,**{x:(f.src==x).values for x in srcs}}
hit=lambda g,t: float((w*(P>=t))[te&G[g]].sum()/w[te&G[g]].sum())
print('variant',v,{g:round(hit(g,.5),3) for g in G},'spam at private blame 5/7/10%:',[round(hit('spam',min(t for t in np.arange(.02,.99,.002) if hit('ppl',t)<=z)),3) for z in (.05,.07,.10)],end=' | ')
q=np.clip(P,1e-4,1-1e-4); print('loss',round(sum(PRI[g]*float((-(np.log(q) if g=='spam' else np.log(1-q))*w)[te&(f.g==g).values].sum()) for g in PRI),4),{k:round(x,2) for k,x in M['times']['shops'].items() if ' 0' in k},round(time.time()-t0),'s')
