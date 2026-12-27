# Share of recordings by region, line type and company; and is a simple rule calibrated on later complaints?
import duckdb,time,json,holders
t0=time.time(); c=duckdb.connect('num.db',read_only=True); X=lambda s:c.execute(s).fetchall()
c.execute("""create temp table y as select d,r n,r[1:7] k,(type_of_call_or_messge ilike '%prerecorded%')::int rec,case when r[1:3] in ('800','888','877','866','855','844','833') then 'TF' when r[1:3] in (select a from npaca) then 'CA' else 'US' end s from f where d between date '2025-07-01' and date '2026-12-31' and r is not null and (type_of_call_or_messge ilike '%prerecorded%' or type_of_call_or_messge ilike '%live%')""")
c.execute("create temp table z as select y.*,coalesce(b8.ty,'none') ty,b8.co from y left join b8 using(k)")
print('by line',X("select s,ty,count(*),round(avg(rec),2) from z where d>=date '2026-08-01' group by 1,2 order by 1,2"))
print('month CA',X("select date_trunc('month',d)::date,count(*),round(avg(rec),2) from z where s='CA' group by 1 order by 1 desc limit 8"))
print('month US',X("select date_trunc('month',d)::date,count(*),round(avg(rec),2) from z where s='US' group by 1 order by 1 desc limit 8"))
# rule: company+line average over the past 180 days, pulled toward the line-type average, then toward the block's own neighbours
c.execute("create temp table tr as select * from z where d>=date '2026-11-01'-180 and d<date '2026-11-01'")
c.execute("create temp table a as select s,ty,avg(rec) m from tr group by 1,2"); c.execute("create temp table b as select s,ty,co,sum(rec) r,count(*) n from tr group by 1,2,3"); c.execute("create temp table e as select k,sum(rec) r,count(*) n from tr group by 1")
c.execute("""create temp table q as select z.s,z.rec,(coalesce(e.r,0)+4*((coalesce(b.r,0)+20*a.m)/(coalesce(b.n,0)+20)))/(coalesce(e.n,0)+4) p from z join a using(s,ty) left join b on b.s=z.s and b.ty=z.ty and b.co is not distinct from z.co left join e on e.k=z.k where z.d>=date '2026-11-01'""")
print('later calls: predicted share of recordings vs real',X("select s,least(floor(p*5),4)/5 bin,count(*),round(avg(p),2),round(avg(rec),2) from q group by 1,2 order by 1,2"))
print('right if we say recording when p>=.5',X("select s,count(*),round(avg(((p>=.5)::int=rec)::int),3),round(avg(rec),3) from q group by 1"))
print(round(time.time()-t0,1))
