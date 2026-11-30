"""Camera-local Wi-Fi client. No download/install or cloud-upload operations."""
import json,os,re,signal,struct,subprocess as sp,time
from pathlib import Path
P=Path('/run/x6-wifi-menu');STORE=Path('/data/x6-wifi-client/networks.json')
PACK=struct.Struct('<4I128s32s');ENTRY=struct.Struct('<i33s3x');MAGIC=0x57494649

def call(args,timeout=12,input=None):
 r=sp.run(args,input=input,stdout=sp.PIPE,stderr=sp.STDOUT,timeout=timeout)
 return r.returncode,r.stdout.decode(errors='replace')
def atomic_path(f,b):
 f.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 tmp=f.with_name(f.name+'.tmp')
 fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as out:out.write(b);out.flush();os.fsync(out.fileno())
 tmp.chmod(0o600);tmp.replace(f)
 d=os.open(f.parent,os.O_RDONLY);os.fsync(d);os.close(d)
def atomic(name,b):
 # Status is RAM-only and not fsync'd at every poll.
 f=P/(name+'.tmp');f.write_bytes(b);f.chmod(0o600);f.replace(P/name)
def idle():
 try:
  if Path('/run/x5-raw-mode/busy').exists() and Path('/run/x5-raw-mode/busy').read_text().strip()!='0':return False
  d=json.loads(call(['ins_bll_cli','{"cmd":"media","action":"get_media_status"}'])[1])['data']
  return d['record_status']['status']=='RecordIdle' and d['capture_status']['status']=='CaptureIdle'
 except Exception:return False

def lease(clear=False):
 method='WifiStaClearUsageLease' if clear else 'WifiStaSetUsageLease'
 call(['ins_ibus_cli'],input=('call-method kCamera kNetd WifiSta '+method+' 6 1\nsleep 1000\nexit\n').encode())
 status=call(['ins_netd_cli','dump-status'])[1].split('sta_usage_leases:')[-1].split('sta_auto_off:')[0]
 if clear:assert 'owner=UI reason=CloudUpload' not in status
 else:assert 'owner=UI reason=CloudUpload' in status

def snapshot():
 text=call(['ins_netd_cli','wifi-utils-get-all-info'])[1]
 m=re.search(r'sta_status=(\w+)',text);state=m.group(1) if m else 'Unknown'
 part=text.split('--- STA ---',1)[-1].split('\n',1)[0]
 ssid=part.split('ssid=',1)[-1].split(' passwd=',1)[0].strip() if 'ssid=' in part else ''
 ip=call(['ip','-4','addr','show','dev','wlan0'])[1];m=re.search(r'inet ([0-9.]+)/',ip)
 return state,m.group(1) if m else '',ssid

def valid(ssid,password):
 return (isinstance(ssid,str) and 0<len(ssid.encode())<=32 and not any(ord(c)<32 for c in ssid)
  and isinstance(password,str) and password.isascii() and (len(password)==0 or 8<=len(password)<=63)
  and not any(ord(c)<32 or ord(c)>126 for c in password))
def load():
 try:
  d=json.loads(STORE.read_text());assert d['version']==1 and type(d['enabled']) is bool and len(d['networks'])<=20
  assert all(valid(n['ssid'],n['password']) for n in d['networks'])
  assert len({n['ssid'] for n in d['networks']})==len(d['networks'])
  return d
 except FileNotFoundError:return {'version':1,'enabled':False,'networks':[]}
 # Corrupt settings fail closed; never erase credentials or guess networks.
def scan():
 code,text=call(['ins_netd_cli','wifi-scan-wifi'],timeout=25);assert code==0
 seen={}
 for line in text.splitlines():
  m=re.fullmatch(r'(.*?)\s+(-?\d+)\s+([0-9a-fA-F:]{17})',line)
  if m and valid(m[1],''):seen[m[1]]=max(int(m[2]),seen.get(m[1],-999))
 return sorted(seen.items(),key=lambda x:x[1],reverse=True)[:20]

