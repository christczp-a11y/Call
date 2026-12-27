import duckdb
c=duckdb.connect(); q=lambda s:c.sql(s).fetchall()
c.execute("""create table g as select d,id, case when len(r)=11 and r[1]='1' then r[2:] else r end n from (select try_cast(issue_date[1:10] as date) d, id, regexp_replace(caller_id_number,'[^0-9]','','g') r from read_csv('fcc/p*.csv',all_varchar=true)) where d between '2014-10-01' and '2026-12-27'""")
c.execute("delete from g where not regexp_matches(n,'^[2-9][0-9]{2}[2-9][0-9]{6}$') or n in ('5555555555','9999999999','8888888888','7777777777')")
print('valid complaints per year',q("select year(d),count(*) from g group by 1 order by 1"))
# FAIR: every year thinned to the same number of complaints (target 40,000), and look back exactly 365 days in the equally thinned data
c.execute("create table y as select year(d) y,count(*) c from g group by 1")
c.execute("create table t as select g.* from g join y on year(d)=y.y where (hash(id)%100000)/100000.0 < 40000.0/y.c or y.c<40000")
print('year | thinned complaints | number already complained about in previous 365 days')
for r in q("""select year(x.d) y,count(*),avg((exists(select 1 from t b where b.n=x.n and b.d between x.d-365 and x.d-1))::int) from t x where x.d>='2016-01-01' group by 1 order by 1"""): print(r[0],r[1],f'{r[2]:.1%}')
print('unthinned, 365-day look-back'); 
for r in q("""select year(x.d) y,count(*),avg((exists(select 1 from g b where b.n=x.n and b.d between x.d-365 and x.d-1))::int) from g x where x.d>='2016-01-01' group by 1 order by 1"""): print(r[0],r[1],f'{r[2]:.1%}')
