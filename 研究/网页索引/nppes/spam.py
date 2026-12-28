import sys; sys.path[:0]=['.']; from mold import *; import duckdb,numpy as np
D=duckdb.connect().execute("select * from 'nppes/all.parquet'").df(); c=duckdb.connect('num.db',read_only=True)
f=load(c,'US'); f=f[f.src!='hidden']; SP=pd.Timestamp(SPLIT['US']); v=f.n.astype('int64').values
med=np.load('nppes/med.npy'); shops=np.load('atp/us.npy'); S={'health lines not on the map':med[~np.isin(med,D[D.on].n.values)],'chain shops':shops}
G={'spam, before the split':((f.g=='spam')&(f.d<SP)).values,'spam, new':((f.g=='spam')&(f.d>=SP)).values}; 
for s in f[f.g!='spam'].src.unique(): G[f'{s} ({f[f.src==s].g.iloc[0]})']=(f.src==s).values
import struct
exec(open('nppes/test.py').read().split("def load(path):")[0].split(';')[-1]) if False else None
code=open('nppes/test.py').read(); code='def readnum(path):'+code.split('def load(path):')[1].split('U=np.sort')[0]; exec(code); U=np.sort(readnum('pack/us.bin')); has=lambda A,x: A[np.searchsorted(A,x).clip(max=len(A)-1)]==x
S={k:np.sort(a) for k,a in S.items()}; print('%-34s %8s %7s'%('group','numbers','map %'),*S,sep=' | ')
for k,i in G.items(): x=v[i]; print('%-34s %8d %7.2f'%(k,len(x),100*has(U,x).mean()),*('%6.3f'%(100*has(a,x).mean()) for a in S.values()),sep=' | ')
print({k:len(a) for k,a in S.items()})
