# As exam2.py, but with the numbers our rules would let through if no map and no list existed: no sites about numbers, no small ads, no free hosting, no hacked pages.
import sys,re,math,collections; sys.path[:0]=['idx','soc']; sys.argv=['x']
import duckdb; from lent import lent,HELP,telling; from tidy import BAD
src=open('idx/webnames.py').read(); FREE=re.compile(re.search(r"FREE=re\.compile\(r'(.*)'\)\n",src)[1])
i=duckdb.connect('idx/idx.db',read_only=True); W=set()
for n,h,nm,fl in i.execute("select p.n,p.h,s.nm,s.fl from p join s using(h) where p.c<=12").fetchall():
    if fl in 'nc' or FREE.search(h) or BAD.search(h.replace('.',' ')) or nm and BAD.search(nm): continue
    if nm and (lent(nm,h) is False or HELP.search(nm) and not any(len(x)>3 and x in h.replace('-','') for x in telling(nm))): continue
    W.add(n)
c=duckdb.connect('num.db',read_only=True); X=lambda s:[n for n, in c.execute(s).fetchall()]
def rate(name,ns): k=sum(n in W for n in ns); print(f'{name:28}{len(ns):7}{k:6}  {k/len(ns):.2%}'); return (k+.5)/(len(ns)+1)
print('numbers let through',len(W))
for seg,froms in (('CA',('2026-07-01',)),('TF',('2026-07-01',))):
    s=rate(f'{seg} complained',X(f"select distinct n from ff where seg='{seg}' and g='spam' and d>=date '{froms[0]}'")); first=rate(f'{seg} complained once only',X(f"select n from ff where seg='{seg}' and g='spam' and d>=date '{froms[0]}' and own=0 group by 1"))
    for a, in c.execute(f"select distinct src from fo where seg='{seg}' order by 1").fetchall(): h=rate(f'{seg} honest {a}',X(f"select distinct n from fo where seg='{seg}' and src='{a}'")); print(f'     honest : complained {h/s:.0f} : 1   log {math.log(h/s):.1f}')
    m=rate(f'{seg} on the map',X(f"select distinct n from ff where seg='{seg}' and g='biz'")); print(f'     map : complained {m/s:.0f} : 1   log {math.log(m/s):.1f}')
