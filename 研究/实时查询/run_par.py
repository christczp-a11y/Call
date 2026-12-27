# Asks for a list of numbers, not faster than one in 1.5 seconds, and stops at the second refusal.
import json,sys,time,re,os; sys.path.insert(0,'.')
import mcp,par
L=[re.sub(r'\D','',l) for f in sys.argv[2:] for l in open(f)]; L=[n for n in L if len(n)==10]
out=sys.argv[1]; done={json.loads(l)['n'] for l in open(out)} if os.path.exists(out) else set()
st,o,ms,sid=mcp.start(par.U); bad=0
with open(out,'a') as f:
    for n in L:
        if n in done: continue
        t0=time.time(); st,ms,t,o=par.ask(sid,n)
        if st==429 or not t:
            bad+=1; print('refused',n,st,json.dumps(o)[:300],flush=True)
            if bad>=2: print('stopping',flush=True); break
            time.sleep(20); continue
        f.write(json.dumps({'n':n,'ms':round(ms),'t':t})+'\n'); f.flush(); time.sleep(max(0,1.5-(time.time()-t0)))
print('finished',sum(1 for _ in open(out)))
