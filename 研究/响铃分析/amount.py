# How much does the amount of complaint data matter? Same exam, but only a random part of the complaints is known. Compared at equal rates of honest callers wrongly shown as spam. usage: amount.py SEG
import sys; from mold import *
seg=sys.argv[1]; c=duckdb.connect('num.db',read_only=True); F=load(c,seg); inside=bool((F.b30>=F.a30).all())
for p in (.04,.1,.25,.5,1):
    R=[]
    for seed in range(1 if p==1 else 4):
        rng=np.random.default_rng(seed); f=F.copy(); early=(f.d<T(SPLIT[seg])).values; sp=(f.g=='spam').values
        a=rng.binomial(F.a30,p); y=rng.binomial(F.a365-F.a30,p); b=rng.binomial(F.b30-F.a30,p)+a if inside else rng.binomial(F.b30,p)
        f['a30'],f['a365'],f['b30']=a,a+y,b
        keep=~(early&sp)|(rng.random(len(f))<p); f=f[keep].reset_index(drop=True); early=early[keep]; te=~early
        w=weights(f,[early,te]); X,S,M=fit(f,seg,early,w); P,_,_=share(S,seg)
        ho=te&(f.g!='spam').values; o=np.argsort(-P[ho]); cum=np.cumsum((w*np.where(f.g=='ppl',PRI['ppl'],PRI['biz']))[ho][o]); cum/=cum[-1]; m=te&(f.g=='spam').values
        R.append([100*float(((P>t)+.5*(P==t))[m].mean()) for t in (P[ho][o][min(np.searchsorted(cum,x),len(o)-1)] for x in (.01,.05,.10))])
    print(seg,p,'caught when 1 / 5 / 10 of 100 honest callers are wrongly flagged:',np.round(np.mean(R,0),1).tolist(),flush=True)
