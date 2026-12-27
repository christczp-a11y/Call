# From the computed facts to the words on the card, in Chinese or English. Never "safe", never "scam", no green tick.
from card import *; import holders; from abroad import ABROAD,RING1
P={'BC':('卑诗省','BC'),'AB':('阿省','AB'),'SK':('萨省','SK'),'MB':('曼省','MB'),'ON':('安省','ON'),'QC':('魁省','QC'),'NB':('新不伦瑞克','NB'),'NS':('新斯科舍','NS'),'PE':('爱德华王子岛','PE'),'NL':('纽芬兰','NL'),'YT':('育空','YT'),'NT':('西北地区','NT'),'NU':('努纳武特','NU')}
US=dict(x.split(':') for x in 'AL:阿拉巴马 AK:阿拉斯加 AZ:亚利桑那 AR:阿肯色 CA:加州 CO:科罗拉多 CT:康涅狄格 DE:特拉华 DC:华盛顿特区 FL:佛罗里达 GA:乔治亚 HI:夏威夷 ID:爱达荷 IL:伊利诺伊 IN:印第安纳 IA:爱荷华 KS:堪萨斯 KY:肯塔基 LA:路易斯安那 ME:缅因 MD:马里兰 MA:麻省 MI:密歇根 MN:明尼苏达 MS:密西西比 MO:密苏里 MT:蒙大拿 NE:内布拉斯加 NV:内华达 NH:新罕布什尔 NJ:新泽西 NM:新墨西哥 NY:纽约州 NC:北卡 ND:北达科他 OH:俄亥俄 OK:俄克拉何马 OR:俄勒冈 PA:宾州 PR:波多黎各 RI:罗德岛 SC:南卡 SD:南达科他 TN:田纳西 TX:德州 UT:犹他 VT:佛蒙特 VA:弗吉尼亚 WA:华盛顿州 WV:西弗吉尼亚 WI:威斯康星 WY:怀俄明 AS:美属萨摩亚 GU:关岛 VI:美属维尔京群岛 MP:北马里亚纳'.split())
FULL={'BRITISH COLUMBIA':'BC','ALBERTA':'AB','SASKATCHEWAN':'SK','MANITOBA':'MB','ONTARIO':'ON','QUEBEC':'QC','NEW BRUNSWICK':'NB','NEWFOUNDLAND AND LABRADOR':'NL','NEWFOUNDLAND':'NL','NOVA SCOTIA - PRINCE EDWARD ISLAND':'NS','NORTHWEST TERRITORIES -YUKON - NUNAVUT':'NT'}
DIG='零一二三四五六七八九'
LINE={'网络电话':'Internet phone','手机':'Mobile','固话':'Landline','手机或固话':'Mobile or landline','企业线路':'Business line','固话或网络电话':'Landline or internet'}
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
def compose(n,t,name=None,official=None,calls=1,today=1,en=0,flag=0):
    copied=flag in (1,3)
    """name = map listing; official = (headline, sub line) from an organisation's own page; calls/today = this phone's own log"""
    L=lambda zh,e: e if en else zh; called=[L('打给你','Called you'),L(f'今天第 {today} 次',f'{today} times today') if today>1 else L(f'第 {calls} 次',f'{calls} times'),'']
    if n[:3] in ABROAD:
        zh,e=ABROAD[n[:3]]; R=[[L('区号 ','Area code ')+n[:3],L(zh,e),'']]+([[L('美国 FTC 警告','FTC warning'),L('常见响一声骗回拨','One-ring call-back trick'),'']] if n[:3] in RING1 else [])+([called] if calls>1 else [])
        return dict(n=n,num=fmt(n),head=L(zh+'的号码','From '+e),sub=L('回拨按国际长途收费','Calling back costs international rates'),parts=[],p=[0.,0.,0.],blank=0,official=False,rows=R,dead=True,seg='US')
    npa=t['npa'].get(n[:3]); live=bool(npa and npa[2]=='Y'); home=FULL.get(npa[1],'') if live and npa[0]=='CANADA' else {'CNMI':'MP'}.get(npa[1],npa[1] if len(npa[1])==2 else '') if live else ''
    if live and not home and n[:3] not in TF:
        return dict(n=n,num=fmt(n),head=L('少见的区号','Unusual area code'),sub=L('不属于任何城市','Not tied to any city'),parts=[],p=[0.,0.,0.],blank=0,official=False,rows=[[L('区号 ','Area code ')+n[:3],L('特殊服务，比如卫星电话','Special services, such as satellite'),'']]+([called] if calls>1 else []),dead=True,seg='US')
    f=facts(n,t); seg=f['seg']
    if name: f['nz']=max(f['nz']-1,0)
    p,x,T=mix(f,t,bool(name)); b,blank=ten(p); R=[]; L=lambda zh,e: e if en else zh; top=max(range(3),key=lambda i:p[i])
    dead=not live or (seg=='CA' and f['ty'] is None and n[:6] not in t['pfx_all'])
    if official: head,sub=official[:2]
    elif dead: head,sub=L('这个号段没人在用','Nobody has this number'),L('没分给任何电话公司，多半是伪造的','Not given to any phone company; likely faked')
    elif f['own30']>=3: head,sub=L(f'这个号码 30 天被投诉 {f["own30"]} 次',f'{f["own30"]} complaints in 30 days'),''
    elif name: head,sub=name,[L('地图资料这样登记','As listed on the map'),L('骗子常冒用这类号码','Scammers often copy numbers like this'),L('政府名单这样登记','As listed in a public register'),L('政府电话簿这样登记，骗子常冒用','Government line, often faked by scammers')][flag]
    elif top==0 and p[0]>=.5: head,sub=(L('可能是骚扰推销','Could be telemarketing') if b[0]<7 else L(('九成以上' if p[0]>=.95 else DIG[b[0]]+'成')+'像骚扰推销','Likely telemarketing')),''
    elif b[top]<5 or top==0 or (seg=='TF' and b[top]==5): head,sub=(L('推销或客服，各一半','Telemarketing or support') if seg=='TF' else L('三种都有可能','Could be any of these')),''
    else: head,sub=L(('九成以上' if p[top]>=.95 else DIG[b[top]]+'成')+'像'+('公司客服' if seg=='TF' else ['','店家或公司','私人电话'][top]),['','Likely a business','Likely a person'][top]),''
    if seg=='CA' and f['prov']: city=(f['city'] or '').split(',')[0]; place=L(P.get(f['prov'],(f['prov'],))[0]+' '+city,f'{city}, {f["prov"]}')
    elif seg=='US' and live: st=f['prov'] or home; place=L('美国'+US.get(st,''),f'{st}, USA')
    else: place=''
    kd=T['kind'].get(x['kind']); ks=T['kind|shops'].get(x['kind']+'|'+x['shops']); z=round(f['nz']); co=holders.line(f['co']) if f['co'] else ''
    line=[L('号段','Number block'),L('免费电话 '+n[:3],'Toll-free '+n[:3]) if seg=='TF' else L(co+'，'+holders.brand(f['co']),LINE[co]+', '+holders.brand(f['co'])) if f['co'] else L('没分给电话公司','Not assigned'),times(kd,en)]
    own=[L('这个号码被投诉','Complaints, this number'),L(f'一年 {f["own"]} 次',f'{f["own"]} this year'),times(55 if f['own']==1 else 200,en)]
    near=[L('同号段投诉','Complaints next door'),L(f'30 天 {f["a30"]} 个',f'{f["a30"]} in 30 days') if f['a30'] else L(f'一年 {f["a365"]} 个',f'{f["a365"]} this year') if f['a365'] else L('一年内没有','None this year'),times(T['heat'].get(x['heat']) if f['a30'] else T['year'].get(x['year']) if f['a365'] else T['heat'].get('0'),en)]
    shop=[L('同号段店家','Businesses next door'),(L(f'{z} 家',f'{z}') if seg=='CA' else L(f'约 {z} 家',f'about {z}')) if z else L('没有','None'),times(ks/kd if ks and kd else None,en)]
    r=t['rec'](n,f); pick=[L('接起来多半是','If you pick up'),L(f'录音（{r:.0%}）',f'a recording ({r:.0%})') if r>=.5 else L(f'真人推销（{1-r:.0%}）',f'a live seller ({1-r:.0%})'),'']
    if official: R=[[a,b_,''] for a,b_ in official[2]]
    elif dead:
        real=live; loc=L(P[home][0],home) if real else L('没有这个区号','No such area code')
        R=[[L('区号 ','Area code ')+n[:3],loc,'']]+([[L('号段 ','Prefix ')+n[:3]+'-'+n[3:6],L('没分给电话公司','Not given out'),times(14,en)]] if real else [])
    else:
        hot=bool(f['a30'] or f['a365']); R=([own] if f['own'] and f['own30']<3 else [])+([near] if hot else [])+[line,shop]+([] if hot or f['own'] else [near])+([pick] if top==0 and b[0]>=7 else [])
        if copied and name: R=[near,line]
        if place: R.append([L('归属地','From'),place,''])
    if calls>1: R=R[:4]+[called]
    return dict(n=n,num=fmt(n),head=head,sub=sub,parts=[[L('骚扰推销','Telemarketing'),b[0]],[L('公司客服','Support') if seg=='TF' else L('店家公司','Business'),b[1]]]+([[L('个人','Person'),b[2]]] if seg!='TF' else []),p=[round(float(v),3) for v in p],pp=[float(v) for v in p],blank=blank,official=bool(official),rows=R,dead=dead or bool(copied and name),seg=seg)
