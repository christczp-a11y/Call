# Name of every site in the index: the titles of its shortest addresses go through the app's own rules (sitename).
import duckdb,os,subprocess,time,sys; DB=sys.argv[1]; TSV=DB.replace('.db','.sites.tsv'); t0=time.time(); c=duckdb.connect(DB); c.execute("set threads=3")
rows=c.execute("select h,list(t order by p,c)[1:6] from (select h,t,min(p) p,min(c) c from a where h in (select h from p) and length(trim(t))>0 group by 1,2) group by 1").fetchall()
data='\n'.join(h+'\t'+'\x01'.join(x.replace('\t',' ').replace('\x01',' ') for x in t) for h,t in rows).encode()
out=subprocess.run(['idx/sitename/target/release/sitename',os.environ['REPO']+'/测试应用/Facts/WebTrace.swift'],input=data,capture_output=True,check=True).stdout; open(TSV,'wb').write(out)
c.execute(f"create or replace table s as select * from read_csv('{TSV}',delim='\t',header=false,quote='',escape='',columns={{'h':'varchar','nm':'varchar','fl':'varchar','site':'varchar'}})")
print(len(rows),'sites',c.execute("select fl,count(*),count(*) filter(where nm<>'') from s group by 1 order by 2 desc").fetchall(),round(time.time()-t0,1),'s')
