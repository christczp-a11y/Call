# What would the American health register add to the list of business numbers, and how many complained-about numbers would it cover?
import sys; sys.path[:0]=['.']; import numpy as np,struct,array,time,duckdb,collections; t0=time.time()
def load(path):
    b=open(path,'rb').read(); m,n,p,t=struct.unpack_from('<4sIII',b); pre=np.frombuffer(b,'<u4',p,16).astype(np.int64); st=np.frombuffer(b,'<u4',p+1,16+4*p).astype(np.int64); a=np.frombuffer(b,np.uint8,t,20+8*p)
    if not (a==255).any(): step=a.astype(np.int64)+1; owner=np.repeat(np.arange(p),np.diff(st)); c=np.cumsum(step); base=np.concatenate([[0],c])[st[:-1]]; return pre[owner]*10000+c-base[owner]-1
    out=np.empty(n,np.int64); k=0; B=a.tobytes()
    for i in range(p):
        j,e,v=st[i],st[i+1],-1; q=int(pre[i])*10000
        while j<e:
            s=B[j]
            if s<255: v+=s+1; j+=1
            else: v+=B[j+1]+256*B[j+2]+1; j+=3
            out[k]=q+v; k+=1
    return out[:k]
U=np.sort(load('pack/us.bin')); print('on the map',len(U),round(time.time()-t0,1),'s')
c=duckdb.connect(); c.execute('set threads=2'); D=c.execute("select n::bigint n,bool_or(k='P') pr,max(e) e,count(*) k,max(substr(d,7,4)) y from read_csv('nppes/phones.tsv',delim='\t',header=false,quote='',columns={'e':'varchar','n':'varchar','k':'varchar','st':'varchar','co':'varchar','d':'varchar'}) group by 1").df(); N=D.n.values; print('health register',len(N),'numbers',round(time.time()-t0,1),'s')
i=np.searchsorted(U,N).clip(max=len(U)-1); on=U[i]==N; print('already on the map',round(on.mean(),3),'new',(~on).sum(),'| practice phones',round(on[D.pr].mean(),3),'new',(~on&D.pr).sum(),'| organisations',round(on[(D.e=='2')].mean(),3),'new',(~on&(D.e=='2')).sum())
for y in ('2005','2010','2015','2020','2023','2025'): a=(D.y>=y).values; print('   updated since',y,a.sum(),'new',(a&~on).sum(),end=';'); 
print(); d=duckdb.connect('num.db',read_only=True); print([t for t, in d.execute('show tables').fetchall()])
np.save('nppes/new.npy',N[~on]); D.assign(on=on).to_parquet('nppes/all.parquet')
