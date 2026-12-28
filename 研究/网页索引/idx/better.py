# Can a finer judge tell better whose number it is? Same data, same split, gradient-boosted trees over all the facts at hand.
import sys; sys.argv=['x','.68','idx/idx3.db','/dev/null']; sys.path[:0]=['idx','soc']; import io,contextlib,collections,re,time; t0=time.time()
src=open('idx/webnames3.py').read().split("if __name__=='__main__':")[0]; g={'__name__':'m'}
with contextlib.redirect_stdout(io.StringIO()): exec(src,g)
import numpy as np; same,cover,fine,kind,worth,X,telling=[g[k] for k in ('same','cover','fine','kind','worth','X','telling')]
R=[r for r in g['R'] if fine(r[1],r[9],r[10])]; NS={r[0] for r in R}
import duckdb; c=g['c']; c.execute("create temp table want(n varchar)"); c.executemany("insert into want values(?)",[(n,) for n in list(NS)[:0]]) if 0 else None
dom=dict(X("select n,count(*) filter(where pages*2>=mx) from (select n,h,pages,max(pages) over(partition by h) mx from p) group by 1 having count(*)>1"))
nms=collections.defaultdict(collections.Counter)
for n,nm in X("select p.n,s.nm from p join s using(h) join m using(n) where s.nm<>''"): nms[n][re.sub(r'\W','',nm.lower())[:12]]+=1
TF={'800','888','877','866','855','844','833'}; CA=set(open('idx/npaca.txt').read().split())
def row(r):
    n,h,cc,k,pg,mx,rk,wh,p,nm,fl,site,mn,hosts=r; key=re.sub(r'\W','',nm.lower())[:12]; lab=re.sub(r'\W','',site.split('.')[0]); w=re.findall(r'\w+',nm)
    return [np.log1p(k),cc,rk,pg/mx,np.log1p(mx),np.log1p(hosts),dom.get(n,1),wh,p,n[:3] in TF,h.endswith('.ca'),n[:3] in CA,cover(lab,nm),len(w),len(nm),nms[n][key],sum(nms[n].values()),h.count('.'),len(lab),bool(re.search('process server|directory|list|guide|news|blog|best|top',nm,re.I))]
A=np.array([row(r) for r in R],float); y=np.array([same(r[9],r[12]) or cover(re.sub(r'\W','',r[11].split('.')[0]),r[12])>=.5 for r in R]); odd=np.array([hash(r[0])%1==0 and int(r[0])%2==1 for r in R]); W=np.array([worth(kind(r[2],r[3],r[4],r[5],r[6],r[7],r[8],r[13])) for r in R])
from sklearn.ensemble import HistGradientBoostingClassifier as H; m=H(max_iter=250,learning_rate=.06,max_leaf_nodes=24,l2_regularization=2,random_state=1).fit(A[odd],y[odd]); P=m.predict_proba(A[~odd])[:,1]; T=y[~odd]; Q=W[~odd]; print(len(T),'test pairs',round(time.time()-t0),'s')
one=np.array([r[13]==1 for r in R])[~odd]
for keep in (.2,.3,.38,.45,.5): a=np.argsort(-P)[:int(keep*len(T))]; b=np.argsort(-Q,kind='stable')[:int(keep*len(T))]; print(f'kept {keep:.0%}: table {T[b].mean():.1%}  trees {T[a].mean():.1%} (cut {P[a[-1]]:.2f}); numbers printed by one site only: table {T[b][one[b]].mean():.1%} trees {T[a][one[a]].mean():.1%}')
from sklearn.inspection import permutation_importance as pi; i=pi(m,A[~odd][:15000],T[:15000],n_repeats=2,random_state=0,scoring='roc_auc').importances_mean; nm='k cc rk share mx hosts dom wh p tf .ca CA cover words len samename names dots label blog'.split(); print(sorted(zip(i.round(4),nm),reverse=True)[:14])
