# Stands in for the search service, so that tests cost the real one nothing: answers after half a second. Usage: python3 fake.py [ANSWERS.jsonl …] with one {"n": ten digits, "t": what the service said} per line; any other number gets an empty answer.
import http.server,json,socketserver,sys,time
known={}
for f in sys.argv[1:]:
    for l in open(f,encoding='utf8',errors='replace'): d=json.loads(l); known[d['n']]=d['t']
class Answer(http.server.BaseHTTPRequestHandler):
    def do_POST(s):
        ask=json.loads(s.rfile.read(int(s.headers['Content-Length']))); n=''.join(c for c in ask['params']['arguments']['search_queries'][0] if c.isdigit()); time.sleep(0.5)
        out=b'event: message\ndata: '+json.dumps({'jsonrpc':'2.0','id':1,'result':{'content':[{'type':'text','text':known.get(n,'{"results":[]}')}]}}).encode()+b'\n\n'
        try: s.send_response(200); s.send_header('Content-Type','text/event-stream'); s.send_header('Content-Length',str(len(out))); s.end_headers(); s.wfile.write(out)
        except OSError: pass
    def log_message(s,*a): pass
class Service(socketserver.ThreadingMixIn,http.server.HTTPServer): daemon_threads=True; allow_reuse_address=True
Service(('127.0.0.1',8790),Answer).serve_forever()
