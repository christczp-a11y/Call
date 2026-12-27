# From the title of a site to a name fit for a card: cleans it, tells page headings from names, keeps private people out, drops hacked and adult pages.
import re,unicodedata,sys; sys.path[:0]=['idx','soc']; from quality import cover
from lent import telling
SEP=re.compile(r'[\u203a\u2039\u00bb\u00ab\u2502\u2503\u00a6\u25ba\u25b8\u25c4\u2022\u00b7\u22c6\u2192\u27a1|]+')
def clean(s):
    s=''.join(' ' if unicodedata.category(x) in ('So','Sk','Cf','Cc','Co','Cs','Cn') else x for x in s); s=re.sub(r'\s+',' ',SEP.sub(' ',s)).strip(' -\u2013\u2014|:;,/\\~*_+=#<>^')
    w=s.split(); h=len(w)//2
    return ' '.join(w[:h]) if h and len(w)%2==0 and w[:h]==w[h:] else s
HEAD=re.compile(r"\u2026|\.\.\.$|\b(for sale|near me|how (to|do|does|much|many|can)|what (is|are)|why (is|are|do)|top \d+|best|cheap(est)?|\d+ (tips|ways|reasons|steps|easy)|frequently asked|click here|read more|lorem ipsum)\b|^(used|new|certified( used)?|pre-owned) (19|20)\d\d|^(vente|\u00e0 vendre)\b",re.I)
WHOLE=re.compile(r"^(home( ?page)?|accueil|welcome.*|bienvenue.*|untitled.*|just a moment.*|coming soon.*|under construction.*|index of.*|error.*|(page )?not found.*|40[34].*|access denied.*|attention required.*|log ?in.*|sign in.*|my account|blog|news|archives?|products?|services?|shop|store|cart|checkout|contact( us)?|about( us)?|privacy( policy)?|terms.*|sitemap|search|faq|default|site name|my site|website|www|test|demo|new page.*|parked.*|domain.*)$",re.I)
BAD=re.compile(r'\btogel\b|\bgacor\b|\bjudi\b|slot online|slot gacor|\bbandar\b|\bporn|\bxxx\b|\bescorts?\b(?! (van|trailer|vehicle|ford|service))|sex (toy|shop|cam|doll)|\berotic|\bviagra|\bcialis\b|\u535a\u5f69|\u5f69\u7968|\u4f53\u5f69|\u5f00\u5956|\u5a31\u4e50|\u8d4c|\u68cb\u724c|\u98de\u8247|\u8001\u864e\u673a|\ubc14\uce74\ub77c|\uce74\uc9c0\ub178|\ud1a0\ud1a0|\uc2ac\ub86f|\u0e2a\u0e25\u0e47\u0e2d\u0e15|\u0e1a\u0e32\u0e04\u0e32\u0e23\u0e48\u0e32|\u043a\u0430\u0437\u0438\u043d\u043e|\u30ab\u30b8\u30ce',re.I)
D='dl_names/'       # lists of given names and surnames: pip download --no-deps names==0.3.0 (unpacked in xa) and gender-guesser==0.4.0 (unpacked in xb)
def fold(s): return ''.join(x for x in unicodedata.normalize('NFD',s.lower()) if not unicodedata.combining(x))
GIVEN=set(l.split()[0].lower() for g in ('male','female') for l in open(D+f'xa/names-0.3.0/names/dist.{g}.first') if l.strip()); LAST={l.split()[0].lower():int(l.split()[3]) for l in open(D+'xa/names-0.3.0/names/dist.all.last') if l.strip()}
for l in open(D+'xb/gender_guesser/data/nam_dict.txt',encoding='utf8'):
    if not l.startswith('#') and len(l)>30 and l[30:36].strip(): GIVEN.add(fold(l[3:29].strip().replace('+','')))      # given names with a frequency in Britain, Ireland, the United States or Italy ...
