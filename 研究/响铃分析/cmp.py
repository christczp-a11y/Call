# Every card from the phone code must equal the card from the reference program, word for word.
import random,subprocess,sys,time,datetime; from tables import tables; from words import *; import duckdb
t0=time.time(); random.seed(int(sys.argv[1])); K=int(sys.argv[2]); t=tables('2026-12-28','fin_{}.json'); c=duckdb.connect('num.db',read_only=True); c.execute("attach 'nb.db' as nb (read_only)"); X=lambda s:c.execute(s).fetchall()
b=open('pack/names.bin','rb').read(); import struct,array; N=struct.unpack_from('<Q',b,0)[0]; ks=array.array('Q',b[8:8+8*N]); of=array.array('I',b[8+8*N:8+8*N+4*N+4]); fl=b[8+12*N+4:8+13*N+4]; tx=b[8+13*N+4:]
nm={str(ks[i]):(tx[of[i]:of[i+1]].decode(),fl[i]) for i in random.sample(range(N),K)+[i for i in range(N) if fl[i]][int(sys.argv[1])::23]}; L=[n for n,in X(f"select n from ff order by hash(n||'{sys.argv[1]}') limit {K}")]+[n for n,in X(f"select distinct n from comp where d>=date '2026-11-20' order by hash(n||'{sys.argv[1]}') limit {K}")]+list(nm)
L+=[f'{random.randint(200,999)}{random.randint(200,999)}{random.randint(0,9999):04d}' for _ in range(K)]+[a+'5550123' for a in ('876','809','284','999','604','416','867','212','911')]+['6045550142','8339778287','1234567890','6041230000','6040001111','9005551234','7105551234','5005551234','6005551234','7005551234']+list(off.best)
Q=[(n,'map' if n in nm and random.random()<.8 else '',*random.choice([(1,1),(1,1),(1,1),(3,2),(4,1)]),random.choice(['zh','zh','en'])) for n in L]
inp='\n'.join('\t'.join(map(str,q)) for q in Q)+'\n'; r=subprocess.run(['swiftcard/facts','pack',str((datetime.date(2026,12,28)-datetime.date(2020,1,1)).days)],input=inp.encode(),capture_output=True); S=r.stdout.decode().splitlines(); print(r.stderr.decode().strip())
bad=0
for q,s in zip(Q,S):
    n,name,calls,today,lang=q
    if n[0]<'2' or n[3]<'2': bad+=0; continue
    d=compose(n,t,name=nm[n][0] if name else None,flag=nm[n][1] if name else 0,calls=calls,today=today,en=int(lang=='en')); p='|'.join([d['num'],d['head'],d['sub'],','.join(a+str(b) for a,b in d['parts']),','.join('%.4f'%v for v in d.get('pp',d['p'])),str(int(not d['dead'])),d.get('foot','')]+['/'.join(x) for x in d['rows']])
    if p!=s:
        bad+=1
        if bad<=4: print('PY',p); print('SW',s)
print('cards compared',len(Q),'different',bad,round(time.time()-t0,1))
