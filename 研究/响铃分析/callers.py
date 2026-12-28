# Numbers that organisations publish as "we call you from this one", gathered from the public web archive (Common Crawl): ../机构外呼号码.csv
# Two kinds of evidence. A collector's own site has one page for each number it calls from ("Who is calling from 1-587-…? MetCredit is a debt collection agency"); or one page of an organisation lists them all.
# Only the organisation's own site counts, only numbers seen there in the last 120 days, and none that somebody else is known to hold.
#   callers.py FOUND.json MORE.json LISTS.json [names.bin]      the three files the archive questions wrote, and the book
import sys,json,re,csv,datetime,collections; from book import Book
TODAY=datetime.date(2026,12,28); OLD=120; TF={'800','888','877','866','855','844','833'}
QUOTE={'MetCredit':'If we are calling you, it is because one of our client businesses has hired us to collect a debt','Midland Credit Management':"If you've received a call from …, it's a member of the Midland Credit Management team calling from one of our offices",
 'Portfolio Recovery Associates':"Who's calling from …? We're Portfolio Recovery Associates, LLC",'Affinity Credit':'Who is calling from Affinity Credit and Why Call Back? … Affinity Credit is a trusted Canadian debt collection agency',
 'HealthPartners':'From time to time, HealthPartners or our affiliates may call or text you from one of the phone numbers listed below','Burke Moore Law Group':'Below is a list of phone numbers that Burke Moore Law Group, LLP calls from','Automated Collection Services':'Our Phone Numbers … This communication is from a debt collector'}
ONE=[('7059902534','Timmins and District Hospital','hospital','https://tadh.com/patients-visitors/patient-reminder-system/','2026-12','The telephone number 705-990-2534 will appear on your caller ID and on incoming text messages'),
 ('8557345070','Town of Mount Royal alerts','government','https://www.ville.mont-royal.qc.ca/fr/ma-ville/vivre-a-vmr/govillemo','2026-12',"vous reconnaîtrez l'appel du portail d'alertes sur votre afficheur avec ce numéro de téléphone : 1 855 734-5070"),
 ('5872094801','Calgary Housing survey (Leger)','survey','https://calgaryhousingcompany.org/satisfaction/','2026-12','Representatives from Leger will phone a random selection of 500 tenants … Call display will appear as (587) 209-4801'),
 ('8888827179','Avon Maitland school board','school','https://avonls.ss20.sharpschool.com/about/school_messenger','2026-12',"If the alert is from the Superintendent's office the call display will show 1-888-882-7179"),
 ('8552331223','Novant Health','health','https://www.novantmychart.org/Mychart/Authentication/Login/StandardFile?option=Faq','2026-12','Novant Health may call patients who need help setting up their payment plan in advance. These calls will come from 855-233-1223'),
 ('8778394782','Pennsylvania DHS','government','https://www.pa.gov/agencies/dhs/resources/medicaid/faq-medicaid-changes','2026-12','recorded phone calls will come from the PA DHS 1-877-839-4782 number'),
 ('8446287223','NC Public Health','government','https://www.dph.ncdhhs.gov/programs/epidemiology/communicable-disease/respiratory-diseases/avian-flu/after-exposure','2026-12','Phone calls will come from 1-844-628-7223 and/or your local health department'),
 ('8003778801','Performance Foodservice recall','company','https://performancefoodservice.com/your-operation/instant-recall-notifications/','2026-12','Calls from Performance Foodservice – Instant Recall will come from 1-800-377-8801'),
 ('8009261898','Western & Southern Life','insurer','https://www.westernsouthern.com/life-insurance/life-insurance-for-cancer-patients','2026-12','Please check your Caller ID for a call from: (800) 926-1898 W&S Life Ins in Cincinnati, Ohio'),
 ('8663222824','Via Benefits','insurance','https://www.aetf.com/news-resources/faqs/retiree-hra-plan-faqs/','2026-12','If Via Benefits calls you … It may appear in caller ID as “Unknown Caller,” “Extend Health,” or as “1-866-322-2824.”')]
def day(t): return datetime.date(int(t[:4]),int(t[4:6]),int(t[6:8]))
def gather(found,more,lists):
    F=json.load(open(found)); O=json.load(open(more)); L=json.load(open(lists)); R={}; old=collections.Counter()
    def put(n,org,trade,url,t):
        if (TODAY-day(t)).days>OLD: old[org]+=1; return
        R.setdefault(n,(org,trade,url,t[:4]+'-'+t[4:6],QUOTE[org]))
    for w,org in (('metcredit','MetCredit'),('midland','Midland Credit Management'),('pra','Portfolio Recovery Associates')):
        for n,(u,t,S) in F[w].items():
            if sorted(S)[-1][1]=='200': put(n,org,'collection',u,t)      # the page still answered when last looked at
    for n,(u,t,s) in O['ca,affinitycredit)/who-called'].items():
        if s=='200': put(n,'Affinity Credit','collection',u,t)
    P=re.compile(r'(?<![\d.-])(?:\+?1[-. ]?)?\(?([2-9]\d\d)\)?[-. ]{0,2}([2-9]\d\d)[-. ]?(\d{4})(?!\d)')
    for u,org,trade,a,b in (('https://www.healthpartners.com/contact/outbound-phone-numbers/','HealthPartners','health','Our outbound-only numbers','HealthPartners\n'),('https://www.burkemoore.com/our-phone-numbers/','Burke Moore Law Group','collection','calls from:',None),('https://automatedcollections.com/our-phone-numbers/','Automated Collection Services','collection','Our Phone Numbers\n',None)):
        t,_,_,_,x=L[u]; i=x.index(a); x=x[i+len(a):]; x=x[:x.index(b)] if b else x
        for m in P.finditer(x): put(''.join(m.groups()),org,trade,u,t)
    for n,org,trade,u,t,q in ONE: R[n]=(org,trade,u,t,q)
    return R,old
if __name__=='__main__':
    R,old=gather(*sys.argv[1:4]); B=Book(sys.argv[4] if len(sys.argv)>4 else 'pack/names.bin'); known={re.sub(r'\D','',r['number'])[-10:]:r['organisation'] for r in csv.DictReader(open('../机构号码表.csv',encoding='utf-8-sig')) if r['number']}
    word=lambda s: {w for w in re.findall(r'[a-z]{3,}',s.lower().replace('extend health','via benefits'))}; keep={}; clash=[]; same=0
    for n,v in sorted(R.items()):
        b=B.get(n)
        if n in known: same+=1; continue
        if b and not (word(b[0])&word(v[0]) or word(b[2])&word(v[2])): clash.append((n,v[0],b[:3])); continue      # somebody else is known to hold it: leave it alone
        keep[n]=v
    with open('../机构外呼号码.csv','w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f,lineterminator='\n'); w.writerow(['number','use','organisation','category','source_url','date','quote','note'])
        for n,v in sorted(keep.items(),key=lambda x:(x[1][0],x[0])): w.writerow([n,'call',v[0],v[1],v[2],v[3],v[4],''])
    print(len(R),'published;',same,'already in the table;',len(clash),'held by somebody else, left out;',len(keep),'kept',collections.Counter(v[0] for v in keep.values()).most_common()); print('too old',dict(old)); print(clash[:40])
