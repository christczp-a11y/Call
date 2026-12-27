import duckdb
c=duckdb.connect(); q=lambda s:c.sql(s).fetchall()
c.execute("""create table f as select try_cast(issue_date[1:10] as date) d, regexp_replace(caller_id_number,'[^0-9]','','g') r, issue, type_of_call_or_messge t
 from read_csv('fcc/p*.csv',all_varchar=true)""")
c.execute("create table g as select d, case when len(r)=11 and r[1]='1' then r[2:] else r end n, issue,t from f where d between '2014-10-01' and '2026-12-27'")
c.execute("delete from g where not regexp_matches(n,'^[2-9][0-9]{2}[2-9][0-9]{6}$') or n in ('5555555555','9999999999','8888888888','7777777777')")
print('rows',q("select count(*),count(distinct n),min(d),max(d) from g"))
print('per year',q("select year(d),count(*),count(distinct n) from g group by 1 order by 1"))
c.execute("create table fs as select n,min(d) fd,count(*) k from g group by 1")
print('complaints per number',q("select case when k=1 then '1' when k=2 then '2' when k<=5 then '3-5' else '6+' end b,count(*) nums,sum(k) compl from fs group by 1 order by 1"))
print('share of complaints whose number was complained about on an EARLIER day, by year')
print(q("select year(g.d),count(*),round(avg((fs.fd<g.d)::int),3) from g join fs using(n) group by 1 order by 1"))
