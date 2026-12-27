# Numbers that have never been asked and whose owner is known: how often is the name right? Stops at the first refusal.
import json,sys,random,re,time; sys.path.insert(0,'.'); import mcp,par
asked={json.loads(l)['n'] for f in ('par1.jsonl','par2.jsonl') for l in open(f)}
rows=[l.rstrip('\n').split('\t') for l in open('../probe_list.tsv')]; random.seed(7)
new=[r for r in rows if r[1] not in asked and r[0] in('map','web','contractor')]; import collections; print(collections.Counter(r[0] for r in new))
pick=[]
for g,k in (('map',16),('web',12),('contractor',8)): x=[r for r in new if r[0]==g]; pick+=random.sample(x,min(k,len(x)))
out=open('par3.jsonl','a')
for g,n,name in pick:
    st,ms,t,o=par.ask(None,n)
    if st!=200 or not t: print('refused',st,json.dumps(o)[:200]); break
    out.write(json.dumps({'n':n,'ms':ms,'t':t})+'\n'); time.sleep(1.2)
out.close()
