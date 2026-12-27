import sys,time; from mold import *
t0=time.time(); c=duckdb.connect('num.db',read_only=True); out={}
for seg in sys.argv[1:]:
    f=load(c,seg); a=(f.d<T(SPLIT[seg])).values; w=weights(f,[a,~a]); X,S,M=fit(f,seg,a,w); P,B,H=share(S,seg); te=~a
    r={g:[round(float((w*(P>=t))[te&(f.g==g).values].sum()),4) for t in (.5,.6,.7,.8,.9)] for g in f.g.unique()}; r.update({x:[round(float((P>=t)[te&(f.src==x).values].mean()),4) for t in (.5,.6,.7,.8,.9)] for x in f.src.unique() if x!='map'}); r['map']=[round(float((P>=t)[te&((f.g=='biz')&(f.src=='map')).values].mean()),4) for t in (.5,.6,.7,.8,.9)]; print(seg,'share of each group shown as spam at 50/60/70/80/90%:',r)
    json.dump(M,open(f'fin_test_{seg}.json','w'))
    w=weights(f,[np.ones(len(f),bool)]); X,S,M=fit(f,seg,np.ones(len(f),bool),w); M['test']=r; json.dump(M,open(f'fin_{seg}.json','w')); print(seg,'final: spam numbers',M['n_spam'],'holders',len(M['holders']),M['times']); print(round(time.time()-t0,1))
