import asyncio,aiohttp,ssl,os,sys,re,zlib,time,random,html,collections
from concurrent.futures import ProcessPoolExecutor
SRC,OUT,CONC,LIMIT=sys.argv[1],sys.argv[2],int(sys.argv[3]),float(sys.argv[4])   # LIMIT seconds
NPA=set(open('cc/npa.txt').read().split()); TF={'800','888','877','866','855','844','833'}
R=re.compile(r'(?<![\d.\-/=&%#_])(?:\+?1[\s.\-\u00a0\u2011]{0,2})?\(?([2-9]\d{2})\)?[\s.\-\u00a0\u2011\u2013/]{0,3}([2-9]\d{2})[\s.\-\u00a0\u2011\u2013]{0,2}(\d{4})(?![\d%])')
TEL=re.compile(r'''href\s*=\s*["']?\s*tel:([^"'>\s?;]{7,40})''',re.I)
T=re.compile(r'<title[^>]*>(.*?)</title>',re.I|re.S); SN=re.compile(r'''<meta[^>]+property=["']og:site_name["'][^>]*content=["']([^"']{2,120})''',re.I)
JN=re.compile(r'"telephone"\s*:\s*"([^"]{7,30})"'); SC=re.compile(r'<(script|style|noscript|svg)[^>]*>.*?</\1>',re.I|re.S); TAG=re.compile(r'<[^>]+>')
FAX=re.compile(r'(fax|télécopieur|telecopieur|téléc)',re.I)
def norm(s):
    d=re.sub(r'\D','',s); d=d[1:] if len(d)==11 and d[0]=='1' else d
    return d if len(d)==10 and (d[:3] in NPA or d[:3] in TF) and d[3] in '23456789' and d[4:6]!='11' and d[3:6]!='555' else None
def parse(job):
    meta,raw=job
    try:
        b=zlib.decompressobj(31).decompress(raw,3_000_000); i=b.find(b'\r\n\r\n'); j=b.find(b'\r\n\r\n',i+4); hd=b[i+4:j].lower(); body=b[j+4:]
        m=re.search(rb'charset=["\']?([\w\-]+)',hd+body[:3000].lower()); cs=(m.group(1).decode() if m else 'utf-8')
        try: s=body.decode(cs,'replace')
        except LookupError: s=body.decode('utf-8','replace')
    except Exception: return meta,None
    src=collections.OrderedDict()
    for x in TEL.findall(s):
        n=norm(html.unescape(x).replace('%20',''))
        if n: src.setdefault(n,set()).add('t')
    for x in JN.findall(s):
        n=norm(x)
        if n: src.setdefault(n,set()).add('j')
    tx=TAG.sub(' ',SC.sub(' ',s)); tx=html.unescape(tx)
    for m in R.finditer(tx):
        n=norm(''.join(m.groups()))
        if n: src.setdefault(n,set()).add('f' if FAX.search(tx[max(0,m.start()-22):m.start()]) else 'x')
    t=T.search(s); t=re.sub(r'\s+',' ',html.unescape(t.group(1))).strip()[:140] if t else ''
    o=SN.search(s); o=re.sub(r'\s+',' ',html.unescape(o.group(1))).strip()[:100] if o else ''
    return meta,(t,o,[(n,''.join(sorted(f))) for n,f in src.items()])
async def main():
    jobs=[l.rstrip('\n').split('\t') for l in open(SRC)]; done=set()
    if os.path.exists(OUT+'.done'): done=set(open(OUT+'.done').read().split())
    jobs=[j for j in jobs if j[2]+':'+j[3] not in done]; t0=time.time(); st=collections.Counter()
    ctx=ssl.create_default_context(cafile='/root/.ccr/ca-bundle.crt'); q=asyncio.Queue(); [q.put_nowait(j) for j in jobs]
    ex=ProcessPoolExecutor(2); f=open(OUT,'a'); fd=open(OUT+'.done','a'); loop=asyncio.get_running_loop(); pend=set(); pause=[0.0]; nxt=[time.time()]; RATE=float(sys.argv[5])
    def write(fut):
        pend.discard(fut)
        try: rs=fut.result()
        except Exception: st['parse_fail']+=1; return
        for (h,k,fn,off,u),r in rs:
            fd.write(fn+':'+off+'\n'); st['ok']+=1
            if r is None: st['bad']+=1; continue
            t,o,ns=r; st['with']+=bool(ns)
            f.write('\t'.join([h,k,u,t.replace('\t',' '),o.replace('\t',' '),str(len(ns)),','.join(n+':'+x for n,x in ns)])+'\n')
    async with aiohttp.ClientSession(trust_env=True,connector=aiohttp.TCPConnector(limit=CONC,ssl=ctx),timeout=aiohttp.ClientTimeout(total=40)) as s:
        async def w():
            buf=[]
            while not q.empty() and time.time()-t0<LIMIT:
                if pause[0]>time.time(): await asyncio.sleep(pause[0]-time.time()+random.random())
                j=q.get_nowait(); h,k,fn,off,ln,u=j; a=int(off); b=a+int(ln)-1
                if int(ln)>600000: st['big']+=1; continue
                for a_ in range(4):
                    t=max(nxt[0],time.time()); nxt[0]=t+1/RATE; await asyncio.sleep(max(0,t-time.time()))
                    if pause[0]>time.time(): await asyncio.sleep(pause[0]-time.time()+random.random())
                    try:
                        async with s.get('https://data.commoncrawl.org/'+fn,headers={'Range':f'bytes={a}-{b}'}) as r:
                            if r.status==206: buf.append(((h,k,fn,off,u),await r.read())); break
                            st[r.status]+=1; pause[0]=max(pause[0],time.time()+60)
                    except Exception as e: st[type(e).__name__]+=1
                    await asyncio.sleep(1.5*2**a_+random.random())
                if len(buf)>=20:
                    fu=loop.run_in_executor(ex,many,buf); pend.add(fu); fu.add_done_callback(write); buf=[]
                    while len(pend)>60: await asyncio.sleep(.1)
            if buf: fu=loop.run_in_executor(ex,many,buf); pend.add(fu); fu.add_done_callback(write)
        async def rep():
            while True:
                await asyncio.sleep(60); print(round(time.time()-t0),'s left',q.qsize(),dict(st),flush=True)
        r=asyncio.create_task(rep()); await asyncio.gather(*[w() for _ in range(CONC)])
        while pend: await asyncio.sleep(.2)
        r.cancel()
    await asyncio.sleep(.3); f.close(); fd.close(); print('END',round(time.time()-t0),'s left',q.qsize(),dict(st),flush=True)
def many(js): return [parse(j) for j in js]
if __name__=='__main__': asyncio.run(main())
