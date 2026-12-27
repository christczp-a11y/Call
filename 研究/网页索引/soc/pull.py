# Overture places in Canada: phone, does the place have a social page (Facebook), a website, and who supplied the record. Unsigned public HTTPS.
import duckdb,json,time,sys
u=json.load(open('urls.json')); t=time.time(); c=duckdb.connect(); c.execute("install httpfs; load httpfs; set threads=16; set enable_object_cache=true; set preserve_insertion_order=false")
c.execute(f"""copy (select id,names."primary" as name,phones,socials,websites,emails,confidence,operating_status,addresses[1].region region,addresses[1].locality city,[x.dataset for x in sources] ds
 from read_parquet({u!r}) where bbox.xmin between -141.1 and -52.5 and bbox.ymin between 41.6 and 83.2 and addresses[1].country='CA') to 'soc/ca_soc.parquet' (format parquet, compression zstd)""")
print('done',round(time.time()-t),c.execute("select count(*),count(socials),count(phones) from 'soc/ca_soc.parquet'").fetchone())
