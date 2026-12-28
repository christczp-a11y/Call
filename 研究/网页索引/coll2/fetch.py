# Fetches single pages out of the public archive (newest copy that answered 200), as text. Page text is only read, never followed.
import sys,re,gzip,json,html; sys.path[:0]=['idx','coll2']; from remote import get,ROOT; from zip import blocks,rng
def surt(u):
    h,_,p=re.sub(r'^https?://','',u).partition('/'); h=re.sub(r'^www\.','',h.lower()); return ','.join(reversed(h.split('.')))+')/'+p.lower()
def find(u,crawls):
    k=surt(u).rstrip('/'); best=None
    for c in crawls:
        for l in blocks(c,k):
            a=l.decode().split('\t'); d=gzip.decompress(rng(f'{ROOT}cc-index/collections/CC-MAIN-{c}/indexes/{a[1]}',int(a[2]),int(a[2])+int(a[3])-1)).decode('utf8','replace')
            for x in d.split('\n'):
                if x.split(' ')[0].rstrip('/')==k:
                    t,j=x.split(' ',2)[1:]; j=json.loads(j)
                    if j.get('status')=='200' and (best is None or t>best[0]): best=(t,j)
        if best: return best
def text(s):
    s=re.sub(r'(?s)<(script|style|svg|noscript|head)\b.*?</\1>',' ',s); s=re.sub(r'(?i)<(?:/p|/div|/li|/tr|br|/h\d|/td|/section)[^>]*>','\n',s); s=html.unescape(re.sub(r'<[^>]+>',' ',s)); return re.sub(r'[ \t\xa0]+',' ',re.sub(r'\s*\n\s*','\n',s))
def page(j):
    d=gzip.decompress(rng(ROOT+j['filename'],int(j['offset']),int(j['offset'])+int(j['length'])-1)); return d.split(b'\r\n\r\n',2)[2].decode(j.get('encoding') or 'utf8','replace')
if __name__=='__main__':
    C=[x['id'][8:] for x in json.load(open('coll2/collinfo.json'))][:4]
    for u in sys.argv[2:]:
        r=find(u,C)
        if not r: print('###',u,'not in the archive'); continue
        t=text(page(r[1])); n=set(re.findall(r'\(?\b[2-9]\d\d\)?[-. ]{0,2}[2-9]\d\d[-. ]\d{4}\b',t)); print('###',u,r[0],len(t),'characters',len(n),'numbers')
        i=[m.start() for m in re.finditer(r'\(?\b[2-9]\d\d\)?[-. ]{0,2}[2-9]\d\d[-. ]\d{4}\b',t)]; a=max(0,(i[0] if i else 0)-700); print(re.sub(r'\n+',' / ',t[a:a+int(sys.argv[1])]))
