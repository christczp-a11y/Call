# Which sites are number farms? They fill page titles with lists of phone numbers, to be found by people who look a number up. What they print belongs to somebody else.
#   Sign 1: a page title with three or more different phone numbers of ten digits.
#   Sign 2: two or more titles that promise to tell who calls from a number, each with another ten-digit number (or one such title on a site that prints several numbers and has none of its own).
#   Sign 3 (handed on, at most four rounds): a site of which we saw only single mentions, most of them farm numbers: printed by two or more known farms, and by more farms than other sites (a well-known hotline is not one).
import duckdb,re,collections,sys,time; t0=time.time()
NUM=re.compile(r'(?<![\d.])(?:\+?1[ .-]?)?\(?([2-9]\d\d)\)?[ .-]{0,2}([2-9]\d\d)[ .-]?(\d{4})(?!\d)')
LOOK=re.compile(r"caller|who(?:'s| is| has|se)?[ -](?:called|calling|number|phone)|look[ -]?up|number (?:info|report|search|detail|registr|record|profile|check|insight)|phone (?:identity|record|report)|spam|scam|reverse|identifier|registry|verif|investigat|unknown number|contact (?:record|registry|info)|customer (?:service|line|support)|assistance|helpline|hotline",re.I)
def farms(c,a='a',p='p',show=True):
    X=lambda s:c.execute(s).fetchall(); T=collections.defaultdict(lambda:[set(),0,set()])
    for h,t in X(f"select distinct h,t from {a} where regexp_matches(t,'[2-9]\\d\\d[ ).-]{{0,3}}[2-9]\\d\\d[ .-]?\\d{{4}}')"):
        n={''.join(m) for m in NUM.findall(t)}
        if n: v=T[h]; v[0]|=n; v[1]=max(v[1],len(n)); v[2]|=n if LOOK.search(t) and len(n)==1 else set()
    k={h:(n,mx) for h,n,mx in X(f'select h,count(*),max(pages) from {p} group by 1')}
    one={h for h,v in T.items() if v[1]>=3}; two={h for h,v in T.items() if len(v[2])>=3 or v[2] and k.get(h,(0,9))[0]>=4 and k[h][1]<=2}; F=one|two; seq=[len(one),len(two),len(F)]
    c.execute('create or replace temp table fh(h varchar)'); c.executemany('insert into fh values(?)',[(h,) for h in F]) if F else None
    for _ in range(4):
        c.execute(f"create or replace temp table fn as select n,count(*) filter(where h in (select h from fh)) k,count(*) alls from {p} group by 1 having k>=2 and k*2>alls")
        new=X(f"select h from (select p.h,count(*) k,count(fn.k) bad,max(p.pages) mx from {p} p left join fn using(n) group by 1) where bad>=2 and bad*2>k and mx<=2 and h not in (select h from fh)")
        if not new: break
        c.executemany('insert into fh values(?)',new); F|={h for h, in new}; seq.append(len(F))
    if show: print('farms: number lists in titles, look-up titles, together, then handed on',seq,round(time.time()-t0,1),'s')
    return F,one,two
if __name__=='__main__':
    c=duckdb.connect('idx/idx.db',read_only=True); c.execute('set threads=2'); F,one,two=farms(c); X=lambda s:c.execute(s).fetchall(); import random; random.seed(3)
    print('lists:',random.sample(sorted(one),min(40,len(one)))); print('look-up:',random.sample(sorted(two-one),min(40,len(two-one)))); print('handed on:',random.sample(sorted(F-one-two),min(40,len(F-one-two))))
    W=[l.rstrip('\n').split('\t') for l in open('soc/in_web.tsv')]; print('numbers in the present book that come from a farm: named',sum(w[2]=='4' and w[3] in F for w in W),'of',sum(w[2]=='4' for w in W),'| only printed',sum(w[2]=='5' and w[3] in F for w in W),'of',sum(w[2]=='5' for w in W))
    print(random.sample([(w[1],w[3],w[0][:6]) for w in W if w[2]=='4' and w[3] in F],50))
