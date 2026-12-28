# Whose number is it? From the index "number -> web page" to one owner per number that no list of ours knows.
#   A number that stands on most pages of a site is the site's own; one that turns up on a single page is somebody else's. How much each kind of finding is worth is learnt from numbers that are on the open map as well (half of them; the other half is the exam).
import sys,re,collections,time; sys.path[:0]=['idx','soc']; from quality import same,cover; from lent import lent,HELP,telling,fold
from tongue import abroad,theirs
from tidy import tidy,person_host,BAD
import duckdb; t0=time.time(); DB=sys.argv[2] if len(sys.argv)>2 else 'idx/idx.db'; OUT=sys.argv[3] if len(sys.argv)>3 else 'soc/in_web.tsv'; c=duckdb.connect(DB,read_only=True); X=lambda s:c.execute(s).fetchall()
c.execute("create temp table m as select n,arg_min(nm,k) nm,min(k) k from read_csv(['soc/in_ca.tsv','soc/in_tf.tsv'],delim='\t',header=false,quote='',escape='',columns={'n':'varchar','nm':'varchar','k':'int','h':'varchar','p':'int'}) group by 1")
c.execute("create temp table hh as select n,count(distinct coalesce(nullif(site,''),h)) hosts from p left join s using(h) group by 1")      # by how many different sites a number is printed: the more, the likelier it is a hotline and not the site's own
c.execute("""create temp table q as select p.n,p.h,p.c,p.wh,p.p,p.pages,p.fax,hs.k,s.nm,s.fl,s.site,max(p.pages) over(partition by p.h) mx,row_number() over(partition by p.h order by p.pages desc,(p.p=0)::int desc,p.wh desc,p.c,p.p) rk,hh.hosts from p join hs using(h) join s using(h) join hh on hh.n=p.n""")
FREE=re.compile(r'(^|\.)(odoo\.com|blogspot\.[a-z.]+|wixsite\.com|weebly\.com|wordpress\.com|github\.io|gitlab\.io|google\.com|business\.site|godaddysites\.com|webflow\.io|netlify\.app|vercel\.app|web\.app|firebaseapp\.com|pages\.dev|workers\.dev|herokuapp\.com|tumblr\.com|medium\.com|substack\.com|livejournal\.com|hatenablog\.com|notion\.site|carrd\.co|strikingly\.com|jimdo(free|site)?\.com|webnode\.[a-z.]+|site123\.me|yolasite\.com|angelfire\.com|tripod\.com|000webhostapp\.com|fandom\.com|reddit\.com|quora\.com|pinterest\.[a-z.]+|issuu\.com|scribd\.com|slideshare\.net|archive\.org|docplayer\.net|studylib\.net|justdial\.com|sharepoint\.com|amazonaws\.com|cloudfront\.net|azurewebsites\.net|appspot\.com|mystrikingly\.com|zohosites\.com|bravesites\.com|webs\.com|page\.tl|ucraft\.site|square\.site|company\.site|ueniweb\.com|hub\.biz|b-cdn\.net|r2\.dev|gitbook\.io|zendesk\.com|freshdesk\.com|myshopify\.com|eventbrite\.[a-z.]+|meetup\.com|flickr\.com|vimeo\.com|dailymotion\.com|soundcloud\.com|patch\.com|craigslist\.org|kijiji\.ca)$')
def kind(cc,k,pg,mx,rk,wh,p,hosts): return ('1' if k==1 else '2-3' if k<4 else '4-10' if k<11 else '11-50' if k<51 else '51+',cc<=4,rk==1,pg/mx>=.5,1 if mx==1 else 2 if mx<5 else 5,1 if hosts==1 else 2 if hosts<4 else 4 if hosts<8 else 8,bool(wh or p==0))
# Platforms, ticket offices and private directories: what stands there belongs to somebody else.
ELSE=re.compile(r'(^|\.)(bpt\.me|brownpapertickets\.com|goldbelly\.com|made-in-china\.com|alibaba\.com|pdffiller\.com|wikipedia\.org|wordpress\.org|bravenet\.com|thundertix\.com|ticketacces\.net|rafflenexus\.com|vomo\.org|raceroster\.com|mediaroom\.com|burnpermits\.com|seotoaster\.com|ticketleap\.com|eventbrite\.com|zoominfo\.com|patientpop\.com|constantcontact\.com|mailchimp\.com|issuu\.com|yumpu\.com|coursehero\.com|chegg\.com|legacy\.com|dignitymemorial\.com|vancouverpos\.com)$|near-?me\b|social-?security|^ss-?(a-?)?offices?|office-?(locations?|near|finder|hours)|(customer|phone)-?(service|support|care)-?(number|phone)|contact-?numbers?')
SSA=re.compile(r'social-?security|^ss-?(a-?)?offices?')      # soc/gov.py deals with these
MINE={l.split('\t')[0]:l.rstrip('\n').split('\t')[1:] for l in open('soc/site_names.tsv',encoding='utf8') if l[0]!='#'}
def house(h):
    p=h.split('.'); return next((MINE['.'.join(p[i:])] for i in range(len(p)-1) if '.'.join(p[i:]) in MINE),None)
