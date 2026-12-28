import sys; sys.argv=['x','.68','idx/idx3.db','/dev/null']; sys.path[:0]=['idx','soc']; import io,contextlib
src=open('idx/webnames3.py').read().split("if __name__=='__main__':")[0]; g={'__name__':'m'}
with contextlib.redirect_stdout(io.StringIO()): exec(src,g)
import re,random; same,cover,fine,kind,worth,tidy=[g[k] for k in ('same','cover','fine','kind','worth','tidy')]; random.seed(11); bad=[]; ok=0
for i,(n,h,cc,k,pg,mx,rk,wh,p,nm,fl,site,mn) in enumerate(g['R']):
    if not fine(h,nm,fl) or int(n)%2: continue
    if worth(kind(cc,k,pg,mx,rk,wh,p))<.68: continue
    if same(nm,mn) or cover(re.sub(r'\W','',site.split('.')[0]),mn)>=.5: ok+=1
    else: bad.append((nm[:38],h[:32],mn[:44],k,mx,pg))
print('agree',ok,'differ',len(bad),round(ok/(ok+len(bad)),3)); [print(' | '.join(map(str,x))) for x in random.sample(bad,90)]
