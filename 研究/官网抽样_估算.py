import duckdb,re,random
c=duckdb.connect(); q=lambda s:c.sql(s).fetchall()
c.execute("create table p as select * from read_csv('cc/o_slow.tsv',delim='\t',quote='',header=false,columns={'h':'varchar','k':'int','u':'varchar','t':'varchar','o':'varchar','c':'int','ns':'varchar'},ignore_errors=true)")
c.execute("create table x as select h,k,u,t,o,c,split_part(z,':',1) n,split_part(z,':',2) f from (select *,unnest(string_split(ns,',')) z from p where ns is not null and ns<>'')")
c.execute("""create table ovn as select n,min(name) name from (select name,case when len(d)=11 then d[2:] else d end n from (select name,regexp_replace(u.p,'[^0-9]','','g') d from 'ca.parquet', unnest(phones) u(p))) where len(n)=10 group by 1""")
H=q("select count(distinct h) from p")[0][0]; HT=421789
print('pages',q("select count(*) from p")[0][0],'hosts',H,'| pages with a number',q("select round(avg((c>0)::int),3) from p")[0][0])
A=q("select count(distinct n),count(distinct n) filter(n not in (select n from ovn)),count(distinct n) filter(n[1:3] in ('604','778','236','250','672')),count(distinct n) filter(n[1:3] in ('604','778','236','250','672') and n not in (select n from ovn)) from x where c<=10")[0]
print('distinct numbers, new, BC, BC new (pages listing <=10 numbers):',A, 'share already in map',round(1-A[1]/A[0],3))
# halves by host -> Chapman estimate of the total number of distinct NEW numbers on .ca home/contact pages
est=[]
for s in range(6):
    a,b,m=q(f"with z as (select n,(hash(h||'{s}')%2) g from x where c<=10 and n not in (select n from ovn)) select count(distinct n) filter(g=0),count(distinct n) filter(g=1),(select count(*) from (select n from z where g=0 intersect select n from z where g=1)) from z")[0]; est.append((a,b,m,round((a+1)*(b+1)/(m+1))))
print('halves',est[:3],'mean total new (Chapman)',round(sum(e[3] for e in est)/len(est)),'| linear upper bound',round(A[1]/H*HT))
# name agreement for numbers present in both sources -> how trustworthy is the map name
import unicodedata
def tok(s):
    s=unicodedata.normalize('NFKD',(s or '').lower()).encode('ascii','ignore').decode(); return {w for w in re.findall(r'[a-z0-9]{3,}',s)}-{'the','and','inc','ltd','home','contact','about','www','com','les','des','pour','services','service','canada','limited','group','centre','center','ltee','corp'}
R=q("select x.n,min(c),any_value(h),any_value(t),any_value(o),any_value(name) from x join ovn using(n) where c<=3 group by 1"); ok=0;tot=0;bad=[]
for n,k,h,t,o,name in R:
    a=tok(name); b=tok(t)|tok(o); host=re.sub('[^a-z0-9]','',''.join(reversed(h.split(',')))[2:] if False else h.split(',',1)[-1]); 
    if not a: continue
    tot+=1; hit=bool(a&b) or any(w in host for w in a) or re.sub('[^a-z0-9]','',(name or '').lower())[:8] in host; ok+=hit
    if not hit: bad.append((name,h,(t or '')[:50]))
print('numbers in both, own page lists <=3 numbers:',tot,'names agree',round(ok/tot,3)); random.seed(1); [print('   differ:',b) for b in random.sample(bad,min(10,len(bad)))]