def fine(h,nm,fl): return fl=='-' and bool(nm) and not FREE.search(h) and not ELSE.search(h)
# The judge: gradient-boosted trees over plain facts (how many numbers the site prints, on how many of its pages this one, how many other sites print it, whether the name fits the address ...), taught by numbers that are on the open map too.
import numpy as np; from sklearn.ensemble import HistGradientBoostingClassifier as Trees
TF={'800','888','877','866','855','844','833'}; CAN=set(open('idx/npaca.txt').read().split()); key=lambda s:re.sub(r'\W','',s.lower())[:12]; LIST=re.compile('process server|directory|list|guide|news|blog|best|top|under construction|coming soon',re.I)
dom=dict(X("select n,count(*) filter(where pages*2>=mx) from (select n,h,pages,max(pages) over(partition by h) mx from p) group by 1 having count(*)>1")); nms=collections.defaultdict(collections.Counter)
for n,nm in X("select n,nm from (select p.n,s.nm,count(*) over(partition by p.n) z from p join s using(h) where s.nm<>'') where z>1"): nms[n][key(nm)]+=1
c.execute("attach 'num.db' as fcc (read_only)"); BL={h:(k,b/k) for h,k,b in X("select p.h,count(distinct p.n) k,count(distinct p.n) filter(where bad.n is not null) b from p left join (select distinct n from fcc.comp) bad using(n) group by 1 having b>0")}; NO=(0,0.)      # sites whose numbers people complained about: pages about hotlines and nuisance calls print other people's numbers
def row(r):
    n,h,cc,k,pg,mx,rk,wh,p,nm,fl,site,hosts=r; lab=re.sub(r'\W','',site.split('.')[0]); z=nms.get(n)
    return [np.log1p(k),cc,rk,pg/mx,np.log1p(mx),np.log1p(hosts),dom.get(n,1),wh,p,n[:3] in TF,h.endswith('.ca'),n[:3] in CAN,cover(lab,nm),len(nm.split()),len(nm),z[key(nm)] if z else 1,sum(z.values()) if z else 1,h.count('.'),len(lab),bool(LIST.search(nm)),*BL.get(h,NO)]
COL="q.n,q.h,q.c,q.k,q.pages,q.mx,q.rk,q.wh,q.p,q.nm,q.fl,q.site,q.hosts"; R=[r for r in X(f"select {COL},m.nm,m.k from q join m using(n) order by hash(q.n||q.h) limit 330000") if fine(r[1],r[9],r[10])]
agree=lambda r: same(r[9],r[13]) or cover(re.sub(r'\W','',r[11].split('.')[0]),r[13])>=.5
A=np.array([row(r[:13]) for r in R],float); y=np.array([agree(r) for r in R]); src=np.array([r[14] for r in R]); half=np.array([int(r[0])%2==1 for r in R]); learn=src<2
fit=lambda i: Trees(max_iter=250,learning_rate=.06,max_leaf_nodes=24,l2_regularization=2,random_state=1).fit(A[i],y[i])
J=fit(learn&half); P=J.predict_proba(A)[:,1]; one=np.array([r[12]==1 for r in R])
for lim in (.5,.6,.65,.7,.75,.8,.85):
    print(f'named from {lim:.0%}:',*(f'{w}: kept {(P[i]>=lim).mean():.0%}, same name {y[i&(P>=lim)].mean():.1%};' for w,i in (('on the map',learn&~half),('  printed by one site',learn&~half&one),('on a public register',src==2),('in the federal directory',src==3)) if (i&(P>=lim)).any()))
