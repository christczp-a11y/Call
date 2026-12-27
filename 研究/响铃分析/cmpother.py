# The same word-for-word comparison for calls that are not from a North American number.
import random,subprocess; from other import *
random.seed(9); T=table(); R=lambda k:''.join(random.choice('0123456789') for _ in range(k)); Q=[]
for c in T: Q+=[f'+{c} {R(3)} {R(4)} {R(4)}',f'+{c}{R(9)}']
Q+=[f'+{a}{b}{c} {R(8)}' for a in '23456789' for b in '0123456789' for c in '0123456789']+HIDDEN+[h.title() for h in HIDDEN]+['911','611','*69','12345','+1 604 681 1828','(604) 681-1828','1-604-681-1828','6046811828','+1 604 681','123456789012','604 681 18281','Mum','Dr. Lee 604','张三','','  ','+','No Caller ID ','+999 1234 5678','O\'Brien','Unknown Pizza']
q=[(x,'other',*random.choice([(1,1),(3,2),(4,1)]),random.choice(['zh','en'])) for x in Q]
S=subprocess.run(['swiftcard/facts','pack'],input=('\n'.join('\t'.join(map(str,x)) for x in q)+'\n').encode(),capture_output=True).stdout.decode().splitlines(); bad=0
for x,s in zip(q,S):
    t,_,calls,today,lang=x; d=None if north(t) else other(t,T,calls,today,int(lang=='en')); p='|'.join([d['num'],d['head'],d['sub'],'','0.0000,0.0000,0.0000','0']+['/'.join(r) for r in d['rows']]) if d else t+' none'
    if p!=s:
        bad+=1
        if bad<6: print('PY',repr(p)); print('SW',repr(s))
print('cards compared',len(q),len(S),'different',bad); [print(' ',s) for s in S[-51:] if 'none' in s or '611' in s or '藏' in s][:0]; print('\n'.join(S[-21:]))
