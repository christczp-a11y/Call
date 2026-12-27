import duckdb,time
t0=time.time(); c=duckdb.connect('num.db'); c.execute("set threads=4"); X=lambda s:c.execute(s).fetchall()
# 1. how firm is "this block is not in service"? share of each group whose block is absent or not assigned, by status
c.execute("create or replace table npaca as select distinct k[1:3] a from cn")
c.execute("create or replace table npaus as select distinct k[1:3] a from tb where k[1:3] not in (select a from npaca)")
c.execute("create or replace table nxx as select distinct p from tb")
c.execute("""create or replace table fj as select distinct n,min(d) d from v where d>='2026-01-01' group by n""")
for name,q in (('complained 2026','select n from fj'),('businesses',"select n from us")):
    print(name,X(f"""select case when n[1:3] in ('800','888','877','866','855','844','833') then 'tollfree' when n[1:3] in (select a from npaca) then 'CA/other' when n[1:3] not in (select a from npaus) then 'no such US area code'
      when tb.s is not null then 'US block '||tb.s when n[1:6] in (select p from nxx) then 'US prefix pooled, block absent' else 'US prefix not in pool list' end g,count(*) c,round(count(*)*100.0/sum(count(*)) over(),3) pct
      from ({q}) x left join tb on tb.k=x.n[1:7] group by 1 order by 2 desc"""))
print(X("select n[1:3] a,count(*) from fj where n[1:3] not in (select a from npaus) and n[1:3] not in (select a from npaca) and n[1:3] not in ('800','888','877','866','855','844','833') group by 1 order by 2 desc limit 40"))
print(round(time.time()-t0,1))
