from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from pathlib import Path
import json, secrets, threading, os
room=os.environ["ROOM_ID"].strip(); key=os.environ["TEACHER_KEY"].strip(); epoch=secrets.token_hex(8); votes=[]; live=False; lock=threading.Lock()
class Handler(BaseHTTPRequestHandler):
 def log_message(self,format,*args): pass
 def reply(self,code,data,kind='application/json'):
  b=data if isinstance(data,bytes) else json.dumps(data,ensure_ascii=False).encode(); self.send_response(code); self.send_header('Content-Type',kind+'; charset=utf-8'); self.send_header('Cache-Control','no-store'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
 def state(self,client): return dict(epoch=epoch,votes=[i for c,i in votes],live=live,submitted=any(c==client for c,i in votes))
 def do_GET(self):
  u=urlparse(self.path); q=parse_qs(u.query)
  if u.path=='/': self.reply(200,Path(__file__).with_name('index.html').read_bytes(),'text/html')
  elif u.path=='/api/state' and q.get('room',[''])[0]==room:
   with lock: self.reply(200,self.state(q.get('client',[''])[0]))
  else:self.reply(404,{'error':'Сеанс не знайдено'})
 def do_POST(self):
  global epoch,live
  try:
   n=int(self.headers.get('Content-Length',0)); assert 0<n<8192; d=json.loads(self.rfile.read(n)); assert isinstance(d,dict)
  except Exception: return self.reply(400,{'error':'Некоректний запит'})
  with lock:
   if d.get('room')!=room or d.get('epoch')!=epoch:return self.reply(409,{'error':'Сеанс змінився'})
   client=d.get('client',''); admin=d.get('key')==key
   if self.path=='/api/vote':
    i=d.get('i');
    if live or type(i)!=int or not 0<=i<4 or not isinstance(client,str) or not 1<=len(client)<=200:return self.reply(400,{'error':'Відповідь недоступна'})
    if len(votes)>=500:return self.reply(409,{'error':'Ліміт відповідей'})
    if admin or not any(c==client for c,_ in votes):votes.append((client,i))
   elif self.path=='/api/control' and admin:
    name=d.get('name')
    if name=='finish' and votes:live=not live
    elif name=='undo' and votes and not live:votes.pop()
    elif name=='reset':votes.clear();live=False;epoch=secrets.token_hex(8)
   else:return self.reply(403,{'error':'Доступ заборонено'})
   self.reply(200,self.state(client))
if __name__=='__main__':
 port=int(os.environ.get('PORT','8765')); base=os.environ.get('PUBLIC_URL',f'http://localhost:{port}').rstrip('/')
 if not os.environ.get('TEACHER_KEY'): print('Учитель: '+base+'/?room='+room+'&teacher='+key,flush=True)
 print('Учні: '+base+'/?room='+room,flush=True)
 ThreadingHTTPServer(('0.0.0.0',port),Handler).serve_forever()
