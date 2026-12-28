import duckdb,glob,collections,re; c=duckdb.connect(); D=glob.glob('dead/out/*.tsv.gz'); used=set(open('prefixes.txt').read().split()); TF={'800','833','844','855','866','877','888'}
c.execute(f"create table a as select * from read_csv({D},delim='\t',header=false,quote='',escape='',columns={{'n':'varchar','h':'varchar','c':'int','p':'int','f':'int','pages':'int','t':'varchar'}},ignore_errors=true)")
src=open('prep3.py').read(); CC=re.search(r'CC="\'(.*)\'"',src)[1]; F=set(open('farms.txt').read().split())
R=[r for r in c.execute("select n,h,min(c),sum(pages),any_value(t) from a where c<=40 group by 1,2").fetchall() if r[0][:3] not in TF]; land=lambda h: bool(re.search(CC,h.rsplit('.',1)[-1])); print(len(R),'Canadian-looking pairs')
def show(name,S):
    d=[r for r in S if r[0][:6] not in used]; print(f'{name}: {len(S)} pairs, on unused prefixes {len(d)}; so foreign or wrong about {len(d)*1.73/max(len(S)-len(d),1):.2%} of what we keep'); return d
show('sites of other countries',[r for r in R if land(r[1])]); G=[r for r in R if not land(r[1]) and r[1] not in F]; d=show('sites we keep',G); show('.ca',[r for r in G if r[1].endswith('.ca')]); show('.com',[r for r in G if r[1].endswith('.com')]); show('one or few numbers on the page',[r for r in G if r[2]<=3]); show('at most 12',[r for r in G if r[2]<=12])
print(collections.Counter(r[0][:3] for r in d).most_common(25)); print(*[(r[0][:6],r[1][:34],r[2],(r[4] or '')[:44]) for r in d[:60]],sep='\n')
