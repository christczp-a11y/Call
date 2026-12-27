# Numbers that our own tables do not know: what does Apple's map add to the web search?
import json,re,sys,struct,bisect,collections
sys.path.insert(0,'.'); import look
op=lambda p: open(p,encoding='utf-8',errors='replace')
pr={l.split('\t')[1]:l.rstrip('\n').split('\t') for l in op('../probe_list.tsv')}
ap={}
for l in op('../maps1.log'):
    m=re.search(r'ROW (\S+) (\d{10}) (yes|no) (\S+)',l)
    if m: ap[m[2]]=(m[1],m[3],m[4])
web={}
for f in ('par1.jsonl','par2.jsonl','par3.jsonl'):
    for l in op(f): d=json.loads(l); web[d['n']]=bool(look.hits(d['n'],d['t']))
raw=open('/home/user/Call/测试应用/Generated/Data/names.bin','rb').read(); c=struct.unpack('<Q',raw[:8])[0]
nums=struct.unpack(f'<{c}Q',raw[8:8+8*c])
def isknown(n): i=bisect.bisect_left(nums,int(n)); return i<c and nums[i]==int(n)
un=[n for n in ap if not isknown(n)]
print('asked Apple, not in our tables:',collections.Counter(ap[n][0] for n in un),'found by Apple:',collections.Counter(ap[n][0] for n in un if ap[n][1]=='yes'))
for n in un:
    if ap[n][1]=='yes': print(n,ap[n],'web',web.get(n,'not asked'),pr[n][2][:90])
both=[n for n in un if n in web]; print('same numbers asked of both, unknown to us:',len(both),'apple',sum(ap[n][1]=='yes' for n in both),'web',sum(web[n] for n in both),'either',sum(web[n] or ap[n][1]=='yes' for n in both))
