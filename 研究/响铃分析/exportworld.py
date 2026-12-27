# Packs Google's public numbering metadata (libphonenumber, Apache 2.0) for every country outside North America into small files.
import json,array,os,sys; from world import *; from phonenumbers.geodata import GEOCODE_DATA; from phonenumbers.carrierdata import CARRIER_DATA; from phonenumbers.tzdata import TIMEZONE_DATA
out=sys.argv[1]; os.makedirs(out,exist_ok=True); W={}
KEY=[('premium',K.PREMIUM_RATE,'premium_rate'),('free',K.TOLL_FREE,'toll_free'),('shared',K.SHARED_COST,'shared_cost'),('voip',K.VOIP,'voip'),('personal',K.PERSONAL_NUMBER,'personal_number'),('pager',K.PAGER,'pager'),('company',K.UAN,'uan'),('voicemail',K.VOICEMAIL,'voicemail'),('fixed',K.FIXED_LINE,'fixed_line'),('mobile',K.MOBILE,'mobile')]
for cc,regs in sorted(pn.COUNTRY_CODE_TO_REGION_CODE.items()):
    if cc==1: continue
    rs=[]
    for r in regs:
        m=pn.PhoneMetadata.metadata_for_region(r,None) if r!='001' else pn.PhoneMetadata.metadata_for_nongeo_region(cc,None)
        if m is None: print('no metadata',cc,r); continue
        zh,en=GLOBAL[cc] if r=='001' else country(r); D=lambda d: [d.national_number_pattern,sorted(x for x in d.possible_length if x>0)] if d is not None and d.national_number_pattern else None
        rs.append(dict(zh=zh,en=en,all=D(m.general_desc),lead=m.leading_digits,same=bool(m.same_mobile_and_fixed_line_pattern),kinds=[[k,*D(getattr(m,a))] for k,_,a in KEY if D(getattr(m,a))]))
    W[str(cc)]=dict(places=rs,geoMobile=cc in pn.phonenumberutil._GEO_MOBILE_COUNTRIES,nowhere=regs[0]=='001')
for cc,(z,e) in SHARED.items(): W[str(cc)]['shared']=[z,e]
json.dump(W,open(out+'/world.json','w'),ensure_ascii=False,separators=(',',':'))
def pack(name,items):       # items: {prefix digits: (zh, en)}; one UInt64 per prefix = ("1"+digits) << 20 | line in the text file, sorted
    rows=sorted({v for v in items.values()}); ix={v:i for i,v in enumerate(rows)}; assert len(rows)<1<<20
    a=array.array('Q',sorted(int('1'+p)<<20|ix[v] for p,v in items.items())); open(f'{out}/{name}.bin','wb').write(a.tobytes()); open(f'{out}/{name}.txt','w').write('\n'.join('\t'.join(v) for v in rows)); print(name,len(a),len(rows),len(a)*8)
ccs=[str(c) for c in W]; home=lambda p: next((c for c in (p[:1],p[:2],p[:3]) if c in W),None)
G={}; 
for p,d in GEOCODE_DATA.items():
    c=home(p)
    if c and not p.startswith('1') and 'en' in d: G[p]=((d.get('zh') if c in ('86','886') else None) or d['en'],d['en'])
pack('places',G)
pack('carriers',{p:(d.get('zh') or d['en'],d['en']) for p,d in CARRIER_DATA.items() if home(p) and not p.startswith('1') and 'en' in d})
pack('zones',{p:('&'.join(z),'') for p,z in TIMEZONE_DATA.items() if home(p) and not p.startswith('1')})
print({f:os.path.getsize(out+'/'+f) for f in sorted(os.listdir(out))})
