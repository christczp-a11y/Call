# Compare with the true owners (companies' own sites; the contractors' register) and with what the first study found.
import json,re,glob,collections,sys
sys.path.insert(0,'.'); import look
S=look.S; D=lambda s:re.sub(r'\D','',s)
web={}
for l in open(S+'web_truth.tsv'):
    f=l.rstrip('\n').split('\t'); web[f[0]]=f[1:]
first={}
for f in glob.glob(S+'trace/out_*.tsv'):
    for l in open(f):
        p=l.rstrip('\n').split('\t')
        if len(D(p[0]))==10: first[D(p[0])]=p[1:]
rows={json.loads(l)['n']:json.loads(l) for l in open('par1.jsonl')}
def comp(n):
    a=web.get(n) or first.get(n) or []; return ' | '.join(a)[:150]
for g in 'BD':
    print('-----',g)
    for n,k in look.grp.items():
        if k!=g: continue
        h=look.hits(n,rows[n]['t']) or []
        print(n,'TRUE:',comp(n)[:110],'\n      GOT:',' ; '.join(f'{a} «{b.strip()[:60]}»' for a,b,_,_ in h[:3]) or '—')
