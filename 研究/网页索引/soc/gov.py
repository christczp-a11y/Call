# Whose numbers do criminals like to show? Banks and governments among the names of the map that the map's own categories miss, and the offices of the American Social Security Administration, which stand in private directories only (its own site turns this machine away).
# Writes soc/in_gov.tsv, which book.py reads first: number, name, kind 1 (often copied), site, page.
import sys,re,collections,duckdb; sys.path[:0]=['soc']; from lent import KIND,telling
GOV=re.compile(KIND.pattern[KIND.pattern.index('|^(the )?')+1:],re.I)      # the second half of the rule: governments
BANK=re.compile(r"(?i)^(the )?(banque nationale|national bank( of canada| financial| independent network| direct brokerage)?\b|financi[eè]re banque nationale|bmo( bank| nesbitt| financ| groupe| private| insurance| assurance| capital|$)|cibc( branch| financial| wood gundy| business| private| imperial| investor| banking|$)|rbc( royal| insurance| assurance| dominion| wealth| ph&n| financ| investments?| banque| direct|$)|td( bank| canada trust| wealth| insurance| assurance| waterhouse| direct|$)|scotia(bank| ?mcleod| wealth)|banque (laurentienne|scotia|de montr[eé]al|royale)|laurentian bank|royal bank of canada|hsbc\b|tangerine bank|caisses? (desjardins|populaire|groupe|alliance|financ))|\b(rbc dominion (securities|valeurs)|cibc wood gundy|bmo nesbitt burns|td bank (private|wealth)|rbc (insurance|financial planning|royal bank)|bmo financial planner|national bank financial|valeurs mobili[eè]res banque|royal bank of canada)\b|\bcredit union( limited| ltd\.?| atm| -.*|, .*)?$")
NOT=re.compile(r'(?i)\b(theat\w+|arena|stadium|cin[eé]ma|convention|oil servicing|painting|aquatics?|place des)\b')      # halls that carry a bank's name
R={}; k=collections.Counter()
for f in ('soc/in_ca.tsv','soc/in_tf.tsv'):
    for l in open(f,encoding='utf8'):
        n,name,kind,site,page=l.rstrip('\n').split('\t')
        if kind=='0' and (GOV.search(name) or BANK.search(name) and not NOT.search(name)): R[n]=(name,site,page); k['government' if GOV.search(name) else 'bank']+=1
c=duckdb.connect('idx/idx3.db' if len(sys.argv)<2 else sys.argv[1],read_only=True)
LISTS="('prepareforsocialsecurity.com','socialsecurityofficesnearme.com','ssofficelocation.org','ssofficelocation.com','socialsecurityoffices.info','socialsecurityoffices.us','socialsecuritybranch.com')"
# Checked on the 416 that stand on the map as well: 389 are called Social Security there, 25 more "Federal Building", "Office of Disability Adjudication" and the like. A number on many pages of such a site is a hotline: the office's own stand on a few.
known={}; [known.setdefault(l.split('\t')[0],l.rstrip('\n').split('\t')) for f in ('soc/in_ca.tsv','soc/in_tf.tsv') for l in open(f,encoding='utf8')]
for n,h,pg in c.execute(f"select n,count(distinct h),max(pages) from p where h in {LISTS} group by 1").fetchall():
    if n in R or pg>40 or n in known and known[n][2]!='0': continue
    if n in known: R[n]=(known[n][1].replace('ssa.gov','Social Security Administration'),known[n][3],known[n][4]); k['on the map under another name']+=1
    else: R[n]=('Social Security Administration','','0'); k[f'Social Security, in {min(h,3)} directories'+(' or more' if h>2 else '')]+=1
open('soc/in_gov.tsv','w',encoding='utf8').write(''.join(f'{n}\t{a}\t1\t{s}\t{p}\n' for n,(a,s,p) in sorted(R.items()))); print(len(R),dict(k))
if len(sys.argv)>2: x=collections.Counter(a for a,_,_ in R.values()); print(' ; '.join(f'{a} {b}' for a,b in x.most_common(60))); import random; random.seed(1); print(random.sample([a for a in x if BANK.search(a)],80))
