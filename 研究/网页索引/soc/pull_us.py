import duckdb,json,time
u=json.load(open('urls.json')); t=time.time(); c=duckdb.connect(); c.execute("install httpfs; load httpfs; set threads=16; set preserve_insertion_order=false")
c.execute(f"""copy (with a as (select unnest(phones) p,socials is not null s,websites is not null w,[x.dataset for x in sources] ds,confidence cf from read_parquet({u!r}) where bbox.xmin between -179.9 and -52.5 and bbox.ymin between 17 and 83.2 and addresses[1].country in ('US','CA','PR') and phones is not null)
 select right(regexp_replace(p,'[^0-9]','','g'),10) n,bool_or(s) s,bool_or(w) w,bool_or(list_contains(ds,'meta')) m,max(len(ds)) k,max(cf) cf,count(*) places from a where length(regexp_replace(p,'[^0-9]','','g')) in (10,11) group by 1) to 'soc/all_flags.parquet' (format parquet, compression zstd)""")
print('done',round(time.time()-t),c.execute("select count(*),avg(s::int),avg(w::int) from 'soc/all_flags.parquet'").fetchone())
