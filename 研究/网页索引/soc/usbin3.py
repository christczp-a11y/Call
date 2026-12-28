# American numbers of businesses: the open map, the chains' own store finders, the health lines. No names. And the health lines once more by themselves, for the words on the card.
import sys,time,struct; sys.path[:0]=['.']; import numpy as np; from book import numbers,Numbers; t=time.time()
code=open('nppes/test.py').read(); exec('def readnum(path):'+code.split('def load(path):')[1].split('U=np.sort')[0])
U=readnum('pack2/us.bin'); shops=np.load('atp/us.npy'); med=np.load('nppes/med.npy'); ok=np.isin(shops//10**7,np.unique(U//10**7)); print('map',len(U),'| chain shops not on it',int((~np.isin(shops,U)).sum()),'| health lines not on it',int((~np.isin(med,U)).sum()),'| shops in unknown area codes',int((~ok).sum()))
med=med[np.isin(med//10**7,np.unique(U//10**7))]; A=np.unique(np.r_[U,shops[ok],med]); numbers(A.tolist(),'pack3/us.bin'); numbers(med.tolist(),'pack3/med.bin')
for p,X in (('pack3/us.bin',A),('pack3/med.bin',med)):
    assert (np.sort(readnum(p))==X).all(); N=Numbers(p); r=np.random.default_rng(1); assert all(n in N for n in r.choice(X,300)); z=r.integers(2*10**9,10**10,3000); i=np.searchsorted(X,z).clip(max=len(X)-1); assert not any(int(n) in N for n in z[X[i]!=z]); print(p,len(X))
print(round(time.time()-t,1),'s')
