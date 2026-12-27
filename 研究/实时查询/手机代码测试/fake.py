# A stand-in for the search service on this machine: /ok/NUMBER sends a stored answer, /refuse 429, /slow answers after 8 s, /junk sends nonsense.
import http.server,json,os,time,socketserver,sys
ans={}
for f in ('par1.jsonl','par2.jsonl','par3.jsonl'):
    for l in open(os.environ['DATA']+'/eng/'+f,encoding='utf-8',errors='replace'): d=json.loads(l); ans[d['n']]=d['t']
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(s):
        body=json.loads(s.rfile.read(int(s.headers['Content-Length']))); n=''.join(c for c in body['params']['arguments']['search_queries'][0] if c.isdigit()); print('ASKED',s.path,n,{k:v for k,v in s.headers.items()},flush=True)
        code=200; out=b''
        if s.path.startswith('/refuse'): code=429; out=b'{"jsonrpc":"2.0","error":{"code":-32000,"message":"limit"}}'
        elif s.path.startswith('/junk'): out=b'<html>hello</html>'
        else:
            if s.path.startswith('/slow'): time.sleep(8)
            else: time.sleep(0.5)
            out=b'event: message\ndata: '+json.dumps({"jsonrpc":"2.0","id":1,"result":{"content":[{"type":"text","text":ans.get(n,'{"results":[]}')}]}}).encode()+b'\n\n'
        try: s.send_response(code); s.send_header('Content-Type','text/event-stream'); s.send_header('Content-Length',str(len(out))); s.end_headers(); s.wfile.write(out)
        except OSError: pass
    def log_message(s,*a): pass
class T(socketserver.ThreadingMixIn,http.server.HTTPServer): daemon_threads=True
T(('127.0.0.1',8791),H).serve_forever()
