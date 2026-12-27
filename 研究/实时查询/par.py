# One question to the search service for each number given.
import json,sys,time,re; sys.path.insert(0,'.')
import mcp
U='https://mcp.parallel.ai/mcp'
def ask(sid,n):   # n: ten digits
    a,b,c=n[:3],n[3:6],n[6:]
    st,o,ms,h=mcp.post(U,{'jsonrpc':'2.0','id':5,'method':'tools/call','params':{'name':'web_search','arguments':{'objective':f'Which business or organisation has the phone number ({a}) {b}-{c}?','search_queries':[f'({a}) {b}-{c}',f'{a}-{b}-{c}']}}},sid)
    r=o.get('result') or {}; t=''.join(x.get('text','') for x in r.get('content',[])); return st,ms,t,o
if __name__=='__main__':
    st,o,ms,sid=mcp.start(U)
    for n in sys.argv[1:]:
        st,ms,t,o=ask(sid,n); print('=====',n,st,round(ms),'ms',len(t)); print((t or json.dumps(o))[:1500]); time.sleep(1.5)
