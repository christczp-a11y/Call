# Packs who holds a number into the two files the phone looks things up in. No connection needed, nothing is asked.
#   names.bin  number -> owner: open map, public registers, federal directory, companies' own websites. Names are squeezed with a table of 255 common pieces of up to 8 letters (the idea of FSST, Boncz, Neumann and Leis 2020), so that one name can be read without unpacking the others.
#   us.bin     which American numbers belong to a business: the open map, the chains' own store finders, the health register. No names: they would take 200 MB.
#   med.bin    those of them that stand on the health register.
# Usage: book.py OUT CANADA.tsv TOLLFREE.tsv [WEB.tsv]      lines: number, name, kind, site, page (1 = has a public Facebook page)
import sys,re,struct,array,time,collections,random
from multiprocessing import Pool
MAP,COPIED,REGISTER,DIRECTORY,SITE,SEEN=range(6); PAGE=8      # kind of source, and a flag
def table(sample,rounds=8):
    """The 255 pieces that save most, grown out of single letters."""
    pieces=[bytes([b]) for b in range(256)]; size=0
    for r in range(rounds):
        rule=re.compile(b'|'.join(re.escape(p) for p in sorted(pieces,key=len,reverse=True)),re.S); one=collections.Counter(); two=collections.Counter()
        for s in sample:
            t=rule.findall(s); one.update(t); two.update(a+b for a,b in zip(t,t[1:]) if len(a)+len(b)<=8)
            if r==rounds-1: size+=len(t)
        gain=collections.Counter({p:n*len(p) for p,n in one.items()})
        for p,n in two.items(): gain[p]=max(gain[p],n*len(p))
        pieces=[p for p,_ in gain.most_common(255)]
    return sorted(pieces,key=len,reverse=True)
def squeeze(a):
    names,pieces=a; code={p:bytes([i]) for i,p in enumerate(pieces)}; rule=re.compile(b'|'.join(re.escape(p) for p in pieces)+b'|.',re.S)
    return [rule.sub(lambda m:code.get(m[0]) or b'\xff'+m[0],n) for n in names]
def loosen(b,pieces):
    o=b'';i=0
    while i<len(b):
        if b[i]==255: o+=b[i+1:i+2]; i+=2
        else: o+=pieces[b[i]]; i+=1
    return o
