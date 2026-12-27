"""Opens every page in 机构原话表.csv and checks that the sentence is still there word for word, and that the official phone is still printed on its page."""
import collections, concurrent.futures as cf, csv, html, os, re, subprocess, sys

TABLE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '机构原话表.csv')

def letters(s):
    return re.sub(r'[^0-9a-zà-ÿ\u4e00-\u9fff]', '', html.unescape(s).lower())

def page(url):
    r = subprocess.run(['curl', '-s', '-m', '25', '-L', '-A', 'Mozilla/5.0 (compatible; research-check)', '-w', '\n%{http_code}', url], capture_output=True)
    body = r.stdout.decode('utf8', 'replace')
    raw, code = body[:-4], body[-3:]
    plain = re.sub(r'(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>', ' ', raw)
    # some sites keep the text inside JSON, so the raw page is searched as well
    return code, [letters(re.sub(r'<[^>]+>', ' ', plain)), letters(re.sub(r'\\u003c[^>]*?\\u003e|<[^>]+>', ' ', raw.replace('\\"', '"').replace('\\n', ' ')))]

rows = list(csv.DictReader(open(TABLE, encoding='utf-8-sig')))
urls = sorted({r['source_url'] for r in rows} | {r['phone_url'] for r in rows if r['phone_url']})
with cf.ThreadPoolExecutor(12) as ex:
    pages = dict(zip(urls, ex.map(page, urls)))
count = collections.Counter()
for r in rows:
    code, texts = pages[r['source_url']]
    s = 'ok' if any(letters(r['sentence']) in t for t in texts) else ('page refused' if code != '200' else 'GONE')
    p = 'none'
    if r['official_phone']:
        code2, texts2 = pages[r['phone_url']]
        p = 'ok' if any(r['official_phone'] in re.sub(r'\D', '', t) for t in texts2) else ('page refused' if code2 != '200' else 'GONE')
    count['sentence', s] += 1; count['phone', p] += 1
    if s != 'ok' or p not in ('ok', 'none'): print(s, '|', p, '|', r['organisation'], r['official_phone'], r['source_url'], r['phone_url'] if p not in ('ok', 'none') else '')
for k, n in sorted(count.items()): print(n, *k)
