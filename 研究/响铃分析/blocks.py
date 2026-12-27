# One table for every 1,000-number block in North America: who holds it, where, since when.
import duckdb,time
t0=time.time(); c=duckdb.connect('num.db'); c.execute("set threads=4"); X=lambda s:c.execute(s).fetchall()
c.execute(r"""create or replace table co as select trim("State") st,replace(trim("NPA-NXX"),'-','') p,trim(both '" ' from "Company") co,trim("RateCenter") rc,trim("Use") us,try_strptime(trim("AssignDate"),'%m/%d/%Y')::date da,trim("Pooled Code") pooled,trim("In Service") ins
 from (select column00 "State",column01 "NPA-NXX",column03 "Company",column04 "RateCenter",column06 "Use",column07 "AssignDate",column09 "Pooled Code",column10 "In Service"
 from read_csv('nanpa/cc/u/CoCodeAssignment_Utilized_AllStates_Public.txt',delim='\t',header=false,skip=1,all_varchar=true,quote='',ignore_errors=true,null_padding=true))""")
print('prefixes',X("select us,ins,pooled,count(*) from co group by 1,2,3 order by 4 desc limit 12"))
print('states with odd names',X("select count(distinct st) from co"),X("select st,count(*) from co where p[1:3] in (select a from npaca) group by 1 limit 5"))
N=r"""trim(regexp_replace(regexp_replace(regexp_replace(upper(replace(coalesce({x},''),'"','')),'\s*[-,(]\s*(A[LKZR]|C[AOT]|D[CE]|FL|GA|HI|I[ADLN]|K[SY]|LA|M[ADEINOST]|N[CDEHJMVY]|O[HKR]|PA|RI|S[CD]|T[NX]|UT|V[AT]|W[AIVY])\)?$',''),'[.,]',' ','g'),'\s+',' ','g'))"""
c.execute(f"""create or replace table b7 as
 select tb.k,'US' ctry,tb.st prov,coalesce(nullif(tb.rc,''),co.rc) city,{N.format(x="case when tb.s='AS' and tb.co<>'' then tb.co else co.co end")} co,coalesce(case when tb.s='AS' then tb.da end,co.da) da,true pooled,tb.s s from tb left join co on co.p=tb.p
 union all select co.p||i::varchar,'US',co.st,co.rc,{N.format(x='co.co')},co.da,false,'CO' from co,range(10) t(i) where co.p not in (select p from tb) and co.p[1:3] not in (select a from npaca) and co.us='AS'
 union all select cn.k||i::varchar,'CA',cn.prov,cn.ex,cn.co,try_cast(cn.da as date),false,'CN' from cn,range(10) t(i) where cn.st='In Service'""")
print('blocks',X("select ctry,s,count(*),count(distinct co),avg((da is null)::int) from b7 group by 1,2 order by 3 desc"))
print('duplicates',X("select count(*)-count(distinct k) from b7"))
print('largest holders',X("select co,count(*) from b7 where s<>'AV' group by 1 order by 2 desc limit 40"))
print('coverage of complaints 2026',X("select ctry,s,count(*) from fj left join b7 on b7.k=fj.n[1:7] group by 1,2 order by 3 desc"))
print(round(time.time()-t0,1))
