# How often does the card call an honest number spam? Learnt from everything before the split, tested on numbers first complained about after it and on honest numbers of every kind.
# Usage: falsely.py CA|US|TF        needs num.db, nb.db, pack/centres.json and fin_test_*.json (fin.py)
# Kinds of honest numbers: map = shops on the open map; list = offices in public registers; rbq = contractors; geds = federal offices; hidden = the same offices as if no list of ours knew anything of their block; ppl = private people (random numbers; 4.5 in 100 on internet phones in Canada, 3 in the US: assumed).
import sys,json,math; from mold import *; from centres import P4,busy; from card import NEAR,OFFBOOK,OFFMAP,HONEST,COPY; from words import SURE,ALONE
WEB={'spam':(.05,.95),'biz':(.50,.50),'ppl':(.02,.98)}      # the web names the owner / names nobody
def base(c,seg):
    f=load(c,seg); a=(f.d<T(SPLIT[seg])).values; f['w']=weights(f,[a,~a]); f['test']=~a; M=json.load(open(f'fin_test_{seg}.json')); X=features(f,seg,M['holders'])
    own=np.where(f.own.values==0,0,np.where(f.own.values==1,4.0,5.3)); S={g:M[g]['b']+sum(X[k].map(M[g]['w'][k]).fillna(0).values for k in COLS)+own for g in ('biz','ppl') if g in M}
    if seg=='US': us={n for n, in c.execute('select n from us').fetchall()}; f['onmap']=[n in us for n in f.n]
    return f,X,S,M
def shares(seg,f,X,S,M,C,home=None,web=None):      # the sums of card.mix and NumberFacts.card, for all rows at once; web 'no' = looked and found nobody
    Sb=S['biz'].copy(); Sp=S['ppl'].copy() if 'ppl' in S else None; on=f.onmap.values if seg=='US' else np.zeros(len(f),bool)
    if seg=='US': Sb=np.where(on,Sb-3.4,Sb+OFFMAP); Sp=np.where(on,Sp+1.6,Sp)
    if web=='no': Sb=Sb+~on*math.log(WEB['spam'][1]/WEB['biz'][1]); Sp=Sp if Sp is None else Sp+~on*math.log(WEB['spam'][1]/WEB['ppl'][1])
    if home and seg=='CA': inn=f.prov.isin(home).values; Sb=Sb+np.where(inn,math.log(COPY/HONEST[0]),math.log((1-COPY)/(1-HONEST[0]))); Sp=Sp+np.where(inn,math.log(COPY/HONEST[1]),math.log((1-COPY)/(1-HONEST[1])))
    if seg=='TF': b=.6*np.exp(-Sb); z=.4+b; return np.c_[.4/z,b/z,0*b,0*b]
    if seg=='US': b=.35*np.exp(-Sb); h=.4*np.exp(-Sp); z=.25+b+h; return np.c_[.25/z,0*b,b/z,h/z]
    clean=sum(X[k].map(M['biz']['w'][k]).fillna(0).values for k in ('heat','year','wide'))+np.where(f.own.values==0,0,np.where(f.own.values==1,4.0,5.3)); near=f.n.str[:8].isin(C['near']).values; r=[np.where(near,v,1-v) for v in NEAR]
    k=np.array([1 if a=='M' else C['busy'][busy(a)][b] for a,b in zip(f.ty.fillna('none'),cut(f.nz.round(),'shops'))])
    v=np.c_[P4[0]*r[0],P4[1]*r[1]*np.exp(-clean)*f.co.map(C['line']).fillna(0).values*k,P4[2]*r[2]*np.exp(-Sb-OFFBOOK),P4[3]*r[3]*np.exp(-Sp)]; return v/v.sum(1,keepdims=True)
NAMES=('spam','reported','centre','careful','nobody','shop','person')
def words(p,f,seg):      # what words.py writes. Three complaints in a year stand for three in a month here: a little too many, never too few
    s,ce,sh,pe=p.T; own=f.own.values; on=f.onmap.values if seg=='US' else np.zeros(len(f),bool); top=p.argmax(1); best=p.max(1); L=np.full(len(p),'nobody',dtype=object)
    L[(top==2)&(best>=.45)]='shop'; L[(top==3)&(best>=.45)]='person'; L[s+ce*(seg=='CA')>=.5]='careful'; L[on&(s>=.5)]='shop'; L[(ce>=.5)&(top==1)]='centre'; L[own>0]='reported'; L[~on&((own>=3)|(s>=np.where(own>0,SURE,ALONE)))]='spam'; return L
if __name__=='__main__':
    seg=sys.argv[1]; c=duckdb.connect('num.db',read_only=True); C=json.load(open('pack/centres.json')); f,X,S,M=base(c,seg); te=f.test.values; ty=f.ty.fillna('none').values
    for home,web in {'CA':((('BC',),'no'),(None,'no'),(('BC',),None)),'US':((None,'no'),(None,None)),'TF':((None,'no'),(None,None))}[seg]:
        p=shares(seg,f,X,S,M,C,home,web); L=words(p,f,seg); print(f"\n{seg}, phone in {home[0] if home else 'an unknown province' if seg=='CA' else 'any place'}, {'the web names nobody' if web else 'without the web'}"); print(f"{'':12}{'numbers':>8}"+''.join(f'{k:>10}' for k in NAMES)+'   spam on internet lines')
        for g,src in f[te].groupby(['g','src']).size().index:
            m=te&(f.g==g).values&(f.src==src).values; w=f.w.values[m].copy() if g=='ppl' else np.ones(m.sum())
            if home and g!='spam': i=f.prov[m].isin(home).values; h=HONEST[g=='ppl']; a=(w*i).sum()/w.sum(); w=np.where(i,w*h/a,w*(1-h)/(1-a))
            w=w/w.sum(); v=ty[m]=='V'; print(f"{g if g!='biz' else src:12}{m.sum():8}"+''.join(f"{(w*(L[m]==k)).sum():10.2%}" for k in NAMES)+(f"   {(w*(L[m]=='spam'))[v].sum()/w[v].sum():.2%}" if seg!='TF' and v.any() else ''))
