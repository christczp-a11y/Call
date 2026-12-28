# Call centres: what sets their numbers apart, learnt from the numbers that organisations say on their own pages they ring people from (../机构号码表.csv and ../机构外呼号码.csv, use=call).
# Three facts: which phone company the line is rented from, how busy the range of 1,000 numbers is, and whether another known call centre sits among the same 100 numbers.
# The exam (one organisation at a time taken out, see exam below) and the tables for the phone come from the same code.   python centres.py exam | python centres.py pack
import csv,re,sys,json,math,collections; from mold import *; import holders
WHOLESALE=re.compile('Zayo|TELUS Integrated|Allstream|Managed Network|Beanfield|Rogers.*Business|Shaw Business',re.I); VO=('Iristel','Distributel','Fibernetics','ISP'); G=VO+('V','W','L','M'); BIN=CUT['shops'][1]; CAP=8      # one fact alone never counts more than eight to one
P4=(.17,.15,.30,.38)      # unlisted Canadian numbers that ring: spam, call centre, office, person. 29% are unwanted (Hiya, Q4 2024, Canada); six tenths of those from made-up numbers, four tenths from real call centres (collectors, phone companies, half of the telemarketing in Truecaller's Canadian figures, 2019); and .03 for call centres nobody minds: banks, clinics, surveys (assumed)
SHORT={'Action Canada for Sexual Health and Rights':'Action Canada','CAMH Foundation':'CAMH','CNIB Foundation':'CNIB',"Children's Aid Foundation of Canada":"Children's Aid",'Heart & Stroke':'Heart & Stroke','Lakeridge Health Foundation':'Lakeridge Health','London Health Sciences Foundation':'London Health','Nature Conservancy of Canada':'Nature Conservancy','North York General Foundation':'North York General','Oxfam Canada':'Oxfam','Simplii Financial':'Simplii',"St. Joseph's Healthcare Hamilton":"St. Joseph's",'Sunnybrook Foundation':'Sunnybrook','UNICEF Canada':'UNICEF','WWF-Canada':'WWF','YMCA of Greater Toronto':'YMCA',
 "Montreal Children's Hospital Foundation":"Montreal Children's",'Amnesty International Canada':'Amnesty','Save the Children Canada':'Save the Children','CARE Canada':'CARE','Doctors Without Borders Canada (MSF)':'MSF',"Children's Health Foundation":"Children's Health",'WRHN Foundation':'WRHN','Toronto Humane Society':'Toronto Humane','SickKids Foundation':'SickKids','Royal Alexandra Hospital Foundation':'Royal Alexandra','Alzheimer Society of Canada':'Alzheimer Society','ALS Canada':'ALS','Greenpeace Canada':'Greenpeace','Environmental Defence':'Env. Defence',"Canadian Women's Foundation":"Women's Foundation",'Canadian Health Coalition':'Health Coalition'}
def group(ty,co):
    co=co if isinstance(co,str) else ''; ty=ty if isinstance(ty,str) else ''
    return 'M' if ty=='M' else next((v for v in VO if co.startswith(v)),'V') if ty=='V' else 'W' if WHOLESALE.search(co) else 'L'
def some(a,room=20):      # as many of the names as one line of the card holds, in English and in Chinese
    k=next((k for k in range(len(a),1,-1) if len(', '.join(a[:k])+(f' +{len(a)-k}' if k<len(a) else ''))<=room),1); return ', '.join(a[:k])+(f' +{len(a)-k}' if k<len(a) else ''),'、'.join(a[:k])+(' 等' if k<len(a) else ' ')
def busy(ty): return 'V' if ty=='V' else 'L'
def rows(paths=('../机构号码表.csv','../机构外呼号码.csv')):      # the table made by hand, and the lists that organisations publish themselves (callers.py)
    r=collections.OrderedDict()
    for path in paths:
        for x in csv.DictReader(open(path,encoding='utf-8-sig')):
            n=re.sub(r'\D','',x['number'])[-10:]
            if x['use']=='call' and len(n)==10: r.setdefault(n,collections.OrderedDict())[x['organisation']]=(x['category'],x['note'].split('agency: ')[-1] if 'agency: ' in x['note'] else '')
    return r
