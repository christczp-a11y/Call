# Puts the raw index together: one line per number and site. Keeps sites that belong to North America or to no country, pages with few numbers, and says how much each pair is worth.
import duckdb,glob,time,sys,os; sys.path[:0]=['idx']; from farm import farms
DB=sys.argv[1]; D=[g[:-5]+'.tsv.gz' for d in ('run','fresh2','run2') for g in glob.glob(f'idx/{d}/*.done')]; D=[g for g in D if os.path.exists(g)]      # only finished batches
t0=time.time(); c=duckdb.connect(DB); c.execute("set threads=2"); c.execute("set memory_limit='5GB'")
c.execute(f"create or replace table a as select * from read_csv({D},delim='\t',header=false,quote='',escape='',columns={{'n':'varchar','h':'varchar','c':'int','p':'int','f':'int','pages':'int','t':'varchar'}},ignore_errors=true)")
CC="'^(ac|ad|ae|af|al|am|ao|ar|at|au|az|ba|bd|be|bg|bh|bj|bn|bo|br|bt|bw|by|cd|cg|ch|ci|cl|cm|cn|cr|cu|cy|cz|de|dk|dz|ee|eg|es|et|eu|fi|fr|ga|ge|gh|gr|gt|hk|hn|hr|hu|id|ie|il|in|iq|ir|is|it|jo|jp|ke|kg|kh|kr|kw|kz|la|lb|lk|lt|lu|lv|ma|md|mk|ml|mm|mn|mo|mt|mu|mx|my|mz|ng|ni|nl|no|np|nz|om|pa|pe|ph|pk|pl|ps|pt|py|qa|ro|rs|ru|rw|sa|sd|se|sg|si|sk|sn|su|sv|sy|th|tn|tr|tw|tz|ua|ug|uk|uy|uz|ve|vn|za|zm|zw)$'"
c.execute(f"create or replace table p as select n,h,min(c) c,sum(pages) pages,bit_or(f&6) wh,bit_and(f&1) fax,min(p) p,arg_min(t,c::bigint*70000+p) t from a where c<=40 and not regexp_matches(regexp_extract(h,'[^.]+$'),{CC}) and regexp_matches(h,'\\.[a-z]') group by 1,2")
nf=sum(1 for g in D for _ in open(g[:-7]+'.done')); X=lambda s:c.execute(s).fetchall()
print('files',nf,'pairs',X("select count(*),count(distinct n),count(distinct h) from p"),round(time.time()-t0),'s')
F,_,_=farms(c); c.execute('delete from p where h in (select h from fh)'); open('idx/farms.txt','w').write('\n'.join(sorted(F)))      # number farms print other people's numbers
# sites that print very many different numbers are directories, number sellers or lists
c.execute("create or replace table hs as select h,count(*) k,sum(pages) pg from p group by 1"); print('sites by how many numbers they print',X("select case when k=1 then '1' when k<=3 then '2-3' when k<=10 then '4-10' when k<=50 then '11-50' else '51+' end b,count(*),sum(k) from hs group by 1 order by 2 desc"))
print(X("select h,k from hs order by k desc limit 25"))
