# Packs the tables into small files a phone can open instantly.
import struct,array,json,os,sys,time,datetime; from tables import tables; import holders,duckdb; from words import P,US,FULL; from mold import age
t0=time.time(); asof=sys.argv[1]; t=tables(asof,'fin_{}.json'); out='pack'; os.makedirs(out,exist_ok=True)
def slot(k): return ((int(k[0])-2)*100+int(k[1:3]))*8000+(int(k[3])-2)*1000+int(k[4:7])        # one slot per 1,000 numbers
N=800*8000; ok=lambda k: k[0]>'1' and k[3]>'1'
hs=sorted({v[1] for v in t['blk'].values()}); hi={h:i for i,h in enumerate(hs)}; cs=['']+sorted({v[2].split(',')[0] for v in t['blk'].values() if v[5]=='CA' and v[2]}); ci={c:i for i,c in enumerate(cs)}
combo={}; a=array.array('H',bytes(2*N))
for k,(ty,co,city,prov,y,ct) in t['blk'].items():
    if ok(k): c=(ty,ct,prov or '',hi[co],ci[(city or '').split(',')[0]] if ct=='CA' else 0,('old','2012','2020').index(age(y or 0)) if ct=='CA' else 0); a[slot(k)]=combo.setdefault(c,len(combo)+1)
open(out+'/blocks.bin','wb').write(a.tobytes())
open(out+'/combos.bin','wb').write(b''.join(struct.pack('<c2sHHB',ty.encode(),p.encode().ljust(2),h,c,g) for ty,ct,p,h,c,g in combo))
s=bytearray(N)
for k,c in t['shops'].items():
    if ok(k): s[slot(k)]=c
open(out+'/shops.bin','wb').write(s)
ra,rb,re_=t['recab']
def q(seg,ty,co): m=ra.get((seg,ty),.6); r,n=rb.get((seg,ty,co),(0,0)); return round((r+20*m)/(n+20),6)
M=t['model']
with open(out+'/holders.txt','w') as f:
    for h in hs: ty=holders.kind(h); f.write('\t'.join([holders.line(h),holders.brand(h),M['CA']['holders'].get(h,'~1'),M['US']['holders'].get(h,'~1'),str(q('CA',ty,h)),str(q('US',ty,h)),str(t['centre']['line'].get(h,0))])+'\n')
open(out+'/centres.tsv','w').write(''.join('\t'.join((k,*v))+'\n' for k,v in sorted(t['centre']['near'].items())))      # hundreds of numbers where a call centre is known to be, and for whom it rings
open(out+'/cities.txt','w').write('\n'.join(cs))
ks=sorted(set(t['h365'])|set(re_)); u=lambda v:min(65535,int(v))
open(out+'/heat.bin','wb').write(b''.join(struct.pack('<IHHHH',int(k),u(t['h30'].get(k,0)),u(t['h365'].get(k,0)),*map(u,re_.get(k,(0,0)))) for k in ks))
open(out+'/own.bin','wb').write(b''.join(struct.pack('<QHH',int(n),u(v[0]),u(v[1])) for n,v in sorted(t['own'].items())))
with open(out+'/areas.txt','w') as f:
    for n,(ct,loc,sv,tz,_,day) in sorted(t['npa'].items()):
        if sv=='Y' or day: f.write(f"{n}\t{ct}\t{FULL.get(loc,'') if ct=='CANADA' else {'CNMI':'MP'}.get(loc,loc if len(loc)==2 else '')}\t{(datetime.date.fromisoformat(day)-datetime.date(2020,1,1)).days if day else ''}\n")      # last column: opens on this day, counted from 2020-01-01
open(out+'/prefixes.txt','w').write('\n'.join(sorted(t['pfx_all'])))      # Canadian prefixes that exist
json.dump({'asof':asof,'seg':{s:{'b':{g:M[s][g]['b'] for g in ('biz','ppl') if g in M[s]},'w':{g:M[s][g]['w'] for g in ('biz','ppl') if g in M[s]},'times':M[s]['times']} for s in M},'rec':{'|'.join(k):round(v,6) for k,v in ra.items()},'busy':t['centre']['busy']},open(out+'/model.json','w'),ensure_ascii=False)
if len(sys.argv)>2:
    c=duckdb.connect('nb.db',read_only=True); r=c.execute("select n,name from m where name is not null and length(name)>0 order by n").fetchall()
    keys=array.array('Q'); off=array.array('I'); blob=bytearray()
    for n,nm in r: keys.append(int(n)); off.append(len(blob)); blob+=nm.encode()
    off.append(len(blob)); open(out+'/names.bin','wb').write(struct.pack('<Q',len(r))+keys.tobytes()+off.tobytes()+bytes(blob)); print('names',len(r))
print('combos',len(combo),'holders',len(hs),'cities',len(cs),{f:os.path.getsize(out+'/'+f) for f in sorted(os.listdir(out))},round(time.time()-t0,1))
