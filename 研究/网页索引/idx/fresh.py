# How much of the open web's numbers does the phone know already? Pages read AFTER the book was built are the exam: of the Canadian and toll-free numbers on them, how many does names.bin know?
import duckdb,glob,os,sys,collections,re; sys.path.insert(0,'.'); from book import Book
built=os.path.getmtime('idx/idx.db') if len(sys.argv)<2 else float(sys.argv[1]); new=[f for f in glob.glob('idx/run/*.tsv.gz') if os.path.getmtime(f)>built+30]; B=Book('pack/names.bin'); print('packs read since',len(new))
c=duckdb.connect(); old=duckdb.connect('idx/idx.db',read_only=True); CC=re.search(r'CC="(.*)"',open('idx/prep.py').read())[1]
R=c.execute(f"select n,h,min(c) c,sum(pages) pg from read_csv({new!r},delim='\t',header=false,quote='',escape='',columns={{'n':'varchar','h':'varchar','c':'int','p':'int','f':'int','pages':'int','t':'varchar'}},ignore_errors=true) where c<=12 and not regexp_matches(regexp_extract(h,'[^.]+$'),{CC}) group by 1,2").fetchall()
hs={h for h, in old.execute("select h from hs").fetchall()}; TF=('800','888','877','866','855','844','833')
for name,f in (('all numbers on them',lambda r:True),('on websites never met before',lambda r:r[1] not in hs)):
    for seg in ('Canada','toll-free'):
        q={r[0] for r in R if f(r) and (r[0][:3] in TF)==(seg=='toll-free')}; k=collections.Counter((lambda e:'-' if e is None else {0:'map',1:'map',2:'list',3:'list',4:'our index, owner',5:'our index, page'}[e[1]])(B.get(n)) for n in q); t=sum(k.values()); print(f'{name:30} {seg:10} {t:7}  known {1-k["-"]/t:.1%} ',{a:f'{b/t:.1%}' for a,b in k.most_common()})
