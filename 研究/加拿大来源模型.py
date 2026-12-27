# Does the "origin" signal work on CANADIAN numbers? strict time split.
import duckdb,csv,numpy as np,pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
c=duckdb.connect(); q=lambda s:c.sql(s).fetchall()
rows=[r for r in list(csv.reader(open('cnac/z/COCodeStatus_ALL.csv',encoding='utf-8-sig',errors='replace')))[2:] if len(r)>8]
c.execute("create table cn(k varchar,npa varchar,st varchar,ex varchar,prov varchar,co varchar,da varchar)")
c.executemany("insert into cn values(?,?,?,?,?,?,?)",[(r[0]+r[1],r[0],r[2],r[4],r[5],r[6],r[8]) for r in rows])
c.execute("""create table g as select d, case when len(r)=11 and r[1]='1' then r[2:] else r end n from (select try_cast(issue_date[1:10] as date) d, regexp_replace(caller_id_number,'[^0-9]','','g') r from read_csv('fcc/p*.csv',all_varchar=true)) where d between '2014-10-01' and '2026-12-27'""")
c.execute("delete from g where not regexp_matches(n,'^[2-9][0-9]{2}[2-9][0-9]{6}$') or n[1:3] not in (select distinct npa from cn)")
c.execute("""create table ov as select distinct case when len(d)=11 then d[2:] else d end n from (select regexp_replace(u.p,'[^0-9]','','g') d from 'ca.parquet', unnest(phones) u(p)) where n[1:3] in (select distinct npa from cn)""")
c.execute("create table biz as select n,hash(n)%4 h from ov where n not in (select n from g)")
def feats(hist,T,end,neg):
    c.execute(f"create or replace table H as select distinct n from g where d>='{hist}' and d<'{T}'")
    c.execute("create or replace table bg as select n from biz where h in (0,1)")
    c.execute(f"create or replace table s as select n,1 y from (select distinct n from g where d>='{T}' and d<'{end}') where n not in (select n from g where d<'{T}') union all select n,0 from biz where h={neg}")
    c.execute("create or replace table a6 as select n[1:6] k,count(*) c from H group by 1"); c.execute("create or replace table z6 as select n[1:6] k,count(*) c from bg group by 1")
    c.execute("create or replace table a3 as select n[1:3] k,count(*) c from H group by 1"); c.execute("create or replace table z3 as select n[1:3] k,count(*) c from bg group by 1")
    c.execute("create or replace table oc as select co,count(*) blk,coalesce(sum(a6.c),0) cc,coalesce(sum(z6.c),0) bc from cn left join a6 using(k) left join z6 using(k) where st='In Service' group by 1")
    return c.sql(f"""select s.n,s.y,coalesce(a6.c,0) c6,coalesce(z6.c,0) b6,coalesce(a3.c,0) c3,coalesce(z3.c,0) b3,oc.blk,oc.cc/oc.blk occ,oc.bc/oc.blk obc,(oc.cc+1)/(oc.bc+5) orat,
      date_diff('day',try_cast(cn.da as timestamp),timestamp '{T}') age,(coalesce(cn.st,'')<>'In Service')::int dead,cn.co from s left join a6 on a6.k=n[1:6] left join z6 on z6.k=n[1:6] left join a3 on a3.k=n[1:3] left join z3 on z3.k=n[1:3] left join cn on cn.k=n[1:6] left join oc on oc.co=cn.co""").df()
tr=pd.concat([feats('2022-01-01','2025-01-01','2026-01-01',2)]); te=feats('2023-01-01','2026-01-01','2026-12-28',3)
print('train',tr.y.value_counts().to_dict(),'test',te.y.value_counts().to_dict())
F=['c6','b6','c3','b3','blk','occ','obc','orat','age','dead']
w=np.where(tr.y==1,(tr.y==0).sum()/(tr.y==1).sum(),1)
S=np.mean([HistGradientBoostingClassifier(max_iter=120,learning_rate=.05,max_leaf_nodes=15,min_samples_leaf=200,random_state=i).fit(tr[F],tr.y,sample_weight=w).predict_proba(te[F])[:,1] for i in range(3)],0)
te['s']=S; y=te.y.values; print('AUC Canada',round(roc_auc_score(y,S),3)); neg=np.sort(S[y==0])[::-1]
for f in (.001,.005,.01,.02,.05,.1): print(f'false alarm {f:.1%}: catches {np.mean(S[y==1]>neg[int(f*len(neg))]):.1%}')
mob=te.co.fillna('').str.contains('Wireless|Mobility|Fido|Freedom|Videotron|Mobile|Cell')
print('mobile share pos/neg',round(mob[te.y==1].mean(),3),round(mob[te.y==0].mean(),3)); th=neg[int(.01*len(neg))]
for nm,m in (('mobile',mob),('not mobile',~mob)): print(nm,'caught at overall 1%',round((te.s[(te.y==1)&m]>th).mean(),3),'false alarm',round((te.s[(te.y==0)&m]>th).mean(),4))
t=te.groupby('co').agg(pos=('y','sum'),n=('y','size')); t['neg']=t.n-t.pos; t['ppos']=t.pos/t.pos.sum(); t['pneg']=t.neg/t.neg.sum(); t['lift']=t.ppos/(t.pneg+1e-4); print(t[t.pos>=12].sort_values('lift',ascending=False).round(3).head(12)[['pos','neg','ppos','pneg','lift']])
