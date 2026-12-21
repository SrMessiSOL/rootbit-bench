"""Loopback UI with optional private Codespaces forwarding."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os, secrets, sys, subprocess, tempfile, json, webbrowser
ROOT=Path(__file__).resolve().parent
HOST='127.0.0.1:8765'
URL='http://'+HOST
SPACE=os.getenv('CODESPACE_NAME') if os.getenv('CODESPACES')=='true' else None
DOMAIN=os.getenv('GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN','app.github.dev')
PUBLIC=f'{SPACE}-8765.{DOMAIN}' if SPACE else None
HOSTS={HOST,'localhost:8765'}
ORIGINS={URL,'http://localhost:8765'}
if SPACE:
    HOSTS.add(PUBLIC)
    ORIGINS.add('https://'+PUBLIC)
SESSION=secrets.token_hex(24)
class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(100)
    def reply(self,body,status=200,mime='application/json'):
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(body)))
        self.send_header('X-Frame-Options','DENY')
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        files={'/':'compare.html','/demo.json':'demo.json'}
        if self.headers.get('Host') not in HOSTS or self.path not in files:
            return self.send_error(404)
        body=(ROOT/'docs'/files[self.path]).read_bytes()
        if self.path=='/':
            body=body.replace(b'__RUNNER_MODE__',b'cloud' if SPACE else b'local').replace(b'__SESSION_VALUE__',SESSION.encode())
        self.reply(body,mime='text/html; charset=utf-8' if self.path=='/' else 'application/json')
    def do_POST(self):
        if self.path!='/compare' or self.headers.get('Host') not in HOSTS or not secrets.compare_digest(self.headers.get('X-Rootbit',''),SESSION):
            return self.reply(b'{"error":"Session expired. Reload this tab."}',403)
        # Forwarding proxies may rewrite Origin. Require a same-origin browser
        # request and a per-process nonce; this server never enables CORS.
        if self.headers.get('Sec-Fetch-Site')!='same-origin' and self.headers.get('Origin') not in ORIGINS:
            return self.reply(b'{"error":"Open the forwarded port in a separate tab."}',403)
        try:
            lengths=list(map(int,self.headers['X-Lengths'].split(',')))
            if len(lengths)!=3 or any(not 0<n<=12*1024*1024 for n in lengths) or sum(lengths)!=int(self.headers['Content-Length']):
                raise ValueError('Invalid file sizes')
            with tempfile.TemporaryDirectory() as folder:
                d=Path(folder)
                for n,name in zip(lengths,['a.so','b.so','cases.json']):
                    data=self.rfile.read(n)
                    if len(data)!=n: raise ValueError('Incomplete input')
                    (d/name).write_bytes(data)
                cases=json.loads(data)['cases']
                if not isinstance(cases,list) or not 1<=len(cases)<=2000: raise ValueError('Use 1–2000 cases')
                job=subprocess.run([sys.executable,str(ROOT/'bench.py'),'compare','--before','a.so','--after','b.so','--fixtures','cases.json'],cwd=d,env={k:os.environ[k] for k in ("PATH","SYSTEMROOT","LANG","WINDIR") if k in os.environ},capture_output=True,timeout=90)
                if job.returncode not in (0,1) or not (d/'report.json').is_file():
                    raise ValueError(job.stderr.decode(errors='replace')[-400:] or 'Runtime rejected input')
                return self.reply((d/'report.json').read_bytes())
        except Exception as e:
            self.reply(json.dumps({'error':str(e)}).encode(),400)
if __name__=='__main__':
    with ThreadingHTTPServer(('127.0.0.1',8765),Handler) as http:
        print(URL,flush=True)
        if '--no-browser' not in sys.argv: webbrowser.open(URL)
        http.serve_forever()