class Study:
    def __init__(s,c,shops):
        s.b8={k:(ty,co) for k,ty,co in c.execute("select k,ty,co from b8 where ctry='CA'").fetchall()}; R=rows(); s.nums={n:set(o) for n,o in R.items() if n[:7] in s.b8}; s.orgs=sorted(set().union(*s.nums.values())); s.of={o:[n for n in s.nums if o in s.nums[n]] for o in s.orgs}
        s.g={n:group(*s.b8[n[:7]]) for n in s.nums}; s.z={n:cut([round(shops.get(n[:7],0))],'shops')[0] for n in s.nums}
        f=load(c,'CA'); f=f[f.src!='hidden'].reset_index(drop=True); s.f=f; q=f[(f.g=='spam')&(f.d<pd.Timestamp(SPLIT['CA']))]; k=collections.Counter(group(a,b) for a,b in zip(q.ty,q.co)); s.spam={g:(k[g]+1)/(len(q)+len(G)) for g in G}
        s.sb={}
        for ty in 'VL': p=q[q.ty==ty]; k=collections.Counter(cut(p.nz.round(),'shops')); s.sb[ty]={b:(k[b]+1)/(len(p)+len(BIN)) for b in BIN}
    def learn(s,out=()):      # each organisation counts once; `out` is what the exam hides
        keep=[o for o in s.orgs if o not in out]; W=collections.Counter(); B={'V':collections.Counter(),'L':collections.Counter()}
        for o in keep:
            for n in s.of[o]:
                W[s.g[n]]+=1/len(s.of[o])
                if s.g[n]!='M': B[busy(s.b8[n[:7]][0])][s.z[n]]+=1/len(s.of[o])
        pc={g:(W[g]+2*{'V':.03,'M':.02}.get(g,s.spam[g]))/(len(keep)+2) for g in G}; z=sum(pc.values()); line={g:pc[g]/z/s.spam[g] for g in G}      # smoothed by two organisations' worth of the spam's own spread
        bz={ty:{b:min(CAP,max(1/CAP,(B[ty][b]+3*s.sb[ty][b])/(sum(B[ty].values())+3)/s.sb[ty][b])) for b in BIN} for ty in 'VL'}
        near=collections.defaultdict(set); rented=set()      # a hundred counts when the line is rented from an internet or wholesale company, or serves several organisations; around a hospital's or a bank's own landline sit its other desks
        for n,o in s.nums.items():
            if o-set(out): near[n[:8]]|=o-set(out); rented|={n[:8]} if s.g[n] not in 'LM' else set()
        near={k:o for k,o in near.items() if k in rented or len(o)>1}
        return dict(line=line,busy=bz,near=near)
    def tables(s,out=()):
        L=s.learn(out); h={co:round(L['line'][group(ty,co)],4) for ty,co in set(s.b8.values())}; return dict(line=h,busy={a:{b:round(v,4) for b,v in x.items()} for a,x in L['busy'].items()},near={k:list(some(sorted(SHORT.get(x,x) for x in v))) for k,v in L['near'].items()})
if __name__=='__main__':
    import pickle; from tables import tables; t=tables('2026-12-28','fin_{}.json'); c=duckdb.connect('num.db',read_only=True); s=Study(c,t['shops']); T=s.tables()
    if sys.argv[1]=='exam':
        from card import facts,mix,HONEST; from words import ten; prov=dict(c.execute("select k,prov from b8 where ctry='CA'").fetchall()); lst={n for n, in c.execute('select distinct n from ca').fetchall()}; f=s.f; tr=(f.d<pd.Timestamp(SPLIT['CA'])).values; f['w']=weights(f,[tr,~tr])
        def say(n,C,home=None,own=True):
            x=facts(n,t)
            if not own and x['own']==1: x['own']=0      # its own complaint had not been made yet
            p=mix(x,dict(t,centre=C),home=home,open_=True)[0]; b,_=ten(p); i=max(range(4),key=lambda i:p[i]); return 'spam' if i==0 and p[0]>=.5 else 'centre' if i==1 and p[1]>=.5 else 'either' if p[0]+p[1]>=.5 else 'any' if b[i]<5 else ('spam','centre','business','person')[i]
        def show(name,L,W=None):
            H=collections.Counter()
            for x,w in zip(L,W or [1/len(L)]*len(L)): H[x]+=w
            print(f'{name:<52}',' '.join(f'{k} {H[k]:.2f}' for k in ('centre','spam','either','any','business','person'))); return H
        L=[(say(n,C),1/len(s.of[o])/len(s.orgs),o,s.g[n]) for o in s.orgs for C in [s.tables({o})] for n in s.of[o]]; print(len(s.nums),'numbers,',len(s.orgs),'organisations'); show('call centres, one organisation left out',[x[0] for x in L],[x[1] for x in L]); print('   organisations with at least half their numbers recognised',sum(sum(x[0]=='centre' for x in L if x[2]==o)*2>=len(s.of[o]) for o in s.orgs))
        R=rows(); fam={o:o for o in s.orgs}      # families: a shared call firm or a shared hundred
        def top(o):
            while fam[o]!=o: o=fam[o]
            return o
        J=collections.defaultdict(set)
        for n in s.nums:
            for o in s.nums[n]: J[n[:8]].add(o); a=R[n][o][1]; J[a or n].add(o)
        for g in J.values():
            g=sorted(g)
            for o in g[1:]: fam[top(o)]=top(g[0])
        F=collections.defaultdict(set)
        for o in s.orgs: F[top(o)].add(o)
        L=[(say(n,C),1/len(N)/len(F),s.g[n]) for g in F.values() for C in [s.tables(g)] for N in [[n for n in s.nums if s.nums[n]&g]] for n in N]; print(len(F),'families, the largest of',max(map(len,F.values())),'organisations'); show('call centres, the whole family left out',[x[0] for x in L],[x[1] for x in L]); show('   of these, numbers on rented lines',[x[0] for x in L if x[2] not in 'LM']); show('   of these, numbers on landlines',[x[0] for x in L if x[2]=='L'])
        C=s.tables()
        for home in (None,{'BC'}):
            for name,q in (('complained about since November',f[(f.g=='spam')&~tr]),('offices that are on none of our lists',f[(f.g=='biz')&~f.n.isin(lst)&tr]),('private people',f[(f.g=='ppl')&tr])):
                k=q if name[0]=='c' else q.sample(1500,weights=q.w,random_state=3); w=None
                if home and name[0]!='c': h=HONEST[name[0]=='p']; i=k.n.str[:7].map(prov).isin(home); w=np.where(i,h/i.mean(),(1-h)/(1-i.mean())); w=list(w/w.sum())
                show(('phone in BC: ' if home else '')+name,[say(n,C,home,name[0]!='c') for n in k.n],w)
    if sys.argv[1]=='pack':
        json.dump(T,open('pack/centres.json','w'),ensure_ascii=False,sort_keys=True); print(len(s.nums),'numbers',len(s.orgs),'organisations',len(T['near']),'ranges of 100; line',{g:round(v,2) for g,v in s.learn()['line'].items()},'busy',T['busy'])
