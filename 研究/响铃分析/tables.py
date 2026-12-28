# The look-up tables a phone would carry, as of one day.
import sys,json,re,csv,time,datetime,holders; from mold import *
def opens(r):       # an area code that is assigned but opens later: the day, as 2027-02-27
    return datetime.datetime.strptime(r['IN_SERVICE_DT'],'%d-%b-%Y').date().isoformat() if r['IN_SERVICE']=='N' and r['ASSIGNED']=='Yes' and r['IN_SERVICE_DT'] and r['COUNTRY'] else ''
def tables(asof,model):
    c=duckdb.connect('num.db',read_only=True); c.execute("attach 'nb.db' as nb (read_only)"); X=lambda s:c.execute(s).fetchall(); t={}
    t['blk']={k:('P' if holders.pager(co) else ty,co,city,prov,y,ct) for k,ty,co,city,prov,y,ct in X("select k,ty,co,city,prov,year(da),ctry from b8")}
    for p,co,ex,prov,da in X("select k,co,ex,prov,da from cn where st='Assigned'"):      # handed out and about to be switched on: in use within months, so never "not in use"
        for i in range(10): t['blk'].setdefault(p+str(i),(holders.kind(co),co,ex,prov,int(da[:4]) if da else None,'CA'))
    t['h30']=dict(X(f"select k,count(distinct n) from comp where d>=date '{asof}'-30 and d<date '{asof}' group by 1")); t['h365']=dict(X(f"select k,count(distinct n) from comp where d>=date '{asof}'-365 and d<date '{asof}' group by 1"))
    t['w30']=dict(X(f"select n[1:6],count(distinct n) from comp where d>=date '{asof}'-30 and d<date '{asof}' group by 1"))
    t['own']={n:(a,b,str(d)) for n,a,b,d in X(f"select n,count(*) filter(where d>=date '{asof}'-30),count(*),max(d) from v where d>=date '{asof}'-365 and d<date '{asof}' group by 1")}
    t['shops0']={k:min(255,int(c+.5)) for k,c in X("select k,c from bz7") if c>=.5}; q=dict(X('select k,c from kn7')); t['shops']={k:min(255,t['shops0'].get(k,0)+q.get(k,0)) for k in set(t['shops0'])|set(q)}      # Canada: every number with a known owner
    t['cats']={k:v for k,v in X("select k,list(cat order by c desc)[1:3] from (select n[1:7] k,cat,count(*) c from nb.m where cat is not null group by 1,2) where c>=2 group by 1")}
    t['npaca']={a for a,in X('select a from npaca')}; t['pfx']={k for k,in X("select k from cn where st='In Service'")}
    t['model']={s:json.load(open(model.format(s))) for s in ('CA','US','TF')}
    t['pfx_all']={k for k,in X("select k from cn where st not in ('Available','New NPA','For Special Use','Not Available')")}
    # what people heard when they picked up (recording or live person), last 180 days; one entry per number and day
    X(f"""create temp table y as select r[1:7] k,(bool_or(type_of_call_or_messge ilike '%prerecorded%'))::int rec,case when r[1:3] in ('800','888','877','866','855','844','833') then 'TF' when r[1:3] in (select a from npaca) then 'CA' else 'US' end s from f where d>=date '{asof}'-180 and d<date '{asof}' and regexp_matches(r,'^[2-9][0-9]{{2}}[2-9][0-9]{{6}}$') and (type_of_call_or_messge ilike '%prerecorded%' or type_of_call_or_messge ilike '%live%') group by r,d""")
    X("create temp table z as select y.*,coalesce(b8.ty,'none') ty,coalesce(b8.co,'?') co from y left join b8 using(k)")
    ra={(s,ty):float(m) for s,ty,m in X("select s,ty,avg(rec) from z group by 1,2")}; rb={(s,ty,co):(r,n) for s,ty,co,r,n in X("select s,ty,co,sum(rec),count(*) from z group by 1,2,3")}; re_={k:(r,n) for k,r,n in X("select k,sum(rec),count(*) from z group by 1")}
    def rec(n,f):
        g=(f['seg'],f['ty'] or 'none'); m=ra.get(g,.6); r,c_=rb.get(g+(f['co'] or '?',),(0,0)); q=(r+20*m)/(c_+20); r,c_=re_.get(n[:7],(0,0)); return float((r+4*q)/(c_+4))
    t['rec']=rec; t['recab']=(ra,rb,re_)
    import os; t['centre']=json.load(open('pack/centres.json')) if os.path.exists('pack/centres.json') else {}
    npa={}
    for r in csv.DictReader(open('nanpa/cc/npa_report.csv').read().split('\n',1)[1].splitlines()): npa[r['NPA_ID']]=(r['COUNTRY'],r['LOCATION'],r['IN_SERVICE'],r['TIME_ZONE'],r['ASSIGNABLE'],opens(r))
    t['npa']=npa; return t
