import sys,re,collections,unicodedata; sys.path[:0]=['.']; F=sys.argv[1]
R=[l.rstrip('\n').split('\t') for l in open(F,encoding='utf8',newline='\n')]; TF={'800','833','844','855','866','877','888'}; print(R[0],len(R))
own=[r for r in R if r[2]=='4']; T=collections.Counter(); ex=collections.defaultdict(list); V=re.compile('[ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]',re.I)
def script(s):
    c=collections.Counter()
    for x in s:
        if x.isalpha(): c['latin' if 'LATIN' in unicodedata.name(x,'') else 'other']+=1
    return 'other' if c['other']>c['latin'] else 'viet' if V.search(s) and re.search('[ăđơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]',s,re.I) else 'latin'
S=collections.Counter(); 
for r in own:
    seg='TF' if r[0][:3] in TF else 'CA'; t=r[3].rsplit('.',1)[-1]; T[seg,t]+=1; ex[seg,t].append(r); k=script(r[1]); S[seg,k]+=1
    if k!='latin': ex[seg,k].append(r)
print(S); 
for seg in ('CA','TF'): print(seg,[(t,n) for (s,t),n in T.most_common(200) if s==seg][:45])
import random; random.seed(2)
for k in (('CA','viet'),('CA','other'),('TF','viet'),('TF','other')): print(k,[(r[0][:6],r[1][:40],r[3]) for r in random.sample(ex[k],min(14,len(ex[k])))])
for t in ('in','pk','vn','br','ru','id','cn','ph','ng','mx','es','eu','info','xyz','top','shop','online','site','store'):
    if ex['CA',t]: print(t,len(ex['CA',t]),[(r[0][:6],r[1][:30],r[3][:34]) for r in random.sample(ex['CA',t],min(5,len(ex['CA',t])))])
