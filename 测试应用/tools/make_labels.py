import duckdb,sys,struct,re
p,out,dbg=sys.argv[1:4]
c=duckdb.connect()
rows=c.sql(f"""with t as (select regexp_replace(ph,'[^0-9]','','g') d,trim(name) n,max(confidence) cf,count(*) k
 from (select name,confidence,unnest(phones) ph from '{p}' where coalesce(operating_status,'open')<>'permanently_closed') where ph like '+1%' group by 1,2),
 r as (select d,n,row_number() over(partition by d order by (n ilike '%atm%')::int, k desc, cf desc, length(n)) rn from t where length(d)=11 and length(n)>0)
 select d,n from r where rn=1 and regexp_matches(d,'^1(604|778|236|672|250|257|800|833|844|855|866|877|888)[2-9]') order by d""").fetchall()
d={int(a):re.sub(r'\s+',' ',b)[:60] for a,b in rows}
d[17372508034]='测试成功 Twilio 来电'
ks=sorted(d)
with open(out,'wb') as f:
    f.write(struct.pack('<I',len(ks)))
    for k in ks:
        b=d[k].encode()
        f.write(struct.pack('<QB',k,len(b)));f.write(b)
print(len(ks),max(len(v.encode()) for v in d.values()))
import os;print(os.path.getsize(out)/1e6,'MB')
print([ (k,d[k]) for k in ks[1000:1003]], d.get(18002249376), d.get(18009598281))
