# What the text of a phone notification says about the caller, and the card for everything that is not a North American number.
import re,unicodedata; from world import world,clean
HIDDEN={'no caller id','private','private number','private caller','blocked','blocked number','restricted','restricted number','anonymous','withheld','withheld number','无主叫号码','无来电显示','隐藏号码','私人号码'}
MISSING={'unknown','unknown caller','unknown number','unavailable','not available','未知','未知来电','未知号码'}
LABEL=re.compile(r'\b(likely|possible|potential|suspected|probable)\s+(spam|fraud|scam)\b|\bscam likely\b|\bspam risk\b',re.I)
# What some phone companies write instead of "spam" (rogers.com: "Political", "Non-profit", "Survey"; att.com: telemarketers, political, account services, nonprofits, surveys). Only as a line of its own next to a number: "Charity" is also a first name.
SORTS={'telemarketer':('电话推销','telemarketer'),'debt collector':('催收','debt collector'),'survey':('调查','survey'),'political':('政治宣传','political call'),'nonprofit':('慈善机构','non-profit'),'account services':('账户服务','account services')}
SORT={**{k:k for k in SORTS},'telemarketers':'telemarketer','telemarketing':'telemarketer','telemarketing call':'telemarketer','debt collection':'debt collector','collections':'debt collector','survey call':'survey','surveys':'survey','political call':'political','non-profit':'nonprofit','nonprofit call':'nonprofit','non-profits':'nonprofit','nonprofits':'nonprofit','charity':'nonprofit'}
def tidy(t):        # invisible characters out, special spaces, dashes and full-width digits to plain ones; line breaks stay
    t=re.sub('[\r\u2028\u2029]','\n',t); return '\n'.join(re.sub('[\ufe63\uff0d]','-',clean(l.translate({0xFF0B:'+',0xFF08:'(',0xFF09:')',**{0xFF10+i:str(i) for i in range(10)}}))) for l in t.split('\n'))
def sort(t,d):
    t=t.strip(' ')
    if t.startswith('+') and not d.startswith('1'): return ('abroad',t) if len(d)>=5 else ('odd',t)
    if len(d)==10: return ('number',d)
    if len(d)==11 and d[0]=='1': return ('number',d[1:])
    if d.startswith('011') and len(d)>=11: return ('abroad','+'+d[3:])
    return ('odd',t)
def number(l):
    d=re.sub('[^0-9]','',l)
    if re.fullmatch(r'[0-9+()\-./*# ]+',l) and len(d)>=3: return sort(l,d)
    m=re.search(r'\+?\(?[0-9][0-9()\-. ]{8,}[0-9]',l)
    if not m: return None
    d=re.sub('[^0-9]','',m[0]); return sort(m[0],d) if len(d)>=10 else None
def read(text):
    ls=[l.strip(' ') for l in tidy(text).split('\n')]; ls=[l for l in ls if l and 'caller id:' not in l.lower()]; low=[l.lower() for l in ls]
    missed=any('missed' in l and 'call' in l or '未接' in l or 'voicemail' in l or '语音留言' in l for l in low); label=next((l for l in ls if LABEL.search(l)),None)
    for l in ls:
        n=number(l)
        if n: return (*n,label or next((l for l in ls if l.lower() in SORT),None),missed)
    if any(l in HIDDEN for l in low): return ('hidden','',label,missed)
    if any(l in MISSING for l in low): return ('missing','',label,missed)
    return ('name',ls[0] if ls else '',label,missed)
def first(d,kind,label,en=0):      # The phone company calls it spam and our own card does not say so: the phone company goes first. It sees how many calls leave a number; a phone does not.
    if not d or not label or len(d.get('parts',[]))==1: return d
    if label.lower() in SORT:      # it names the trade: goes before what the number alone suggests, not before the owner's name
        z,e=SORTS[SORT[label.lower()]]; return d if d.get('named') else dict(d,head='Carrier: '+e if en else '电话公司说是'+z,sub=('By the number alone: ' if en else '光看号码：')+d['head'])
    if d.get('accused') and not d['sub']: return d
    fraud=re.search('fraud|scam',label,re.I); own=d['head']
    if d.get('named') and not d.get('lent'):      # a known owner keeps the first line: phone companies mark honest firms too. Not police, banks and the like: there a marked call is most likely somebody showing their number
        return dict(d,sub='Carrier: likely '+('fraud' if fraud else 'spam')+'; maybe not them' if en else '电话公司标了'+('诈骗' if fraud else '骚扰')+'，打来的未必是它')
    return dict(d,head=('Carrier: likely '+('fraud' if fraud else 'spam')) if en else '电话公司说可能是'+('诈骗' if fraud else '骚扰'),sub=own if kind in ('hidden','missing','name') else ('By the number alone: ' if en else '光看号码：')+own)
def called(calls,today,L): return [[L('打给你','Called you'),L(f'今天第 {today} 次',f'{today} times today') if today>1 else L(f'第 {calls} 次',f'{calls} times'),'']] if calls>1 else []
def other(kind,text,label,now,calls=1,today=1,en=0): return first(plain(kind,text,label,now,calls,today,en),kind,label,en)      # not for kind 'number'
def plain(kind,text,label,now,calls,today,en):
    L=lambda zh,e: e if en else zh; mark=[[L('电话公司标记','Phone company says'),label,'']] if label else []; no=L('没有号码，不猜','No number, so no guess')
    def card(head,sub,num,rows,foot): return dict(num=num,head=head,sub=sub,rows=mark+rows+called(calls,today,L),foot=foot)
    if kind=='abroad': d=world(text,now,en); return card(d['head'],d['sub'],text,d['rows'],d['foot'])
    if kind=='odd': n=len(re.sub('[^0-9]','',text)); return card(L('位数不对的号码','Wrong number of digits'),L('北美的电话是 10 位','North American numbers have 10'),text,[[L('这个号码','This number'),L(f'{n} 位',f'{n} digits'),'']],L('位数不对，没法比较','Nothing to compare it with'))
    if kind=='hidden': return card(L('对方藏了号码','Hidden number'),L('是对方自己关掉的','Blocked by the caller'),'',[[L('会这样打的','Who calls this way'),L('部分医院和警察局','Some hospitals and police'),''],[L('正规推销','Lawful telemarketers'),L('按规定要显示号码','Must show a number'),'']],no)
    if kind=='missing': return card(L('没收到号码','No number received'),L('线路没把号码传过来','The network did not send one'),'',[[L('跟藏号码不同','Not the same as hidden'),L('不一定是对方故意的','May not be on purpose'),'']],no)
    if not label: return None
    return card(L('通知里没有号码','No number in the notice'),'','' if text==label else text,[],no)
