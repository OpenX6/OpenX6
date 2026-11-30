"""Rebase tested GUI additions and build the exact-kernel USB power gate."""
from pathlib import Path
import json,hashlib,subprocess,os
sha=lambda b:hashlib.sha256(b).hexdigest()
def packed(o):return (json.dumps(o,sort_keys=True,separators=(',',':'))+'\n').encode()
def build(src,out,gui,setup,put):
 module=src/'module';llvm=Path(os.environ['OPENX6_KERNEL_LLVM'])
 subprocess.run([os.environ.get('OPENX6_MAKE','make'),'-C',os.environ['OPENX6_KERNEL_SRC'],'O='+os.environ['OPENX6_KERNEL_OUT'],'M='+str(module),'ARCH=arm64','LLVM='+str(llvm)+'/', 'HOSTCC=/usr/bin/clang','HOSTCXX=/usr/bin/clang++','KBUILD_EXTRA_SYMBOLS='+str(module/'imports.symvers'),'modules'],check=True)
 ko=(module/'x6_trust_usb.ko').read_bytes();assert ko[:4]==b'\x7fELF'
 put('/usr/share/x6-trust-usb/x6_trust_usb.ko',ko)
 evidence=[]
 for feature in ('x6-wifi-client','x6-trust-usb'):
  d=src/feature;p=json.loads((d/'patch.json').read_bytes());m=json.loads((d/'manifest.json').read_bytes())
  # Original verified inputs, with only same-length release caption changed.
  normalized=gui.replace(b'1.2.36 OpenX6 1.2\0',b'1.2.36 OpenX6 1.1\0')
  assert sha(normalized)==p['base'],feature+' verified GUI preimage'
  base=sha(gui);p['base']=base;b=bytearray(gui)
  for at,old,new in p['edits']:
   old,new=bytes.fromhex(old),bytes.fromhex(new);assert b[at:at+len(old)]==old
   b[at:at+len(old)]=new
  assert sha(bytes(b).replace(b'1.2.36 OpenX6 1.2\0',b'1.2.36 OpenX6 1.1\0'))==p['sha256']
  gui=bytes(b);p['sha256']=sha(gui);m['base_setup']=sha(setup)
  assert setup.count(base.encode())==1
  patch=packed(p);m['files']['patch.json']=sha(patch)
  if feature=='x6-trust-usb':m['files']['x6_trust_usb.ko']=sha(ko)
  for n,h in m['files'].items():
   if n not in ('patch.json','x6_trust_usb.ko'):assert sha((d/n).read_bytes())==h,n
  put('/usr/share/'+feature+'/patch.json',patch);put('/usr/share/'+feature+'/manifest.json',packed(m))
  setup=setup.replace(base.encode(),sha(gui).encode())
  evidence.append(dict(feature=feature,base=p['base'],gui=sha(gui),setup=sha(setup)))
 (out/'connected-gui').write_bytes(gui);(out/'connected-setup').write_bytes(setup)
 (out/'power-wifi-build.json').write_bytes(packed(evidence))
