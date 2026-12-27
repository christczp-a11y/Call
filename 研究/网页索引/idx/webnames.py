# Whose number is it? From the index "number -> web page" to one owner per number that no list of ours knows.
#   A number that stands on most pages of a site is the site's own; one that turns up on a single page is somebody else's. How much each kind of finding is worth is learnt from numbers that are on the open map as well (half of them; the other half is the exam).
import sys,re,collections,time; sys.path[:0]=['idx','soc']; from quality import same,cover; from lent import lent,HELP,telling,fold
from tidy import tidy,person_host,BAD
import duckdb; t0=time.time(); c=duckdb.connect('idx/idx.db',read_only=True); X=lambda s:c.execute(s).fetchall()
c.execute("create temp table m as select n,arg_min(nm,k) nm,min(k) k from read_csv(['soc/in_ca.tsv','soc/in_tf.tsv'],delim='\t',header=false,quote='',escape='',columns={'n':'varchar','nm':'varchar','k':'int','h':'varchar','p':'int'}) group by 1")
c.execute("""create temp table q as select p.n,p.h,p.c,p.wh,p.p,p.pages,p.fax,hs.k,s.nm,s.fl,s.site,max(p.pages) over(partition by p.h) mx,row_number() over(partition by p.h order by p.pages desc,(p.p=0)::int desc,p.wh desc,p.c,p.p) rk,count(*) over(partition by p.n) hosts from p join hs using(h) join s using(h)""")
FREE=re.compile(r'(^|\.)(odoo\.com|blogspot\.[a-z.]+|wixsite\.com|weebly\.com|wordpress\.com|github\.io|gitlab\.io|google\.com|business\.site|godaddysites\.com|webflow\.io|netlify\.app|vercel\.app|web\.app|firebaseapp\.com|pages\.dev|workers\.dev|herokuapp\.com|tumblr\.com|medium\.com|substack\.com|livejournal\.com|hatenablog\.com|notion\.site|carrd\.co|strikingly\.com|jimdo(free|site)?\.com|webnode\.[a-z.]+|site123\.me|yolasite\.com|angelfire\.com|tripod\.com|000webhostapp\.com|fandom\.com|reddit\.com|quora\.com|pinterest\.[a-z.]+|issuu\.com|scribd\.com|slideshare\.net|archive\.org|docplayer\.net|studylib\.net|justdial\.com|sharepoint\.com|amazonaws\.com|cloudfront\.net|azurewebsites\.net|appspot\.com|mystrikingly\.com|zohosites\.com|bravesites\.com|webs\.com|page\.tl|ucraft\.site|square\.site|company\.site|ueniweb\.com|hub\.biz|b-cdn\.net|r2\.dev|gitbook\.io|zendesk\.com|freshdesk\.com|myshopify\.com|eventbrite\.[a-z.]+|meetup\.com|flickr\.com|vimeo\.com|dailymotion\.com|soundcloud\.com|patch\.com|craigslist\.org|kijiji\.ca)$')
def kind(cc,k,pg,mx,rk,wh,p): return ('1' if k==1 else '2-3' if k<4 else '4-10' if k<11 else '11-50' if k<51 else '51+',cc<=4,rk==1,pg/mx>=.5,1 if mx==1 else 2 if mx<5 else 5,bool(wh or p==0))
def fine(h,nm,fl): return fl=='-' and bool(nm) and not FREE.search(h)
L=collections.defaultdict(lambda:[0,0])
R=X("select q.n,q.h,q.c,q.k,q.pages,q.mx,q.rk,q.wh,q.p,q.nm,q.fl,q.site,m.nm from q join m using(n) where m.k<2 order by hash(q.n||q.h) limit 90000"); test=[]
for i,(n,h,cc,k,pg,mx,rk,wh,p,nm,fl,site,mn) in enumerate(R):
    if not fine(h,nm,fl): continue
    a=kind(cc,k,pg,mx,rk,wh,p); ok=same(nm,mn) or cover(re.sub(r'\W','',site.split('.')[0]),mn)>=.5
    if hash(n)%2 or int(n)%2: z=L[a]; z[0]+=1; z[1]+=ok; z=L[a[:-1]]; z[0]+=1; z[1]+=ok
    else: test.append((a,ok))
def worth(a):
    z=L.get(a) or (0,0); y=L.get(a[:-1]) or (0,0); base=(y[1]+4*.4)/(y[0]+4); return (z[1]+20*base)/(z[0]+20)
for lim in (.5,.6,.65,.7,.75,.8):
    s=[ok for a,ok in test if worth(a)>=lim]; print(f'named from {lim:.0%}: kept {len(s)/len(test):.0%}, same name as the map {sum(s)/max(len(s),1):.1%}')
if __name__=='__main__':
    LIM=float(sys.argv[1]) if len(sys.argv)>1 else .68; G=collections.defaultdict(list); st=collections.Counter()
    for r in X("select q.* from q left join m using(n) where m.n is null"): G[r[0]].append(r)
    out=[]; ex=collections.defaultdict(list)
    for n,rs in G.items():
        best=None; seen=None; bad=False
        for (_,h,cc,wh,p,pg,fax,k,nm,fl,site,mx,rk,hosts) in rs:
            if FREE.search(h) or fl=='n' or fl=='c': continue
            w=worth(kind(cc,k,pg,mx,rk,wh,p)) if fine(h,nm,fl) else 0
            z=lent(nm,h) if nm else None
            if z is False or nm and HELP.search(nm) and not any(len(x)>3 and x in h.replace('-','') for x in telling(nm)): bad=True; continue
            if w>=LIM and (best is None or w>best[0]): best=(w,nm,h,z,fax)
            if cc<=12 and (seen is None or (pg/mx,-k)>seen[0]): seen=((pg/mx,-k),h)
        name,what=tidy(best[1],best[2]) if best else ('','')
        if what=='bad' or seen and BAD.search(seen[1].replace('.',' ')): st['adult or hacked']+=1; continue
        if best and what=='heading' and person_host(best[2]): what='person'
        if what in ('name','heading'): out.append((n,name,1 if best[3] else 4,'' if best[3] else best[2])); st['named'+(' (often copied)' if best[3] else '')+(', by its address' if what=='heading' else '')]+=1; ex['named'].append((name,best[2],round(best[0],2)))
        elif best or seen:      # a private person's site: that a page prints the number is kept, whose page is not
            h='' if what=='person' or person_host(seen[1]) else seen[1]; out.append((n,'',5,h)); st['a page, no name' if h else 'a private page']+=1; ex['seen'].append(h)
        else: st['left out']+=1
    TF=('800','888','877','866','855','844','833'); print(dict(st),'toll-free',sum(o[0][:3] in TF for o in out),'Canada',sum(o[0][:3] not in TF for o in out),round(time.time()-t0,1),'s')
    open('soc/in_web.tsv','w').write(''.join(f"{n}\t{re.sub(chr(9),' ',nm)}\t{k}\t{h}\t0\n" for n,nm,k,h in sorted(out)))
    import random; random.seed(4); print(random.sample(ex['named'],min(40,len(ex['named'])))); print(random.sample(ex['seen'],min(16,len(ex['seen']))))
