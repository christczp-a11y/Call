# How telling is a neighbour in the same hundred that belongs to a known call centre, now that the known ones are five times as many?
import sys,json,collections; sys.path[:0]=['.']; from mold import *; import centres,duckdb
from centres import group,rows
c=duckdb.connect('num.db',read_only=True); b7={k:(ty,co) for k,ty,co in c.execute("select k,ty,co from b8 where ctry='CA'").fetchall()}
F=json.load(open('coll2/found.json')); O=json.load(open('coll2/more.json')); met=set(F['metcredit']); aff=set(O['ca,affinitycredit)/who-called']); oth=set(O['ca,collectionagencies)/who-called-me-from/'])-met-aff
old=set(rows()); g=lambda n: group(*b7[n[:7]]) if n[:7] in b7 else None
def near(N,strict=True): return {n[:8] for n in N if g(n) and (g(n) not in 'LM' or not strict)}
A0=near(old); A1=near(old|met|aff); print('numbers',len(old),len(met),len(aff),'others',len(oth),'| in Canada',sum(n[:7] in b7 for n in met),sum(n[:7] in b7 for n in oth)); print('hundreds before',len(A0),'after',len(A1))
print('line of MetCredit',collections.Counter(g(n) for n in met if g(n)),'| others',collections.Counter(g(n) for n in oth if g(n)))
f=load(c,'CA'); f=f[f.src!='hidden']; SP=pd.Timestamp(SPLIT['CA']); S={'spam, all':f[f.g=='spam'].n,'spam, new':f[(f.g=='spam')&(f.d>=SP)].n}
for s in f[f.g!='spam'].src.unique(): S[s]=f[f.src==s].n
S['other agencies (third-party list)']=[n for n in oth if n[:7] in b7]; mine=old|met|aff
for k,v in S.items():
    v=[n for n in v if n not in mine]; print(f'{k:36}{len(v):7}  in a known hundred before {sum(n[:8] in A0 for n in v)/len(v):.3%}  after {sum(n[:8] in A1 for n in v)/len(v):.3%}')
import random; random.seed(2); M=[n for n in met if n[:7] in b7]; H=collections.defaultdict(list); [H[n[:7]].append(n) for n in M]; print('MetCredit numbers per hundred',collections.Counter(collections.Counter(n[:8] for n in M).values()).most_common(8),'per thousand',collections.Counter(map(len,H.values())).most_common(8))
half=set(random.sample(M,len(M)//2)); rest=[n for n in M if n not in half]; a=near(half); print('half of MetCredit known: the other half in a known hundred',round(sum(n[:8] in a for n in rest)/len(rest),3))
