# Chain stores that companies list on their own store finders (AllThePlaces, CC0): number, name, country, spider. Only Canada, the United States and toll-free.
import zipfile,re,sys,json,time; from multiprocessing import Pool
Z='atp/output.zip'; TEL=re.compile(rb'"(?:contact:)?phone": ?"((?:[^"\\]|\\.)*)"'); NUM=re.compile(r'(?:\+?1[ .-]?)?\(?([2-9]\d\d)\)?[ .-]{0,3}([2-9]\d\d)[ .-]?(\d{4})(?!\d)')
def G(k): return re.compile(rb'"'+k+rb'": ?"((?:[^"\\]|\\.)*)"')
NAME,BRAND,CTRY,STATE,OP,WEB,LOC=G(b'name'),G(b'brand'),G(b'addr:country'),G(b'addr:state'),G(b'operator'),G(b'website'),G(b'located_in'); S=lambda m: json.loads(b'"'+m[1]+b'"') if m else ''
def one(names):
    z=zipfile.ZipFile(Z); out=[]
    for nm in names:
        sp=nm.split('/')[-1].replace('.geojson','')
        with z.open(nm) as f:
            for l in f:
                m=TEL.search(l)
                if not m: continue
                c=CTRY.search(l); c=c[1].decode() if c else ''
                if c not in ('US','CA',''): continue
                try: p=S(m)
                except Exception: continue
                if c=='' and '+1' not in p: continue
                n={''.join(x.groups()) for x in NUM.finditer(p)}
                if not n: continue
                nm2=S(NAME.search(l)); br=S(BRAND.search(l)) or S(OP.search(l)); st=S(STATE.search(l)); w=S(WEB.search(l)); w=re.sub(r'^(?:https?:)?//(?:www\.)?','',w).split('/')[0].split('?')[0].lower()[:60]; T=lambda x: re.sub(r'\s+',' ',x)[:90]
                for x in n: out.append((x,T(nm2),T(br),T(w),c,T(st),sp))
    return out
if __name__=='__main__':
    t0=time.time(); z=zipfile.ZipFile(Z); W={l.rstrip('\n').split('\t')[-1] for l in open('atp/na.tsv',encoding='utf8',newline='\n')}; L=sorted((i for i in z.infolist() if i.file_size and i.filename.split('/')[-1].replace('.geojson','') in W),key=lambda i:-i.compress_size); print(len(L),'files',round(sum(i.file_size for i in L)/1e9,1),'GB'); B=[[] for _ in range(60)]
    for k,i in enumerate(L): B[k%60].append(i.filename)
    n=0
    with Pool(3) as p, open('atp/na2.tsv','w') as f:
        for r in p.imap_unordered(one,B): n+=len(r); f.writelines('\t'.join(x)+'\n' for x in r)
    print(n,'rows',round(time.time()-t0),'s')
