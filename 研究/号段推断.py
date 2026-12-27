import duckdb,numpy as np,pandas as pd,sys
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
c=duckdb.connect(); q=lambda s:c.sql(s).fetchall()
c.execute("""create table g as select d, case when len(r)=11 and r[1]='1' then r[2:] else r end n from (select try_cast(issue_date[1:10] as date) d, regexp_replace(caller_id_number,'[^0-9]','','g') r from read_csv('fcc/p*.csv',all_varchar=true)) where d between '2014-10-01' and '2026-12-27'""")
bad="n[1:3] in ('800','888','877','866','855','844','833')"
c.execute(f"delete from g where not regexp_matches(n,'^[2-9][0-9]{{2}}[2-9][0-9]{{6}}$') or n in ('5555555555','9999999999','8888888888','7777777777') or {bad}")
c.execute("""create table tb as select NPA||NXX||X b7, any_value("STATUS") st, any_value("Assigned To") co, any_value(OCN) ocn, max(try_strptime("Date Assigned",'%m/%d/%Y')) da from read_csv('nanpa/tb/*.txt',all_varchar=true,ignore_errors=true) group by 1""")
print('blocks',q("select count(*),count(co),count(distinct ocn) from tb"), q("select st,count(*) from tb group by 1"))
c.execute(f"create table biz as select distinct p[3:] n, hash(p) h from 'us.parquet' where regexp_matches(p,'^\\+1[2-9][0-9]{{2}}[2-9][0-9]{{6}}$') and p[3:5] not in ('800','888','877','866','855','844','833')")
def feats(T,hist,end,name):
    # biz halves: h%2=0 used only as density background, h%2=1 used as negatives
    c.execute(f"create or replace table H as select distinct n from g where d>='{hist}' and d<'{T}'")
    c.execute("create or replace table bg as select n from biz where h%2=0")
    c.execute(f"""create or replace table s as select n,1 y from (select distinct n from g where d>='{T}' and d<'{end}') where n not in (select n from g where d<'{T}')
       union all select n,0 y from biz where h%2=1 and n not in (select n from g)""")
    for L in (3,6,7,8):
        c.execute(f"create or replace table a{L} as select n[1:{L}] k,count(*) c from H group by 1")
        c.execute(f"create or replace table z{L} as select n[1:{L}] k,count(*) c from bg group by 1")
    c.execute("create or replace table oc as select t.ocn, count(*) blk, coalesce(sum(a7.c),0) cc, coalesce(sum(z7.c),0) bc from tb t left join a7 on a7.k=b7 left join z7 on z7.k=b7 where ocn is not null group by 1")
    return c.sql(f"""select s.n,s.y, coalesce(a3.c,0) c3, coalesce(z3.c,0) b3, coalesce(a6.c,0) c6, coalesce(z6.c,0) b6, coalesce(a7.c,0) c7, coalesce(z7.c,0) b7n, coalesce(a8.c,0) c8, coalesce(z8.c,0) b8n,
      oc.blk, oc.cc/oc.blk occ, oc.bc/oc.blk obc, (oc.cc+1)/(oc.bc+1) oratio, date_diff('day',tb.da,timestamp '{T}') age, (tb.ocn is null)::int unk, tb.st, tb.co
      from s left join a3 on a3.k=n[1:3] left join z3 on z3.k=n[1:3] left join a6 on a6.k=n[1:6] left join z6 on z6.k=n[1:6] left join a7 on a7.k=n[1:7] left join z7 on z7.k=n[1:7] left join a8 on a8.k=n[1:8] left join z8 on z8.k=n[1:8]
      left join tb on tb.b7=n[1:7] left join oc on oc.ocn=tb.ocn""").df()
tr=feats('2026-01-01','2024-07-01','2026-07-01','train')
te=feats('2026-07-01','2025-01-01','2026-12-28','test')
te=te[~((te.y==0)&(te.n.isin(set(tr.n[tr.y==0].sample(frac=.5,random_state=1)))))]
trn=pd.concat([tr[tr.y==1],tr[(tr.y==0)&(~tr.n.isin(set(te.n[te.y==0])))]])
print('train',trn.y.value_counts().to_dict(),'test',te.y.value_counts().to_dict())
F=['c3','b3','c6','b6','c7','b7n','c8','b8n','blk','occ','obc','oratio','age','unk']
w=np.where(trn.y==1,(trn.y==0).sum()/(trn.y==1).sum(),1)
m=HistGradientBoostingClassifier(max_iter=250,random_state=0).fit(trn[F],trn.y,sample_weight=w)
s=m.predict_proba(te[F])[:,1]; y=te.y.values
print('AUC',round(roc_auc_score(y,s),3))
neg=np.sort(s[y==0])[::-1]
for f in (.001,.005,.01,.02,.05,.1):
    th=neg[int(f*len(neg))]; print(f'false alarm {f:.1%}: catches {np.mean(s[y==1]>th):.1%}')

te=te.assign(s=s); te.to_pickle('fcc/te.pkl')
th1=neg[int(.01*len(neg))]
n0=te[te.y==0]; p1=te[te.y==1]
print('HARD negatives: businesses whose block is on the pooled list with a named carrier', len(n0[n0.co.notna()]))
for nm,N,Pp in [('assigned blocks',n0[n0.co.notna()],p1[p1.co.notna()]),
  ('VoIP wholesale',n0[n0.co.fillna('').str.contains('ONVOY|BANDWIDTH|PEERLESS|TELNYX|TWILIO|LEVEL 3|IP HORIZON|COMMIO|BRIGHTLINK|TELEPORT|INTELEPEER|YMAX')],p1[p1.co.fillna('').str.contains('ONVOY|BANDWIDTH|PEERLESS|TELNYX|TWILIO|LEVEL 3|IP HORIZON|COMMIO|BRIGHTLINK|TELEPORT|INTELEPEER|YMAX')]),
  ('mobile carriers',n0[n0.co.fillna('').str.contains('CELLCO|T-MOBILE|OMNIPOINT|CINGULAR|METROPCS|NEW CINGULAR')],p1[p1.co.fillna('').str.contains('CELLCO|T-MOBILE|OMNIPOINT|CINGULAR|METROPCS|NEW CINGULAR')])]:
    ns=np.sort(N.s.values)[::-1]
    print(nm,'neg',len(N),'pos',len(Pp),'share of all scam',round(len(Pp)/len(p1),3),'AUC',round(roc_auc_score(np.r_[np.ones(len(Pp)),np.zeros(len(N))],np.r_[Pp.s,N.s]),3),
      'false alarm at overall-1% threshold',round((N.s>th1).mean(),4),'caught',round((Pp.s>th1).mean(),3),'| own 1%:',round((Pp.s>ns[int(.01*len(ns))]).mean(),3),'own 5%:',round((Pp.s>ns[int(.05*len(ns))]).mean(),3))
import numpy as np
