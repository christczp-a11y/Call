# Does it help to leave out the sites that write about nuisance calls? Those sites are found with complaints from before July; tested on numbers first complained about since then.
import sys,re,math,collections; sys.path[:0]=['idx','soc']; sys.argv=['x']; import duckdb; from lent import lent,HELP,telling; from tidy import BAD; from blamers import blamers
src=open('idx/webnames3.py').read(); FREE=re.compile(re.search(r"FREE=re\.compile\(r'(.*)'\)\n",src)[1]); i=duckdb.connect('idx/idx3.db',read_only=True); i.execute("attach 'num.db' as d (read_only)")
B=blamers(i,'2026-07-01',2,.1); K={h:(k,b) for h,k,b,_,_ in B}
rules={'as now':lambda h:False}
for least,share,few in ((3,.2,5),(3,.1,5),(2,.2,5),(2,.33,3),(2,.1,5)): rules[f'>={least} and >={share:.0%} of >={few}']=lambda h,l=least,s=share,f=few: h in K and K[h][1]>=l and K[h][1]>=s*K[h][0] and K[h][0]>=f
W={r:set() for r in rules}; hit={r:set() for r in rules}
for n,h,nm,fl in i.execute("select p.n,p.h,s.nm,s.fl from p join s using(h) where p.c<=12").fetchall():
    if fl in 'nc' or FREE.search(h) or BAD.search(h.replace('.',' ')) or nm and BAD.search(nm): continue
    if nm and (lent(nm,h) is False or HELP.search(nm) and not any(len(x)>3 and x in h.replace('-','') for x in telling(nm))): continue
    for r,f in rules.items():
        if f(h): hit[r].add(h)
        else: W[r].add(n)
c=duckdb.connect('num.db',read_only=True); X=lambda s:[n for n, in c.execute(s).fetchall()]; Q={}
for seg in ('CA','TF'):
    Q[seg,'complained']=X(f"select distinct n from ff where seg='{seg}' and g='spam' and d>=date '2026-07-01'"); Q[seg,'map']=X(f"select distinct n from ff where seg='{seg}' and g='biz'")
    for a, in c.execute(f"select distinct src from fo where seg='{seg}' order by 1").fetchall(): Q[seg,a]=X(f"select distinct n from fo where seg='{seg}' and src='{a}'")
for r in rules:
    f=lambda k:(sum(n in W[r] for n in Q[k])+.5)/(len(Q[k])+1); print(f'{r:28} sites left out {len(hit[r]):5}',*(f'{s} {a} {f((s,a)):.2%}' for s,a in Q),'| shops:complained CA %.0f TF %.0f'%(f(('CA','map'))/f(('CA','complained')),f(('TF','map'))/f(('TF','complained'))),sep='  ')