class Controller:
 def __init__(self):
  self.networks=[];self.gen=0;self.state=0;self.msg='Scan or choose a saved network';self.ip='';self.ssid='';self.stopping=False
  self.db=load();self.connected=False;self.next_retry=time.monotonic()+25;self.backoff=15;self.last_wire=None
  self.networks=[(n['ssid'],-127) for n in self.db['networks']]
  if self.db['enabled']:self.msg='Auto reconnect enabled'
 def save(self):atomic_path(STORE,json.dumps(self.db,ensure_ascii=False).encode())
 def publish(self):
  wire=(self.state,tuple(self.networks),self.msg,self.ip)
  if wire==self.last_wire:return
  self.last_wire=wire;self.gen+=1
  b=PACK.pack(MAGIC,self.gen,self.state,len(self.networks),self.msg.encode()[:127],self.ip.encode()[:31])
  for ssid,rssi in self.networks:b+=ENTRY.pack(rssi,ssid.encode())
  atomic('status',b+bytes((20-len(self.networks))*ENTRY.size))
 def release(self):
  try:lease(True)
  finally:
   call(['ins_netd_cli','wifi-sta-stop-auto-scan'])
   call(['ins_netd_cli','wifi-exit-ap-sta','ap','149']);time.sleep(1)
   state,_,_=snapshot()
   if state!='Disabled':call(['ins_netd_cli','wifi-sta-off'])
   self.connected=False;self.ip=''
 def disconnect(self):
  self.db['enabled']=False;self.save();self.release()
  self.ssid='';self.state=0;self.msg='Disconnected / Auto reconnect off';self.publish()
 def connect(self,ssid,password):
  assert valid(ssid,password)
  self.state=2;self.ip='';self.msg='Connecting: '+ssid;self.publish()
  self.ssid=ssid
  code,_=call(['ins_netd_cli','wifi-into-ap-sta-on',ssid,password],timeout=40)
  assert code==0;lease()
  for _ in range(20):
   if self.stopping:return False
   state,ip,current=snapshot()
   if state=='Connected' and ip and current==ssid:
    self.connected=True;self.ip=ip;self.state=3;self.msg='Connected: '+ssid;self.backoff=15;self.publish();return True
   time.sleep(1)
  self.release();self.state=4;self.msg='Could not connect: '+ssid;self.publish();return False
 def request(self,b):
  if len(b)!=102:raise ValueError('bad request')
  action=struct.unpack_from('<I',b)[0]
  ssid=b[4:37].split(b'\0',1)[0].decode('utf-8');password=b[37:102].split(b'\0',1)[0].decode('ascii')
  if action not in (1,2,3):raise ValueError('bad action')
  if not idle():self.msg='Stop shooting before changing Wi-Fi';self.publish();return
  if action==1:
   self.state=1;self.msg='Scanning...';self.publish();self.networks=scan()
   for n in self.db['networks']:
    if n['ssid'] not in [x[0] for x in self.networks] and len(self.networks)<20:self.networks.append((n['ssid'],-127))
   state,self.ip,current=snapshot();self.state=3 if state=='Connected' and self.ip else 0
   if self.state!=3:self.ip=''
   else:self.ssid=current
   self.msg='Connected: '+self.ssid if self.state==3 else 'Select a network';self.publish()
  elif action==2:
   assert ssid in [x[0] for x in self.networks]
   old=next((n for n in self.db['networks'] if n['ssid']==ssid),None)
   if not password and old:password=old['password']
   if not valid(ssid,password):self.state=4;self.msg='Password needs 8-63 characters';self.publish();return
   # Manual selection cancels old reconnect preference until a successful join.
   self.db['enabled']=False;self.save()
   if self.connected:self.release()
   if self.connect(ssid,password):
    self.db['networks']=([{'ssid':ssid,'password':password}]+[n for n in self.db['networks'] if n['ssid']!=ssid])[:20]
    self.db['enabled']=True;self.save()
   password='';b=b''
  else:self.disconnect()
 def poll(self):
  if not self.db['enabled']:return
  state,ip,current=snapshot()
  if state=='Connected' and ip and current in [n['ssid'] for n in self.db['networks']]:
   self.connected=True;self.ssid=current;self.ip=ip;self.state=3;self.msg='Connected: '+current;self.publish();return
  if self.connected and state=='Disabled':
   # Respect the native Wi-Fi Off control; do not immediately turn it back on.
   self.db['enabled']=False;self.save();self.connected=False
   try:lease(True)
   except Exception:pass
   self.ip='';self.state=0;self.msg='Wi-Fi off / Auto reconnect off';self.publish();return
  self.connected=False;self.ip=''
  if time.monotonic()<self.next_retry or not idle():return
  self.next_retry=time.monotonic()+self.backoff;self.backoff=min(120,self.backoff*2)
  available=scan();self.networks=available
  n=next((n for n in self.db['networks'] if n['ssid'] in [x[0] for x in available]),None)
  if n:self.connect(n['ssid'],n['password'])
  else:self.state=0;self.msg='Waiting for saved Wi-Fi';self.publish()
 def run(self):
  self.publish();last=0
  while not self.stopping:
   f=P/'command'
   try:
    if f.exists():
     b=f.read_bytes();f.unlink()
     try:self.request(b)
     finally:b=b''
    if time.monotonic()-last>5:last=time.monotonic();self.poll()
   except Exception as e:
    self.next_retry=time.monotonic()+60
    try:self.release()
    except Exception:pass
    self.state=4;self.ip='';self.msg='Wi-Fi failed. Scan and retry.';self.publish()
    atomic('last-error.json',json.dumps({'type':type(e).__name__,'time':time.time()}).encode())
   time.sleep(.3)
  # Shutdown/restart releases the lease but preserves the reconnect preference.
  if self.connected:
   try:self.release()
   except Exception:pass
if __name__=='__main__':
 os.umask(0o077);P.mkdir(mode=0o700,exist_ok=True);c=Controller()
 signal.signal(signal.SIGTERM,lambda *_:setattr(c,'stopping',True))
 signal.signal(signal.SIGINT,lambda *_:setattr(c,'stopping',True))
 c.run()
