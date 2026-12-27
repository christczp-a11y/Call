# The exam once more, now with what a live web search adds. Test calls are later than everything the model has learnt from.
# Measured with the search the phone can use: an owner is printed somewhere for `f` of the numbers of a group. Assumed: this does not depend on the other facts.
import sys,json; from mold import *
seg=sys.argv[1]; c=duckdb.connect('num.db',read_only=True); f=load(c,seg); a=(f.d<T(SPLIT[seg])).values; w=weights(f,[a,~a]); X,S,M=fit(f,seg,a,w); te=~a
spam=(f.g=='spam').values; ppl=(f.g=='ppl').values; biz=(f.g=='biz').values
def run(fs,fb,fp,truth):        # what the model believes; truth = what is really found, per group
    af,an=np.log(fb/fs),np.log((1-fs)/(1-fb)); cf,cn=np.log(fs/fp),np.log((1-fs)/(1-fp)); out={}
    F={g:(S[g]+(-af if g=='biz' else cf)) for g in S}; N={g:(S[g]+(an if g=='biz' else cn)) for g in S}
    P0=share(S,seg)[0]; PF=share(F,seg)[0]; PN=share(N,seg)[0]; q=np.where(spam,truth[0],np.where(ppl,truth[2],truth[1]))
    for name,P in (('before',(P0,P0)),('with web',(PF,PN))):
        hit=q*(P[0]>=.5)+(1-q)*(P[1]>=.5); hi=q*(P[0]>=.7)+(1-q)*(P[1]>=.7); r={}
        for g in f.g.unique(): m=te&(f.g==g).values; r[g]=(round(100*float((w*hit)[m].sum()/w[m].sum()),1),round(100*float((w*hi)[m].sum()/w[m].sum()),1))
        for s in f.src.unique(): m=te&biz&(f.src==s).values; r['src '+s]=(round(100*float(hit[m].mean()),1),round(100*float(hi[m].mean()),1)) if m.any() else None
        out[name]=r
    return round(af,2),round(an,2),round(cf,2),round(cn,2),out
for label,args in {'as measured: owner found for 3.3% of spam, 70% of business, 2% of people':((.033,.70,.02),(.033,.70,.02)),
                   'cautious: three business callers in ten use a line that is printed nowhere':((.05,.50,.02),(.05,.49,.02))}.items():
    r=run(*args[0],args[1]); print(seg,'|',label,'| weights',r[:4])
    for k,v in r[4].items(): print('   ',k,v)
