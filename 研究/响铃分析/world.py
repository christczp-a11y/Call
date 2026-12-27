# Calls that are not from a North American number. Everything on the card comes from Google's public numbering metadata (Apache 2.0) or from an official page; no shares are given, because no complaint data exist for these numbers.
import re,sys,datetime,unicodedata,phonenumbers as pn; from phonenumbers import geocoder,carrier,timezone,PhoneNumberType as K; from zoneinfo import ZoneInfo
from babel import Locale
ZT=Locale.parse('zh_Hans_CN').territories; ET=Locale('en').territories
OWN={'HK':('香港','Hong Kong'),'MO':('澳门','Macao'),'TW':('台湾','Taiwan'),'CC':('科科斯群岛','Cocos Islands'),'AC':('阿森松岛','Ascension Island'),'TA':('特里斯坦达库尼亚','Tristan da Cunha'),'XK':('科索沃','Kosovo'),'CD':('刚果（金）','DR Congo'),'CG':('刚果（布）','Congo'),'BQ':('荷属加勒比','Dutch Caribbean'),'BA':('波黑','Bosnia'),'CF':('中非共和国','Central African Republic'),'MM':('缅甸','Myanmar')}
GLOBAL={800:('国际免费电话','International freephone'),808:('国际分摊付费电话','International shared-cost line'),870:('卫星电话','Satellite phone'),878:('国际个人号码','International personal number'),881:('卫星电话','Satellite phone'),882:('国际网络号码','International network number'),883:('国际网络号码','International network number'),888:('国际救灾通信','Disaster relief line'),979:('国际收费电话','International premium line')}
SHARED={7:('俄罗斯或哈萨克斯坦','Russia or Kazakhstan')}      # when the digits do not tell which of the countries that share a code
KIND={K.MOBILE:('手机','Mobile'),K.FIXED_LINE:('固话','Landline'),K.FIXED_LINE_OR_MOBILE:('固话或手机','Landline or mobile'),K.VOIP:('网络电话','Internet phone'),K.TOLL_FREE:('免费电话','Toll-free line'),K.PREMIUM_RATE:('收费电话','Premium-rate line'),K.SHARED_COST:('分摊付费电话','Shared-cost line'),K.PERSONAL_NUMBER:('个人转接号','Personal number'),K.PAGER:('寻呼机','Pager'),K.UAN:('企业统一号码','Company number'),K.VOICEMAIL:('语音信箱','Voicemail')}
def country(r): return OWN.get(r) or (ZT[r].split('（')[0],ET[r].split(' (')[0])
def clean(s):       # phones wrap numbers in invisible direction marks and special spaces and dashes
    s=''.join(c for c in s if unicodedata.category(c) not in ('Cf','Cc') or c in '\n\t'); return re.sub(r'[\u2010-\u2015\u2212]','-',re.sub(r'\s',' ',s)).strip()
def clock(t,en):        # local time in words
    h,m=t.hour,t.minute
    if en: return f"{['Mon','Tue','Wed','Thu','Fri','Sat','Sun'][t.weekday()]} {h%12 or 12}:{m:02d} {'AM' if h<12 else 'PM'}"
    part='凌晨' if h<6 else '早上' if h<9 else '上午' if h<12 else '中午' if h<13 else '下午' if h<18 else '晚上'; return f"周{'一二三四五六日'[t.weekday()]}{part} {h%12 or 12}:{m:02d}"
