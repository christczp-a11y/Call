# Toll-free with the web clue: from which share on should the card say "telemarketing"?
from mold import *
seg='TF'; c=duckdb.connect('num.db',read_only=True); f=load(c,seg); a=(f.d<T(SPLIT[seg])).values; w=weights(f,[a,~a]); X,S,M=fit(f,seg,a,w); te=~a
spam=(f.g=='spam').values; biz=(f.g=='biz').values
for name,af,an,ts,tb in (('before',0,0,0,0),('cautious',2.30,.64,.05,.49),('web finds as much as measured, cautious weights',2.30,.64,.033,.70)):
    F={'biz':S['biz']-af}; N={'biz':S['biz']+an}; PF=share(F,seg)[0]; PN=share(N,seg)[0]; q=np.where(spam,ts,tb)
    print(name,'| '.join(f"{t:.2f}: spam {100*(w*(q*(PF>=t)+(1-q)*(PN>=t)))[te&spam].sum()/w[te&spam].sum():.1f} companies {100*(w*(q*(PF>=t)+(1-q)*(PN>=t)))[te&biz].sum()/w[te&biz].sum():.1f} " for t in (.5,.55,.6,.65,.7,.75)))
