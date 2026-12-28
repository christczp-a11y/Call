# From the computed facts to the words on the card, in Chinese or English. Never "safe", never "scam", no green tick.
# An honest number must not be called spam. The word takes a number that nobody is known to hold, and: three complaints about it in a month, or one in a year and 19 chances in 20, or, when only its neighbours were complained about, 49 in 50.
# (Blackstone would let ten guilty go rather than punish one innocent, Franklin a hundred.) With less the card says that nobody knows the owner, and the dark share is called unsure. falsely.py counts what that costs.
SURE,ALONE=.95,.98
from card import *; import holders; from abroad import ABROAD,RING1,special; import official as off
P={'BC':('卑诗省','BC'),'AB':('阿省','AB'),'SK':('萨省','SK'),'MB':('曼省','MB'),'ON':('安省','ON'),'QC':('魁省','QC'),'NB':('新不伦瑞克','NB'),'NS':('新斯科舍','NS'),'PE':('爱德华王子岛','PE'),'NL':('纽芬兰','NL'),'YT':('育空','YT'),'NT':('西北地区','NT'),'NU':('努纳武特','NU')}
US=dict(x.split(':') for x in 'AL:阿拉巴马 AK:阿拉斯加 AZ:亚利桑那 AR:阿肯色 CA:加州 CO:科罗拉多 CT:康涅狄格 DE:特拉华 DC:华盛顿特区 FL:佛罗里达 GA:乔治亚 HI:夏威夷 ID:爱达荷 IL:伊利诺伊 IN:印第安纳 IA:爱荷华 KS:堪萨斯 KY:肯塔基 LA:路易斯安那 ME:缅因 MD:马里兰 MA:麻省 MI:密歇根 MN:明尼苏达 MS:密西西比 MO:密苏里 MT:蒙大拿 NE:内布拉斯加 NV:内华达 NH:新罕布什尔 NJ:新泽西 NM:新墨西哥 NY:纽约州 NC:北卡 ND:北达科他 OH:俄亥俄 OK:俄克拉何马 OR:俄勒冈 PA:宾州 PR:波多黎各 RI:罗德岛 SC:南卡 SD:南达科他 TN:田纳西 TX:德州 UT:犹他 VT:佛蒙特 VA:弗吉尼亚 WA:华盛顿州 WV:西弗吉尼亚 WI:威斯康星 WY:怀俄明 AS:美属萨摩亚 GU:关岛 VI:美属维尔京群岛 MP:北马里亚纳'.split())
FULL={'BRITISH COLUMBIA':'BC','ALBERTA':'AB','SASKATCHEWAN':'SK','MANITOBA':'MB','ONTARIO':'ON','QUEBEC':'QC','NEW BRUNSWICK':'NB','NEWFOUNDLAND AND LABRADOR':'NL','NEWFOUNDLAND':'NL','NOVA SCOTIA - PRINCE EDWARD ISLAND':'NS','NORTHWEST TERRITORIES -YUKON - NUNAVUT':'NT'}
DIG='零一二三四五六七八九'; MAPPED=(.35*.429+.40*.02)/.75; LOCAL=(.35*HONEST[0]+.40*HONEST[1])/.75      # ordinary calls: share from numbers on the American map (offices: measured, people: assumed), share from the own province
LINE={'网络电话':'Internet phone','手机':'Mobile','固话':'Landline','手机或固话':'Mobile or landline','企业线路':'Business line','固话或网络电话':'Landline or internet','网络批发号':'Wholesale internet line','寻呼机':'Pager','卫星电话':'Satellite phone'}
def fmt(n,mask=0): s=n if not mask else n[:10-mask]+'•'*mask; return ('1 ' if n[:3] in TF else '')+f'({s[:3]}) {s[3:6]}-{s[6:]}'
def times(x,en=0):      # how much more common this fact is among complained numbers; one significant digit
    if x is None: return ''
    if x>=95: return '100×+' if en else '百倍以上'
    if x>=1.5: r=int(round(x,-1)) if x>=9.5 else int(round(x)) if x>=1.75 else 1.5; return f'{r}×' if en else f'{r} 倍'
    return ('Same' if en else '差不多') if x>=.5 else ('Rare' if en else '少见')
