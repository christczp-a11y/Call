# The composition model. Used for the test (learn before a date, test after) and for the final tables (learn from everything).
import duckdb,numpy as np,pandas as pd,json,warnings; warnings.filterwarnings('ignore')
from sklearn.linear_model import LogisticRegression
T=pd.Timestamp
PRI={'spam':.25,'biz':.35,'ppl':.40}; PRI_TF={'spam':.40,'biz':.60}   # assumed mix of unknown callers
MIX={'M':.80,'L':.17,'V':.03}                                        # assumed mix of private people's phones
START={'CA':'2026-08-15','US':'2025-07-01','TF':'2025-07-01'}; SPLIT={'CA':'2026-11-01','US':'2026-07-01','TF':'2026-07-01'}; END='2026-12-28'
COLS=['heat','year','wide','shops','neat','kind','holder']
CUT={'heat':([0,1,2,4],['0','1','2','3-4','5+']),'year':([0,1,3,9],['0','1','2-3','4-9','10+']),'wide':([0,1,2,4,9],['0','1','2','3-4','5-9','10+']),'shops':([0,4,19,59],['0','1-4','5-19','20-59','60+'])}
HL=['/3+','/1.5-3','~1','x1.5-3','x3+']; HC=[-1.58,-.58,.58,1.58]
def cut(v,k): e,l=CUT[k]; return np.array(l,dtype=object)[np.searchsorted(np.array(e)+.5,np.asarray(v,float))]
UP=('heat','year','wide')      # more complaints around a number can never lower its spam share
def smooth(v,n,col):              # v = log ratio per bin, n = how many examples each rests on; every bin of an ordered fact gets a value
    lab=CUT[col][1]; blocks=[]
    for l in lab:
        if l not in v or n.get(l,0)<=0: continue
        blocks.append([v[l]*n[l],n[l],[l]])
        while len(blocks)>1 and blocks[-2][0]/blocks[-2][1]>=blocks[-1][0]/blocks[-1][1]: b=blocks.pop(); blocks[-1]=[blocks[-1][0]+b[0],blocks[-1][1]+b[1],blocks[-1][2]+b[2]]
    r={l:a/b for a,b,ls in blocks for l in ls}; last=0.
    for l in lab: last=r[l]=r.get(l,last)
    return r
def load(c,seg):
    q=f"where seg='{seg}' and d>=date '{START[seg]}' and d<date '{END}'"
    f=c.execute(f"select *,'map' src from ff {q}"+(f" union all by name select * from fo {q}" if seg=='CA' else '')).df()    # US and toll-free office lines are kept back as an independent check
    f['nz0']=f.nz
    if seg=='CA':       # next door counts every number with a known owner: map, public registers, federal directory; the number itself left out
        kb=dict(c.execute('select k,c from kn7').fetchall()); own=set(n for n, in c.execute("select distinct n from fo where seg='CA' and n not in (select n from ca)").fetchall())
        f['nz']=f.nz0+[kb.get(n[:7],0)-(n in own) for n in f.n]
        g=f[f.src=='geds'].copy(); g['src']='hidden'; g['nz']=g.nz0; f=pd.concat([f,g],ignore_index=True)      # the federal desks once more, as an organisation none of our lists knows
    return f
ORG=.5      # assumed: half of the honest organisations that ring you show a number the map lists, half a desk line, a contractor's mobile and so on
ANY=.10     # assumed: one private person in ten has a number that could sit in any block, however empty
def age(y): return '2020' if y>=2020 else '2012' if y>=2012 else 'old'      # when the block of 1,000 was opened; no date counts as old
def shopbin(nz,year,kind,seg):      # Canada: nobody known in an old block is odd, in a new block it is normal, and it depends on the kind of line
    b=cut([nz],'shops')[0]; return b if seg!='CA' else kind+' '+(b if b!='0' else '0 '+age(year or 0))
def seats(f,p):         # where real people's numbers sit: contractors' mobiles, clinics' and schools' lines, federal workers' mobiles
    C=pd.Series([age(y) for y in pd.to_datetime(f.da).dt.year.fillna(0)],index=f.index)+'|'+pd.Series(cut(f.nz0.round(),'shops'),index=f.index).astype(str); r={}
    for ty,src in (('M',('rbq','list','geds')),('L',('rbq','list')),('V',('rbq','list'))):
        q=[C[p&(f.src==s).values&(f.ty==ty).values].value_counts(normalize=True) for s in src]; r[ty]={k:sum(x.get(k,0) for x in q)/len(q) for k in set().union(*[x.index for x in q])}
    return r,C
def features(f,seg,holders=None):
    X=pd.DataFrame({'heat':cut(f.a30,'heat'),'year':cut(f.a365-f.a30,'year'),'wide':cut(f.b30,'wide'),'shops':cut(f.nz.round(),'shops'),'neat':f.neat.astype(str).values},index=f.index)
    X['kind']=f.ty.fillna('none').values if seg!='TF' else f.n.str[:3].values
    X['holder']=f.co.fillna('?').map(holders or {}).fillna('~1').values
    if seg=='CA':
        a=np.array([age(y) for y in pd.to_datetime(f.da).dt.year.fillna(0)],dtype=object); z=X.shops.values.astype(object); X['shops']=X.kind.values+' '+np.where(z=='0','0 '+a,z)
    return X
