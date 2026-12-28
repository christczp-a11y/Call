import sys,re,collections,random; sys.path[:0]=['.','idx','soc','atp']; from chains import rows,key; from quality import same; random.seed(3)
R=rows(); TF={'800','888','877','866','855','844','833'}
for path in ('soc/in_web.tsv','soc/in_web3.tsv'):
    K=collections.Counter(); D=[]
    for l in open(path,encoding='utf8',newline='\n'):
        n,nm,k,h,_=l.rstrip('\n').split('\t')
        if n not in R or not nm: continue
        t,w=R[n]; ok=same(t,nm) or same(nm,t) or key(nm)[:8] in key(t) or key(t)[:8] in key(nm) or key(t)[:8] in key(h); K[n[:3] in TF,ok]+=1
        if not ok: D.append((n[:6],'chain says',t[:40],'| site',nm[:40],h[:34]))
    print(path,{('toll-free' if a else 'Canada'):(K[a,True]+K[a,False],round(K[a,True]/(K[a,True]+K[a,False]),3)) for a in (True,False)})
for x in random.sample(D,min(70,len(D))): print(*x)
