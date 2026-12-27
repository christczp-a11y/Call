# Does the hour of the call help? Spam hours learned from complaints before the split, tested on numbers first complained about after it. Ordinary hours come from time-use diaries and a phone network.
import sys,csv,collections; from mold import *
import re
seg=sys.argv[1]; B=['wd08-09','wd09-12','wd12-17','wd17-19','wd19-21','we','night']
def band(wd,h): return 'night' if h<8 or h>=21 else 'we' if wd>=5 else 'wd08-09' if h<9 else 'wd09-12' if h<12 else 'wd12-17' if h<17 else 'wd17-19' if h<19 else 'wd19-21'
S=collections.defaultdict(collections.Counter)
for r in csv.DictReader(open('hours/wanted.csv')): S[r['source'][:5]+r['group'][:3]][band({'weekday':0,'saturday':5,'sunday':6}[r['day']],int(r['hour']))]+=float(r['weight'])/100
c=duckdb.connect('num.db',read_only=True)
q=c.execute("""select r n, d, issue_time t from f where r is not null and issue_time is not null and length(r)=10""").df()
def hour(t):
    m=re.match(r'\s*(\d{1,2}):(\d\d)\s*([ap])',str(t).lower()); 
    if not m: return None
    h=int(m[1])%12+(12 if m[3]=='p' else 0); return h
q['h']=q.t.map(hour); q=q.dropna(subset=['h']); q['b']=[band(d.weekday(),int(h)) for d,h in zip(pd.to_datetime(q.d),q.h)]
f=load(c,seg); a=(f.d<T(SPLIT[seg])).values; w=weights(f,[a,~a]); X,_,M=fit(f,seg,a,w); P,BZ,H=share(_,seg); te=~a
first=q.sort_values('d').drop_duplicates(['n','d']).set_index(['n','d']).b
sp=f[(f.g=='spam').values].copy(); sp['b']=[first.get((n,d)) for n,d in zip(sp.n,sp.d)]
tr=sp[sp.d<T(SPLIT[seg])].b.dropna(); ts=sp[sp.d>=T(SPLIT[seg])]
L=(tr.value_counts().reindex(B).fillna(0)+1)/(len(tr)+7); L2=ts.b.dropna().value_counts(normalize=True).reindex(B).fillna(0)
print(seg,'spam calls with a time: learnt',len(tr),'tested',ts.b.notna().sum(),'of',len(ts)); print(' learnt',{b:round(100*L[b],1) for b in B}); print(' tested',{b:round(100*L2[b],1) for b in B})

V=lambda k: np.array([S[k][b] for b in B])/sum(S[k].values())
pri,can,mil,bus=V('us_atpri'),V('canadall'),V('milanall'),V('us_atbus'); Ls=np.array([L[b] for b in B])
models={'none':(np.ones(7),np.ones(7),np.ones(7)),'diaries':(Ls,bus,pri),'blend':(Ls,(bus+mil)/2,(pri+can+mil)/3),'careful':(Ls,(bus+mil)/2,(can+2*mil)/3)}
truth={'US diary':(bus,pri),'Canada diary':(bus,can),'network':(mil,mil)}
wt=w*te; g=f.g.values; src=f.src.values; idx=np.array([B.index(b) if isinstance(b,str) else -1 for b in sp.b]); sidx=pd.Series(idx,index=sp.index).reindex(f.index).fillna(-1).astype(int).values
for name,(ls,lb,lh) in models.items():
    PB=np.stack([P*s/(P*s+BZ*b+H*h) for s,b,h in zip(ls,lb,lh)],1)      # share of spam for each band
    m=te&(g=='spam')&(sidx>=0); v=PB[m,sidx[m]]; out=[' '.join('%5.1f'%(100*(v>=t).mean()) for t in (.5,.7,.9))]
    for tn,(tb,th) in truth.items():
        r=[]
        for lab,mm,q in (('people',te&(g=='ppl'),th),('map',te&(g=='biz')&(src=='map'),tb),('other org',te&(g=='biz')&(src!='map'),tb)):
            if mm.any(): x=wt[mm]; r.append(lab+' '+' '.join('%4.1f'%(100*(((PB[mm]>=t)*q).sum(1)*x).sum()/x.sum()) for t in (.5,.7)))
        out.append(tn+': '+', '.join(r))
    # score with the assumed mix of callers; lower is better
    pr=PRI_TF if seg=='TF' else PRI; ll=-pr['spam']*np.log(np.clip(v,1e-9,1)).mean()
    for tn,(tb,th) in list(truth.items())[:1]:
        for gg,q in (('biz',tb),('ppl',th)):
            mm=te&(g==gg)
            if mm.any(): x=wt[mm]; l2=-(np.log(np.clip(1-PB[mm],1e-9,1))*q).sum(1); ll+=pr[gg]*(l2*x).sum()/x.sum()
    print('%-8s spam %s | %s | log loss (spam or not) %.4f'%(name,out[0],' | '.join(out[1:]),ll))
print('factors spam:person',{b:round(float(x),2) for b,x in zip(B,Ls/models['blend'][2])}); print('factors spam:business',{b:round(float(x),2) for b,x in zip(B,Ls/models['blend'][1])})
# at each band: how many of the really tested spam calls are shown as spam, blend model
ls,lb,lh=models['blend']; PB=np.stack([P*s/(P*s+BZ*b+H*h) for s,b,h in zip(ls,lb,lh)],1); m=te&(g=='spam')&(sidx>=0)
print('by band, spam shown at 50%:',{b:(int((sidx[m]==i).sum()),round(100*float((PB[m][sidx[m]==i,i]>=.5).mean()),1)) for i,b in enumerate(B) if (sidx[m]==i).any()})
