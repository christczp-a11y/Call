import duckdb
c=duckdb.connect(); X=lambda s:c.execute(s).fetchall()
c.execute("create table fb as select distinct right(regexp_replace(p,'[^0-9]','','g'),10) n from (select unnest(phones) p,socials from 'soc/ca_soc.parquet' where len([x for x in socials if x ilike '%facebook.com%'])>0)")
c.execute("create table b as select * from read_csv('soc/names_ca.tsv',delim='\t',header=false,quote='',escape='',columns={'n':'varchar','nm':'varchar','k':'int'})")
c.execute("copy (select b.n,nm,k,'' site,(b.n in (select n from fb) and k<2)::int pg from b order by b.n) to 'soc/in_ca.tsv' (delimiter '\t',header false,quote '',escape '')")
c.execute("create table t as select * from read_csv('soc/tfnames.tsv',delim='\t',header=false,quote='',escape='',columns={'n':'varchar','nm':'varchar','k':'int','h':'varchar'})")
c.execute("create table tf as select distinct n from 'soc/tf.parquet' where s ilike '%facebook.com%'")
c.execute("copy (select n,nm,k,'' site,(n in (select n from tf))::int pg from t order by n) to 'soc/in_tf.tsv' (delimiter '\t',header false,quote '',escape '')")
print(X("select count(*),avg(pg) from (select (n in (select n from fb) and k<2)::int pg from b)"),X("select count(*),avg((n in (select n from tf))::int) from t"))
