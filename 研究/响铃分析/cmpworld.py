# The phone's analysis of foreign numbers against Google's own library, on real-looking and on random numbers from every country.
import random,subprocess,sys,datetime; from world import *
random.seed(int(sys.argv[1])); K=int(sys.argv[2]); now=datetime.datetime(2026,12,28,18,5,tzinfo=datetime.timezone.utc); Q=[]
R=lambda k:''.join(random.choice('0123456789') for _ in range(k))
for cc,regs in pn.COUNTRY_CODE_TO_REGION_CODE.items():
    if cc==1: continue
    for r in regs:
        m=pn.PhoneMetadata.metadata_for_region(r,None) if r!='001' else pn.PhoneMetadata.metadata_for_nongeo_region(cc,None)
        ex=[d.example_number for d in (m.fixed_line,m.mobile,m.toll_free,m.premium_rate,m.shared_cost,m.personal_number,m.voip,m.pager,m.uan,m.voicemail) if d is not None and d.example_number]
        for e in ex:
            for _ in range(K): i=random.randint(1,len(e)); Q.append(f'+{cc}'+e[:i]+R(len(e)-i))
        for _ in range(K): Q.append(f'+{cc}'+R(random.randint(5,12)))
Q+=['+'+random.choice('23456789')+R(random.randint(6,13)) for _ in range(3000)]
Q=[(q,random.random()<.4) for q in Q]
p=subprocess.run(['swiftworld/w','packworld',str(now.timestamp())],input=''.join(('e' if en else 'z')+q+'\n' for q,en in Q).encode(),capture_output=True); S=p.stdout.decode().splitlines(); bad=0; val=0
for (q,en),s in zip(Q,S):
    d=world(q,now,int(en)); w='|'.join([d['head'],d['sub'],d['foot']]+[a+'/'+b for a,b,_ in d['rows']]); val+=len(d['rows'])>2
    if q.startswith('+53') and w.split('|')[:-1]==s.split('|')[:-1]: cuba=globals().get('cuba',0)+1; continue      # two versions of the time-zone tables disagree about Cuba
    if w!=s:
        bad+=1
        if bad<=5: print(q,'\n PY',w,'\n SW',s)
print('Cuba clock',globals().get('cuba',0)); print('numbers',len(Q),len(S),'different',bad,'with a real number',val,p.stderr.decode().strip())
