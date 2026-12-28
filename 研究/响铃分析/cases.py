# Expected cards for the self-check inside the app: language, calls, today, notification text, then what the reference program makes of it.
import random,sys,datetime,duckdb; from tables import tables; from words import *; import other as oth
random.seed(5); K=int(sys.argv[1]); t=tables('2026-12-28','fin_{}.json'); now=datetime.datetime(2026,12,28,18,5,tzinfo=datetime.timezone.utc)
from book import Book,Numbers; book=Book('pack/names.bin'); t['map']=Numbers('pack/us.bin'); t['med']=Numbers('pack/med.bin'); ks=book.numbers(); N=book.n; fl=[x&7 for x in book.flag]; HOME=({'BC'},{'ON','QC'})      # Chinese cards as in Vancouver, English ones as in Toronto
usmap=lambda k:[r[0] for r in duckdb.sql(f"select n from 'soc/all_flags.parquet' where regexp_matches(n,'^[2-9][0-9]{{2}}[2-9][0-9]{{6}}$') order by hash(n||'u') limit {k}").fetchall()]
c=duckdb.connect('num.db',read_only=True); L=[n for n,in c.execute(f"select n from ff order by hash(n||'c') limit {K}").fetchall()]+[ks[random.randrange(N)] for _ in range(K//2)]+[ks[i] for k in range(1,6) for i in (lambda z:random.sample(z,min(len(z),K//8)))([i for i in range(N) if fl[i]==k])]+usmap(K//3)+[str(n) for n in __import__('numpy').random.default_rng(3).choice(__import__('numpy').load('nppes/med.npy'),K//6,replace=False)]
L+=[f'{random.randint(200,999)}{random.randint(200,999)}{random.randint(0,9999):04d}' for _ in range(K//3)]+[a+'5550123' for a in ('876','809','284','999','604','416','867','212','911','900','710','500','600','700')]+['6045550142','8339778287','2178637204','2367090043','6046810137']+list(off.best)+[k+f'{random.randint(0,99):02d}' for k in sorted(t['centre']['near'])]; KINDS=['Telemarketer','Survey','Non-profit','Political','Debt Collector','Account Services','Charity']; marked=[f'({n[:3]}) {n[3:6]}-{n[6:]}\\nLikely '+w for i,n in enumerate(L[::9]) for w in (['Spam','Fraud'][i%2],)]+[f'({n[:3]}) {n[3:6]}-{n[6:]}\\n{KINDS[i%7]}' for i,n in enumerate(L[::23])]
F=[random.choice(['+86 138 {0} {1}','+44 20 {0} {1}','+852 {0} {1}','+33 1 {0} {1}','+91 98{0}{1}','+52 55 {0} {1}','011 86 10 {0} {1}','+222 45 {0}','+{0}{1}','+234 80 {0} {1}','+63 9{0}{1}','+7 9{0}{1}5']).format(random.randint(1000,9999),random.randint(1000,9999)) for _ in range(K//2)]
W=['No Caller ID','Unknown','Unknown Caller','Private Number','无主叫号码','未知','Blocked','Mom','张三','','911','*98','+1','1234567','Likely Spam','Mom\\nMissed call','Texas\\nMartindale, TX, United States\\nMissed call']
fmtn=lambda n: random.choice(['({0}) {1}-{2}','({0}) {1}-{2}','+1 ({0}) {1}-{2}','\u202a({0})\u00a0{1}-{2}\u202c','{0}-{1}-{2}']).format(n[:3],n[3:6],n[6:]); Q=[fmtn(n) for n in L]+F+W+marked+[x+'\\nLikely Spam' for x in F[::9]+W[:4]+['VANCOUVER BC']]; random.shuffle(Q); bad=0
with open(sys.argv[2],'w') as f:
    for x in Q:
        if random.random()<.12 and '\\n' not in x: x+='\\n'+random.choice(['Likely Spam','Suspected spam','Vancouver, BC','Missed call','Caller Facts Caller ID: Vancouver General','Truecaller Caller ID: Likely Spam'])
        en=int(random.random()<.3); calls,today=random.choice([(1,1),(1,1),(1,1),(3,2),(4,1)]); k,v,lab,mi=oth.read(x.replace('\\n','\n')); w=f"{k}:{v}|{lab or ''}|{int(mi)}"
        if k=='number':
            if v[0]<'2' or v[3]<'2': continue
            nm,flag,site,page=book.get(v) or (None,0,'',False); d=oth.first(compose(v,t,name=nm,flag=flag,site=site,page=page,home=HOME[en],calls=calls,today=today,en=en),k,lab,en); r=([[('Phone company says' if en else '电话公司标记'),lab,'']] if lab else [])+d['rows']; ps=','.join(a+str(q) for a,q in d['parts']); foot=d.get('foot','')
        else:
            d=oth.other(k,v,lab,now,calls,today,en); r=d['rows'] if d else []; ps=''; foot=d['foot'] if d else ''
        w+='|none' if d is None else '|'+'|'.join([d['head'],d['sub'],d['num'],ps,foot]+['/'.join(q) for q in r]); f.write('\t'.join([str(en),str(calls),str(today),x,w])+'\n')
print(sum(1 for _ in open(sys.argv[2])),'cases')
