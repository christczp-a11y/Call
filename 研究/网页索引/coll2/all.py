import sys,json,re,collections,time; sys.path[:0]=['idx','coll2']; from zip import pages
from multiprocessing.pool import ThreadPool
KEY={'metcredit':['com,metcredit)/who-called-me-from/','com,agencerecouvrement)/qui-appelle/'],'pra':['com,portfoliorecovery)/prapay/phone/','ca,portfoliorecovery)/','ca,pragroup)/','com,portfoliorecovery)/prapay/telefono'],'midland':['com,midlandcredit)/phone-number/','com,midlandcredit)/es/phone-number/']}
C=[x['id'][8:] for x in json.load(open('coll2/collinfo.json'))][:22]
def one(a):
    who,k,c=a
    try: return who,k,c,pages(c,k)
    except Exception as e: return who,k,c,str(e)[:80]
J=[(w,k,c) for w,K in KEY.items() for k in K for c in C]; t0=time.time(); R=collections.defaultdict(dict); bad=[]
with ThreadPool(4) as p:
    for who,k,c,r in p.imap_unordered(one,J):
        if isinstance(r,str): bad.append((who,k,c,r)); continue
        for u,s,t in r:
            m=re.search(r'(?:from|appelle|phone|phone-number|telefono)/1?-?\(?(\d{3})\)?-?(\d{3})-?(\d{4})\b',u)
            if m:
                n=''.join(m.groups()); v=R[who].setdefault(n,[u,t,set()]); v[2].add((c,s)); 
                if t>v[1]: v[0],v[1]=u,t
print(round(time.time()-t0),'s',len(J),'questions; failed',len(bad),bad[:3])
for w,v in R.items(): print(w,len(v),'numbers; seen in the newest month',sum(any(c==C[0] for c,s in x[2]) for x in v.values()),'; area codes',collections.Counter(n[:3] for n in v).most_common(12))
json.dump({w:{n:[x[0],x[1],sorted(x[2])] for n,x in v.items()} for w,v in R.items()},open('coll2/found.json','w'))