def book(rows,out,jobs=3):      # rows: {number: (text, flags)}
    ks=sorted(rows); T=[re.sub(r'[ \n\r]+',' ',rows[k][0]).encode()[:110].decode('utf8','ignore').encode() for k in ks]; random.seed(5); pieces=table(random.sample(T,min(len(T),40000)))
    step=max(1,len(T)//(jobs*8)+1)
    with Pool(jobs) as p: Z=[z for part in p.map(squeeze,[(T[i:i+step],pieces) for i in range(0,len(T),step)]) for z in part]
    assert all(len(z)<256 for z in Z); assert all(loosen(Z[i],pieces)==T[i] for i in range(0,len(T),997))
    pre=[];start=[];four=array.array('H');flag=bytearray();length=bytearray();check=array.array('I');at=0
    for i,k in enumerate(ks):
        p=int(k[:6])
        if not pre or pre[-1]!=p: pre.append(p); start.append(i)
        if i%32==0: check.append(at)
        four.append(int(k[6:])); flag.append(rows[k][1]); length.append(len(Z[i])); at+=len(Z[i])
    start.append(len(ks)); sym=b''.join(p.ljust(8,b'\0') for p in pieces).ljust(255*8,b'\0')+bytes(len(p) for p in pieces).ljust(255,b'\0')
    with open(out,'wb') as f:
        f.write(struct.pack('<4sIIII',b'BOK2',len(ks),len(pre),len(check),at)); f.write(array.array('I',pre).tobytes()+array.array('I',start).tobytes()+check.tobytes()+four.tobytes()+bytes(flag)+bytes(length)+sym); f.writelines(Z)
    return len(ks),sum(map(len,T)),at
def numbers(ns,out):      # a sorted list of numbers: per six digits, the steps from one to the next in one byte each (255 = the step stands in the two bytes that follow)
    pre=[];start=[];b=bytearray();last=0
    for n in ns:
        p,q=divmod(n,10000)
        if not pre or pre[-1]!=p: pre.append(p); start.append(len(b)); last=-1
        d=q-last-1; last=q
        if d<255: b.append(d)
        else: b+=b'\xff'+struct.pack('<H',d)
    start.append(len(b))
    with open(out,'wb') as f: f.write(struct.pack('<4sIII',b'NUM1',len(ns),len(pre),len(b))+array.array('I',pre).tobytes()+array.array('I',start).tobytes()+bytes(b))
class Book:      # reads names.bin back, one number at a time, as the phone does: number -> (name, kind, site, page) or None
    def __init__(s,path):
        b=s.b=open(path,'rb').read(); m,s.n,p,c,t=struct.unpack_from('<4sIIII',b); assert m==b'BOK2'; A=lambda code,at,k: array.array(code,b[at:at+k*array.array(code).itemsize]); at=20
        s.pre=A('I',at,p); at+=4*p; s.start=A('I',at,p+1); at+=4*(p+1); s.check=A('I',at,c); at+=4*c; s.four=A('H',at,s.n); at+=2*s.n; s.flag=b[at:at+s.n]; at+=s.n; s.len=b[at:at+s.n]; at+=s.n; L=b[at+2040:at+2295]; s.pieces=[b[at+8*i:at+8*i+L[i]] for i in range(255)]; s.text=at+2295; assert s.text+t==len(b)
    def get(s,n):
        from bisect import bisect_left as f
        p,q=divmod(int(n),10000); h=f(s.pre,p)
        if h==len(s.pre) or s.pre[h]!=p: return None
        i=f(s.four,q,s.start[h],s.start[h+1])
        if i==s.start[h+1] or s.four[i]!=q: return None
        a=s.text+s.check[i//32]+sum(s.len[i//32*32:i]); x=loosen(s.b[a:a+s.len[i]],s.pieces).decode().split('\t'); k=s.flag[i]&7
        return ('' if k==SEEN else x[0],k,x[0] if k==SEEN else x[1] if len(x)>1 else '',bool(s.flag[i]&PAGE))
    def numbers(s): return [f'{p}{q:04d}' for p,a,e in zip(s.pre,s.start,s.start[1:]) for q in s.four[a:e]]
class Numbers:      # reads a list made by numbers()
    def __init__(s,path):
        b=s.b=open(path,'rb').read(); m,s.n,p,t=struct.unpack_from('<4sIII',b); assert m==b'NUM1'; s.pre=array.array('I',b[16:16+4*p]); s.start=array.array('I',b[16+4*p:20+8*p]); s.at=20+8*p
    def __contains__(s,n):
        from bisect import bisect_left as f
        p,q=divmod(int(n),10000); h=f(s.pre,p)
        if h==len(s.pre) or s.pre[h]!=p: return False
        i,e,v=s.at+s.start[h],s.at+s.start[h+1],-1
        while i<e and v<q:
            if s.b[i]<255: v+=s.b[i]+1; i+=1
            else: v+=struct.unpack_from('<H',s.b,i+1)[0]+1; i+=3
        return v==q
if __name__=='__main__':
    t0=time.time(); out=sys.argv[1]; R={}; k=collections.Counter()
    for path in sys.argv[2:]:
        for l in open(path,encoding='utf8'):
            n,name,kind,site,page=l.rstrip('\n').split('\t'); kind=int(kind)
            if n in R: k['known already']+=1; continue
            R[n]=(name if kind<SITE else site if kind==SEEN else name+'\t'+site,kind|(PAGE if page=='1' else 0)); k[kind]+=1
    print(dict(k)); print('numbers, letters, squeezed:',book(R,out+'/names.bin'),round(time.time()-t0,1),'s')