def world(text,now,en=0):       # now = aware datetime
    L=lambda zh,e: e if en else zh; s=clean(text); d=re.sub('[^0-9]','',s); cc=next((int(d[:k]) for k in (1,2,3) if d[:k] and int(d[:k])!=1 and not d.startswith('0') and int(d[:k]) in pn.COUNTRY_CODE_TO_REGION_CODE),None); foot=L('国外号码没有投诉数据，不猜','No complaint data abroad, so no guess')
    if cc is None: return dict(num=s,head=L('没有这个国家代码','No such country code'),sub=L('国际上没分配过，多半是伪造的','Never handed out; likely faked'),foot='',rows=[])
    nsn=d[len(str(cc)):]; regs=pn.COUNTRY_CODE_TO_REGION_CODE[cc]; n=pn.PhoneNumber(country_code=cc,national_number=int(nsn or 0),italian_leading_zero=nsn.startswith('0') and len(nsn)>1 or None); z=len(nsn)-len(nsn.lstrip('0'))
    if z>1 and int(nsn or 0): n.number_of_leading_zeros=z
    ok=pn.is_valid_number(n)
    if not ok and nsn.startswith('0'):      # the domestic 0 left in front by mistake
        q=pn.PhoneNumber(country_code=cc,national_number=int(nsn[1:] or 0)); 
        if not nsn[1:].startswith('0') and pn.is_valid_number(q): n,ok,nsn=q,True,nsn[1:]
    r=pn.region_code_for_number(n) if ok else regs[0]; line='' 
    if r=='001' or regs[0]=='001': c=GLOBAL[cc]; ty=None
    else: c=SHARED.get(cc) if not ok and cc in SHARED else country(r); ty=pn.number_type(n) if ok else None
    R=[]; code='+'+str(cc)
    if not ok:
        L0=pn.PhoneMetadata.metadata_for_region(regs[0],None) if regs[0]!='001' else pn.PhoneMetadata.metadata_for_nongeo_region(cc,None); pl=sorted(x for x in L0.general_desc.possible_length if x>0); good=len(nsn) in pl
        R=[[L('国家代码 ','Country code ')+code,L(*c),''],[L('位数','Digits'),L(f'{code} 后面 {len(nsn)} 位，'+('对得上' if good else f'应为 {pl[0]} 位' if len(pl)==1 else f'应为 {pl[0]} 到 {pl[-1]} 位'),f'{len(nsn)} after {code}; '+('fits' if good else f'should be {pl[0]}' if len(pl)==1 else f'should be {pl[0]} to {pl[-1]}')),'']]
        if good: R.append([L('号段','Number block'),L('公开的编号规则里没有','Not in the public numbering plan'),''])
        return dict(num=s,head=L(c[0]+'没有这种号码' if regs[0]!='001' else '没有这种号码','No such number in '+c[1] if regs[0]!='001' else 'No such number'),sub=L('对不上编号规则，可能是伪造的','Does not fit the numbering plan; may be faked'),foot=foot,rows=R)
    if ty is None: head,sub=L(*c),L('不属于任何国家','Belongs to no country'); R=[[L('国家代码 ','Country code ')+code,L(*c),'']]
    else:
        kz,ke=KIND[ty]; head=L(c[0]+'的'+(kz if ty!=K.FIXED_LINE_OR_MOBILE else '号码'),(ke if ty!=K.FIXED_LINE_OR_MOBILE else 'Number')+', '+c[1]); sub=L('回拨会另外收费','Calling back costs extra') if ty==K.PREMIUM_RATE else L('回拨按国际长途收费','Calling back costs international rates')
        geo=pn.phonenumberutil.is_number_type_geographical(ty,cc); names=(geocoder._prefix_description_for_number(geocoder.GEOCODE_DATA,geocoder.GEOCODE_LONGEST_PREFIX,n,'zh' if not en and cc in (86,886) else 'en',None,None) or geocoder._prefix_description_for_number(geocoder.GEOCODE_DATA,geocoder.GEOCODE_LONGEST_PREFIX,n,'en',None,None)) if geo else ''
        com=(carrier.name_for_number(n,'zh') if not en else '') or carrier.name_for_number(n,'en')
        R=[[L('号段','Number block'),L(kz,ke)+(L('，',', ')+com if com else ''),'']]+([[L('归属地','From'),names,'']] if names and names not in c else [])+[[L('号码规则','Numbering plan'),L('位数和号段都对得上','Length and block both fit'),'']]
    if cc==222: R.append([L('美国 FCC 警告','FCC warning'),L('常见响一声骗回拨','One-ring call-back trick'),''])
    zs=[x for x in timezone.time_zones_for_number(n) if x!='Etc/Unknown']; ts=[]
    for x in zs:
        try: ts.append(now.astimezone(ZoneInfo(x)))
        except Exception: pass
    if ts and ty is not None and len({t.utcoffset() for t in ts})==1: R.append([L('那边现在','Local time there'),clock(ts[0],en),''])
    return dict(num=s,head=head,sub=sub,foot=foot,rows=R)
if __name__=='__main__':
    now=datetime.datetime(2026,12,28,18,5,tzinfo=datetime.timezone.utc)
    for x in ('+86 138 0013 8000','+86 10 6529 6114','+86 17012345678','+862088888888','+852 9123 4567','+886 912 345 678','+44 20 7183 8750','+44 7400 123456','+4402071838750','+91 98765 43210','+63 917 123 4567','+7 916 123-45-67','+7 701 123 4567','+61 412 345 678','+61 2 9374 4000','+55 11 96123-4567','+222 22 12 34 56','+232 25 123456','+870 773 123456','+800 1234 5678','+999 1234 5678','+86 110','+86 138 0013 80001','+44 9098 123456','+39 02 1234 5678','+52 55 1234 5678','+81 90-1234-5678','\u202a+86 138\u00a00013\u00a08000\u202c','+210 12345'):
        for en in (0,1): d=world(x,now,en); print(d['num'],'|',d['head'],'|',d['sub'],'|',' ; '.join(a+' '+b for a,b,_ in d['rows']))
