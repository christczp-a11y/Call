import duckdb,time
t0=time.time(); c=duckdb.connect('nb.db'); c.execute("set threads=4")
c.execute("""create or replace table p as select distinct case when len(d)=11 and d[1]='1' then d[2:] else d end n, name, basic_category cat, confidence conf,
 regexp_replace(lower(regexp_extract(coalesce(websites[1],''),'^(?:https?://)?(?:www\\.)?([^/:?#]+)',1)),'^(www[0-9]?|m|fr|en)\\.','') host
 from (select regexp_replace(u.p,'[^0-9]','','g') d,name,basic_category,confidence,websites from 'ca.parquet', unnest(phones) u(p))""")
c.execute("delete from p where not regexp_matches(n,'^[2-9][0-9]{2}[2-9][0-9]{6}$') or n[1:3] in ('800','888','877','866','855','844','833')")
c.execute("""create or replace table h as select n,name,cat,conf,case when host in ('facebook.com','instagram.com','m.facebook.com','twitter.com','linkedin.com','ca.linkedin.com','google.com','sites.google.com','linktr.ee','yelp.ca','yelp.com','youtube.com','goo.gl','business.site','wixsite.com') or host='' then null
  else array_to_string(string_split(host,'.')[ case when host like '%.gc.ca' or host like '%.on.ca' or host like '%.qc.ca' or host like '%.bc.ca' or host like '%.gov.bc.ca' or host like '%.ab.ca' or host like '%.mb.ca' or host like '%.sk.ca' or host like '%.ns.ca' or host like '%.nb.ca' or host like '%.nl.ca' then -3 else -2 end :],'.') end dom from p""")
c.execute("create or replace table o as select n,mode(dom) dom,any_value(name) name,max(conf) conf,count(distinct dom) nd from h group by n")
print('numbers',c.sql("select count(*),count(dom) from o").fetchall(), round(time.time()-t0,1))
for w,l in ((8,'100-block'),(7,'1000-block')):
    c.execute(f"create or replace table b as select n[1:{w}] k,dom,count(*) c from o where dom is not null group by 1,2")
    c.execute("create or replace table bt as select k,sum(c) t from b group by 1")
    # leave one out: for every number, the best domain among its neighbours
    c.execute(f"""create or replace table r as select o.n,o.dom,arg_max(b.dom,b.c-(b.dom=o.dom)::int) best,max(b.c-(b.dom=o.dom)::int) m,any_value(bt.t)-1 t
      from o join b on b.k=o.n[1:{w}] join bt on bt.k=b.k where o.dom is not null group by o.n,o.dom""")
    N=c.execute("select count(*) from r").fetchone()[0]
    for m,s in ((2,.5),(3,.5),(3,.7),(5,.6),(5,.8),(10,.6)):
        x=c.execute(f"select count(*),avg((best=dom)::int) from r where m>={m} and m*1.0/t>={s}").fetchone(); print(l,f'>= {m} neighbours, share {s}:','covers',round(x[0]/N,4),x[0],'right',round(x[1] or 0,3))
print(round(time.time()-t0,1),'s')
