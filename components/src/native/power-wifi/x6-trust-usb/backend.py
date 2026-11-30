"""Opt-in USB-only power adaptation. A dead daemon cannot renew the kernel lease."""
from pathlib import Path
import hashlib,json,os,signal,subprocess,time
HERE=Path(__file__).resolve().parent
PREF=Path('/data/x6-owner-features/trust-usb-power')
MOD=Path('/sys/module/x6_trust_usb/parameters')
STATUS=Path('/run/x6-trust-usb/status.json')
Q=Path('/sys/class/qcom-battery'); U=Path('/sys/class/power_supply/usb')
VPH=Path('/sys/bus/iio/devices/iio:device0/in_voltage_pm8550_vph_pwr_input')
stop=False
def read(p):return p.read_text().strip()
def integer(p):return int(read(p))
def snapshot():
 return dict(absent=integer(Q/'no_batt_charge_enable'),valid=integer(Q/'no_batt_params_valid'),
             online=integer(U/'online'),kind=read(U/'type'),pd_uv=integer(U/'voltage_max'),
             pd_ua=integer(U/'current_max'),usb_mv=integer(Q/'usb_real_voltage'),vph_uv=integer(VPH))
def eligible(s):
 if s['absent']!=1 or s['valid']!=1:return 'Battery present or unknown'
 if s['online']!=1 or s['kind']!='USB_PD':return 'Waiting for USB PD'
 if not 8500000<=s['pd_uv']<=9500000 or s['pd_ua']<2000000:return 'Requires 9V PD, at least 2A'
 if not 8000<=s['usb_mv']<=10000:return 'USB input out of range'
 if not 4200000<=s['vph_uv']<=4700000:return 'System supply out of range'
 return None
class Policy:
 def __init__(self):self.since=None;self.cooldown=0;self.last=None
 def decide(self,now,selected,s,error,fault):
  if self.last is not None and now-self.last>1:self.since=None
  self.last=now
  reason='Off' if not selected else error or eligible(s)
  if fault:self.cooldown=now+30
  if reason or fault:
   self.since=None;return False,reason or 'Protection restored; retry in 30s'
  if now<self.cooldown:return False,'Waiting after protection event'
  if self.since is None:self.since=now
  if now-self.since<3:return False,'Checking USB supply'
  return True,'Active'
def lease(v):
 if MOD.exists():(MOD/'lease').write_text('1' if v else '0')
def publish(state):
 STATUS.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 tmp=STATUS.with_suffix('.tmp');tmp.write_text(json.dumps(state));tmp.replace(STATUS)
def halt(*_):
 global stop
 stop=True
def main():
 global stop
 m=json.loads((HERE/'manifest.json').read_text())
 for n,h in m['files'].items():assert hashlib.sha256((HERE/n).read_bytes()).hexdigest()==h,n
 assert hashlib.sha256(Path('/proc/config.gz').read_bytes()).hexdigest()==m['kernel_config_gz']
 assert hashlib.sha256(Path('/sys/kernel/btf/vmlinux').read_bytes()).hexdigest()==m['kernel_btf']
 # This initial deployment is limited to the verified board, not other hardware revisions.
 assert read(Path('/sys/devices/soc0/soc_id'))=='702'
 assert not MOD.exists(),'another controller already owns the gate'
 subprocess.run(['insmod',str(HERE/'x6_trust_usb.ko')],check=True)
 policy=Policy();last=None;command=None
 for sig in (signal.SIGTERM,signal.SIGINT):signal.signal(sig,halt)
 try:
  while not stop:
   selected=PREF.is_file();s={};error=None
   if selected:
    try:s=snapshot()
    except (OSError,ValueError):error='Power status unavailable'
   fault=read(MOD/'fault')=='Y'
   allow,reason=policy.decide(time.monotonic(),selected,s,error,fault)
   if allow or command is not False:
    try:lease(allow);command=allow
    except OSError:command=None;reason='Guard refused request';policy.since=None
   active=read(MOD/'active')=='Y'
   if reason=='Active' and not active:reason='Enabling'
   state=dict(selected=selected,active=active,status=reason)
   if state!=last:publish(state);last=state
   time.sleep(.25 if selected else 1)
 finally:
  lease(False)
  subprocess.run(['rmmod','x6_trust_usb'],check=True)
  publish(dict(selected=PREF.is_file(),active=False,status='Stopped'))
if __name__=='__main__':main()
