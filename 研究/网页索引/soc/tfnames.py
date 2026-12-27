import duckdb,re,collections,sys; sys.path.insert(0,'soc'); from lent import *
c=duckdb.connect(); X=lambda s:c.execute(s).fetchall(); H=lambda w:re.sub(r'^www\.','',re.sub(r'^https?://','',(w or '').lower()).split('/')[0].split('?')[0].split(':')[0])
rows=X("select n,nm,w,cf,cat,br from 'soc/tf.parquet' where co in ('US','CA','PR','VI','GU') and coalesce(os,'')<>'permanently_closed' and nm is not null and length(trim(nm))>1 and n[4]>'1'"); G=collections.defaultdict(list)
for r in rows: G[r[0]].append(r)
SOCIAL={'facebook.com','m.facebook.com','instagram.com','linktr.ee','google.com','sites.google.com','yelp.com','goo.gl','business.site','twitter.com','linkedin.com','youtube.com'}; st=collections.Counter(); R={}; ex=collections.defaultdict(list)
def common(ns):      # words that all the names start with
    w=[x.split() for x in ns]; k=0
    while all(len(x)>k for x in w) and len({fold(x[k]).strip(',.-|:') for x in w})==1: k+=1
    return ' '.join(w[0][:k]).strip(' ,-|:–&') if k else ''
for n,L in G.items():
    ns=collections.Counter(); keep={}
    for _,nm,w,cf,cat,br in L: ns[fold(nm.strip())]+=1; keep.setdefault(fold(nm.strip()),nm.strip())
    top,k=ns.most_common(1)[0]; tot=sum(ns.values()); hosts=collections.Counter(H(x[2]) for x in L if x[2]); host=hosts.most_common(1)[0][0] if hosts else ''
    br=collections.Counter(x[5] for x in L if x[5])
    if len(ns)==1 or k/tot>=.6: nm=keep[top]; st['one name']+=1
    elif br and br.most_common(1)[0][1]/tot>=.6: nm=br.most_common(1)[0][0]; st['brand']+=1
    else:
        m=common(list(keep.values())); hk=hosts.most_common(1)[0][1]/sum(hosts.values()) if hosts else 0; flat=host.replace('-','')
        inh=[x for x in keep.values() if any(len(w)>3 and w in flat for w in telling(x))] if hk>=.6 else []
        if len(re.sub(r'\W','',m))>=4: nm=m; st['same beginning']+=1
        elif len(inh)==1: nm=inh[0]; st['the one its website is named after']+=1
        elif hk>=.6 and host not in SOCIAL: nm='.'.join(host.split('.')[-2:]); st['its website']+=1
        else: st['several owners, left out']+=1; ex['several'].append((n,list(keep.values())[:4],host)); continue
    z=lent(nm,host)
    if z is False: st['borrowed name on another site, left out']+=1; ex['borrowed'].append((nm,host)); continue
    if HELP.search(nm) and not any(len(w)>3 and w in host.replace('-','') for w in telling(nm)): st['nameless help line, left out']+=1; ex['help'].append((nm,host)); continue
    R[n]=(nm,1 if z else 0,host); st['often copied']+=bool(z)
print(len(rows),len(G),dict(st),len(R)); import random; random.seed(3)
for k in ex: print(k,len(ex[k])); [print('   ',x) for x in random.sample(ex[k],min(9,len(ex[k])))]
print('copied',random.sample([v for v in R.values() if v[1]],14))
open('soc/tfnames.tsv','w').write(''.join(f"{n}\t{re.sub(chr(9)+'|'+chr(10),' ',v[0])}\t{v[1]}\t{v[2]}\n" for n,v in sorted(R.items())))
