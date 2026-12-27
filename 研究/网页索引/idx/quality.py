# How often is the name a website gives itself the same as the name the open map gives the number? By how many numbers the site prints and how the page looks.
import duckdb,sys,collections; sys.path.insert(0,'soc'); from lent import *
def cover(label,name):
    l=fold(label); w=words(name)
    if not l or not w: return 0
    best=[0.]*(len(l)+1)
    for x in w:
        nx=best[:]
        for i in range(len(l)):
            nx[i+1]=max(nx[i+1],nx[i]); k=0
            while k<len(x) and i+k<len(l) and x[k]==l[i+k]: k+=1; nx[i+k]=max(nx[i+k],best[i]+(.8 if k==1 and len(x)>2 else k))
        best=nx
    return best[-1]/len(l)
def same(a,b):
    x,y=telling(a),telling(b); few,many=(x,y) if len(x)<=len(y) else (y,x); return bool(few) and few<=many and any(len(w)>2 for w in few)
if __name__=='__main__':
    c=duckdb.connect('idx/idx.db',read_only=True); c.execute("create temp table m as select n,nm from read_csv(['soc/in_ca.tsv','soc/in_tf.tsv'],delim='\t',header=false,quote='',escape='',columns={'n':'varchar','nm':'varchar','k':'int','h':'varchar','p':'int'}) where k<2")
    R=c.execute("select p.n,p.h,hs.k,p.c,p.wh,p.p,s.nm,s.fl,m.nm,s.site from p join m using(n) join hs using(h) join s using(h) order by hash(p.n||p.h) limit 40000").fetchall()
    T=collections.defaultdict(lambda:[0,0,0]); ex=[]
    for n,h,k,cc,wh,p,nm,fl,mn,site in R:
        lab=re.sub(r'\W','',site.split('.')[0]); ok=(bool(nm) and same(nm,mn)) or cover(lab,mn)>=.5
        kb='1' if k==1 else '2-3' if k<4 else '4-10' if k<11 else '11+'; pg='contact/front' if wh or p==0 else 'other page'; cb='<=4' if cc<=4 else '>4'
        for key in (('flag',fl),('named' if nm else 'no name',kb,'numbers on the page '+cb,pg)):
            if key[0]!='flag' and fl!='-': continue
            z=T[key]; z[0]+=1; z[1]+=ok; z[2]+=0
        if fl=='-' and nm and not ok and len(ex)<400: ex.append((nm,h,mn,k,cc))
    print(len(R),'pairs on the map as well')
    for k,v in sorted(T.items(),key=lambda x:-x[1][0]): print(f"{v[0]:6} {v[1]/v[0]:.0%}",k)
    import random; random.seed(2); [print('  ',e) for e in random.sample(ex,24)]
