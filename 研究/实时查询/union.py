# The same numbers asked of Apple's map and of the web search: who finds more?
import json,re,sys,collections
sys.path.insert(0,'.'); import look
A={}
for l in open('../maps1.log',errors='replace'):
    m=re.search(r'ROW (\S+) (\d{10}) (yes|no) (\S+) (\d+) ([\d.]+)',l)
    if m: A[m[2]]=(m[1],m[3]=='yes',m[4],float(m[6]))
NUM=re.compile(r'(?i)trustornah|whocallingyou|phoneya|callersmart|canadial|fullreveal|robokiller')
truth={}
for l in open('../probe_list.tsv'):
    f=l.rstrip('\n').split('\t'); truth[f[1]]=f[2]
T=collections.defaultdict(collections.Counter); ms=[]
show=len(sys.argv)>1
for l in open('par2.jsonl'):
    d=json.loads(l); n=d['n']; hs=look.hits(n,d['t']) or []; own=[h for h in hs if not NUM.search(h[0])]; lists=len(hs)-len(own); g=A[n][0]; ms.append(d['ms'])
    T[g]['n']+=1; T[g]['apple']+=A[n][1]; T[g]['web']+=bool(own); T[g]['either']+=A[n][1] or bool(own); T[g]['apple only']+=A[n][1] and not own; T[g]['web only']+=bool(own) and not A[n][1]; T[g]['on number lists']+=lists>0
    if show and g==sys.argv[1]: print(n,'apple' if A[n][1] else '-','|',truth[n][:60],'|',' ; '.join(f'{a} «{b.strip()[:55]}»' for a,b,_,_ in own[:3]) or '—')
for g in T: print(g,dict(T[g]))
ms.sort(); print('median',ms[len(ms)//2],'90%',ms[int(len(ms)*.9)],'max',ms[-1])
