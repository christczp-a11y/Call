# Companies often call from unlisted lines right next to their listed one. How far does "right next to" reach?
import duckdb,time,re
t0=time.time(); c=duckdb.connect('nb.db'); c.execute("set threads=4"); X=lambda s:c.execute(s).fetchall()
c.execute(r"""create or replace table m as select n,any_value(dom) dom,any_value(nm) nm,any_value(name) name,any_value(cat) cat from
 (select n,dom,name,cat,trim(regexp_replace(regexp_replace(lower(strip_accents(name)),'[^a-z0-9 ]',' ','g'),'\s+',' ','g')) nm from h where name is not null) group by n""")
c.execute("alter table m add column v bigint"); c.execute("update m set v=n::bigint")
same="(a.dom is not null and a.dom=b.dom or a.nm=b.nm or (length(split_part(a.nm,' ',1))>=4 and split_part(a.nm,' ',1)=split_part(b.nm,' ',1) and split_part(a.nm,' ',2)=split_part(b.nm,' ',2)))"
print('distance: pairs of listed numbers, share with the same owner')
print(X(f"select b.v-a.v k,count(*),round(avg(({same})::int),3) from m a join m b on b.v between a.v+1 and a.v+12 and b.n[1:6]=a.n[1:6] group by 1 order by 1"))
print('far apart in the same prefix',X(f"select round(avg(({same})::int),4),count(*) from m a join m b on b.v=a.v+437 and b.n[1:6]=a.n[1:6]"))
# how many unlisted numbers have a listed neighbour within 1,2,5,10
tot=X("select count(*) from m")[0][0]; print('listed',tot)
c.execute("create or replace table gaps as select v,lead(v) over(order by v)-v g from m")
for r in (1,2,5,10): print('unlisted numbers within',r,'of a listed one',X(f"select sum(least(g-1,{2*r}))::bigint from gaps")[0][0])
print(round(time.time()-t0,1))
