# Calls that are not from a North American number: from abroad, hidden, or a number of the wrong length. Every ring gets a card, even when there is little to say.
import os,re
HIDDEN=['no caller id','unknown','unknown caller','unknown number','blocked','private','private number','private caller','restricted','anonymous','unavailable','withheld','无主叫号码','未知','未知来电']      # what phones print in place of a number; the wording on iOS 27 still has to be seen on a real phone
def table(path='pack/countries.txt'): return {l.split('\t')[0]:l.rstrip('\n').split('\t')[1:] for l in open(path)}
def north(text):      # the ten digits of a North American number however the phone writes it, or None
    d=re.sub(r'[^0-9]','',text)
    if '+' in text and d[:1]!='1': return None
    return d if len(d)==10 else d[1:] if len(d)==11 and d[0]=='1' else None
def other(text,T,calls=1,today=1,en=0):
    L=lambda zh,e: e if en else zh; text=text.strip(); d=re.sub(r'[^0-9]','',text)
    called=[[L('打给你','Called you'),L(f'今天第 {today} 次',f'{today} times today') if today>1 else L(f'第 {calls} 次',f'{calls} times'),'']] if calls>1 else []
    if text.lower() in HIDDEN: return dict(num='',head=L('对方藏了号码','Hidden number'),sub=L('没有号码，算不出成分','No number to work with'),rows=[[L('会这样打的','Who calls this way'),L('部分医院和警察局','Some hospitals and police'),'']]+called)
    if not d or re.search(r'[^0-9+()\-.\s\u00a0*#]',text): return None      # a name: somebody in the contacts
    if text.startswith('+') and d[0]!='1':
        for k in (3,2,1):
            if d[:k] in T: zh,e=T[d[:k]]; return dict(num=text,head=L(zh+'的号码','From '+e),sub=L('回拨按国际长途收费','Calling back costs international rates'),rows=[[L('国家代码 ','Country code ')+'+'+d[:k],L(zh,e),''],[L('成分','Make-up'),L('只算得出北美的号码','North American numbers only'),'']]+called)
        return dict(num=text,head=L('没有这个国家','No such country'),sub=L('国家代码不存在，多半是伪造的','The country code does not exist; likely faked'),rows=called)
    return dict(num=text,head=L('位数不对的号码','Wrong number of digits'),sub=L('北美的电话是 10 位','North American numbers have 10'),rows=[[L('这个号码','This number'),L(f'{len(d)} 位',f'{len(d)} digits'),'']]+called)
if __name__=='__main__':
    from phonenumbers import COUNTRY_CODE_TO_REGION_CODE as C; from babel import Locale
    z=Locale.parse('zh_Hans_CN').territories; e=Locale('en').territories
    own={7:('俄罗斯或哈萨克斯坦','Russia or Kazakhstan'),852:('香港','Hong Kong'),853:('澳门','Macao'),870:('卫星电话','a satellite phone'),881:('卫星电话','a satellite phone'),247:('阿森松岛','Ascension Island'),262:('留尼汪或马约特','Réunion or Mayotte'),212:('摩洛哥或西撒哈拉','Morocco or Western Sahara'),599:('库拉索或荷属加勒比','Curaçao or the Dutch Caribbean')}
    with open('pack/countries.txt','w') as f:
        for c,r in sorted(C.items()):
            if c!=1: a=own.get(c) or (('国际特殊号码','a special international line') if r[0]=='001' else (z[r[0]],e[r[0]])); f.write(f'{c}\t{a[0]}\t{a[1]}\n')
    print(len(table()),os.path.getsize('pack/countries.txt'),'longest',max((len(v[0]),v[0]) for v in table().values()),[ (k,v[0]) for k,v in table().items() if k in ('86','852','886','44','91','63','870','979')])
