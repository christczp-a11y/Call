import json,duckdb; from tables import tables; from words import *; import other
t=tables('2026-12-28','fin_{}.json'); c=duckdb.connect('nb.db',read_only=True); nm=lambda n:c.execute('select name from m where n=?',[n]).fetchone()[0]
out=[]
def add(cap,sub,n,mask=3,**k): r=compose(n,t,**k); r['num']=fmt(n,mask); r['cap']=cap; r['capsub']=sub; out.append(r); print(r['num'],'|',r['head'],'|',r['sub'],'|',r['parts'],r['p']); [print('      ',' | '.join(q)) for q in r['rows']]
add('加拿大骚扰号码','没人投诉过它，照样认得出来。','2362498137')
add('免费电话轰炸','30 天里，这一千个号码有 30 个被投诉。','8554330137')
add('手机号','加拿大的骚扰也有三成用手机号，所以留两格。','6722550137')
add('地图上没有的公司','查不到名字，也算得出多半是公司。','6046810137')
add('地图上有的店','直接写店名。','6042281533',mask=0,name='Shoppers Drug Mart')
add('机构公布过的号码','写在它官网上，就写它的名字。','8339778287',mask=0,official=('加拿大统计局','官网说：做调查通常用这个号码打',[('出处','statcan.gc.ca'),('号段','免费电话 833'),('同号段投诉','一年内没有')]))
add('官方号码被冒用','号码是真的，打来的人不一定是。','6046469999',mask=0,official=('本拿比骑警','警方说：骗子在冒用这个号码',[('出处','rcmp.ca，2025 年 9 月'),('号段','固话，TELUS'),('想核实','挂断，自己拨 604-646-9999')]))
add('假号码','这个号段没分给任何电话公司，却在响。','6045550142',mask=0)
add('假装本地的国外号码','看着像北美号码，其实在加勒比海。','8765550137')
T=other.table()
def addo(cap,sub,text,shown): r=other.other(text,T); r.update(num=shown,parts=[],p=[0,0,0],dead=True,official=False,cap=cap,capsub=sub); out.append(r); print(shown,'|',r['head'],'|',r['sub'],r['rows'])
addo('国外打来的','只说得出是哪个国家。','+86 138 0013 8000','+86 138 •••• ••••')
addo('藏了号码的','不一定是坏人，医院也会这样打。','No Caller ID','')
add('英文版','同一套计算，跟着手机语言走。','2362498137',en=1)
json.dump(out,open('mock/cards.json','w'),ensure_ascii=False)
