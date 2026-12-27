import duckdb,time
t0=time.time(); c=duckdb.connect('num.db'); c.execute("set threads=4")
X=lambda s:c.execute(s).fetchall()
c.execute("""create or replace table tb as select NPA||NXX||X k,NPA||NXX p,State st,"Rate Center" rc,"Assigned To" co,OCN ocn,try_strptime("Date Assigned",'%m/%d/%Y')::date da,STATUS s from read_csv('nanpa/tb/ThousandsBlockAssignment_All_Augmented.txt',all_varchar=true,header=true,ignore_errors=true)""")
print('US blocks',X("select s,count(*) from tb group by 1 order by 2 desc limit 6"))
# all 1,000-number blocks, US and Canada, with the company that holds them
c.execute("""create or replace table blk as select k,co,st prov,rc city,da,'US' ctry from tb where s='AS' union all
 select k||i::varchar,co,prov,ex,try_cast(da as date),'CA' from cn,range(10) t(i) where st='In Service'""")
c.execute("create or replace table v as select distinct d,n,n[1:7] k from g where regexp_matches(n,'^[2-9][0-9]{2}[2-9][0-9]{6}$')")
print('blocks',X("select ctry,count(*),count(distinct co) from blk group by 1"))
def dens(name,T,days):
    c.execute(f"create or replace table cc as select k,count(distinct n) c from v where d<date '{T}' and d>=date '{T}'-{days} group by 1")
    c.execute("create or replace table co1 as select ctry,co,count(*) nb,sum(coalesce(c,0)) c from blk left join cc using(k) group by 1,2")
    c.execute("create or replace table av as select ctry,sum(c)*1.0/sum(nb) a from co1 group by 1")
    # company rate shrunk to the national average, block rate shrunk to its company
    c.execute(f"""create or replace table {name} as select blk.k,blk.ctry,blk.co,blk.city,blk.prov,blk.da,coalesce(cc.c,0) c,
       (co1.c+20*av.a)/(co1.nb+20) rc,(coalesce(cc.c,0)+3*(co1.c+20*av.a)/(co1.nb+20))/4 rb,av.a,
       ((co1.c+20*av.a)/(co1.nb+20))/av.a mc,((coalesce(cc.c,0)+3*(co1.c+20*av.a)/(co1.nb+20))/4)/av.a mb
       from blk left join cc using(k) join co1 on co1.co=blk.co and co1.ctry=blk.ctry join av on av.ctry=blk.ctry""")
dens('dn','2026-07-01',365)
print(X("select * from av"),round(time.time()-t0,1))
c.execute("create or replace table pos as select distinct n,k from v where d>='2026-07-01' and n not in (select n from v where d<'2026-07-01')")
c.execute("""create or replace table us as select distinct case when len(d)=11 then d[2:] else d end n from (select regexp_replace(p,'[^0-9]','','g') d from 'us.parquet') where len(d) in (10,11)""")
c.execute("""create or replace table ca as select distinct case when len(d)=11 then d[2:] else d end n from (select regexp_replace(x,'[^0-9]','','g') d from (select unnest(phones) x from 'ca.parquet')) where len(d) in (10,11)""")
for ctry,biz in (('US','us'),('CA','ca')):
    print('==',ctry)
    P=X(f"select count(*) from pos join dn on dn.k=pos.k where ctry='{ctry}'")[0][0]; B=X(f"select count(*) from {biz} b join dn on dn.k=b.n[1:7] where ctry='{ctry}' and b.n not in (select n from v)")[0][0]; print('new complained',P,'ordinary businesses',B)
    for lo,hi in ((0,.5),(.5,1.5),(1.5,3),(3,6),(6,12),(12,25),(25,1e9)):
        a=X(f"select count(*) from pos join dn on dn.k=pos.k where ctry='{ctry}' and mb>={lo} and mb<{hi}")[0][0]/P; b=X(f"select count(*) from {biz} b join dn on dn.k=b.n[1:7] where ctry='{ctry}' and mb>={lo} and mb<{hi} and b.n not in (select n from v)")[0][0]/B
        r=X(f"select count(*) from dn where ctry='{ctry}' and mb>={lo} and mb<{hi}")[0][0]/X(f"select count(*) from dn where ctry='{ctry}'")[0][0]
        print(f'density {lo:>4}-{hi:<6g} x average: complained {a:7.2%}  businesses {b:7.2%}  all blocks {r:7.2%}  ratio {a/max(b,1e-6):6.1f}')
print(round(time.time()-t0,1),'s')
