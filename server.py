"""Loopback-only preview and opt-in testnet settlement scheduler."""
import json,re,sys,subprocess,time
from pathlib import Path
from http.server import HTTPServer,SimpleHTTPRequestHandler

HOST='127.0.0.1:8764'
ROOT=Path(__file__).resolve().parent
NET=json.loads((ROOT/'network.json').read_text())
LIVE='0xe1ba10ddfab99204eb2288c7c0fdafa64269e324-live046'
enabled=sys.argv[1:]==['--keeper']
jobs={}
def valid(key):return isinstance(key,str) and re.fullmatch('0x[a-f0-9]{40}-[a-z0-9]{1,24}',key)
def start(key):
    with (ROOT/('job-'+key+'.log')).open('a') as f:
        jobs[key]=subprocess.Popen([sys.executable,'-u','-B',('demo_worker.py' if key[43:].startswith('demo') else 'keeper.py'),key,'--send'],cwd=ROOT,stdout=f,stderr=f,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
    def out(self,value):
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(json.dumps(value).encode())
    def do_HEAD(self):self.send_error(405)
    def do_GET(self):
        if self.headers.get('Host')!=HOST:return self.send_error(403)
        if self.path=='/health':return self.out(dict(address=NET['address'],keeper=enabled,demo=True))
        if self.path.startswith('/job/'):
            key=self.path[5:]
            if not valid(key):return self.send_error(400)
            try:d=json.loads((ROOT/('live.json' if key==LIVE else 'job-'+key+'.json')).read_text())
            except (ValueError,OSError):return self.out(dict(state='starting') if key in jobs and jobs[key].poll() is None else {})
            state=d.get('watcher')
            if state!='closed' and (time.time()-d.get('heartbeat',0)>360 or key in jobs and jobs[key].poll()!=None):state='stopped - settle manually'
            return self.out(dict(state=state,verified=d.get('passed',False),cover=d.get('cover',{}).get('hash'),settle=(d.get('attempts') or [{}])[-1].get('hash')))
        if self.path.split('?')[0] not in ('/','/index.html','/app.css','/app.js','/live.json'):return self.send_error(404)
        return super().do_GET()
    def do_POST(self):
        if not enabled or self.path!='/watch' or self.headers.get('Host')!=HOST or self.headers.get('Origin')!='http://'+HOST or self.headers.get('Content-Type')!='application/json':return self.send_error(403)
        try:
            n=int(self.headers['Content-Length'])
            if not 1<=n<=150:raise ValueError()
            key=json.loads(self.rfile.read(n))['key']
            if not valid(key) or key==LIVE:raise ValueError()
        except Exception:return self.send_error(400)
        if key not in jobs or jobs[key].poll()!=None:
            if sum(p.poll() is None for p in jobs.values())>=6:return self.send_error(429)
            start(key)
        self.out({'registered':True})
if __name__=='__main__':
    import os
    os.chdir(ROOT)
    print('http://'+HOST,flush=True)
    HTTPServer(('127.0.0.1',8764),Handler).serve_forever()
