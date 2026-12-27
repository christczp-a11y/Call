# A number with a known owner (on the map) AND an earlier complaint: how much more common is that among spam calls than among calls from shops?
# The app multiplies the two clues as if they had nothing to do with each other. Measured on every complaint of the last half year and on every shop of the map.
import duckdb
c=duckdb.connect('num.db',read_only=True); c.execute("set threads=4")
c.execute("create temp table al as select distinct n,d from (select n,d from comp union all select n,d from g) where length(n)=10 and d>=date '2025-06-01'")
c.execute("create temp table m as select n,'CA' s from ca union select n,'US' s from us")
col=c.execute("describe npaca").fetchall()[0][0]; c.execute(f"create temp table npa as select cast({col} as varchar) a from npaca")
tf="('800','888','877','866','855','844','833')"; seg=f"case when substr(n,1,3) in {tf} then 'TF' when substr(n,1,3) in (select a from npa) and substr(n,1,3) not in {tf} then 'CA' else 'US' end"
c.execute(f"""create temp table ev as select a.n,a.d,{seg.replace('n,','a.n,')} seg,(select count(*) from al b where b.n=a.n and b.d<a.d and b.d>=a.d-365) own,a.n in (select n from m) listed from al a where a.d>=date '2026-07-01'""")
c.execute(f"""create temp table shop as select x.n,{seg.replace('n,','x.n,')} seg,(select count(*) from al b where b.n=x.n and b.d<date '2026-12-27' and b.d>=date '2025-12-27') own from (select distinct n from m) x""")
print('                     complained calls  on the map | shops of the map')
for s in ('CA','US','TF'):
    e=c.execute(f"select count(*),avg(listed::int),avg((own=1)::int),avg((own>1)::int),sum((listed and own=0)::int),sum((listed and own=1)::int),sum((listed and own>1)::int) from ev where seg='{s}'").fetchone()
    h=c.execute(f"select count(*),avg((own=1)::int),avg((own>1)::int),sum((own=0)::int),sum((own=1)::int),sum((own>1)::int) from shop where seg='{s}'").fetchone()
    print(s,e[0],f'{e[1]:.2%}','|',h[0],'| complaint before: calls one',f'{e[2]:.2%} more {e[3]:.2%}, shops one {h[1]:.3%} more {h[2]:.3%}')
    for name,a,b,ia,ib in (('no',e[4],h[3],1-e[2]-e[3],1-h[1]-h[2]),('one',e[5],h[4],e[2],h[1]),('more',e[6],h[5],e[3],h[2])):
        ps,pb=a/e[0],b/h[0]
        print(f'    on the map, {name:4s} complaint: {a} of the calls = {ps:.4%}, {b} of the shops = {pb:.4%} -> {ps/pb if pb else float("nan"):.2f} times as common among spam; as the app multiplies it: {(e[1]*ia)/(1*ib) if ib else float("nan"):.2f}')
