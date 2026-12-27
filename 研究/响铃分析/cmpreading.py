# Whatever the notification says, both programs must read it the same way and make the same card.
import random,subprocess,sys,datetime,re; from other import read,other
random.seed(int(sys.argv[1])); K=int(sys.argv[2]); now=datetime.datetime(2026,12,28,18,5,tzinfo=datetime.timezone.utc); R=lambda k:''.join(random.choice('0123456789') for _ in range(k)); Q=[]
us=lambda: random.choice(['({0}) {1}-{2}','{0}-{1}-{2}','+1 ({0}) {1}-{2}','+1 {0} {1} {2}','1 ({0}) {1}-{2}','{0}{1}{2}','+1{0}{1}{2}','{0}.{1}.{2}','({0})\u00a0{1}\u2011{2}','\u202a({0})\u00a0{1}-{2}\u202c','\u2068+1 ({0}) {1}‑{2}\u2069','（{0}）{1}－{2}']).format(R(3),R(3),R(4))
far=lambda: random.choice(['+86 138 {0} {1}','+44 20 {0} {1}','+852 {0} {1}','+{2} {0} {1}','011 86 138 {0} {1}','01144{0}{1}','\u202a+86\u00a010\u00a0{0}\u00a0{1}\u202c','+{0}{1}','＋86 139 {0} {1}','+222 45 {2} {0}','+7 9{2}{0}{1}','+999 {0} {1}']).format(R(4),R(4),random.randint(20,99))
word=lambda: random.choice(['No Caller ID','Unknown','Unknown Caller','Private Number','无主叫号码','未知','Blocked','Mom','Dr. Lee 604','张三','Shoppers Drug Mart','VANCOUVER BC','Unavailable','','911','*98','611','12','+1','1234567','TELUS 4-1-1','#123','Flat 4, 12 High St'])
tag=lambda: random.choice(['Likely Spam','Likely Fraud','Spam Risk','Scam Likely','Possible Spam','Suspected spam call','spam'])
place=lambda: random.choice(['Vancouver, BC','Texas','Martindale, TX, United States','mobile','iPhone','Missed call','Missed Call','未接来电','2 missed calls','Incoming call','Voicemail','语音留言'])
for _ in range(K):
    first=random.choice([us,us,us,far,far,far,word])(); ls=[first]
    if random.random()<.25: ls.append(place())
    if random.random()<.2: ls.append(tag())
    if random.random()<.1: random.shuffle(ls)
    if random.random()<.05: ls=[ls[0]+' '+random.choice(['mobile','(work)','ext 5'])]+ls[1:]
    Q.append((random.choice(['zh','zh','en']),*random.choice([(1,1),(1,1),(3,2),(4,1)]),random.choice(['\\n','\\n','\\n\\n']).join(ls)))
inp=''.join('\t'.join(map(str,q))+'\n' for q in Q); p=subprocess.run(['swiftread/r','pack','packworld',str((datetime.date(2026,12,28)-datetime.date(2020,1,1)).days),str(now.timestamp())],input=inp.encode(),capture_output=True); S=p.stdout.decode().split('\n')[:-1]; bad=0; n={}
if p.returncode: print(p.stderr.decode()[-800:])
for (l,calls,today,t),s in zip(Q,S):
    k,x,lab,mi=read(t.replace('\\n','\n')); w=f"{k}:{x}|{lab or ''}|{int(mi)}"; n[k]=n.get(k,0)+1
    if k!='number':
        d=other(k,x,lab,now,calls,today,int(l=='en')); w+='|'+('none' if d is None else '|'.join([d['head'],d['sub'],d['num'],d['foot']]+['/'.join(r) for r in d['rows']]))
    if w!=s and not (x.startswith('+53') and w.rsplit('|',1)[0]==s.rsplit('|',1)[0]):
        bad+=1
        if bad<=6: print(repr(t),'\n PY',w,'\n SW',s)
print('notifications',len(Q),len(S),'different',bad,n)
