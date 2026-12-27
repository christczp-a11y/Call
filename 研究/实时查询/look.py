# Which of the stored answers really print the number? Pages of number lists count separately.
import json,re,sys,collections,glob,os
S=os.environ['DATA']+'/'     # the folder with the lists of numbers and the stored answers; neither is in this repository
tf=dict(l.rstrip('\n').split('\t') for l in open(S+'web_tf.tsv'))
grp={}
for f in glob.glob(S+'trace/in_*'):
    for l in open(f):
        n=re.sub(r'\D','',l)
        if len(n)==10: g=f.split('in_')[1][0]; grp[n]='C '+tf[n] if g=='C' else g
def rx(n): a,b,c=n[:3],n[3:6],n[6:]; return re.compile(rf'(?<!\d)(?:\+?1[\s.\-]*)?\(?{a}\)?[\s.\-\u2011\u2013\u00a0/\\]*{b}[\s.\-\u2011\u2013\u00a0\\]*{c}(?!\d)')
def hits(n,t):
    try: R=json.loads(t)['results']
    except Exception: return None
    r=rx(n); out=[]
    for x in R:
        body=(x.get('title') or '')+'\n'+'\n'.join(x.get('excerpts') or [])+'\n'+x['url']
        if r.search(body): out.append((re.sub(r'^www\.','',x['url'].split('/')[2]),x.get('title') or '',x['url'],body))
    return out
if __name__=='__main__':
    T=collections.defaultdict(collections.Counter); ms=[]
    for l in open(sys.argv[1]):
        d=json.loads(l); h=hits(d['n'],d['t']); ms.append(d['ms']); g=grp[d['n']]
        T[g]['asked']+=1; T[g]['printed']+=bool(h)
        if len(sys.argv)>2 and g.startswith(sys.argv[2]): print(g,d['n'],d['ms'],'|',' ; '.join(f'{a} «{b[:70]}»' for a,b,_,_ in (h or [])[:4]) or '—')
    for g in sorted(T): print(g,dict(T[g]))
    ms.sort(); print('ms median',ms[len(ms)//2],'90%',ms[int(len(ms)*.9)],'max',ms[-1],'n',len(ms))
