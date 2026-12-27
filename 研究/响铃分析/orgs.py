# Real Canadian organisation numbers the map does not have (government desks, contractors' mobiles, schools, clinics): same facts as every other group, as of a random day.
import duckdb,time
t0=time.time(); c=duckdb.connect('num.db'); c.execute("attach 'nb.db' as nb (read_only)"); X=lambda s:c.execute(s).fetchall(); TF="('800','888','877','866','855','844','833')"
c.execute("create or replace temp table a as select * from read_csv('open/all.csv',all_varchar=true,header=true) where licence not like '%not an open licence%'")
c.execute("create or replace temp table m as select distinct case when length(d)=11 then substr(d,2) else d end n from (select regexp_replace(x,'[^0-9]','','g') d from (select unnest(phones) x from 'ca.parquet'))")
c.execute(f"""create or replace temp table s as select number n,any_value(case source when 'geds' then 'geds' when 'rbq' then 'rbq' else 'list' end) src,case when number[1:3] in {TF} then 'TF' else 'CA' end seg,number[1:7] k,date '2026-08-15'+(hash(number||'o')%135)::int d
 from a where number not in (select n from m) and (number[1:3] in {TF} or number[1:3] in (select a from npaca)) group by number""")
import json,pandas as pd
r=pd.DataFrame(json.load(open('npi/rows.json')),columns=['ty','pu','n']); c.register('r',r)
c.execute(f"""insert into s select n,case when count(distinct ty)=1 and any_value(ty)='NPI-1' then 'npi1' else 'npi2' end,case when n[1:3] in {TF} then 'TF' else 'US' end,n[1:7],date '2025-07-01'+(hash(n||'o')%545)::int from r where regexp_matches(n,'^[2-9][0-9]{{2}}[2-9][0-9]{{6}}$') and n[1:3] not in (select a from npaca) and n[7:]<>'0000' group by n""")
c.execute("""create or replace table fo as select s.n,s.d,'biz' g,s.seg,b.co,b.ty,b.city,b.prov,b.da,b.s bs,(b.k is null)::int dead,
 (select count(distinct q.n) from comp q where q.k=s.k and q.n<>s.n and q.d<s.d and q.d>=s.d-30) a30,(select count(distinct q.n) from comp q where q.k=s.k and q.n<>s.n and q.d<s.d and q.d>=s.d-365) a365,
 (select count(*) from comp q where q.n=s.n and q.d<s.d and q.d>=s.d-365) own,(select count(distinct q.n) from comp q where q.n[1:6]=s.n[1:6] and q.k<>s.k and q.d<s.d and q.d>=s.d-30) b30,
 coalesce(z.c,0) nz,date_diff('day',b.da,s.d) age,
 case when s.n[8:10]='000' then 3 when s.n[9:10]='00' then 2 when s.n[7:7]=s.n[8:8] and s.n[8:8]=s.n[9:9] and s.n[9:9]=s.n[10:10] then 2 when s.n[9:9]=s.n[10:10] and s.n[8:8]=s.n[9:9] then 1 when s.n[10:10]='0' then 1 else 0 end neat,s.src
 from s left join b8 b on b.k=s.k left join bz7 z on z.k=s.k""")
print(X("select seg,src,count(*),avg((a30>0)::int),avg((b30>0)::int),avg((own>0)::int),avg((nz=0)::int) from fo group by 1,2 order by 1,2"),round(time.time()-t0,1))
