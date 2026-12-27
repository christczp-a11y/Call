import duckdb,json,time
u=json.load(open('urls.json')); t=time.time(); c=duckdb.connect(); c.execute("install httpfs; load httpfs; set threads=12; set preserve_insertion_order=false")
c.execute(f"""copy (with a as (select id,names.primary nm,unnest(phones) p,websites[1] w,socials[1] s,confidence cf,basic_category cat,operating_status os,[x.dataset for x in sources] ds,addresses[1].country co,brand.names.primary br from read_parquet({u!r}) where phones is not null and bbox.xmin between -179.9 and -52.5 and bbox.ymin between 17 and 83.2),
 b as (select *,right(regexp_replace(p,'[^0-9]','','g'),10) n,length(regexp_replace(p,'[^0-9]','','g')) l from a)
 select n,nm,w,s,cf,cat,os,ds,co,br from b where l in (10,11) and n[1:3] in ('800','888','877','866','855','844','833')) to 'soc/tf.parquet' (format parquet, compression zstd)""")
print(round(time.time()-t),'s',c.execute("select count(*),count(distinct n),count(distinct n) filter(co='CA') from 'soc/tf.parquet'").fetchone())
