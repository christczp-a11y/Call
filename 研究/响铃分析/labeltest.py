# Does a finer company label help? Same exam, same dates; only the label of the holder changes. usage: labeltest.py SEG VARIANT(0 as now, 1 label instead, 2 both)
import sys,mold,time; from mold import *; from labels import group
t0=time.time(); seg,v=sys.argv[1],int(sys.argv[2]); c=duckdb.connect('num.db',read_only=True); f=load(c,seg); a=(f.d<T(SPLIT[seg])).values; te=~a; w=weights(f,[a,~a]); f['grp']=f.co.map({x:group(x) for x in f.co.dropna().unique()}).fillna('none')
old=mold.features
def feat(f2,seg2,H=None):
    X=old(f2,seg2,H)
    if v==1: X['kind']=f2.grp.values
    if v==2: X['kind']=(f2.ty.fillna('none')+' '+f2.grp).values
    return X
mold.features=feat; X,S,M=fit(f,seg,a,w); P,B,H=share(S,seg); srcs=[x for x in f.src.unique() if x!='map']
r={g:[round(float((w*(P>=t))[te&(f.g==g).values].sum()),3) for t in (.5,.7,.9)] for g in ('spam','ppl')}; r['map']=[round(float((P>=t)[te&((f.g=='biz')&(f.src=='map')).values].mean()),3) for t in (.5,.7,.9)]; r.update({x:[round(float((P>=t)[te&(f.src==x).values].mean()),3) for t in (.5,.7,.9)] for x in srcs})
q=np.clip(P,1e-4,1-1e-4); loss=sum(PRI[g]*float((-(np.log(q) if g=='spam' else np.log(1-q))*w)[te&(f.g==g).values].sum()) for g in PRI)
print(seg,['labels as now','company label instead','line type + label'][v],r,'loss',round(loss,4),'|',{k:round(x,2) for k,x in M['times']['kind'].items()},round(time.time()-t0),'s')