J=fit(learn)
if __name__=='__main__':
    LIM=float(sys.argv[1]) if len(sys.argv)>1 else .68; G=collections.defaultdict(list); st=collections.Counter()
    for r in X("select q.* from q left join m using(n) where m.n is null"): G[r[0]].append(r)
    AB={h:abroad(h,[x or '' for x in t]) for h,t in X("select h,list(t)[1:12] from (select distinct h,t from a where h in (select h from p) and not h like '%.ca') group by 1")}; AB={h:w for h,w in AB.items() if w}; print('sites of other countries or in other languages',collections.Counter(AB.values()))
    I=[r for rs in G.values() for r in rs if fine(r[1],r[8],r[9])]; V=J.predict_proba(np.array([row((r[0],r[1],r[2],r[7],r[5],r[11],r[12],r[3],r[4],r[8],r[9],r[10],r[13])) for r in I],float))[:,1]; V={(r[0],r[1]):v for r,v in zip(I,V)}
    out=[]; ex=collections.defaultdict(list)
    for n,rs in G.items():
        best=None; seen=None; bad=away=False
        for (_,h,cc,wh,p,pg,fax,k,nm,fl,site,mx,rk,hosts) in rs:
            if FREE.search(h) or fl=='n' or fl=='c' or SSA.search(h): continue
            f=AB.get(h,'')
            if theirs(n,f): away=True; continue
            w=0 if f=='script' and n[:3] not in TF else V.get((n,h),0)      # its page is named, whose number it is not
            z=lent(nm,h) if nm else None
            if z is False or nm and HELP.search(nm) and not any(len(x)>3 and x in h.replace('-','') for x in telling(nm)): bad=True; continue
            if w>=LIM and (best is None or w>best[0]): best=(w,nm,h,z,fax)
            if cc<=12 and (seen is None or (w,pg/mx,-k)>seen[0]): seen=((w,pg/mx,-k),h)
        name,what=tidy(best[1],best[2]) if best else ('','')
        if best and (o:=house(best[2])): name,what=o[0],'name'; best=(*best[:3],o[1]=='1',best[4])
        if what=='bad' or seen and BAD.search(seen[1].replace('.',' ')): st['adult or hacked']+=1; continue
        if best and what=='heading' and person_host(best[2]): what='person'
        if what in ('name','heading'): out.append((n,name,1 if best[3] else 4,'' if best[3] else best[2])); st['named'+(' (often copied)' if best[3] else '')+(', by its address' if what=='heading' else '')]+=1; ex['named'].append((name,best[2],round(best[0],2)))
        elif best or seen:      # a private person's site: that a page prints the number is kept, whose page is not
            h='' if what=='person' or person_host(seen[1]) else seen[1]; out.append((n,'',5,h)); st['a page, no name' if h else 'a private page']+=1; ex['seen'].append(h)
        else: st['a foreign number' if away else 'left out']+=1
    TF=('800','888','877','866','855','844','833'); print(dict(st),'toll-free',sum(o[0][:3] in TF for o in out),'Canada',sum(o[0][:3] not in TF for o in out),round(time.time()-t0,1),'s')
    open(OUT,'w').write(''.join(f"{n}\t{re.sub(chr(9),' ',nm)}\t{k}\t{h}\t0\n" for n,nm,k,h in sorted(out)))
    import random; random.seed(4); print(random.sample(ex['named'],min(40,len(ex['named'])))); print(random.sample(ex['seen'],min(16,len(ex['seen']))))
