import duckdb,csv,os
TABLE=os.path.join(os.path.dirname(os.path.abspath(__file__)),'机构号码表.csv')
c=duckdb.connect(); q=lambda s:c.sql(s).fetchall()
c.execute("create table o as select number::varchar n,organisation org,category cat from read_csv('"+TABLE+"',all_varchar=true) where \"use\"='call'")
rows=[r for r in list(csv.reader(open('cnac/z/COCodeStatus_ALL.csv',encoding='utf-8-sig',errors='replace')))[2:] if len(r)>8]
c.execute("create table cn(k varchar,st varchar,co varchar)"); c.executemany("insert into cn values(?,?,?)",[(r[0]+r[1],r[2],r[6]) for r in rows])
c.execute("""create table ov as select distinct case when len(d)=11 then d[2:] else d end n from (select regexp_replace(u.p,'[^0-9]','','g') d from 'ca.parquet', unnest(phones) u(p))""")
c.execute("""create table g as select d, case when len(r)=11 and r[1]='1' then r[2:] else r end n from (select try_cast(issue_date[1:10] as date) d, regexp_replace(caller_id_number,'[^0-9]','','g') r from read_csv('fcc/p*.csv',all_varchar=true)) where d>='2025-12-01'""")
V="regexp_matches(coalesce(co,''),'Iristel|Distributel|Fibernetics|Comwave|IXICA|ISP Telecom|Telehop|Bragg|Bandwidth|Peerless|Onvoy|Voxbone|Convergia|Allstream|VoIP|Vonage|Twilio|Telnyx|Sinch|Inteliquent|Thinktel|Frontier Networks|TekSavvy')"
TF="n[1:3] in ('800','888','877','866','855','844','833')"
print('in map library',q("select sum((n in (select n from ov))::int),count(*) from o"))
print('local numbers on internet-phone carriers',q(f"select count(*),sum({V}::int),round(avg({V}::int),3) from o left join cn on cn.k=o.n[1:6] where not {TF}"))
for w in (30,90,365): print('neighbour complaint within',w,'days before 2026-12-26:',q(f"select count(*),sum((exists(select 1 from g where g.n[1:7]=o.n[1:7] and g.n<>o.n and g.d>=date '2026-12-26'-{w}))::int) from o")[0])
print('number itself complained about in 12 months',q("select sum((exists(select 1 from g where g.n=o.n and g.d>=date '2025-12-26'))::int) from o"))
