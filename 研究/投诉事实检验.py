import duckdb,csv
c=duckdb.connect(); q=lambda s:c.sql(s).fetchall()
rows=[r for r in list(csv.reader(open('cnac/z/COCodeStatus_ALL.csv',encoding='utf-8-sig',errors='replace')))[2:] if len(r)>8]
c.execute("create table cn(k varchar,npa varchar,st varchar,ex varchar,prov varchar,co varchar,da varchar)")
c.executemany("insert into cn values(?,?,?,?,?,?,?)",[(r[0]+r[1],r[0],r[2],r[4],r[5],r[6],r[8]) for r in rows])
c.execute("""create table g as select d, case when len(r)=11 and r[1]='1' then r[2:] else r end n from (select try_cast(issue_date[1:10] as date) d, regexp_replace(caller_id_number,'[^0-9]','','g') r from read_csv('fcc/p*.csv',all_varchar=true)) where d between '2014-10-01' and '2026-12-27'""")
c.execute("delete from g where not regexp_matches(n,'^[2-9][0-9]{2}[2-9][0-9]{6}$') or n[1:3] not in (select distinct npa from cn)")
c.execute("""create table ov as select distinct case when len(d)=11 then d[2:] else d end n from (select regexp_replace(u.p,'[^0-9]','','g') d from 'ca.parquet', unnest(phones) u(p)) where n[1:3] in (select distinct npa from cn)""")
c.execute("create table f as select n,min(d) d from g group by 1"); c.execute("create table fb as select n[1:6] b,n[1:7] t,d,n from f")
VO="regexp_matches(co,'Iristel|Distributel|Fibernetics|Comwave|IXICA|ISP Telecom|Telehop|Bragg|Bandwidth|Peerless|Onvoy|Voxbone|Convergia|Allstream|VoIP|Vonage|Twilio|Telnyx|Sinch|Inteliquent|Thinktel|Frontier Networks|TekSavvy')"
MO="regexp_matches(co,'Wireless|Mobility|Fido|Freedom|Mobile|Cell|Videotron|Quebecor')"
c.execute(f"create table cn2 as select k,co,{VO} vo,{MO} mo,try_cast(da as date) da from cn where st='In Service'")
# random numbers = uniform over in-service prefixes (upper bound for "ordinary person": includes unassigned numbers); mobile-only variant = proxy for a private mobile caller
c.execute("create table rnd as select k||lpad((hash(k||i::varchar)%10000)::varchar,4,'0') n, date '2024-01-01'+(hash(i::varchar||k)%1080)::int d,mo from cn2, range(12) t(i)")
c.execute("create table pos as select n,d from f where d>='2024-01-01'"); c.execute("create table biz as select n, date '2024-01-01'+(hash(n)%1080)::int d from ov where hash(n)%4=1")
c.execute("create table bt as select n[1:7] t,count(*) c from ov where hash(n)%4<>1 group by 1")
F={'A forged prefix':"cn2.k is null",'B wholesale/internet carrier':"coalesce(cn2.vo,false)",'C prefix < 24 months old':"coalesce(cn2.da>x.d-730,false)",
'D no business in 1,000 block':"bt.t is null",'E 20+ businesses in block':"coalesce(bt.c>=20,false)",'G neighbour complained 30d':"exists(select 1 from fb where fb.t=x.n[1:7] and fb.d between x.d-30 and x.d-1 and fb.n<>x.n)",
'H neighbour complained 365d':"exists(select 1 from fb where fb.t=x.n[1:7] and fb.d between x.d-365 and x.d-1 and fb.n<>x.n)",
'I 3+ in 10,000 block 365d':"(select count(*) from fb where fb.b=x.n[1:6] and fb.d between x.d-365 and x.d-1 and fb.n<>x.n)>=3"}
T={'complained':'pos x','business':'biz x','random':'rnd x','mobile':'(select * from rnd where mo) x'}; J="left join cn2 on cn2.k=x.n[1:6] left join bt on bt.t=x.n[1:7]"
print(f"{'fact':32s}"+''.join(f'{t:>12s}' for t in T)+'   vs biz  vs mobile'); 
for k,e in F.items():
    v=[q(f"select avg(({e})::int) from {t} {J}")[0][0] for t in T.values()]
    print(f'{k:32s}'+''.join(f'{x:12.3%}' for x in v)+f'   x{v[0]/max(v[1],1e-9):.0f}   x{v[0]/max(v[3],1e-9):.1f}')
for nm,u in (('A|C|H|I (rare strong facts)','A C H I'),('A|B|C|H|I (plus internet carrier)','A B C H I')):
    e=' or '.join('('+F[k]+')' for k in F if k[0] in u.split()); v=[q(f"select avg(({e})::int) from {t} {J}")[0][0] for t in T.values()]
    print(f'{nm:32s}'+''.join(f'{x:12.3%}' for x in v)+f'   x{v[0]/max(v[1],1e-9):.0f}   x{v[0]/max(v[3],1e-9):.1f}')
