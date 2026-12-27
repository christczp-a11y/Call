# Real office lines that the US and toll-free models have never seen: how often would the card wrongly call them spam?
import json; from mold import *
c=duckdb.connect('num.db',read_only=True)
for seg in ('US','TF'):
    f=c.execute(f"select * from fo where seg='{seg}'").df(); M=json.load(open(f'fin_{seg}.json')); X=features(f,seg,M['holders']); S={g:np.full(len(f),M[g]['b'])+sum(X[k].map(M[g]['w'][k]).fillna(0).values for k in COLS) for g in ('biz','ppl') if g in M}; P,B,H=share(S,seg)
    top=(P>=B)&(P>=H); print(seg,{x:(int((f.src==x).sum()),[round(float(((P>=t)&top)[(f.src==x).values].mean()),3) for t in (.45,.65)]) for x in f.src.unique()},'all',[round(float(((P>=t)&top).mean()),3) for t in (.45,.65)])
