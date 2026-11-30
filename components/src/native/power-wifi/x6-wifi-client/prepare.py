"""Boot-local Wi-Fi menu overlay. Unknown GUI bases fail closed without blocking GUI."""
from pathlib import Path
import hashlib,json,os,subprocess as sp
HERE=Path(__file__).resolve().parent;P=Path('/run/x6-wifi-menu')
G=Path('/usr/bin/ins_gui');S=Path('/usr/local/sbin/x6-owner-gui-setup')
sha=lambda b:hashlib.sha256(b).hexdigest()
def prepare():
 if not Path('/run/x6-boot/features-allowed').is_file():return
 m=json.loads((HERE/'manifest.json').read_text())
 for n,h in m['files'].items():assert sha((HERE/n).read_bytes())==h,n
 p=json.loads((HERE/'patch.json').read_text());base=G.read_bytes();helper=S.read_bytes()
 assert sha(base)==p['base'] and sha(helper)==m['base_setup']
 b=bytearray(base)
 for at,a,c in p['edits']:
  a,c=bytes.fromhex(a),bytes.fromhex(c);assert b[at:at+len(a)]==a;b[at:at+len(a)]=c
 assert sha(b)==p['sha256'];assert helper.count(p['base'].encode())==1
 P.mkdir(mode=0o700,exist_ok=True)
 for n in ['command','command.tmp','ready']:(P/n).unlink(missing_ok=True)
 for name,data,src in [('gui',b,G),('setup',helper.replace(p['base'].encode(),p['sha256'].encode()),S)]:
  f=P/(name+'.next');f.write_bytes(data);f.chmod(0o755);os.setxattr(f,'security.selinux',os.getxattr(src,'security.selinux'));f.replace(P/name)
 mounted=[]
 try:
  for name,dest in [('gui',G),('setup',S)]:
   sp.run(['mount','--bind',str(P/name),str(dest)],check=True);mounted.append(dest)
  (P/'ready').write_text(Path('/proc/sys/kernel/random/boot_id').read_text())
 except BaseException:
  for dest in reversed(mounted):sp.run(['umount',str(dest)],check=True)
  raise
if __name__=='__main__':prepare()
