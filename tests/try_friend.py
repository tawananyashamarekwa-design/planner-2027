# A practice copy to try the planner as a new person: any email and password work.
# Nothing leaves this computer, and everything is forgotten when it stops. Run: python tests/try_friend.py
import json,re,uuid,base64,time,pathlib,http.server,mimetypes
from urllib.parse import urlparse,parse_qs
ROOT=pathlib.Path(__file__).resolve().parent.parent/'docs';PORT=8127;ME=f'http://localhost:{PORT}';DB={}
HOST=re.search(r'https://([\w.-]+)',(ROOT/'config.js').read_text('utf-8').split('url:')[1])[1]
b64=lambda o:base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip('=')
def user(em):return {'id':str(uuid.uuid5(uuid.NAMESPACE_DNS,em)),'email':em,'aud':'authenticated','role':'authenticated','app_metadata':{},'user_metadata':{},'factors':[],'created_at':'2027-01-01'}
def session(em):
  u=user(em);x=int(time.time())+3600
  return {'access_token':'.'.join([b64({'alg':'HS256','typ':'JWT'}),b64({'sub':u['id'],'email':em,'aal':'aal1','exp':x}),'c2ln']),'refresh_token':em,'token_type':'bearer','expires_in':3600,'expires_at':x,'user':u}
class H(http.server.BaseHTTPRequestHandler):
  protocol_version='HTTP/1.1'
  def log_message(self,*a):pass
  def out(self,body=b'',code=200,ct='application/json'):
    if not isinstance(body,bytes):body=json.dumps(body).encode()
    self.send_response(code);self.send_header('content-type',ct);self.send_header('content-length',str(len(body)));self.send_header('cache-control','no-store');self.end_headers();self.wfile.write(body)
  def go(self):
    u=urlparse(self.path);a=parse_qs(u.query);n=int(self.headers.get('content-length') or 0);d=json.loads(self.rfile.read(n) or '{}') if n else {}
    try:em=json.loads(base64.urlsafe_b64decode(self.headers['authorization'].split('.')[1]+'=='))['email']
    except Exception:em=None
    if u.path=='/auth/v1/signup' and (d.get('data') or {}).get('invite')!='practice':return self.out({'code':500,'msg':'Database error saving new user'},500)
    if u.path in('/auth/v1/token','/auth/v1/signup'):return self.out(session((d.get('email') or d.get('refresh_token') or 'friend').lower()))
    if u.path=='/auth/v1/user':return self.out(user(em)) if em else self.out({'msg':'signed out'},401)
    if u.path=='/auth/v1/logout':return self.out(code=204)
    if u.path.startswith('/auth/'):return self.out({'code':'off','msg':'This part is not in the practice copy.'},400)
    if u.path=='/rest/v1/docs':
      if not em:return self.out({'code':'42501','message':'signed out'},401)
      db=DB.setdefault(em,{});eq=lambda k:a[k][0][3:] if k in a else None;one='vnd.pgrst.object' in self.headers.get('accept','')
      if self.command=='GET':
        f=a.get('path',[''])[0];m=lambda k:k==f[3:] if f.startswith('eq.') else not k.startswith(f[9:].rstrip('%*')) if f.startswith('not.like.') else k.startswith(f[5:].rstrip('%*')) if f.startswith('like.') else True
        l=[x for k,x in sorted(db.items()) if m(k)];return self.out(l if not one else l[0] if l else None)
      if self.command=='DELETE':db.pop(eq('path'),None);return self.out(code=204)
      if self.command=='POST':
        if d['path'] in db:return self.out({'code':'23505','message':'dup'},409)
        db[d['path']]={k:d[k] for k in('path','data','version')};return self.out(code=201)
      x=db.get(eq('path'))
      if not x or x['version']!=int(eq('version')):return self.out([])
      x.update(d);return self.out([{'version':d['version']}])
    if u.path=='/config.js':return self.out(f'window.PLANNER_CONFIG={{url:"{ME}",key:"sb_publishable_practice"}}'.encode(),ct='text/javascript')
    f=(ROOT/(u.path.lstrip('/') or 'index.html')).resolve()
    if ROOT not in f.parents or not f.is_file():return self.out(b'',404,'text/plain')
    b=f.read_bytes()
    if f.name=='index.html':b=b.replace(f'https://{HOST} wss://{HOST}'.encode(),f'{ME} ws://localhost:{PORT}'.encode())
    self.out(b,ct=mimetypes.guess_type(f.name)[0] or 'application/octet-stream')
  do_GET=do_POST=do_PATCH=do_DELETE=do_PUT=do_HEAD=go
if __name__=='__main__':print('Practice copy: '+ME+'  Sign-up link: '+ME+'/#join=practice',flush=True);http.server.ThreadingHTTPServer(('127.0.0.1',PORT),H).serve_forever()
