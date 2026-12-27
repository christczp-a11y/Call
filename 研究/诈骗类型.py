import duckdb
c=duckdb.connect(); q=lambda s:c.sql(s).fetchall()
c.execute("""create table r as select try_cast("Date Received / Date reçue" as date) d,"Fraud and Cybercrime Thematic Categories" cat,"Solicitation Method" m,"Country" co,"Province/State" pr,"Victim Age Range / Tranche d'âge des victimes" age,"Complaint Type" ct,
 try_cast("Number of Victims / Nombre de victimes" as int) v, try_cast(regexp_replace("Dollar Loss /pertes financières",'[$,]','','g') as double) loss from read_csv('cafc.csv',all_varchar=true,ignore_errors=true)""")
print('by year, Direct call:',[(y,n,v,round(l/1e6,1)) for y,n,v,l in q("select year(d),count(*),sum(v),sum(loss) from r where m='Direct call' group by 1 order by 1")])
print('all methods 2025 (Jan-Sep):',[(m,n,round(l/1e6,1)) for m,n,l in q("select m,count(*),sum(loss) from r where d>='2025-01-01' group by 1 order by 3 desc limit 9")])
T=q("select count(*),sum(v),sum(loss) from r where m='Direct call' and d>='2025-01-01'")[0]; print('Direct call Jan-Sep 2025 total reports, victims, loss',T)
print('category | reports | share | victims | loss $M | share of loss | victim rate | median loss of victims with loss')
for x in q(f"select cat,count(*),count(*)/{T[0]},sum(v),sum(loss)/1e6,sum(loss)/{T[2]},avg(v), median(loss) filter(loss>0) from r where m='Direct call' and d>='2025-01-01' group by 1 order by 2 desc limit 26"): print(x[0],'|',x[1],f'| {x[2]:.1%} | {x[3]} | {x[4]:.2f} | {x[5]:.1%} | {x[6]:.0%} |',x[7])
print('BC share',q("select pr,count(*),sum(loss)/1e6 from r where m='Direct call' and d>='2025-01-01' group by 1 order by 2 desc limit 6"))
print('60+ share of losses among known age', q("select sum(loss) filter(age like '%60%' or age like '%70%' or age like '%80%' or age like '%90%' or age like '%100%')/sum(loss) from r where m='Direct call' and d>='2025-01-01' and age not like '%Not Available%'"))
print('60+ losses in bank/emergency/service/extortion',q("select cat,sum(loss) filter(age like '%60%' or age like '%70%' or age like '%80%' or age like '%90%' or age like '%100%')/sum(loss),count(*) from r where m='Direct call' and d>='2025-01-01' and age not like '%Not Available%' and (cat ilike '%bank%' or cat ilike '%emerg%' or cat='Service' or cat='Extortion') group by 1"))
FOUR="cat ilike '%bank inv%' or cat='Service' or cat='Extortion' or cat ilike 'Emergency%'"
print('four identity-based categories, share of reports and of loss:',q(f"select sum(({FOUR})::int)/count(*), sum(loss) filter({FOUR})/sum(loss) from r where m='Direct call' and d>='2025-01-01'"))
