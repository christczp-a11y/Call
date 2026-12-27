import sys,re,random,urllib.request,time,csv,subprocess,bisect,gzip
from concurrent.futures import ProcessPoolExecutor,as_completed
from urllib.parse import urlsplit
SP='./'
ins={r[0]+r[1] for r in list(csv.reader(open(SP+'cnac/z/COCodeStatus_ALL.csv',encoding='utf-8-sig',errors='replace')))[2:] if len(r)>2 and r[2]=='In Service'}
TF={'800','888','877','866','855','844','833'}
NP={x[:3] for x in ins}|TF
PAT=r'[2-9][0-9]{2}\)?[-. ]{1,3}[2-9][0-9]{2}[-. ][0-9]{4}'
def one(p):
    data=None
    for t in range(4):
        try: data=urllib.request.urlopen('https://data.commoncrawl.org/'+p,timeout=60).read();break
        except Exception: time.sleep(3*(t+1))
    if data is None: return 0,0,[]
    b=subprocess.run(['gunzip','-c'],input=data,capture_output=True).stdout
    st=[];hs=[]; i=b.find(b'WARC/1.0\r\n')
    while i>=0:
        st.append(i); i=b.find(b'WARC/1.0\r\n',i+10)
    g=subprocess.run(['grep','-aobE',PAT],input=b,capture_output=True,env={'LC_ALL':'C'}).stdout
    by={}
    for ln in g.split(b'\n'):
        o,_,t=ln.partition(b':')
        if not t: continue
        n=re.sub(rb'\D',b'',t).decode()[-10:]
        if len(n)<10 or not(n[:3] in TF or n[:6] in ins): continue
        by.setdefault(bisect.bisect_right(st,int(o))-1,set()).add(n)
    out=[]
    for k,ms in by.items():
        s=st[k]; r=b[s:s+1500]; h,_,bd=r.partition(b'\r\n\r\n')
        u=re.search(rb'WARC-Target-URI: (\S+)',h); u=u.group(1).decode('utf8','replace') if u else ''
        ti=bd.split(b'\n',1)[0][:90].decode('utf8','replace').replace('\t',' ').strip()
        for n in ms: out.append((n,urlsplit(u).hostname or '',len(ms),ti,u[:200]))
    return len(data),len(st)-1,out
if __name__=='__main__':
    ps=open('cc/wet.paths').read().split(); random.seed(7); s=random.sample(ps,int(sys.argv[1]))
    t=time.time();B=P=N=0
    with open('cc/hits.tsv','w') as f, ProcessPoolExecutor(4) as ex:
        for i,fu in enumerate(as_completed([ex.submit(one,p) for p in s]),1):
            b,pg,o=fu.result();B+=b;P+=pg;N+=len(o)
            for r in o: f.write('\t'.join(map(str,r))+'\n')
            if i%10==0: print(i,round(time.time()-t),'s',round(B/1e9,2),'GB',P,'pages',N,'hits',flush=True)
    print('done',i,round(time.time()-t),B/1e9,P,N)
