# Talks to a hosted search service the official way (MCP over HTTPS). No key, no account.
import json,sys,time,urllib.request,urllib.error
def post(url,body,sid=None,timeout=25):
    h={'Content-Type':'application/json','Accept':'application/json, text/event-stream','User-Agent':'mcp-client/1.0'}
    if sid: h['Mcp-Session-Id']=sid
    r=urllib.request.Request(url,json.dumps(body).encode(),h)
    t=time.time()
    try:
        with urllib.request.urlopen(r,timeout=timeout) as f: raw=f.read().decode('utf-8','replace'); st=f.status; hd=dict(f.headers)
    except urllib.error.HTTPError as e: raw=e.read().decode('utf-8','replace'); st=e.code; hd=dict(e.headers)
    ms=(time.time()-t)*1000; out=None
    for l in raw.splitlines():
        if l.startswith('data:'):
            try: d=json.loads(l[5:])
            except Exception: continue
            if 'result' in d or 'error' in d: out=d
    if out is None:
        try: out=json.loads(raw)
        except Exception: out={'raw':raw[:600]}
    return st,out,ms,hd
def start(url):
    st,o,ms,hd=post(url,{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-06-18','capabilities':{},'clientInfo':{'name':'lookup-test','version':'1'}}})
    sid=next((v for k,v in hd.items() if k.lower()=='mcp-session-id'),None)
    if sid: post(url,{'jsonrpc':'2.0','method':'notifications/initialized'},sid)
    return st,o,ms,sid
if __name__=='__main__':
    for url in sys.argv[1:]:
        st,o,ms,sid=start(url); print('##',url,st,round(ms),'ms session',bool(sid),json.dumps(o)[:700])
        st,o,ms,_=post(url,{'jsonrpc':'2.0','id':2,'method':'tools/list'},sid); 
        for t in (o.get('result') or {}).get('tools',[]): print('  -',t['name'],'|',t.get('description','')[:260].replace('\n',' '),'|',json.dumps(t.get('inputSchema',{}).get('properties',{}))[:700])
        if 'result' not in o: print('  ',st,json.dumps(o)[:500])
