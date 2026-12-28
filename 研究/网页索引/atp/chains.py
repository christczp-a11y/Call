# Names for the numbers that chains print in their own store finders (AllThePlaces, CC0): one line per number for book.py, kind 6 -> see there.
#   A chain's own page (its address holds the brand): "BMO - Yonge & Gerrard"; an independent shop on a maker's list: "Quincaillerie Liege Inc. (PPG Paints)".
import collections,re,sys,unicodedata
CA=set(open('idx/npaca.txt').read().split()); TF={'800','888','877','866','855','844','833'}
key=lambda s: re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower())
def nice(s):
    s=re.sub(r'\s+',' ',s).strip(' -–|,')
    if len(s)>5 and s.upper()==s and re.search('[A-Z]{4}',s): s=re.sub(r"(['’])S\b",r'\1s',s.title()); s=re.sub(r"(?<=\w)(['’])([A-Z])(?=\w)",lambda m:m[1]+m[2],s); s=re.sub(r'\b(Llc|Lp|Llp|Usa|Bc|Ab|Sk|Mb|Qc|Ns|Nb|Pei|Nl|Ii|Iii|Iv|Rbc|Td|Bmo|Cibc|Bmw|Gmc|Ups|Atm|Kfc|Lcbo|Saq)\b',lambda m:m[0].upper(),s)
    return s
def label(name,brand,web):
    n,b=nice(name),nice(brand)
    if not n and not b: return web if '.' in web else ''
    if not n or key(n)==key(b): return b or n
    if not b or key(b) in key(n): return n
    return f'{b} - {n}' if key(b)[:12] in key(web) or key(b).replace('and','') in key(web) else f'{n} ({b})'
def rows(path='atp/na2.tsv'):
    N=collections.defaultdict(collections.Counter)
    for l in open(path,encoding='utf8',newline='\n'):
        a=l.rstrip('\n').split('\t')
        if len(a)!=7 or not re.fullmatch(r'[2-9]\d\d[2-9]\d{6}',a[0]): continue
        n,name,brand,web,cc,st,sp=a; t=label(name,brand,web)
        if t: N[n][(t,nice(brand) or t,web if '.' in web else '')]+=1
    out={}
    for n,c in N.items():
        if len(c)==1: t,b,w=next(iter(c)); out[n]=(t,w); continue
        br=collections.Counter(); [br.update({b:k}) for (t,b,w),k in c.items()]; b,k=br.most_common(1)[0]      # one number for many shops: the brand, when one brand has most of them
        if k*2>=sum(br.values()): w=collections.Counter(); [w.update({w0:k0}) for (t,b0,w0),k0 in c.items() if b0==b]; T={t for (t,b0,_) in c if b0==b}; out[n]=(next(iter(T)) if len(T)==1 else b,w.most_common(1)[0][0])
    return out
if __name__=='__main__':
    sys.path[:0]=['.','idx','soc']; from book import Book; from quality import same,cover; import random; random.seed(2); B=Book('pack2/names.bin'); R=rows(); H=collections.Counter(); D=[]; K=collections.Counter()
    for n,(t,w) in R.items():
        if n[:3] not in CA|TF: continue
        b=B.get(n); r='toll-free' if n[:3] in TF else 'Canada'
        if not b: H[r,'new']+=1; continue
        if not b[0]: H[r,'had no name']+=1; continue
        ok=same(t,b[0]) or same(b[0],t) or key(b[0])[:8] in key(t) or key(t)[:8] in key(b[0]); K[r,b[1],ok]+=1
        if not ok: D.append((n[:6],t[:44],b[0][:44],b[1]))
    print(len(R),'numbers with a name',dict(H)); print('agree with the name in the book, by its source',{(r,k):round(K[r,k,True]/(K[r,k,True]+K[r,k,False]),3) for r,k,_ in K},sum(K.values())); [print(x) for x in random.sample(D,40)]
    print(random.sample([(n[:6],)+v for n,v in R.items() if n[:3] in CA and not B.get(n)],25))
