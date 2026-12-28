import sys,re,json; sys.path[:0]=['idx','coll2']; from fetch import find,page,text
from multiprocessing.pool import ThreadPool
C=[x['id'][8:] for x in json.load(open('coll2/collinfo.json'))][:3]
J=[l.split('\t') for l in open('coll2/check.tsv').read().split('\n') if l]
def one(j):
    n,u=j; 
    try: r=find(u,C)
    except Exception as e: return n,u,None,str(e)[:80]
    if not r: return n,u,None,'not in the archive'
    t=text(page(r[1])); i=re.search(n[:3]+r'\D{0,3}'+n[3:6]+r'\D{0,2}'+n[6:],t); k=i.start() if i else 0
    return n,u,r[0][:8],' / '.join(t[max(0,k-420):k+330].split('\n')),' '.join(sorted(set(re.findall(r'\b(?:19|20)\d\d\b',t)))[-6:])
with ThreadPool(6) as p:
    for r in p.imap(one,J): print('###',*r,sep=' | ')
