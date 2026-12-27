# Every row = one number on one day, described only with what was public before that day.
import duckdb,time
t0=time.time(); c=duckdb.connect('num.db'); c.execute("set threads=4"); X=lambda s:c.execute(s).fetchall()
TF="('800','888','877','866','855','844','833')"
c.execute("create or replace table comp as select distinct n,d,k from v where d>='2023-06-01'")
c.execute("create or replace table first as select n,min(d) d,n[1:7] k from v group by n")
c.execute(f"""create or replace table biz as select n,'US' g from us where n[1:3] not in (select a from npaca) and n[1:3] not in {TF} union all select n,'CA' from ca where n[1:3] in (select a from npaca)""")
c.execute("delete from biz where n in (select n from v)")
c.execute("create or replace table bgb as select n[1:7] k,g,count(*) c from biz where hash(n)%4 in (0,1) group by 1,2")   # map businesses used as knowledge
def day(a,b,s): return f"date '{a}'+(hash(n||'{s}')%{b})::int"
c.execute(f"""create or replace table samp as
 select n,d,1 y,'spam' g,case when d<'2026-07-01' then 'train' else 'test' end part from first where d>='2025-07-01' and n[1:3] not in {TF}
 union all select n,date '2025-07-01'+(hash(n||'a')%365)::int,0,'biz','train' from biz where hash(n)%4=2 and hash(n||'s')%100<case when g='CA' then 60 else 25 end
 union all select n,date '2026-07-01'+(hash(n||'a')%179)::int,0,'biz','test' from biz where hash(n)%4=3 and hash(n||'s')%100<case when g='CA' then 60 else 25 end
 union all select k||lpad((hash(k||'r')%1000)::varchar,3,'0'),date '2025-07-01'+(hash(k||'a')%365)::int,0,'any','train' from b7 where s not in ('AV','AP','AF') and hash(k)%16=2
 union all select k||lpad((hash(k||'r')%1000)::varchar,3,'0'),date '2026-07-01'+(hash(k||'a')%179)::int,0,'any','test' from b7 where s not in ('AV','AP','AF') and hash(k)%16=3""")
c.execute("alter table samp add column k varchar"); c.execute("update samp set k=n[1:7]")
print(X("select part,g,count(*) from samp group by 1,2 order by 1,2"),round(time.time()-t0,1))
# monthly holder and area rates, seen from the first of the month
c.execute("create or replace table mon as select distinct date_trunc('month',d)::date m from samp")
c.execute("create or replace table hn as select ctry,co,count(*) nb from b7 where s not in ('AV','AP','AF') group by 1,2")
c.execute("create or replace table hr as select m,b7.ctry,b7.co,count(distinct comp.n) filter(where comp.d>=m-30) c30,count(distinct comp.n) c365 from mon,comp join b7 on b7.k=comp.k where comp.d<m and comp.d>=m-365 group by 1,2,3")
c.execute("create or replace table an as select k[1:3] a,count(*) nb from b7 where s not in ('AV','AP','AF') group by 1")
c.execute("create or replace table ar as select m,comp.k[1:3] a,count(distinct n) c from mon,comp where d<m and d>=m-365 group by 1,2")
c.execute("create or replace table cr as select m,b7.ctry,b7.city,b7.prov,count(distinct n) c from mon,comp join b7 on b7.k=comp.k where comp.d<m and comp.d>=m-365 group by 1,2,3,4")
c.execute("create or replace table cnn as select ctry,city,prov,count(*) nb from b7 where s not in ('AV','AP','AF') group by 1,2,3")
print('rates',round(time.time()-t0,1))
for name,L in (('k7',7),('k6',6)):
    c.execute(f"""create or replace table {name} as select s.n,s.d,s.part,s.g,
      count(distinct q.n) filter(where q.d>=s.d-7) a7,count(distinct q.n) filter(where q.d>=s.d-30) a30,count(distinct q.n) filter(where q.d>=s.d-90) a90,count(distinct q.n) filter(where q.d>=s.d-365) a365,count(distinct q.n) aall
      from samp s left join comp q on q.n[1:{L}]=s.n[1:{L}] and q.d<s.d and q.d>=s.d-730 and q.n<>s.n group by 1,2,3,4""")
    print(name,round(time.time()-t0,1))
c.execute("""create or replace table feat as select s.n,s.d,s.y,s.g,s.part,b.ctry,b.co,b.city,b.prov,b.pooled::int pooled,(b.s='RT')::int rt,(b.s in ('AV','AP','AF') or b.s is null)::int dead,
  date_diff('day',b.da,s.d) age,k7.a7,k7.a30,k7.a90,k7.a365,k7.aall,k6.a30 b30,k6.a90 b90,k6.a365 b365,
  hn.nb,(coalesce(hr.c365,0)+1.0)/(hn.nb+30) h365,(coalesce(hr.c30,0)+.1)/(hn.nb+30) h30,(coalesce(ar.c,0)+1.0)/(an.nb+30) ar,(coalesce(cr.c,0)+.5)/(cnn.nb+20) cr,cnn.nb citynb,
  coalesce(bg.c,0)*(case when b.ctry='US' then 6 else 1 end) bz,s.n[7:7]::int x7
  from samp s left join b7 b on b.k=s.k join k7 on k7.n=s.n and k7.d=s.d and k7.part=s.part and k7.g=s.g join k6 on k6.n=s.n and k6.d=s.d and k6.part=s.part and k6.g=s.g
  left join hn on hn.co=b.co and hn.ctry=b.ctry left join hr on hr.co=b.co and hr.ctry=b.ctry and hr.m=date_trunc('month',s.d)::date
  left join an on an.a=s.n[1:3] left join ar on ar.a=s.n[1:3] and ar.m=date_trunc('month',s.d)::date
  left join cnn on cnn.city=b.city and cnn.prov=b.prov and cnn.ctry=b.ctry left join cr on cr.city=b.city and cr.prov=b.prov and cr.ctry=b.ctry and cr.m=date_trunc('month',s.d)::date
  left join bgb bg on bg.k=s.k""")
print(X("select part,g,ctry,count(*) from feat group by 1,2,3 order by 1,2,3"),round(time.time()-t0,1))
