# The same count with the new reader's columns: which signs tell our numbers from foreign ones and from digits that are no phone number.
import glob,gzip,collections,re,sys
used=set(open('prefixes.txt').read().split()); TF={'800','833','844','855','866','877','888'}; live=collections.Counter(u[:3] for u in used); src=open('prep3.py').read(); CC=re.search(r'CC="\'(.*)\'"',src)[1]; F=set(open('farms.txt').read().split())
P={}
for g in glob.glob(sys.argv[1]+'/*.tsv.gz'):
    for l in gzip.open(g,'rt',encoding='utf8',errors='replace'):
        x=l.rstrip('\n').split('\t')
        if len(x)!=10: continue
        n,h,cnt,pth,fl,pg,la,ti,ri,be=x; cnt=int(cnt);fl=int(fl);pg=int(pg)
        if n[:3] in TF or n[3:6]=='555' or n[:3] in('600','622') or cnt>40 or h in F or re.search(CC,h.rsplit('.',1)[-1]): continue
        k=(n,h); o=P.get(k)
        if o is None: P[k]=[cnt,fl,pg,la,ti,ri,be]
        else:
            o[1]=(o[1]&fl&1)|((o[1]|fl)&0xFE); o[2]+=pg
            if cnt<o[0]: o[0]=cnt;o[3:]=[la,ti,ri,be]
R=[(k[0],k[1],*v) for k,v in P.items()]
def show(name,S):
    d=[r for r in S if r[0][:6] not in used]; a=collections.Counter(r[0][:3] for r in d); est=sum(k*live[x]/max(792-live[x],1) for x,k in a.items()); keep=len(S)-len(d); print(f'{name:44} kept {keep:6}, on unused prefixes {len(d):4}, foreign among the kept about {est:5.0f} = {est/max(keep,1):6.2%}'); return d
show('all',R); ca=[r for r in R if r[1].endswith('.ca')]; X=[r for r in R if not r[1].endswith('.ca')]; show('.ca',ca); show('others',X)
show('  with 1 in front',[r for r in X if r[3]&8]); Y=[r for r in X if not r[3]&8]; show('  without',Y)
for la in 'efspdinjx?': show('  without 1, language '+la,[r for r in Y if r[5]==la])
E1=[r for r in Y if r[5] in 'ef?']; show('  without 1, English/French/unknown',E1); show('     Canadian postcode on the page',[r for r in E1 if r[3]&64]); show('     US state and ZIP, no Canadian code',[r for r in E1 if r[3]&128 and not r[3]&64]); N=[r for r in E1 if not r[3]&192]; show('     neither',N)
show('        written with dash',[r for r in N if r[3]&16]); show('        in brackets, no dash',[r for r in N if r[3]&32 and not r[3]&16]); d=show('        neither',[r for r in N if not r[3]&48])
for r in d[:40]: print(r[0][:3],r[0][3:6],r[1][:34],r[2],r[3],r[5],'|',(r[6] or '')[:40],'|',r[8][-60:])
