# The owner that the phone's reader takes from the stored answers, next to the true one.
import sys,os,re,glob,collections
os.chdir(os.environ['DATA']+'/eng'); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import look
S=look.S; D=lambda s:re.sub(r'\D','',s); web={}; first={}; pr={}
for l in open(S+'web_truth.tsv'):
    f=l.rstrip('\n').split('\t'); web[f[0]]=f[1:]
for f in glob.glob(S+'trace/out_*.tsv'):
    for l in open(f):
        p=l.rstrip('\n').split('\t')
        if len(D(p[0]))==10: first[D(p[0])]=p[1:]
for l in open(S+'probe_list.tsv'):
    f=l.rstrip('\n').split('\t'); pr[f[1]]=(f[0],f[2])
rows=[l.rstrip('\n').split('\t') for l in open('../swiftweb/names.tsv')]; bad=[r for r in rows if len(r)<6]; rows=[r for r in rows if len(r)>5]; print('unreadable',bad)
def g(n):
    k=look.grp.get(n) or (pr[n][0] if n in pr else '?'); return k if k[0]!='A' else 'A spam'
def tr(n): return ' | '.join(web[n]) if n in web else first[n][2] if n in first and first[n][0]=='yes' else pr[n][1] if n in pr else '-'
T=collections.defaultdict(collections.Counter)
for r in rows: T[g(r[0])]['n']+=1; T[g(r[0])]['owner']+=r[2]!='-'; T[g(r[0])]['reported']+=r[5]!='-'
for k in T: print(k,dict(T[k]))
want=sys.argv[1:]
for r in sorted(rows,key=lambda r:g(r[0])):
    if want and not any(g(r[0]).startswith(w) for w in want): continue
    if r[2]!='-' or r[5]!='-' and 'spam' not in g(r[0]): print(g(r[0])[:9],r[0],'|',r[1],'|',r[2],r[3],r[4],'| rep',r[5],'  <<',tr(r[0])[:75])
