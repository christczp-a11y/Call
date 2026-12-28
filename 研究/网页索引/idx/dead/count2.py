# How many Canadian-looking numbers are foreign or no phone numbers at all: counted on prefixes that are not in use, area code by area code.
import duckdb,glob,collections,re,sys; used=set(open('prefixes.txt').read().split()); TF={'800','833','844','855','866','877','888'}; live=collections.Counter(u[:3] for u in used); src=open('prep3.py').read(); CC=re.search(r'CC="\'(.*)\'"',src)[1]; F=set(open('farms.txt').read().split())
def read(folder):
    c=duckdb.connect(); D=glob.glob(folder+'/*.tsv.gz')
    c.execute(f"create table a as select * from read_csv({D},delim='\t',header=false,quote='',escape='',columns={{'n':'varchar','h':'varchar','c':'int','p':'int','f':'int','pages':'int','t':'varchar'}},ignore_errors=true)")
    return [r for r in c.execute("select n,h,min(c),sum(pages),bit_or(f&14)|bit_and(f&1),any_value(t) from a where c<=40 group by 1,2").fetchall() if r[0][:3] not in TF and r[0][:3] not in ('600','622') and r[0][3:6]!='555' and r[1] not in F and not re.search(CC,r[1].rsplit('.',1)[-1])]
def show(name,S):
    d=[r for r in S if r[0][:6] not in used]; a=collections.Counter(r[0][:3] for r in d); est=sum(k*live[x]/max(792-live[x],1) for x,k in a.items()); keep=len(S)-len(d); print(f'{name:34} kept {keep:6}, on unused prefixes {len(d):4}, so foreign among the kept about {est:5.0f} = {est/max(keep,1):.2%}'); return d
if __name__=='__main__':
    for folder in sys.argv[1:]:
        G=read(folder); print('==',folder); d=show('all sites we keep',G); show('.ca',[r for r in G if r[1].endswith('.ca')]); X=[r for r in G if not r[1].endswith('.ca')]; show('others',X); show('others, with the 1 in front',[r for r in X if r[4]&8]); show('others, without it',[r for r in X if not r[4]&8]); show('others, 1-3 numbers on the page',[r for r in X if r[2]<=3])
        print(collections.Counter(r[0][:3] for r in d).most_common(14)); print(*[(r[0][:3]+' '+r[0][3:6],r[1][:34],r[2],r[4],(r[5] or '')[:44]) for r in d[:45]],sep='\n')
