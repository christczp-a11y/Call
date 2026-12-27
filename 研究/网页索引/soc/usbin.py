import duckdb,sys,time; sys.path.insert(0,'.'); from book import numbers
t=time.time(); c=duckdb.connect(); c.execute("attach 'num.db' as d (read_only)")
ns=[r[0] for r in c.execute("select n::bigint from 'soc/all_flags.parquet' where regexp_matches(n,'^[2-9][0-9]{2}[2-9][0-9]{6}$') and n[1:3] not in ('800','888','877','866','855','844','833') and n[1:3] not in (select a from d.npaca) and n[1:3] in (select substr(k,1,3) from d.b8 where ctry='US') order by 1").fetchall()]
numbers(ns,'pack2/us.bin'); print(len(ns),round(time.time()-t,1)); open('soc/us_sample.txt','w').write('\n'.join(map(str,ns[::70001])))
