# Sites that write about nuisance calls: many of the numbers they print were complained about at the FCC. An honest firm prints its own numbers; a page about calls prints other people's.
import duckdb,sys
def blamers(i,until='2027-01-01',least=2,share=.2):
    i.execute(f"create or replace temp table bad as select distinct n from d.comp where d<date '{until}'")
    return i.execute(f"select p.h,count(distinct p.n) k,count(distinct p.n) filter(where bad.n is not null) b,any_value(s.nm),any_value(s.fl) from p left join bad using(n) join s using(h) group by 1 having b>={least} and b>={share}*k order by b desc").fetchall()
if __name__=='__main__':
    i=duckdb.connect('idx/idx3.db',read_only=True); i.execute("attach 'num.db' as d (read_only)")
    for u in ('2026-07-01','2027-01-01'):
        R=blamers(i,u); print(u,len(R),'sites; not yet known as lists:',sum(r[4] not in 'nc' for r in R)); 
    N=[r for r in R if r[4] not in 'nc']; print(*[f'{h[:40]} prints {k}, {b} complained | {str(nm)[:40]} | {fl}' for h,k,b,nm,fl in N[:75]],sep='\n')
