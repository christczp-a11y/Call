# Makes answers the way the search service would send them for a number that everybody complains about: only look-up sites, complaint lists and sellers of numbers.
# The addresses and titles follow real sites as a web search showed them on 2026-12-27, with the number put in; somethingnew.com, somegov.fr and localnews.com are made up and stand for sites never seen before. The texts follow the wording of those pages.
# Usage: python3 举报网站.py OUT_FOLDER ; then  read OUT_FOLDER/lookup_sites.jsonl  and  online PACK OUT_FOLDER/cards.jsonl
# Right: no name and no site in any line of the first file; in the second what the comments at the end say.
import json, os, sys
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
n = '2178637204'; w = '217-863-7204'; p = '(217) 863-7204'
sites = [
    ('https://phoneregistry.org/us/217-863-7204/', 'Reports for (217) 863-7204'),
    ('https://www.reportedcalls.com/2178637204', 'www.reportedcalls.com'),
    ('https://www.nomorobo.com/lookup/217-863-7204', '217-863-7204 | 12178637204 - Robocaller Warning! - Nomorobo'),
    ('https://www.nomorobo.com/lookup/217-863-7204', '(217) 863-7204 is a Robocall'),
    ('https://lookup.robokiller.com/p/217-863-7204', 'lookup.robokiller.com'),
    ('https://www.shadycall.com/217-863-7204', '217-863-7204 | ShadyCall'),
    ('https://www.shadycall.com/recent', 'Shady Call'),
    ('https://www.thisnumber.com/217-863-7204', 'US Reverse Phone Lookup / Illinois / Seymour'),
    ('https://www.somethingnew.com/217-863-7204', '217-863-7204 | Illinois | Something New'),
    ('https://somethingnew.com/n/2178637204', 'Illinois - Something New'),
    ('https://www.phone2.io/lookup/217-863-7204', '217-863-7204 — Seymour, Illinois'),
    ('https://aruljohn.com/phone/2178637204', 'Phone Number Lookup for 217-863-7204'),
    ('https://directory.youmail.com/phone/217-863-7204', '217-863-7204 | 2178637204 | YouMail Directory'),
    ('https://www.yellowpages.ca/fs/1-217-863-7204', '217-863-7204 Received Call Information'),
    ('https://www.bbb.org/scamtracker/lookupscam/939520', 'Cookies on BBB.org'),
    ('https://www.solosuit.com/stop-calls/217-863-7204', 'Number identified · TD Bank'),
    ('https://scamverify.ai/phone/2178637204', '217-863-7204 FTC complaints'),
    ('https://robocallindex.com/217/2026/november', 'Put Robocallers Out of Business'),
    ('https://www.ftc.gov/sites/default/files/DNC_Complaint_Numbers_2026-12-10.csv', 'DNC Complaint Numbers 2026-12-10'),
    ('https://www.numberbarn.com/217-863-7204', '217-863-7204 | NumberBarn'),
    ('https://www.somegov.fr/sites/default/files/2025-12/who-is-217-863-7204-complete-guide.pdf', 'who is 217 863 7204 complete guide'),
    ('https://callersmart.com/phone-number/217-863-7204', 'CallerSmart (217) 863-7204 is a Scammer Call'),
    ('https://www.localnews.com/2026/11/loan-scam-callers-using-217-number', 'Police warn of loan scam | Local News'),
    ('https://800notes.com/Phone.aspx/1-217-863-7204/2', '800notes.com'),
]
rich = f"# {p}\n\n## Illinois\n\n{p} has been reported 16 times as unsafe. Users say the caller offers a loan.\n\nCarrier: Peerless Network"
bare = f"## Illinois\n\n{p}\n\nSeymour, Champaign County"
line = lambda number, results: json.dumps({'n': number, 't': json.dumps({'results': results})}) + '\n'
with open(os.path.join(out, 'lookup_sites.jsonl'), 'w') as f:
    for url, title in sites:
        for text in (rich, bare): f.write(line(n, [{'url': url, 'title': title, 'excerpts': [text]}]))

def page(url, title, text): return {'url': url, 'title': title, 'excerpts': [text]}
def heavy(d):
    a, b, c = d[:3], d[3:6], d[6:]; w = f'{a}-{b}-{c}'; p = f'({a}) {b}-{c}'
    return [page(f'https://www.shadycall.com/{w}', f'{w}: Debt Relief Call? 60 Reports | ShadyCall', f'# Who called from {w}?\n\nLandline · Bondville, IL\n\n{w} has 53 FTC/FCC complaints since Oct 2026, 96% robocalls.'),
            page(f'https://www.reportedcalls.com/{d}', f'Who called me from {w}? ILLINOIS | ReportedCalls', f'# {d}\n\n| Location | ILLINOIS |\n\n902 consumers filed FTC complaints against {w}.'),
            page(f'https://www.nomorobo.com/lookup/{w}', f'{w} | 1{d} - Robocaller Warning! - Nomorobo', f'# Spam Phone Number Lookup\n\n{p} is a robocaller\n\nBe cautious.'),
            page(f'https://lookup.robokiller.com/p/{w}', f'{p} - RoboKiller Lookup', f'# {p}\n\nScam\n\n665 total calls, 24 user reports'),
            page(f'https://phoneregistry.org/us/{w}/', f'Reports for {p}', f'{p} has been reported 16 times as unsafe.')]
shop = page('https://www.pishop.ca/contact-us/', 'Contact Us | PiShop.ca', 'PiShop.ca\n\nPhone: 613-663-4560\n\ninfo@pishop.ca')
with open(os.path.join(out, 'cards.jsonl'), 'w') as f:
    f.write(line('2178637204', heavy('2178637204')))                    # stays "complaints in 30 days"
    f.write(line('6046811113', heavy('6046811113')))                    # made up: "902 reports online"
    f.write(line('8552223344', heavy('8552223344')))                    # made up, toll-free: the same
    f.write(line('6136634560', [shop] + heavy('6136634560')[:1]))       # PiShop.ca, with a row for the reports
