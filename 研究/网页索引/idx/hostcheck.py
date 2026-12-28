import sys; sys.argv=['x','.68','idx/idx3.db','/dev/null']; sys.path[:0]=['idx','soc']; import io,contextlib,collections,re
src=open('idx/webnames3.py').read().split("if __name__=='__main__':")[0]; g={'__name__':'m'}
with contextlib.redirect_stdout(io.StringIO()): exec(src,g)
same,cover,fine,kind,worth,X=[g[k] for k in ('same','cover','fine','kind','worth','X')]
hosts=dict(X("select n,count(distinct h) from p where n in (select n from m) group by 1")); dom=dict(X("select n,count(*) filter(where pages*2>=mx) from (select n,h,pages,max(pages) over(partition by h) mx from p) where n in (select n from m) group by 1"))
D=collections.defaultdict(lambda:[0,0]); E=collections.defaultdict(lambda:[0,0]); K=collections.defaultdict(lambda:[0,0]); tf={'800','888','877','866','855','844','833'}
for i,(n,h,cc,k,pg,mx,rk,wh,p,nm,fl,site,mn) in enumerate(g['R']):
    if not fine(h,nm,fl) or worth(kind(cc,k,pg,mx,rk,wh,p))<.68: continue
    ok=same(nm,mn) or cover(re.sub(r'\W','',site.split('.')[0]),mn)>=.5; b=hosts[n]; b=b if b<4 else 4 if b<7 else 7 if b<15 else 15
    for z,key in ((D,(n[:3] in tf,b)),(E,(n[:3] in tf,min(dom[n],4)))): z[key][0]+=1; z[key][1]+=ok
    w=re.search(r'under construction|coming soon|sitemap|archives?\b|home ?page|untitled|domain|parked|index of|404|not found|just a moment|welcome',nm,re.I); K[bool(w)][0]+=1; K[bool(w)][1]+=ok
print('by how many sites print the number'); [print('  toll-free' if t else '  Canada   ',b,v[0],round(v[1]/v[0],3)) for (t,b),v in sorted(D.items())]
print('by how many sites carry it on most of their pages'); [print('  toll-free' if t else '  Canada   ',b,v[0],round(v[1]/v[0],3)) for (t,b),v in sorted(E.items())]; print('odd titles',dict(K))
