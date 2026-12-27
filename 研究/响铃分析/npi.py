# Phone numbers only (no names) from the US government's public register of health-care providers, as a sample of ordinary US office lines.
import json,random,sys,time,urllib.request,concurrent.futures as F
random.seed(7); Z=[f'{z:03d}' for z in range(10,999)]; random.shuffle(Z); Z=Z[:260]; t0=time.time()
def get(a):
    z,ty=a
    try:
        r=json.load(urllib.request.urlopen(f'https://npiregistry.cms.hhs.gov/api/?version=2.1&enumeration_type={ty}&postal_code={z}*&limit=200&skip={random.choice([0,200,400])}',timeout=25))
        return [(ty,x.get('address_purpose'),''.join(ch for ch in x.get('telephone_number','') if ch.isdigit())) for q in r.get('results',[]) for x in q.get('addresses',[]) if x.get('country_code')=='US']
    except Exception as e: return [('error',str(e)[:80],'')]
with F.ThreadPoolExecutor(4) as p: R=[x for r in p.map(get,[(z,ty) for z in Z for ty in ('NPI-1','NPI-2')]) for x in r]
bad=[x for x in R if x[0]=='error']; R=sorted({x for x in R if len(x[2])==10 and x[0]!='error'}); json.dump(R,open('npi/rows.json','w')); print('numbers',len({x[2] for x in R}),'errors',len(bad),bad[:2],round(time.time()-t0,1))
