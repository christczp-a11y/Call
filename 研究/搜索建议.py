"""Asks Google's public search suggestions which "does X call you / why is X calling me" questions people type about 40 often-faked organisations.
Suggestions reflect real searches (support.google.com/websearch/answer/7368877) but say nothing about how many people search."""
import concurrent.futures as cf, json, re, urllib.parse, urllib.request

ORGS = ['CRA','Service Canada','RBC','TD','Scotiabank','CIBC','BMO','National Bank','Desjardins','Simplii','Tangerine','CBSA','IRCC','Statistics Canada','RCMP','police','Rogers','Bell','Telus','Fido','Freedom Mobile','Amazon','Apple','Microsoft','Google','Canada Post','Purolator','FedEx','UPS','DHL','BC Hydro','Hydro One','Enbridge','Interac','Visa','Mastercard','PayPal','Equifax','Chinese consulate','Chinese embassy']
ASK = ['does {} call you','will {} call you','would {} call you','is {} calling me','{} scam call','{} fraud department call','does {} ask for verification code','why is {} calling me','how to know if {} is calling']

def suggest(q):
    u = 'https://suggestqueries.google.com/complete/search?client=firefox&hl=en&gl=ca&q=' + urllib.parse.quote(q)
    r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=10)
    return json.loads(r.read().decode('latin-1'))[1]

with cf.ThreadPoolExecutor(6) as ex:
    seen = {x.lower() for s in ex.map(suggest, [a.format(o) for o in ORGS for a in ASK]) for x in s}
total = 0
for o in ORGS:
    k = re.escape(o.lower())
    p = re.compile(r'^(does|do|can|will|would|is|are|why is|why are|why does)\b.*\b' + k + r'\b.*\b(call|calls|calling|phone) (you|me|u)\b|^(does|do|will|would)\b.*\b' + k + r'\b.*\b(ask|asking)\b.*\b(code|password|pin|info)')
    hits = sorted(x for x in seen if p.search(x)); total += bool(hits)
    print(o, len(hits), hits[:3])
print(total, 'of', len(ORGS), 'organisations have such a question')
print('about hidden numbers:', sorted(x for x in seen if re.search('private number|no caller id|blocked number', x)))
