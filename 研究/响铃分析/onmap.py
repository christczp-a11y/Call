# US and toll-free numbers: what does "it stands on the open map" add, without any connection? Honest offices are the health-care register's lines, which have nothing to do with the map.
import sys; from mold import *
seg=sys.argv[1]; c=duckdb.connect('num.db',read_only=True); f=load(c,seg); a=(f.d<T(SPLIT[seg])).values; w=weights(f,[a,~a]); X,S,M=fit(f,seg,a,w); te=~a
m=duckdb.connect(); known={n for n, in m.execute("select n from 'soc/tfnames.tsv.parquet'" if False else ("select column0 n from read_csv('soc/tfnames.tsv',delim='\t',header=false,quote='',all_varchar=true)" if seg=='TF' else "select n from 'soc/all_flags.parquet'")).fetchall()}
O=c.execute(f"select * from fo where seg='{seg}' and src in ('npi1','npi2','list')").df(); O['nz0']=O.nz; O=O.drop_duplicates('n').reset_index(drop=True); XO=features(O,seg,M['holders']); SO={g:M[g]['b']+sum(XO[col].map(M[g]['w'][col]).fillna(0).values.astype(float) for col in COLS) for g in ('biz','ppl') if g in M}; onO=O.n.isin(known).values
on=f.n.isin(known).values; spam=(f.g=='spam').values; ppl=(f.g=='ppl').values; off=None
print(seg,'on the map: complained',round(on[te&spam].mean(),4),'offices',round(onO.mean(),3),'numbers',int((te&spam).sum()),len(O))
YES=(-3.4,1.6); NO=(.55,.0); WEB={'spam':.033,'off':.49,'ppl':.02}; PS,PB,PH=.05,.50,.02
def res(mode,web,th=.5):
    out=[]
    for g,mask in (('spam',te&spam),('private',te&ppl),('offices',None)):
        if g=='offices': b=SO['biz']; h=SO.get('ppl'); ww=np.ones(len(O)); o=onO
        elif not mask.any(): out.append('-'); continue
        else: b=S['biz'][mask]; h=S['ppl'][mask] if 'ppl' in S else None; ww=w[mask]; o=on[mask] if g!='private' else None
        ww=ww/ww.sum(); r=0.
        for flag,pf in ((True,.02),(False,.98)) if o is None else ((True,o.astype(float)),(False,1-o.astype(float))):
            for found,pw in ((1,WEB['off' if g=='offices' else 'ppl' if g=='private' else 'spam']),(0,None)) if web else ((None,1.),):
                if pw is None: pw=1-WEB['off' if g=='offices' else 'ppl' if g=='private' else 'spam']
                bb=b.copy(); hh=h.copy() if h is not None else None
                if mode and flag: bb=bb+YES[0]; hh=hh+YES[1] if hh is not None else None
                if mode==2 and not flag: bb=bb+NO[0]
                if web and not (mode and flag):
                    bb=bb+(np.log(PS/PB) if found else np.log((1-PS)/(1-PB))); hh=hh+(np.log(PS/PH) if found else np.log((1-PS)/(1-PH))) if hh is not None else None
                s=share({'biz':bb,**({'ppl':hh} if hh is not None else {})},seg)[0]; r+=float((ww*pf*pw*(s>=th)).sum())
        out.append(f'{r:.1%}')
    return f"{g and ''}spam {out[0]} | private wrongly {out[1]} | offices wrongly {out[2]}"
ths=(.5,.6) if seg=='TF' else (.5,)
for th in ths:
    for web in (0,1):
        for mode,l in ((0,'as now'),(1,'+ on the map'),(2,'+ on the map, and "not on it" counts a little')): print(f"  {'with web' if web else 'phone only':10} from {th} {l:46}",res(mode,web,th))
