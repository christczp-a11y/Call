# The home-made screen against Apple's: heights card by card, and how much of the picture differs. Usage: python3 compare.py APPLE/check.txt OURS/check.txt [APPLE/cards OURS/pictures]
import sys,re
def cards(f): return {m[1]:(int(m[2]),m[3]) for m in re.finditer(r'^CARD (\S+) (\d+) pt \| (.*)$',open(f,encoding='utf8').read(),re.M)}
a,b=cards(sys.argv[1]),cards(sys.argv[2]); both=[n for n in a if n in b]; same=[n for n in both if a[n][1]==b[n][1]]
print(len(a),'cards from Apple,',len(b),'from here,',len(both),'with the same name,',len(same),'with the same text')
d={n:b[n][0]-a[n][0] for n in same}; from collections import Counter
print('height here minus height there, in points:',dict(sorted(Counter(d.values()).items())))
for n in same:
    if d[n]: print('  ',n,a[n][0],'there',b[n][0],'here |',a[n][1][:110])
for n in both:
    if n not in same: print('   other text:',n,a[n][0],b[n][0],'|',b[n][1][:150])
if len(sys.argv)>3:
    from PIL import Image,ImageChops
    r=[]
    for n in same:
        x,y=(Image.open(f'{p}/{n}.png').convert('L') for p in sys.argv[3:5]); w,h=min(x.width,y.width),min(x.height,y.height); z=ImageChops.difference(x.crop((0,0,w,h)),y.crop((0,0,w,h)))
        r.append((sum(z.histogram()[128:])/(w*h),n))
    r.sort(); print('share of pixels that differ clearly: median',f'{r[len(r)//2][0]:.1%}','worst',[(n,f'{v:.1%}') for v,n in r[-4:]])
