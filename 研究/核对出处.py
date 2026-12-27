"""Opens every source page in 机构号码表.csv and checks that the number, and for statements the exact sentence, is still printed there.
Prototype of the daily re-check: a row that fails twice should leave the card."""
import collections, concurrent.futures as cf, csv, html, os, re, sys, urllib.request

TABLE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '机构号码表.csv')
STATEMENT = {'never_calls_from', 'spoof_warning'}
HIDDEN = re.compile(r'(private|blocked|unknown|no caller id|masqu|priv[ée]|confidentiel|inconnu)', re.I)

def letters(s):
    return re.sub(r'[^0-9a-zà-ÿ\u4e00-\u9fff]', '', html.unescape(s).lower())

def page(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (compatible; research-check)', 'Accept-Language': 'en-CA,en,fr'})
    try:
        body = urllib.request.urlopen(req, timeout=15).read(4_000_000).decode('utf8', 'replace')
    except Exception as e:
        return None, str(e)[:60]
    body = re.sub(r'(?is)<(script|style)[^>]*>.*?</\1>', ' ', body)
    return html.unescape(re.sub(r'<[^>]+>', ' ', body)), ''

rows = list(csv.DictReader(open(TABLE, encoding='utf-8-sig')))
urls = sorted({r['source_url'] for r in rows})
with cf.ThreadPoolExecutor(12) as ex:
    pages = dict(zip(urls, ex.map(page, urls)))
result = collections.Counter()
for r in rows:
    text, error = pages[r['source_url']]
    if text is None: state = 'page refused'
    else:
        ok = r['number'] in re.sub(r'\D', '', text) if r['number'] else True
        if r['use'] in STATEMENT: ok = ok and letters(r['quote'])[:120] in letters(text)
        elif not r['number']: ok = bool(HIDDEN.search(text))
        state = 'ok' if ok else 'GONE'
    result[r['use'], state] += 1
    if state != 'ok': print(state, r['use'], r['organisation'], r['number'], r['source_url'], error)
for k, n in sorted(result.items()): print(n, *k)
print(len(rows), 'rows,', len(urls), 'pages')
