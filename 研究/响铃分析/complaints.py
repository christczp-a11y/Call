# Packs every published complaint of the last 13 months into one sorted list the phone can extend by itself each day.
# Header: "CPL1", UInt32 count, Double newest publication time. Then UInt64 = number << 20 | days since 2020-01-01 << 6 | heard (0 nothing noted, 1 live person, 2 recording).
import duckdb,struct,array,sys
def pack(asof,out='pack/complaints.bin',upto='2100-01-01'):
    c=duckdb.connect('num.db',read_only=True); X=lambda s:c.execute(s).fetchall()
    c.execute("create temp table p as select column0 id,column1::timestamp ts from read_csv('pub/*.tsv',delim='\t',header=false,columns={'column0':'varchar','column1':'varchar'})")
    r=X(f"""select r,date_diff('day',date '2020-01-01',d),case when bool_or(type_of_call_or_messge ilike '%prerecorded%') then 2 when bool_or(type_of_call_or_messge ilike '%live%') then 1 else 0 end
      from f join p using(id) where p.ts<=timestamp '{upto}' and r is not null and regexp_matches(r,'^[2-9][0-9]{{2}}[2-9][0-9]{{6}}$') and d>=date '{asof}'-400 and d<date '{asof}' group by 1,2""")
    new=X(f"select epoch(max(ts)) from p join f using(id) where p.ts<=timestamp '{upto}'")[0][0]; a=array.array('Q',sorted(int(n)<<20|day<<6|h for n,day,h in r))
    open(out,'wb').write(b'CPL1'+struct.pack('<Id',len(a),new)+a.tobytes()); return len(a),new
if __name__=='__main__': print(pack(*sys.argv[1:]))
