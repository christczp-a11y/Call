# Every address of the newest month that sounds like "the numbers we call from" or "did we call you?": fetch the page, keep those with numbers and with words about calling.
import sys,re,json,glob,collections,time; sys.path[:0]=['idx','coll2']; from fetch import find,page,text
from multiprocessing.pool import ThreadPool
A=re.compile(r"our[-_](?:phone|telephone|outbound|calling|caller|contact)[-_](?:numbers|ids?)\b|outbound[-_](?:calling[-_]|call[-_]|phone[-_]|dialing[-_])*numbers?\b|numbers?[-_](?:that[-_])?we[-_](?:call|use|dial|may)|we[-_](?:may[-_]|might[-_]|will[-_])?call(?:ed|ing)?[-_](?:you[-_])?from\b|(?:did|have|has|why|when|are|if|how|what)[-_](?:did[-_]|are[-_]|do[-_]|does[-_]|is[-_])?(?:we|us)[-_](?:just[-_]|be[-_])?call(?:ed|ing)?[-_]you|we[-_](?:just[-_])?called[-_]you|why[-_](?:did|are|is|do|does|was|were|am)[-_][a-z0-9_-]{2,30}[-_](?:call|calling|called|phoning)[-_](?:me|you|us)\b|who[-_]?(?:just[-_])?called[-_]me[-_]from|who[-_]is[-_]calling[-_](?:me|you|from)\b|call(?:s|ed|ing)?[-_]from[-_](?:us|our)\b|(?:received|missed|got|get|receive|getting|receiving)[-_](?:a[-_]|an[-_]|phone[-_]|your[-_])*calls?[-_]from[-_](?!the[-_]|his|her|my)|is[-_](?:this|it)[-_](?:call|number|phone|really)|verify[-_](?:a[-_]|our[-_]|the[-_]|that[-_])?(?:call|caller)s?\b|recogni[sz]e[-_](?:our|a)[-_](?:call|number)|identify(?:ing)?[-_](?:our|a)[-_]call|(?:genuine|legitimate|official|authentic)[-_](?:calls?|phone[-_]numbers?|numbers)\b|qui[-_](?:m|vous|nous)?[-_]?appelle|pourquoi[-_][a-z-]{0,30}appel|telemarketing[-_](?:numbers|disclosure)|caller[-_]id[-_](?:numbers|names?)|phone[-_]numbers[-_](?:we|used|for[-_]call)|call[-_]display",re.I)
NO=re.compile(r"free-spins|casino|lookup|reverse|spam|truecaller|hiya|robokiller|callerapi|bible|church|lyrics|netflix|movie|song|jesus|lord|christ|crm|docs\.|developer|afficheur|virtuemart|genesys|twilio|ringcentral|vonage|dialpad|telnyx|zoom|8x8|webex|yeastar|3cx|asterisk|freepbx|callrail|aircall|/tag/|/category/|why-we-call-|we-called-it|turf|pmu|course|zecomment|voip|dialer|salesforce|hubspot|wikihow|quora|reddit",re.I)
U=collections.OrderedDict(); H=collections.Counter()
for f in sorted(glob.glob('idx/urls/*.tsv')):
    for l in open(f,encoding='utf8',errors='replace'):
        a=l.rstrip('\n').split('\t')
        if len(a)<5 or a[0]!='W' or not A.search(a[2]) or NO.search(a[1]+a[2]) or a[1].split('.')[-1] in ('ru','in','za','au','uk','fr','nl','de','it','jp','es','id','ng','pk','tr','br','pl','se','ma','tn','fi','gr','ch','at','dk','no','cz','hu','ro','ua','vn','th','my','nz','ie','be'): continue
        H[a[1]]+=1
        if H[a[1]]<=6: U['https://'+a[1]+a[2]]=1
U=list(U); print(len(U),'addresses',len(H),'sites',flush=True)
CA=set(open('idx/npaca.txt').read().split()); TF={'800','888','877','866','855','844','833'}
P=re.compile(r'(?<![\d.-])(?:\+?1[-. ]?)?\(?([2-9]\d\d)\)?[-. ]{0,2}([2-9]\d\d)[-. ]?(\d{4})(?![\d])'); SAY=re.compile(r"\b(?:we|our|us|they|agents?|representatives?|staff|team|members?)\b[^.\n]{0,100}\bcall(?:s|ing|ed)?\b[^.\n]{0,60}\bfrom\b|outbound|caller id|call display|numbers? (?:that )?we (?:call|use)|calls? (?:you )?(?:will|may|can)[^.\n]{0,30}(?:come|be|appear)[^.\n]{0,20}from|calling from|called from",re.I)
def one(u):
    try:
        r=find(u,['2026-51'])
        if not r: return u,None
        t=text(page(r[1])); n=[''.join(m.groups()) for m in P.finditer(t)]; m=SAY.search(t); return u,(r[0],len(set(n)),sorted(set(n)),t[max(0,m.start()-160):m.end()+260].replace('\n',' / ') if m else '',t)
    except Exception as e: return u,str(e)[:90]
t0=time.time(); R={}; miss=bad=0; end=time.time()+float(sys.argv[1])
with ThreadPool(14) as p:
    for u,r in p.imap_unordered(one,U):
        if r is None: miss+=1
        elif isinstance(r,str): bad+=1
        else: R[u]=r
        if (len(R)+miss+bad)%200==0: print(len(R),miss,bad,round(time.time()-t0),flush=True)
        if time.time()>end: print('time is up'); p.terminate(); break
json.dump(R,open('coll2/own_lists.json','w')); print('read',len(R),'not found',miss,'failed',bad,round(time.time()-t0),'s; with numbers',sum(r[1]>0 for r in R.values()),'; with the words too',sum(r[1]>0 and r[3]!='' for r in R.values()))
