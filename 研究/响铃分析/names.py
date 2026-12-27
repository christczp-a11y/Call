# Names the card may show: map businesses plus the public lists Canadian governments publish under open licences.
# Flag 0 map, 1 map but a kind criminals like to imitate (police, banks, government), 2 government register (schools, clinics, licensed firms), 3 government phone directory (also imitated).
import duckdb,struct,array,re,time
t0=time.time(); c=duckdb.connect(); q=lambda s:c.execute(s).fetchall(); ok="regexp_matches(n,'^[2-9][0-9]{2}[2-9][0-9]{6}$')"
c.execute("create table p as select regexp_replace(x,'[^0-9]','','g') n,trim(name) name,basic_category cat,confidence cf from (select unnest(phones) x,name,basic_category,confidence from 'ca.parquet') where name is not null and trim(name)<>''")
c.execute("update p set n=substr(n,2) where length(n)=11 and n[1]='1'"); c.execute(f"delete from p where not {ok}")
WHO="regexp_matches({0},'(?i)\\bRCMP\\b|\\bpolice\\b|gendarmerie|service canada|consulate|embassy|revenue agency')"; ONE="(regexp_matches({0},'^(Dr|Dre)\\.? ') or regexp_matches({0},'(?i)realt|mortgage|courtier|notar'))"
c.execute("create table many as select n from p group by n having count(distinct lower(name))>1")
c.execute(f"create table guard as select distinct n from p where cat in('police_station','bank_or_credit_union','government_office','government_department','embassy','courthouse','community_and_government') or {WHO.format('name')}")
c.execute(f"create table person as select distinct n from p where {ONE.format('name')} or cat='attorney_or_law_firm'")
c.execute("create table a as select number n,trim(organisation) o,kind,source,row_number() over() r from read_csv('open/all.csv',all_varchar=true,header=true) where licence not like '%not an open licence%'")
# federal directory: every line reads "unit, department"; the card shows the department. Its name is the longest ending shared by many lines.
D=dict(q("select n,o from (select n,o,row_number() over(partition by n order by length(o)) k from a where source='geds') where k=1")); C={}
for o in D.values():
    s=o.split(', ')
    for i in range(len(s)): e=', '.join(s[i:]); C[e]=C.get(e,0)+1
def dep(o):
    s=o.split(', '); best=s[-1]
    for i in range(len(s)-1,-1,-1):
        e=', '.join(s[i:])
        if C[e]>=.98*C[best]: best=e        # "Science and Economic Development Canada" never stands without "Innovation"
        else: break
    return ' '.join(w.lower() if w in ('OF','AND','FOR','THE') else w.capitalize() for w in best.split()) if best.isupper() and len(best)>8 else best
R={n:(nm,g) for n,nm,g in q("select p.n,arg_max(p.name,p.cf),max((p.n in (from guard))::int) from p where p.n not in (from many) and p.n not in (from person) group by 1")}; k0=len(R)
reg={n:o for n,o in q(f"select n,any_value(o) from a where source<>'geds' and {ok} and (kind='school' or not {ONE.format('o')}) and length(o)>2 group by n having count(distinct lower(o))=1")}; gov={n for n, in q(f"select distinct n from a where source<>'geds' and (kind='government' or {WHO.format('o')})")}
person={n for n, in q('from person')}
for n,o in reg.items():
    if n not in R and n not in person: R[n]=(o,3 if n in gov else 2)
k1=len(R)
for n,o in D.items():
    if re.fullmatch('[2-9][0-9]{2}[2-9][0-9]{6}',n): R[n]=(dep(o),3)
k=array.array('Q'); o=array.array('I'); f=bytearray(); b=bytearray()
for n in sorted(R): nm,g=R[n]; k.append(int(n)); o.append(len(b)); f.append(g); b+=re.sub(r'\s+',' ',nm).encode()[:120].decode('utf8','ignore').encode()
o.append(len(b)); open('pack/names.bin','wb').write(struct.pack('<Q',len(R))+k.tobytes()+o.tobytes()+bytes(f)+bytes(b))
import collections; print('map',k0,'with registers',k1,'with the federal directory',len(R),'flags',collections.Counter(f),'bytes',8+len(R)*13+4+len(b),round(time.time()-t0,1))
