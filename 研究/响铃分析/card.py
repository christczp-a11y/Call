# One ringing number in, one full card out. Everything comes from tables that fit on the phone; nothing is sent anywhere.
import math,re
TF=('800','888','877','866','855','844','833')
def cutv(v,e,l):
    for x,y in zip(e,l):
        if v<=x: return y
    return l[-1]
from mold import CUT,PRI,PRI_TF,COLS,shopbin,age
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
    if seg=='US' and 'map' in t: f['map']=n in t['map']; f['nz']=max(f['nz']-f['map'],0)      # the open map of the United States: 14 million numbers, no names on the phone
    return f
OFFMAP=.55      # an American number that is not on the map: 57% of honest offices are missing there, 98.6% of complained numbers (onmap.py)
HONEST=(.70,.84); COPY=.50      # honest calls that come from the own province: businesses (assumed), people (FCC 2008); complained ones: unknown in Canada, one half is the belief that does least harm (distance.py)
PAGE=(.05,.50,.02)      # how often a web page prints the number: complained ones, businesses, people; the same careful figures as for a look on the web while it rings
def mix(f,t,listed=False,home=None,page=False):
    M=t['model'][f['seg']]; x={'heat':cutv(f['a30'],*CUT['heat']),'year':cutv(f['a365']-f['a30'],*CUT['year']),'wide':cutv(f['b30'],*CUT['wide']),'shops':shopbin(round(f['nz']),f['year'],f['ty'] or 'none',f['seg']),'neat':str(f['neat']),'kind':(f['ty'] or 'none') if f['seg']!='TF' else f['n'][:3],'holder':M['holders'].get(f['co'] or '?','~1')}
    S={g:M[g]['b']+sum(M[g]['w'][c].get(x[c],0) for c in COLS) for g in ('biz','ppl') if g in M}
    if f['own']: S={g:s+(4.0 if f['own']==1 else 5.3) for g,s in S.items()}      # 5% of complained calls had an earlier complaint, 0.07% of shops
    if listed or f.get('map'): S['biz']-=3.4; S.update({'ppl':S['ppl']+1.6} if 'ppl' in S else {})   # under 1% of new complained numbers are on the map
    elif f.get('map') is False: S["biz"]+=OFFMAP
    if page and not listed: S={g:s+(((-3.4,1.6)[g=='ppl']) if f['own']==1 and f['seg']!='TF' else math.log(PAGE[0]/PAGE[1+(g=='ppl')])) for g,s in S.items()}      # our own index of web pages has the number
    if home and f['seg']=='CA' and f['prov']: S={g:s+math.log((COPY/HONEST[g=='ppl']) if f['prov'] in home else (1-COPY)/(1-HONEST[g=='ppl'])) for g,s in S.items()}
    p=PRI_TF if 'ppl' not in S else PRI; b=p['biz']*math.exp(-S['biz']); h=p['ppl']*math.exp(-S['ppl']) if 'ppl' in S else 0; s=p['spam']; z=s+b+h
    return (s/z,b/z,h/z),x,M['times']
