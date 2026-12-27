# Numbers an organisation (or the police) has spoken about on its own page, one line each: number, kind, name, source site, year-month.
# kinds: fake = named as a scammer's number; never = "we never call from it"; copied = "scammers copy it"; calls = "we call from it"; line = printed as its contact number
import csv,re; from urllib.parse import urlparse
RANK={'fake':0,'never':1,'copied':2,'calls':3,'line':4}; KIND={'never_calls_from':'never','spoof_warning':'copied','call':'calls','official_line':'line'}; best={}
def site(u): h=urlparse(u).netloc; return re.sub(r'^(www|amp|app|toronto|atlantic|vancouverisland|newsroom)\.','',h)
def put(n,k,name,url,date):
    n=re.sub(r'\D','',n)[-10:]
    if len(n)==10 and (n not in best or RANK[k]<RANK[best[n][0]]): best[n]=(k,name.strip(),site(url),(date or '')[:7])
for r in csv.DictReader(open('../机构号码表.csv',encoding='utf-8-sig')):
    if r['use'] in KIND and r['number']: put(r['number'],KIND[r['use']],r['organisation'],r['source_url'],r['date'])
for r in csv.DictReader(open('公开点名的号码.csv')):
    if r['kind']=='spoofed': put(r['number'],'copied',re.sub(r"\s*\(.*?\)|\s+(detachment|main line|complaint line|non-emergency line|main|Burquitlam Community Police Office|Community Police Office)\b.*$",'',r['organisation_or_topic'].split(',')[0]),r['source_url'],r['date'])
    else: put(r['number'],'fake','Hydro One',r['source_url'],'2026-12')
if __name__=='__main__':
    import collections
    with open('pack/official.tsv','w') as f:
        for n,v in sorted(best.items()): f.write('\t'.join((n,*v))+'\n')
    print(len(best),collections.Counter(v[0] for v in best.values())); print([ (n,)+v for n,v in best.items() if v[0] in ('fake','never','copied')])