def ten(p):   # ten squares; at 95% or more one square stays blank, because a number alone can never prove anything
    b=tenths(p); i=max(range(len(b)),key=lambda j:p[j])
    if p[i]>=.95: return [9 if j==i else 0 for j in range(len(b))],1
    if b[i]==10: b[i]=9; j=max((j for j in range(len(b)) if j!=i),key=lambda j:p[j]); b[j]=1
    return b,0
def compose(n,t,name=None,calls=1,today=1,en=0,flag=0,site='',page=False,home=None):
    copied=flag in (1,3) and bool(name); O=off.best.get(n); ok=O[0] if O else ''; seen=flag==5 and not O      # seen: a web page prints the number and does not say whose it is; home: the provinces of the phone's own clock
    """name = map listing; calls/today = this phone's own log"""
    L=lambda zh,e: e if en else zh; called=[L('打给你','Called you'),L(f'今天第 {today} 次',f'{today} times today') if today>1 else L(f'第 {calls} 次',f'{calls} times'),'']
    if n[:3] in ABROAD:
        zh,e=ABROAD[n[:3]]; k=n[:7]; o=t['own'].get(n); m30=t['h30'].get(k,0)-(1 if o and o[0] else 0); m365=t['h365'].get(k,0)-(1 if o else 0)
        R=[[L('区号 ','Area code ')+n[:3],L(zh,e),'']]+([[L('美国 FTC 警告','FTC warning'),L('常见响一声骗回拨','One-ring call-back trick'),'']] if n[:3] in RING1 else [])+([[L('这个号码被投诉','This number reported'),L(f'一年 {o[1]} 次',f'{o[1]} this year'),'']] if o else [])
        R+=[[L('同号段投诉','Similar numbers reported'),L(f'30 天 {m30} 个',f'{m30} in 30 days') if m30 else L(f'一年 {m365} 个',f'{m365} this year') if m365 else L('一年内没有','None this year'),'']]+([called] if calls>1 else [])
        return dict(n=n,num=fmt(n),head=L(zh+'的号码','From '+e),sub=L('回拨按国际长途收费','Calling back costs international rates'),parts=[],p=[0.,0.,0.],blank=0,foot=L('国外号码数据太少，不猜','Too little data abroad, so no guess'),rows=R,dead=True,seg='US')
    npa=t['npa'].get(n[:3]); live=bool(npa and npa[2]=='Y'); state=FULL.get(npa[1],'') if live and npa[0]=='CANADA' else {'CNMI':'MP'}.get(npa[1],npa[1] if len(npa[1])==2 else '') if live else ''
    if live and not state and n[:3] not in TF:
        z=special(n[:3],npa[0]=='CANADA')
        return dict(n=n,num=fmt(n),head=L(*z[:2]),sub=L(*z[2:]),parts=[],p=[0.,0.,0.],blank=0,foot=L('这种号码没有来电数据，不猜','No call data for these, so no guess'),rows=[[L('区号 ','Area code ')+n[:3],L(*z[:2]),'']]+([called] if calls>1 else []),dead=True,seg='US')
    f=facts(n,t); seg=f['seg']
    if name and flag<4: f['nz']=max(f['nz']-1,0)
    open_=not name and not O and seg=='CA'; p,x,T=mix(f,t,bool(name) and flag!=4 or ok in ('calls','line'),home,bool(name) and flag==4 or seen,open_); b,blank=ten(p); centre=t.get('centre',{}).get('near',{}).get(n[:8]) if open_ else None; R=[]; pager=f['ty']=='P' and not name and not O and not f.get('map'); top=max(range(4),key=lambda i:p[i])
    dead=not live or (seg=='CA' and f['ty'] is None and n[:6] not in t['pfx_all'])
    spam=not (O or name or dead or pager or f.get('map')) and (f['own30']>=3 or p[0]>=(SURE if f['own'] else ALONE)); doubt=bool(name) and not copied and f['own']>0 and p[0]>=.5; many=f['own30']>=3
    mapped=L('美国医疗机构登记册上有','On the US health register') if f.get('med') else L('公开地图上有这个号码','On the public map of businesses')
    if O: head=L('冒充 '+O[1]+' 的号码','Number faking '+O[1]) if ok=='fake' else O[1]; sub={'fake':L('它公开说，这是骗子的号码',"It says this is a scammer's number"),'never':L('它说从不用这个号码打给人','It says it never calls from this number'),'copied':L('它警告过，骗子在冒用','It warns that scammers spoof it'),'calls':L('它自己说会用这个号码打','It says it calls from this number'),'line':L('官网上的电话，来电可能是冒用','On its website; a caller may be spoofing it')}[ok]
    elif dead: head,sub=L('这个号段没人在用','Number not in use'),L('没分给任何电话公司，多半是伪造的','Not assigned to a carrier; likely faked')
    elif pager: head,sub=L('寻呼机公司的号段',"Pager company's range"),L('寻呼机打不出电话，号码可能转给了手机','Pagers cannot call; it may have moved to a phone')
    elif many and not name: head,sub=L(f'这个号码 30 天被投诉 {f["own30"]} 次',f'{f["own30"]} complaints in 30 days'),mapped if f.get('map') else ''
    elif name: head,sub=name,L(f'30 天被投诉 {f["own30"]} 次，打来的未必是它',f'{f["own30"]} complaints in 30 days; maybe not them') if doubt and many else L('号码是它的，打来的未必是它','Their number, but maybe not their call') if doubt else [L('地图和 Facebook 主页都这样写','On the map and its Facebook page') if page else L('地图资料这样登记','As listed on the map'),L('骗子常冒用这类号码','Scammers often spoof numbers like this'),L('政府名单这样登记','As listed in a public register'),L('政府电话簿这样登记，骗子常冒用','Government line, often faked by scammers'),L('它的网站印着这个号码：','Printed on its website: ')+site][flag]
    elif spam: head,sub=L('九成以上像骚扰推销','Likely spam'),''
    elif f['own']: head,sub=L(f'这个号码一年被投诉 {f["own"]} 次','Reported once this year' if f['own']==1 else f'Reported {f["own"]} times this year'),mapped if f.get('map') else L('查不到是谁','No owner found')
    elif seg=='CA' and top==1 and p[1]>=.5: head,sub=L('可能是呼叫中心','Could be a call centre') if b[1]<7 else L(('九成以上' if p[1]>=.95 else DIG[b[1]]+'成')+'像呼叫中心','Likely a call centre'),''
    elif f.get('med'): head,sub=L('美国的诊所或医疗机构','US clinic or health service'),mapped
    elif f.get('map') and (b[top]<5 or top==0): head,sub=mapped,''
    elif p[0]+(p[1] if seg=='CA' else 0)>=.5: head,sub=L('查不到是谁，小心','Unknown, be careful'),''
    elif seg=='TF': head,sub=L('可能是呼叫中心','Could be a call centre') if b[1]<7 else L(('九成以上' if p[1]>=.95 else DIG[b[1]]+'成')+'像呼叫中心','Likely a call centre'),''
    elif b[top]<5 or top==0: head,sub=L('查不到是谁','No owner found'),''
    else: head,sub=L(('九成以上' if p[top]>=.95 else DIG[b[top]]+'成')+'像'+['','呼叫中心','店家或公司','私人电话'][top],['','Likely a call centre','Likely a business','Likely a person'][top]),mapped if top==2 and f.get('map') else ''
    if seg=='CA' and f['prov']: city=(f['city'] or '').split(',')[0]; place=L(P.get(f['prov'],(f['prov'],))[0]+' '+city,f'{city}, {f["prov"]}')
    elif seg=='US' and live: st=f['prov'] or state; place=L('美国'+US.get(st,''),f'{st}, USA')
    else: place=''
    kd=T['kind'].get(x['kind']); ks=T['kind|shops'].get(x['kind']+'|'+x['shops']); z=round(f['nz']); co=holders.line(f['co']) if f['co'] else ''
    line=[L('号段','Line type'),L('免费电话 '+n[:3],'Toll-free '+n[:3]) if seg=='TF' else L(co+'，'+holders.brand(f['co']),LINE[co]+', '+holders.brand(f['co'])) if f['co'] else L('没分给电话公司','Not assigned'),times(kd,en)]
    own=[L('这个号码被投诉','This number reported'),L(f'一年 {f["own"]} 次',f'{f["own"]} this year'),times(55 if f['own']==1 else 200,en)]
    near=[L('同号段投诉','Similar numbers reported'),L(f'30 天 {f["a30"]} 个',f'{f["a30"]} in 30 days') if f['a30'] else L(f'一年 {f["a365"]} 个',f'{f["a365"]} this year') if f['a365'] else L('一年内没有','None this year'),times(T['heat'].get(x['heat']) if f['a30'] else T['year'].get(x['year']) if f['a365'] else T['heat'].get('0'),en)]
    shop=[L('同号段有主的','Similar numbers listed'),L(f'{z} 个',f'{z}') if z else {'old':L('没有（老号段）','None (old range)'),'2012':L('没有','None'),'2020':L('没有（新号段）','None (new range)')}[age(f['year'] or 0)],''] if seg=='CA' else [L('同号段店家','Similar numbers listed'),L(f'约 {z} 家'+{None:'',True:'，也有它',False:'，没有它'}[f.get('map')],f'about {z}'+{None:'',True:', and this one',False:', not this one'}[f.get('map')]) if z else L('只有它','Only this one') if f.get('map') else L('没有','None'),'']
    ks=ks*{None:1,True:.0142/MAPPED,False:(1-.0142)/(1-MAPPED)}[f.get('map')] if ks else ks; shop[2]=times(ks/kd if ks and kd else None,en)
    r=t['rec'](n,f); pick=[L('接起来多半是','If you pick up'),L(f'录音（{r:.0%}）',f'likely a recording ({r:.0%})') if r>=.5 else L(f'真人推销（{1-r:.0%}）',f'likely a live seller ({1-r:.0%})'),'']
    if dead and not O:
        real=live; loc=L(P[state][0],state) if real else L('没有这个区号','No such area code')
        R=[[L('区号 ','Area code ')+n[:3],loc,'']]+([[L('号段 ','Prefix ')+n[:3]+'-'+n[3:6],L('没分给电话公司','Not assigned'),times(14,en)]] if real else [])
    else:
        hot=bool(f['a30'] or f['a365']); R=([own] if f['own'] and (not many or O or name) else [])+([near] if hot else [])+[line,shop]+([] if hot or f['own'] else [near])+([pick] if spam else [])
        if centre and not pager: R.insert(0,[L('最近的号码','Nearest numbers'),L('是替 '+centre[1]+'打电话的','call centre for '+centre[0]),''])
        if copied: R=([own] if f['own'] else [])+[near,line]
        if O: y=O[3]; R=[[L('出处','Source'),O[2]+((L('，','')+L(f'{y[:4]} 年 {int(y[5:7])} 月' if len(y)>4 else f'{y} 年',', '+y)) if y else ''),'']]+([[L('打来多半为了','Calls are about'),L(*off.ABOUT[O[4]]),'']] if O[4] else [])+([own] if f['own'] else [])+[near,line]
        if pager: line[2]=''; R=([own] if f['own'] else [])+[line,near]
        far=f['prov'] not in home if home and seg=='CA' and f['prov'] and not copied and not pager and ok in ('','calls','line') else None
        if place: R.append([L('归属地（外省）','Out of province') if far else L('归属地','From'),place,times(None if far is None else (1-COPY)/(1-LOCAL) if far else COPY/LOCAL,en)])
        if name and flag==4 and doubt and not O: R.insert(0,[L('它的网站','Its website'),site,''])
        if seen and not pager: R.insert(0,[L('网页上','On the web'),L(site+' 上有它' if site else '有网页印着它',site+' lists it' if site else 'a page lists it'),times(.05/((.35*.5+.4*.02)/.75),en)])
    if calls>1: R=R[:4]+[called]
    fake=(dead and not O) or ok=='never'; real=not fake and (copied and not O or ok=='copied')      # nobody can hold it, or its owner says it never calls / the number is real, the caller may not be
    if fake or ok=='fake': b,blank=[9],1
    return dict(n=n,num=fmt(n),head=head,sub=sub,parts=[[L('假号码','Fake number'),9]] if fake else [[L('骗子号码',"Scammer's number"),9]] if ok=='fake' else [] if pager or real else [[L('骚扰推销','Spam') if spam else L('说不准','Unsure'),b[0]]]+([[L('呼叫中心','Call centre'),b[1]]] if seg=='TF' or open_ else [])+([[L('呼叫中心','Call centre') if ok=='calls' and O[4] else L('店家公司','Business'),b[2]],[L('个人','Person'),b[3]]] if seg!='TF' else []),p=[round(float(v),3) for v in p],pp=[float(v) for v in p],blank=blank,named=bool(name or O),accused=bool(spam or fake or ok=='fake'),lent=bool(real),foot=L('寻呼机号段没有来电数据，不猜','No call data for pagers, so no guess') if pager else L('号码是真的，打来的人不一定是','The number is real; the caller may not be') if real else '',rows=R,dead=pager or real,seg=seg)
