# One ringing number in, one full card out. Everything comes from tables that fit on the phone; nothing is sent anywhere.
import math,re
TF=('800','888','877','866','855','844','833')
def cutv(v,e,l):
    for x,y in zip(e,l):
        if v<=x: return y
    return l[-1]
from mold import CUT,PRI,PRI_TF,COLS,shopbin,age; from centres import P4,busy
def neat(n): return 3 if n[7:]=='000' else 2 if n[8:]=='00' or len(set(n[6:]))==1 else 1 if len(set(n[7:]))==1 or n[9]=='0' else 0
def tenths(p):   # ten blocks that always add up
    q=[x*10 for x in p]; b=[int(x) for x in q]
    for i in sorted(range(len(q)),key=lambda i:b[i]-q[i])[:10-sum(b)]: b[i]+=1
    return b
def facts(n,t):
    k=n[:7]; b=t['blk'].get(k); o=t['own'].get(n); a=t['npa'].get(n[:3]); seg='TF' if n[:3] in TF else 'CA' if a and a[0]=='CANADA' and a[2]=='Y' else 'US'
    own365=o[1] if o else 0; f=dict(n=n,seg=seg,ty=b[0] if b else None,co=b[1] if b else None,city=b[2] if b else None,prov=b[3] if b else None,year=b[4] if b else None)
    self30=1 if o and o[0] else 0; self365=1 if o else 0
    f['a30']=t['h30'].get(k,0)-self30; f['a365']=t['h365'].get(k,0)-self365; f['b30']=max(t['w30'].get(n[:6],0)-t['h30'].get(k,0),0); f['nz']=t['shops'].get(k,0); f['own30']=o[0] if o else 0; f['own']=own365; f['last']=o[2] if o else None; f['neat']=neat(n)
    f['cats']=t['cats'].get(k,[])
    if seg=='US' and 'map' in t: f['map']=n in t['map']; f['med']=n in t.get('med',()); f['nz']=max(f['nz']-f['map'],0)      # the open map of the United States, with the chains' own store finders and the health register: 15 million numbers, no names on the phone; med: on the health register
    return f
OFFMAP=.55      # an American number that is not on the map: 57% of honest offices are missing there, 98.6% of complained numbers (onmap.py)
HONEST=(.70,.84); COPY=.50      # honest calls that come from the own province: businesses (assumed), people (FCC 2008); complained ones: unknown in Canada, one half is the belief that does least harm (distance.py)
OFFBOOK=.5      # an office among Canadian numbers that no list of ours has: about .6 of what it is among all (own lists know 77% of the numbers offices print; half of the offices ring from a line they do not print)
NEAR=(.0005,.30,.0010,.0002)      # how often the number sits in a hundred where a call centre is known to be: spam, call centres (37 of 200), offices, people
PAGE=(.05,.50,.02)      # how often a web page prints the number: complained ones, businesses, people; the same careful figures as for a look on the web while it rings
def mix(f,t,listed=False,home=None,page=False,open_=False):      # open_: nobody we know has the number; only then a call centre is told apart. Shares: spam, call centre, office, person
    M=t['model'][f['seg']]; x={'heat':cutv(f['a30'],*CUT['heat']),'year':cutv(f['a365']-f['a30'],*CUT['year']),'wide':cutv(f['b30'],*CUT['wide']),'shops':shopbin(round(f['nz']),f['year'],f['ty'] or 'none',f['seg']),'neat':str(f['neat']),'kind':(f['ty'] or 'none') if f['seg']!='TF' else f['n'][:3],'holder':M['holders'].get(f['co'] or '?','~1')}
    S={g:M[g]['b']+sum(M[g]['w'][c].get(x[c],0) for c in COLS) for g in ('biz','ppl') if g in M}
    if f['own']: S={g:s+(4.0 if f['own']==1 else 5.3) for g,s in S.items()}      # 5% of complained calls had an earlier complaint, 0.07% of shops
    if listed or f.get('map'): S['biz']-=3.4; S.update({'ppl':S['ppl']+1.6} if 'ppl' in S else {})   # under 1% of new complained numbers are on the map
    elif f.get('map') is False: S["biz"]+=OFFMAP
    if page and not listed: S={g:s+(((-3.4,1.6)[g=='ppl']) if f['own']==1 and f['seg']!='TF' else math.log(PAGE[0]/PAGE[1+(g=='ppl')])) for g,s in S.items()}      # our own index of web pages has the number
    if home and f['seg']=='CA' and f['prov']: S={g:s+math.log((COPY/HONEST[g=='ppl']) if f['prov'] in home else (1-COPY)/(1-HONEST[g=='ppl'])) for g,s in S.items()}
    if open_ and f['seg']=='CA' and 'centre' in t:
        C=t['centre']; r=[v if f['n'][:8] in C['near'] else 1-v for v in NEAR]; clean=sum(M['biz']['w'][c].get(x[c],0) for c in ('heat','year','wide'))+(0 if not f['own'] else 4.0 if f['own']==1 else 5.3)      # complaints speak against a call centre as much as against an office: not one of 200 was ever complained about at the FCC
        k=1 if f['ty']=='M' else C['busy'][busy(f['ty'])][cutv(round(f['nz']),*CUT['shops'])]
        v=[P4[0]*r[0],P4[1]*r[1]*math.exp(-clean)*C['line'].get(f['co'],0)*k*(f['ty']!='P'),P4[2]*r[2]*math.exp(-S['biz']-(0 if page else OFFBOOK)),P4[3]*r[3]*math.exp(-S['ppl'])]; z=sum(v); return tuple(a/z for a in v),x,M['times']
    p=PRI_TF if 'ppl' not in S else PRI; b=p['biz']*math.exp(-S['biz']); h=p['ppl']*math.exp(-S['ppl']) if 'ppl' in S else 0; s=p['spam']; z=s+b+h
    return ((s/z,b/z,0.,0.) if 'ppl' not in S else (s/z,0.,b/z,h/z)),x,M['times']      # nobody rings from a toll-free number but a call centre
