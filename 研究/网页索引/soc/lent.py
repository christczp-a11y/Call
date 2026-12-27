# The Swift rules on borrowed names, read from the app's own source, so that both sides say the same.
import re,unicodedata
import os; APP=os.environ['REPO']+'/测试应用/Facts/'
src=open(APP+'NumberFacts.swift',encoding='utf8').read(); web=open(APP+'WebTrace.swift',encoding='utf8').read()
def fold(s): return ''.join(ch for ch in unicodedata.normalize('NFKD',s) if not unicodedata.combining(ch)).lower()
EMPTY=set(fold(re.search(r'static let empty: Set<String> = parted\(fold\("""(.*?)"""',web,re.S).group(1)).split())|{'inc','ltd','llc','ltee','corp','co','com','ca','org','net'}
def words(s): return re.findall(r'[^\W_]+',fold(s))
def telling(s):
    a=set(words(s)); f={w for w in a if len(w)>1 and w not in EMPTY}; return f or a
B=[]
for part in re.split(r'[;\n]',re.search(r'private static let borrowed.*?"""(.*?)"""',src,re.S).group(1)):
    if ':' in part: a,b=part.split(':'); a=a.strip(); B.append((telling(a.replace('=','')),a.startswith('='),b.split(),' '+a.replace('=','')+' '))
DESK=set(re.findall(r'"([^"]+)"',re.search(r'private static let desk[^\[]*\[(.*?)\]',src,re.S).group(1)))
KIND=re.compile(r'(?i)\b(rcmp|police|gendarmerie|consulate|consulat|embassy|ambassade|revenue agency|credit union|caisse|banque|(?<!food )(?<!blood )bank)\b')
def lent(name,host):      # None: an ordinary name; True: often borrowed and the site is theirs; False: borrowed, and the site is somebody else's
    a=telling(name); w=a-DESK; th=lambda s: any(host==x or host.endswith('.'+x) for x in s)
    sp=' '+' '.join(words(name))+' '; k=[b for b in B if ((b[0]==w or b[0]==a) if b[1] else b[3] in sp)]
    if k: return any(th(b[2]) for b in k)
    return True if KIND.search(name) else None
HELP=re.compile(r'(?i)\b(customer (service|care|support)|(tech|technical|printer|email|antivirus) support|support (number|phone|team|service)|help ?line|help ?desk|toll ?free|(phone|contact|helpline|support) number)\b')
if __name__=='__main__':
    print(len(B),'borrowed names',sorted(EMPTY)[:12],len(DESK)); print(lent('Amazon','amazon.com'),lent('Microsoft Support','x.com'),lent('TD Bank','td.com'),lent('Red Wing',''),lent('Food Bank',''))
