# How many numbers that people complained about would the new book call by a name? And who are they?
import sys,collections; sys.path[:0]=['.']; import duckdb; from book import Book; c=duckdb.connect('num.db',read_only=True); A=Book('pack_06/names.bin') if __import__('os').path.exists('pack_06/names.bin') else None; B=Book('pack2/names.bin'); D=Book('pack3/names.bin'); K={0:'map',1:'copied',2:'register',3:'directory',4:'own site',5:'some page'}; ex=[]
for seg in ('CA','TF'):
    N=[n for n, in c.execute(f"select distinct n from ff where seg='{seg}' and g='spam' and d>=date '2026-07-01'").fetchall()]
    for w,X in (('app now',A),('second',B),('third',D)):
        if X is None: continue
        H=collections.Counter(); 
        for n in N:
            b=X.get(n); H[K[b[1]] if b else '-']+=1
            if w=='third' and b and b[1]==4 and (not B.get(n) or B.get(n)[1]!=4): ex.append((n[:6],b[0],b[2]))
        print(seg,len(N),w,{k:f'{v/len(N):.2%}' for k,v in H.most_common() if k!='-'})
print(len(ex),'newly named complained numbers'); [print(*x,sep=' | ') for x in ex[:60]]