def weights(f,parts):
    w=np.zeros(len(f))
    for p in parts:
        m=p&(f.g=='spam').values; w[m]=1/m.sum(); srcs=[x for x in f.src.unique() if x!='map']
        m=p&((f.g=='biz')&(f.src=='map')).values; w[m]=(1-ORG if srcs else 1)/m.sum()
        for x in srcs: m=p&(f.src==x).values; w[m]=ORG/len(srcs)/m.sum()
        m=p&(f.g=='ppl').values
        if m.any():
            R=seats(f,p) if 'hidden' in srcs else None
            for k,s in MIX.items():
                q=m&(f.ty==k).values; w[q]=s/q.sum()
                if R: r,C=R; u=C[q].value_counts(normalize=True); z=C[q].map(lambda x:(1-ANY)*r[k].get(x,0)/u[x]+ANY).values.astype(float); w[q]=s*z/z.sum()
            w[m]/=w[m].sum()
    return w
def fit(f,seg,tr,w):
    y=(f.g=='spam').values; gs=['biz','ppl'] if (f.g=='ppl').any() else ['biz']; H={}
    if seg!='TF':   # does this company's share of spam exceed what its kind of company has?
        inn=w*((f.g=='biz').values*.5+(f.g=='ppl').values*.5)
        q=pd.DataFrame({'co':f.co.fillna('?')[tr],'ty':f.ty.fillna('none')[tr],'s':(w*y)[tr],'i':inn[tr],'n':y[tr].astype(int)}).groupby(['co','ty']).sum().reset_index(); N=q.n.sum()
        es=q.groupby('ty').s.transform('sum')*q.i/q.groupby('ty').i.transform('sum').clip(lower=1e-9)
        lr=np.log2((q.s*N+6)/(es*N+6)); H={a:HL[int(np.digitize(b,HC))] for a,b in zip(q.co,lr)}; H={a:b for a,b in H.items() if b!='~1'}
    X=features(f,seg,H); S={}; M={'holders':H,'n_spam':int(y[tr].sum())}; n0=.5/y[tr].sum()
    for g in gs:
        ig=(f.g==g).values; Z=np.zeros((len(f),len(COLS))); W={}
        for j,col in enumerate(COLS):
            t=pd.DataFrame({'b':X[col].values[tr],'s':(w*y)[tr],'i':(w*ig)[tr]}).groupby('b').sum(); W[col]=np.log((t.s+n0)/(t.i+n0)).to_dict()
            if col in UP: W[col]=smooth(W[col],pd.Series(X[col].values[tr&y]).value_counts().add(1,fill_value=1).to_dict(),col)
            Z[:,j]=X[col].map(W[col]).fillna(0)
        m=tr&(y|ig); use=list(range(len(COLS))); co=np.zeros(len(COLS))
        while True:                       # a fact may never push against its own direction: drop it if it does
            L=LogisticRegression(C=5,max_iter=400).fit(Z[m][:,use],y[m],sample_weight=w[m]*m.sum()/2)
            if (L.coef_[0]>=0).all(): break
            use.pop(int(np.argmin(L.coef_[0])))
        co[use]=L.coef_[0]; S[g]=Z@co+L.intercept_[0]; M[g]={'b':round(float(L.intercept_[0]),4),'w':{col:{k:round(float(v*co[j]),4) for k,v in W[col].items()} for j,col in enumerate(COLS)}}
    # how many times more often each single fact is seen on complained numbers than on ordinary ones (shown on the card)
    inn=(w*(f.g=='biz').values*(PRI['biz'] if 'ppl' in gs else 1)+w*(f.g=='ppl').values*PRI['ppl']); inn=inn/inn[tr].sum(); M['times']={}
    for col in ('heat','year','wide','shops','kind'):
        t=pd.DataFrame({'b':X[col].values[tr],'s':(w*y)[tr],'i':inn[tr]}).groupby('b').sum(); q=np.log((t.s+n0)/(t.i+n0)).to_dict(); q=smooth(q,pd.Series(X[col].values[tr&y]).value_counts().add(1,fill_value=1).to_dict(),col) if col in UP else q
        M['times'][col]={k:round(float(np.exp(v)),3) for k,v in q.items()}
    t=pd.DataFrame({'b':(X.kind+'|'+X.shops).values[tr],'s':(w*y)[tr],'i':inn[tr]}).groupby('b').sum(); M['times']['kind|shops']={k:round(float(v),3) for k,v in ((t.s+n0)/(t.i+n0)).items()}
    return X,S,M
def share(S,seg):
    p=PRI_TF if 'ppl' not in S else PRI; b=p['biz']*np.exp(-S['biz']); h=p.get('ppl',0)*np.exp(-S['ppl']) if 'ppl' in S else 0*b; t=p['spam']+b+h; return p['spam']/t,b/t,h/t
