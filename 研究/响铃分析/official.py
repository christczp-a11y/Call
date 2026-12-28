# Numbers an organisation (or the police) has spoken about on its own page, one line each: number, kind, name, source site, year-month, what the calls are about.
# kinds: fake = named as a scammer's number; never = "we never call from it"; copied = "scammers copy it"; calls = "we call from it"; line = printed as its contact number
import csv,re; from urllib.parse import urlparse
RANK={'fake':0,'never':1,'copied':2,'calls':3,'line':4}; KIND={'never_calls_from':'never','spoof_warning':'copied','call':'calls','official_line':'line'}; best={}
# what such calls are about, where the page says so: d donations, s survey, c debt, f card alerts, v medical exam for veterans, m offers for members
ABOUT={'d':('募捐','donations'),'s':('做调查','a survey'),'c':('催收欠款','a debt'),'f':('银行卡异常提醒','a card-fraud alert'),'v':('退伍军人体检','a VA medical exam'),'m':('向会员推销','offers for members'),'n':('学校通知','school notices')}
TRADE={'charity':'d','hospital foundation':'d','survey':'s','collection':'c'}; ONE={'CIBC':'f','Simplii Financial':'f','Scotiabank':'f','Bank card fraud alerts':'f','Credit card fraud alerts':'f','CAA-Quebec':'m','Carbon School District':'n','Dixon Public Schools':'n','Avon Maitland school board':'n','Kids Help Phone':'d','Statistics Canada':'s','NRECA co-op survey':'s','GreatBlue Research':'s','Alzheimer Society of Canada':'d'}
def about(org,trade): return ONE.get(org) or ('v' if '(VA exams)' in org else 'd' if trade=='school' else TRADE.get(trade,''))
def site(u): h=urlparse(u).netloc; return re.sub(r'^(www|amp|app|toronto|atlantic|vancouverisland|newsroom)\.','',h)
def put(n,k,name,url,date,what=''):
    n=re.sub(r'\D','',n)[-10:]
    if len(n)==10 and (n not in best or RANK[k]<RANK[best[n][0]]): best[n]=(k,name.strip(),site(url),(date or '')[:7],what)
for r in (x for path in ('../机构号码表.csv','../机构外呼号码.csv') for x in csv.DictReader(open(path,encoding='utf-8-sig'))):
    if r['use'] in KIND and r['number']: put(r['number'],KIND[r['use']],r['organisation'],r['source_url'],r['date'],about(r['organisation'],r['category']) if r['use']=='call' else '')
for r in csv.DictReader(open('公开点名的号码.csv')):
    if r['kind']=='spoofed': put(r['number'],'copied',re.sub(r"\s*\(.*?\)|\s+(detachment|main line|complaint line|non-emergency line|main|Burquitlam Community Police Office|Community Police Office)\b.*$",'',r['organisation_or_topic'].split(',')[0]),r['source_url'],r['date'])
    else: put(r['number'],'fake','Hydro One',r['source_url'],'2026-12')
import centres      # one call centre, several clients: name them all, as far as they fit
for n,o in centres.rows().items():
    if len(o)>1 and best[n][0]=='calls': s=[centres.SHORT.get(x,x) for x in o]; best[n]=(best[n][0],', '.join(s[:2])+(f' +{len(s)-2}' if len(s)>2 else ''))+best[n][2:]
if __name__=='__main__':
    import collections
    with open('pack/official.tsv','w') as f:
        for n,v in sorted(best.items()): f.write('\t'.join((n,*v))+'\n')
    print(len(best),collections.Counter(v[0] for v in best.values())); print([ (n,)+v for n,v in best.items() if v[0] in ('fake','never','copied')])
