# Canada: what if we knew how full each block of 1,000 mobile numbers is, instead of guessing it from listed owners?
# The fill of every block is drawn from what the listed owners allow; the exam numbers, their complaints and the other clues are the real ones.
import pickle,sys,numpy as np; rng=np.random.default_rng(1)
d=pickle.load(open('exam.pkl','rb')); L=np.load('mobL.npy'); Y=np.load('mobY.npy'); PRI=(.25,.35,.40); TARGET=38.07/90.95
band=lambda y:np.digitize(y,[2000,2005,2010,2015,2020,2023]); B=band(Y); G=np.linspace(.0,.95,39); G[0]=.004
def fills(same_rate):       # per age band: how blocks of that age are spread over the fill levels G, and how many owners get listed per number in use
    # EM for the spread of fill, given Poisson(listed | rate * fill)
    out={}; rate=L.sum()/(TARGET*len(L))
    for b in range(7):
        l=L[B==b]; u,cnt=np.unique(np.round(l).astype(int),return_counts=True); r=rate if same_rate else l.mean()/TARGET
        lam=np.maximum(r*G,1e-9); P=np.exp(-lam[None,:]+u[:,None]*np.log(lam)[None,:]-np.array([sum(np.log(np.arange(1,x+1))) for x in u])[:,None]); pi=np.ones(len(G))/len(G)
        for _ in range(400): post=P*pi; post/=post.sum(1,keepdims=True); pi=(post*cnt[:,None]).sum(0)/cnt.sum()
        out[b]=(u,P,pi)
    return out
def draw(rs,F,person):      # the true fill of the block a number sits in; a real person's number is more likely to sit in a full block
    z=np.full(len(rs),np.nan)
    for i,r in enumerate(rs):
        if r[1]!='M': continue
        u,P,pi=F[int(band(np.array([r[6]]))[0])]; k=min(np.searchsorted(u,round(r[5])),len(u)-1); p=P[k]*pi*(G if person else 1); z[i]=rng.choice(G,p=p/p.sum())
    return z
def table(name,F,sample,any_=.05):
    mean=sum((B==b).sum()*(F[b][2]*G).sum() for b in F)/len(B); prior=sum((B==b).sum()*F[b][2] for b in F)/len(B)
    def see(z):             # what a check of `sample` numbers per block would tell us
        if sample is None: return z
        k=rng.binomial(sample,np.nan_to_num(z)); ex=np.array([(prior*G**(x+1)*(1-G)**(sample-x)).sum()/(prior*G**x*(1-G)**(sample-x)).sum() for x in range(sample+1)]); return ex[k]
    def flag(rs,z,th=.5):
        v=see(z); o=[]
        for r,u in zip(rs,v):
            s,b,h=r[2]
            if r[1]=='M':
                lr=1/((1-any_)*u/mean+any_); b,h=b/s*np.exp(r[3])/lr,h/s*np.exp(r[4])/lr; s=1/(1+b+h)       # take the old clue about neighbours out, put the fill in
            o.append(s)
        return np.array(o)
    sp,pe,co=[],[],[]
    for _ in range(6):
        sp.append(flag(d['spam'],draw(d['spam'],F,False))); pe.append(flag(d['ppl'][:5000],draw(d['ppl'][:5000],F,True))); co.append(flag(d['own'][:1500],draw(d['own'][:1500],F,True)))
    sp,pe,co=map(np.concatenate,(sp,pe,co)); w=np.tile(d['W'][:5000],6); w=w/w.sum(); hit=lambda v,w,t:(w*(v>=t)).sum(); fa=hit(pe,w,.5); base=.071
    th=next(x/500 for x in range(1,500) if hit(pe,w,x/500)<=base)
    print(f'{name:40s} spam {(sp>=.5).mean():.1%}  private wrongly {fa:.1%}  contractors wrongly {(co>=.5).mean():.1%} | at 7.1% wrongly: spam {(sp>=th).mean():.1%}')
s=np.array([r[2][0] for r in d['spam']]); p=np.array([r[2][0] for r in d['ppl']]); o=np.array([r[2][0] for r in d['own']]); print(f"now: spam {(s>=.5).mean():.1%} private wrongly {(d['W']*(p>=.5)).sum():.1%} contractors wrongly {(o>=.5).mean():.1%}")
for same in (True,False):
    F=fills(same); f=np.concatenate([np.repeat(G,np.round(F[b][2]*(B==b).sum()).astype(int)) for b in F]); print('--- listing rate the same for all ages' if same else '--- every age equally full',f'mean fill {f.mean():.2f}, blocks under 5% full {(f<.05).mean():.0%}, 5-30% {((f>=.05)&(f<.3)).mean():.0%}, over 60% {(f>.6).mean():.0%}')
    for a in (.05,.02): table(f'fill known, {a:.0%} of people anywhere',F,None,a)
    for m in (3,10,30): table(f'{m} numbers checked per block',F,m)
