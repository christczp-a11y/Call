# Does the FTC sample (another agency, other people) agree? Numbers the FCC list had never seen, scored with the model learnt before July 2026.
import json,re,time; from mold import *
t0=time.time(); c=duckdb.connect('num.db',read_only=True)
rows=json.load(open('ftc2/rows_all.json')); TF=('800','888','877','866','855','844','833'); ca={x[0] for x in c.execute('select a from npaca').fetchall()}
t=pd.DataFrame([(re.sub(r'\D','',a['company-phone-number'] or '')[-10:],a['created-date'][:10],a['subject'],a['recorded-message-or-robocall']) for a in rows],columns=['n','d','subj','robo'])
t=t[t.n.str.match(r'^[2-9]\d\d[2-9]\d{6}$')].drop_duplicates('n'); t['d']=pd.to_datetime(t.d); t['seg']=['TF' if n[:3] in TF else 'CA' if n[:3] in ca else 'US' for n in t.n]; print(len(rows),'rows',len(t),'valid distinct',t.seg.value_counts().to_dict())
c.register('t',t)
q=c.execute("""select t.*,b.co,b.ty,(b.k is null)::int dead,'spam' g,
 (select count(distinct q.n) from comp q where q.k=t.n[1:7] and q.n<>t.n and q.d>=t.d::date-30 and q.d<t.d::date) a30,(select count(distinct q.n) from comp q where q.k=t.n[1:7] and q.n<>t.n and q.d>=t.d::date-365 and q.d<t.d::date) a365,(select count(*) from comp q where q.n=t.n and q.d>=t.d::date-365 and q.d<t.d::date) own,
 (select count(distinct q.n) from comp q where q.n[1:6]=t.n[1:6] and q.k<>t.n[1:7] and q.d>=t.d::date-30 and q.d<t.d::date) b30,coalesce(z.c,0) nz,
 case when t.n[8:10]='000' then 3 when t.n[9:10]='00' then 2 when t.n[7:7]=t.n[8:8] and t.n[8:8]=t.n[9:9] and t.n[9:9]=t.n[10:10] then 2 when t.n[9:9]=t.n[10:10] and t.n[8:8]=t.n[9:9] then 1 when t.n[10:10]='0' then 1 else 0 end neat
 from t left join b8 b on b.k=t.n[1:7] left join bz7 z on z.k=t.n[1:7]""").df()
print('already in the FCC list within a year:',int((q.own>0).sum()),'of',len(q))
for seg in ('US','TF','CA'):
    k=q[(q.seg==seg)&(q.own==0)].reset_index(drop=True)
    if not len(k): continue
    M=json.load(open(f'fin_test_{seg}.json')); X=features(k,seg,M['holders']); S={g:M[g]['b']+sum(X[col].map(M[g]['w'][col]).fillna(0).values for col in COLS) for g in ('biz','ppl') if g in M}; P,B,H=share(S,seg)
    print(seg,'new to the FCC list:',len(k),'shown as spam at 50/70/80%:',[f'{np.mean(P>=x):.0%}' for x in (.5,.7,.8)],'biggest part spam',f'{np.mean(P>=np.maximum(B,H)):.0%}')
print(round(time.time()-t0,1))
