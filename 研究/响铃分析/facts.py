# Facts a phone can look up offline, for spam numbers, listed businesses and ordinary people's numbers. Time split: learn before, test after.
import duckdb,time
t0=time.time(); c=duckdb.connect('num.db'); c.execute("attach 'nb.db' as nb (read_only)"); c.execute("set threads=4"); X=lambda s:c.execute(s).fetchall()
TF="('800','888','877','866','855','844','833')"
import holders
c.execute("create or replace table kd as select * from (values "+','.join("('%s','%s')"%(x.replace("'","''"),holders.kind(x)) for x, in X("select distinct co from b7"))+") v(co,ty)")
c.execute("create or replace table b8 as select b7.*,kd.ty from b7 join kd on kd.co=b7.co where s not in ('AV','AP','AF')")
c.execute("create or replace table bz7 as select n[1:7] k,count(*)::double c from nb.m group by 1 union all select n[1:7],count(*)*6.0::double from us where n[1:3] not in (select a from npaca) group by 1")
# people: random numbers in mobile and ordinary landline blocks, 4 in 100 on internet-phone wholesalers (assumption, no public figure)
c.execute(f"""create or replace table fs as
 select n,d,'spam' g,case when n[1:3] in {TF} then 'TF' when n[1:3] in (select a from npaca) then 'CA' else 'US' end seg from first where d>='2025-07-01'
 union all select n,date '2025-07-01'+(hash(n||'q')%540)::int,'biz',seg from (select n,'US' seg from us where n[1:3] not in {TF} and n[1:3] not in (select a from npaca) and hash(n)%6=1 union all select n,'CA' from ca where n[1:3] in (select a from npaca) and hash(n)%3=1 union all select distinct n,'TF' from (select n from us union all select n from ca) where n[1:3] in {TF})
 union all select k||lpad((hash(k||'p')%1000)::varchar,3,'0'),date '2025-07-01'+(hash(k||'q')%540)::int,'ppl',ctry from b8 where hash(k)%100<case when ctry='CA' then 80 else 16 end and (ty<>'V' or hash(k||'v')%1000<case when ctry='CA' then 45 else 30 end)""")
c.execute("alter table fs add column k varchar"); c.execute("update fs set k=n[1:7]")
print(X("select seg,g,count(*),avg((d>='2026-07-01')::int) from fs group by 1,2 order by 1,2"),round(time.time()-t0,1))
c.execute("""create or replace table fk7 as select s.n,s.d,s.g,count(distinct q.n) filter(where q.n<>s.n and q.d>=s.d-30) a30,count(distinct q.n) filter(where q.n<>s.n) a365,count(q.d) filter(where q.n=s.n) own
 from fs s left join comp q on q.k=s.k and q.d<s.d and q.d>=s.d-365 group by 1,2,3""")
c.execute("""create or replace table fk6 as select s.n,s.d,s.g,count(distinct q.n) b30 from fs s left join comp q on q.n[1:6]=s.n[1:6] and q.k<>s.k and q.d<s.d and q.d>=s.d-30 group by 1,2,3""")
print('counts',round(time.time()-t0,1))
c.execute("""create or replace table ff as select s.n,s.d,s.g,s.seg,b.co,b.ty,b.city,b.prov,b.da,b.s bs,(b.k is null)::int dead,f7.a30,f7.a365,f7.own,f6.b30,
 greatest(coalesce(z.c,0)-(case when s.g='biz' then case when s.seg='CA' then 1 else 6 end else 0 end),0) nz,date_diff('day',b.da,s.d) age,
 case when s.n[8:10]='000' then 3 when s.n[9:10]='00' then 2 when s.n[7:7]=s.n[8:8] and s.n[8:8]=s.n[9:9] and s.n[9:9]=s.n[10:10] then 2 when s.n[9:9]=s.n[10:10] and s.n[8:8]=s.n[9:9] then 1 when s.n[10:10]='0' then 1 else 0 end neat
 from fs s left join b8 b on b.k=s.k join fk7 f7 on f7.n=s.n and f7.d=s.d and f7.g=s.g join fk6 f6 on f6.n=s.n and f6.d=s.d and f6.g=s.g left join bz7 z on z.k=s.k""")
print(X("select seg,g,count(*) from ff group by 1,2 order by 1,2"),round(time.time()-t0,1))
