# Shop names the card may show. Dropped: numbers listed under several names, and names that look like one person.
# Police, bank and government numbers stay but are flagged: criminals copy exactly these, so the card says so instead of vouching for them.
import duckdb,struct,array,re,time
t0=time.time(); c=duckdb.connect(); q=lambda s:c.execute(s).fetchall()
c.execute("create table p as select regexp_replace(x,'[^0-9]','','g') n,trim(name) name,basic_category cat,confidence cf from (select unnest(phones) x,name,basic_category,confidence from 'ca.parquet') where name is not null and trim(name)<>''")
c.execute("update p set n=substr(n,2) where length(n)=11 and n[1]='1'"); c.execute("delete from p where not regexp_matches(n,'^[2-9][0-9]{2}[2-9][0-9]{6}$')")
c.execute("create table many as select n from p group by n having count(distinct lower(name))>1")
c.execute("create table guard as select distinct n from p where cat in('police_station','bank_or_credit_union','government_office','government_department','embassy','courthouse','community_and_government') or regexp_matches(name,'(?i)\\bRCMP\\b|\\bpolice\\b|gendarmerie|service canada|consulate|embassy|revenue agency')")
c.execute("create table person as select distinct n from p where regexp_matches(name,'^(Dr|Dre)\\.? ') or regexp_matches(name,'(?i)realt|mortgage|courtier|notar') or cat='attorney_or_law_firm'")
r=q("select p.n,arg_max(p.name,p.cf),max((p.n in (from guard))::int) from p where p.n not in (from many) and p.n not in (from person) group by 1 order by 1")
k=array.array('Q'); o=array.array('I'); f=bytearray(); b=bytearray()
for n,nm,g in r: k.append(int(n)); o.append(len(b)); f.append(g); b+=re.sub(r'\s+',' ',nm).encode()[:120].decode('utf8','ignore').encode()
o.append(len(b)); open('pack/names.bin','wb').write(struct.pack('<Q',len(r))+k.tobytes()+o.tobytes()+bytes(f)+bytes(b))
print('all numbers',q("select count(distinct n) from p"),'kept',len(r),'flagged',sum(f),'bytes',8+len(r)*13+4+len(b),round(time.time()-t0,1))
