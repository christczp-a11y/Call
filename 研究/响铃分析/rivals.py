# CallWall's method on the same calls: a call is known only if its number was already in the federal complaint list when it rang.
import duckdb,json,time
t=time.time(); c=duckdb.connect('num.db',read_only=True); X=lambda s:c.execute(s).fetchall()
npaca="(select a from npaca)"; TF="('800','888','877','866','855','844','833')"
print('complaint columns',[(r[0],r[1]) for r in X('describe f')])
c.execute(f"create temp table z as select r n,d::date d,case when r[1:3] in {TF} then 'TF' when r[1:3] in {npaca} then 'CA' else 'US' end s from f where r is not null and d>=date '2014-10-01' and d<=date '2026-12-28'")
print('numbers in the list today',X("select count(distinct n) from z"))
c.execute("create temp table q as select n,min(d) d0 from z group by 1")
for lag in (0,1,3):      # days until a complaint is public
    r=X(f"select z.s,count(*),avg((q.d0<=z.d-1-{lag})::int),count(distinct z.n),count(distinct z.n) filter (q.d0<=z.d-1-{lag}) from z join q using(n) where z.d>=date '2026-11-01' and z.d<=date '2026-12-24' group by 1 order by 1")
    print('public after',lag,'days: calls whose number was already listed',[(a,b,f'{x:.1%}',f'numbers {k}/{m}={k/m:.1%}') for a,b,x,m,k in r])
# the same with only fresher or stronger entries, as a blocking level would do
for w,cond in (('complained in the last 12 months',"q2.d between z.d-365 and z.d-2"),('last 30 days',"q2.d between z.d-30 and z.d-2")):
    r=X(f"select z.s,count(*),avg((exists(select 1 from z q2 where q2.n=z.n and {cond}))::int) from z where z.d>=date '2026-11-01' and z.d<=date '2026-12-24' group by 1 order by 1"); print(w,[(a,b,f'{x:.1%}') for a,b,x in r])
print(round(time.time()-t,1),'s')