FIRM=re.compile(r"\b(inc|ltd|llc|ltee|corp|co|company|group|groupe|services?|shop|store|studio|centre|center|clinic|dental|auto|law|homes?|design|music|farm|farms|foods?|cafe|restaurant|church|school|club|hotel|inn|motors?|electric|plumbing|heating|consulting|solutions|systems|media|photo(graphy)?|salon|spa|bakery|pharmacy|insurance|travel|tours|events|art|gallery|books|&|and|et|the|of|de la)\b",re.I)
import collections,os,pickle
def usage():      # is a last word a family name or an ordinary word ("College", "Wells")? In names of firms ordinary words follow anything, family names mostly follow a given name. Same for first words ("Royal", "King").
    f=D+'usage.pkl'
    if os.path.exists(f): return pickle.load(open(f,'rb'))
    a=collections.Counter(); b=collections.Counter(); W=[]
    for path in ('soc/in_ca.tsv','soc/in_tf.tsv'):
        for l in open(path,encoding='utf8'):
            w=[x for x in re.split(r"[^a-z']+",fold(l.split('\t')[1])) if x]
            if 2<=len(w)<=5: W.append(w); (a if w[0] in GIVEN else b)[w[-1]]+=1
    last={x for x in set(a)|set(b) if a[x]+b[x]>=6 and a[x]<.17*(a[x]+b[x])}; c=collections.Counter(); d=collections.Counter()
    for w in W:
        if w[0] in GIVEN and len(w)==2: (c if w[1] in LAST and a[w[1]]>=.5*(a[w[1]]+b[w[1]]) else d)[w[0]]+=1
    first={x for x in set(c)|set(d) if c[x]+d[x]>=12 and c[x]<.08*(c[x]+d[x])}; pickle.dump((last,first),open(f,'wb')); return last,first
WORDS_LAST,WORDS_FIRST=usage()
TITLE=re.compile(r"^(dr|dre|mr|mrs|ms|prof|rev|me)\.? ",re.I); TRADE=re.compile(r"realt|mortgage|courtier|notar|real estate agent|avocat|attorney|\u7ecf\u7eaa|\u7d93\u7d00|\u5730\u4ea7",re.I)
def personal(nm):      # one private person: "Dr. Jane Roe", "Jane Q. Roe"
    if TITLE.search(nm):
        x=[y for y in re.split(r"[^a-z\-]+",fold(TITLE.sub('',nm))) if y][:2]
        if any(y in GIVEN and y not in WORDS_FIRST or y in LAST and y not in WORDS_LAST for y in x): return True
    s=re.sub(r",.*$|\b(phd|md|dds|cpa|esq|mba|rmt|nd)\b\.?",'',nm,flags=re.I).strip(); w=[fold(x).strip('.') for x in s.split()]
    if not 2<=len(w)<=4 or FIRM.search(s) or any(not re.fullmatch(r"[a-z'\-]+",x) for x in w): return False
    return w[0] in GIVEN and w[0] not in WORDS_FIRST and w[-1] not in WORDS_LAST and (LAST.get(w[-1],99999)<60000 or w[-1].split('-')[0] in LAST) and all(len(x)==1 or x in GIVEN or x in LAST for x in w[1:-1])
def person_host(site):      # janeroe.ca
    l=re.sub(r'^(www|en|fr|blog|shop|dr)[.\-]?','',site.split('.')[0].lower()).replace('-','')
    return any(l[:i] in GIVEN and l[:i] not in WORDS_FIRST and l[i:] not in WORDS_LAST and LAST.get(l[i:],99999)<20000 for i in range(3,len(l)-2) if len(l[i:])>=3)
def tidy(nm,h):      # -> (name, what)   what: name, heading (the site's address is shown instead), person, bad
    if BAD.search(nm) or BAD.search(h.replace('.',' ')): return '','bad'
    s=clean(nm); site=re.sub(r'^www\.','',h)
    if personal(s) or personal(nm): return '','person'
    if TRADE.search(s) and not re.search(r"\b(inc|ltd|llc|llp|apc|pllc|corp|co|company|group|groupe|team|office|law|brokers|partners|associates|centre|center|services?)\b",s,re.I): return ('','person') if person_host(site) else (site,'heading')
    if not re.search(r'[^\W\d_]',s) or len(s)<2 or HEAD.search(s) or WHOLE.search(s) or len(s.split())>8 or s.endswith('?') or (re.search(r'[\u3400-\u9fff]',s) and len(re.findall(r'[\u3400-\u9fff]',s))>16) or len(s.encode())>100: return site,'heading'
    if cover(re.sub(r'\W','',site.split('.')[-2 if len(site.split('.'))>2 and len(site.split('.')[-2])>3 else 0]),s)<.3 and cover(re.sub(r'\W','',site.split('.')[0]),s)<.3: return site,'heading'      # the address and the title have nothing in common: on the open map the address is right more often
    return s,'name'
if __name__=='__main__':
    for x in ('Léa Gilbert','Anita Verma','Peter Francis Geraci','Rex Power Magnetics','Morgan Stanley','Kelowna Harley-Davidson','Dr. Jane Roe','John Li Realtor','Jesse Garant Metrology Center','Martin Bros. Distributing','Will Ross'): print(x,personal(x))
    for x in ('leagilbert.ca','robertstephens.com','anitaverma.ca','kingroofing.ca','maxbell.com','pishop.ca','applianceallservice.ca'): print(x,person_host(x))
