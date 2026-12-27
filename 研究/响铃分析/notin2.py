# The same question in the exam that also has offices none of our lists knows ("hidden").
import sys; sys.argv=['x','CA']; src=open('webexam.py').read().split("for label,args in")[0]; exec(src)
def res(no,web):
    Z={g:(s+no if g=='biz' else s) for g,s in S.items()}; fs,fb,fp=.05,.50,.02; tr=(.033,.70,.02)
    af,an=np.log(fb/fs),np.log((1-fs)/(1-fb)); cf,cn=np.log(fs/fp),np.log((1-fs)/(1-fp))
    if web:
        PF=share({g:(Z[g]+(-af if g=='biz' else cf)) for g in Z},seg)[0]; PN=share({g:(Z[g]+(an if g=='biz' else cn)) for g in Z},seg)[0]; q=np.where(spam,tr[0],np.where(ppl,tr[2],tr[1])); hit=q*(PF>=.5)+(1-q)*(PN>=.5)
    else: hit=(share(Z,seg)[0]>=.5).astype(float)
    r=lambda m:round(100*float((w*hit)[m&te].sum()/w[m&te].sum()),1)
    return dict(spam=r(spam),private=r(ppl),**{s:round(100*float(hit[te&biz&(f.src==s).values].mean()),1) for s in ('rbq','list','geds','hidden')})
for web in (0,1):
    for no in (0,.2,.35,.55): print('with web  ' if web else 'phone only',no,res(no,web))
