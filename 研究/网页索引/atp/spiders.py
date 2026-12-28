# How reliable is each chain's list? Compare the name it gives with the name the open map and the registers give for the same number, chain by chain.
import sys,re,collections,random; sys.path[:0]=['.','idx','soc','atp']; from chains import label,key,nice; from book import Book; from quality import same
CA=set(open('idx/npaca.txt').read().split()); TF={'800','888','877','866','855','844','833'}; B=Book('pack2/names.bin'); random.seed(5)
S=collections.defaultdict(lambda:[0,0,0,0,[]])     # numbers, compared, agreeing, name says more than the brand
seen=set()
for l in open('atp/na2.tsv',encoding='utf8',newline='\n'):
    a=l.rstrip('\n').split('\t')
    if len(a)!=7 or a[0][:3] not in CA|TF or not re.fullmatch(r'[2-9]\d\d[2-9]\d{6}',a[0]) or (a[0],a[6]) in seen: continue
    seen.add((a[0],a[6])); n,nm,br,web,cc,st,sp=a; t=label(nm,br,web); s=S[sp]; s[0]+=1; b=B.get(n)
    if not t: continue
    s[3]+=key(nm)!=key(br)
    if b and b[0] and b[1] in (0,1,2):
        ok=same(t,b[0]) or same(b[0],t) or key(b[0])[:8] in key(t) or key(t)[:8] in key(b[0]) or bool(key(br)[:6] and key(br)[:6] in key(b[0])); s[1]+=1; s[2]+=ok
        if not ok: s[4].append((t[:34],b[0][:34]))
T=[(v[0],k,v[1],v[2]/max(v[1],1),v[3]/v[0],v[4]) for k,v in S.items()]; T.sort(reverse=True)
print(len(T),'lists',sum(t[0] for t in T),'numbers; compared',sum(t[2] for t in T),'agree',round(sum(t[2]*t[3] for t in T)/sum(t[2] for t in T),3))
bad=[t for t in T if t[2]>=5 and t[3]<.85]; print('below 85%:',len(bad),'lists',sum(t[0] for t in bad),'numbers')
for t in bad[:60]: print(t[0],t[1],'compared',t[2],f'{t[3]:.0%}','own names',f'{t[4]:.0%}',random.sample(t[5],min(3,len(t[5]))))
few=[t for t in T if t[2]<5]; print('fewer than 5 compared:',len(few),'lists',sum(t[0] for t in few),'numbers, agree',round(sum(t[2]*t[3] for t in few)/max(1,sum(t[2] for t in few)),3)); good=[t for t in T if t[2]>=5 and t[3]>=.85]; print('at least 85%:',len(good),'lists',sum(t[0] for t in good),'numbers, agree',round(sum(t[2]*t[3] for t in good)/sum(t[2] for t in good),3))
