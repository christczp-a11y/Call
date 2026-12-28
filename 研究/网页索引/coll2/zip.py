# Which pages under one address does a month of the archive hold? Looks into the sorted index files themselves (a binary search with small range requests), not through the busy question service.
import sys,re,gzip,json,time; sys.path.insert(0,'idx'); from remote import get,ROOT
def size(u): h=get(['-I',u]).decode(); return int(re.findall(r'(?i)content-length:\s*(\d+)',h)[-1])
def rng(u,a,b): return get(['-r',f'{a}-{b}',u])
def blocks(crawl,key):      # the index blocks whose lines may start with `key`
    u=f'{ROOT}cc-index/collections/CC-MAIN-{crawl}/indexes/cluster.idx'; n=size(u); lo,hi=0,n; k=key.encode()
    while hi-lo>200000:
        m=(lo+hi)//2; t=rng(u,m,min(n-1,m+4000)); L=t.split(b'\n'); l=L[1]
        if l<k: lo=m
        else: hi=m
    t=rng(u,max(0,lo-4000),min(n-1,hi+400000)); L=[l for l in t.split(b'\n')[1:-1]]; out=[]; prev=None
    for l in L:
        s=l.split(b'\t')[0]
        if s<k: prev=l; continue
        if prev is not None: out.append(prev); prev=None
        if s[:len(k)]>k: break
        out.append(l)
    return out
def pages(crawl,key):
    R=[]
    for l in blocks(crawl,key):
        a=l.decode().split('\t'); d=rng(f'{ROOT}cc-index/collections/CC-MAIN-{crawl}/indexes/{a[1]}',int(a[2]),int(a[2])+int(a[3])-1)
        for x in gzip.decompress(d).decode('utf8','replace').split('\n'):
            if x.startswith(key): s,t,j=x.split(' ',2); j=json.loads(j); R.append((j['url'],j.get('status'),t))
    return R
if __name__=='__main__':
    t0=time.time(); r=pages(sys.argv[1],sys.argv[2]); print(len(r),'pages',round(time.time()-t0,1),'s'); print(r[:3])
