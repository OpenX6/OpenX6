from pathlib import Path
import os,sys,struct,subprocess as sp,hashlib,ctypes
P=Path.cwd()
def check(ok):
 if not ok:raise OSError(ctypes.get_errno(),os.strerror(ctypes.get_errno()))
c=ctypes.CDLL(None,use_errno=True)
check(c.unshare(0x20000)==0)
check(c.mount(None,b'/',None,ctypes.c_ulong(0x40000|0x4000),None)==0)
assert Path('/proc/self/ns/mnt').readlink()!=Path('/proc/1/ns/mnt').readlink()
assert not any('shared:' in l for l in Path('/proc/self/mountinfo').read_text().splitlines())
def bind(src,dst):
 check(c.mount(os.fsencode(src),os.fsencode(dst),None,ctypes.c_ulong(4096),None)==0)
def scoped(dst,base,changes,oldsha):
 src=P/base
 data=bytearray(Path(dst).read_bytes());assert hashlib.sha256(data).hexdigest()==oldsha
 for off,old,new in changes:
  assert data[off:off+len(old)]==old,(off,data[off:off+len(old)].hex())
  data[off:off+len(old)]=new
 src.write_bytes(data)
 os.setxattr(src,'security.selinux',os.getxattr(dst,'security.selinux'))
 src.chmod(0o700)
 bind(src,dst)
# Preserve all matching criteria except the Raw target's maximum height.
scoped('/usr/lib/com.qti.chiusecaseselector.so','selector',[(0xb0930,struct.pack('<I',6144),struct.pack('<I',7680))],'c10310dd6cb50ed0ef84794171b99f5ff8f172b8e193a556c83f7814b356c1e2')
def word(x):return struct.pack('<I',x)
# Only reached by this isolated single-stream RAW10 validation run.
hal='/usr/lib/hw/camera.qcom.so'
scoped(hal,'hal',[(0x7cdc10,word(0x360048a0),word(0xd503201f)),(0x109af28,word(0xf9400008),word(0xb9428660)),(0x109af2c,word(0xf9415908),word(0x11000400)),(0x109af30,word(0xd63f0100),word(0xd503201f)),(0x1093bc0,word(0xf9400008),word(0xb9428660)),(0x1093bc4,word(0xf9415908),word(0x11000400)),(0x1093bc8,word(0xd63f0100),word(0xd503201f))],'25e3605f33ad201b82a06ea6ee85f6b6f1fa6a3095d144bbef35a8036a9adca3')
# Recheck free-buffer count after taking the same wait mutex; retain original
# condition wait, timeout, release and downstream checks when none is available.
def branch(a,b): return word(0x14000000 | (((b-a)//4)&0x3ffffff))
cave=0x494e40
code=word(0xb9401328)+word(0x34000068)+word(0x2a1f03e0)+branch(cave+12,0x25088c)+word(0xa9448276)+branch(cave+20,0x250878)
scoped('/usr/lib/hw/com.qti.chi.override.so','chi',[
 (96,struct.pack('<Q',0x494e34),struct.pack('<Q',cave+len(code))),
 (104,struct.pack('<Q',0x494e34),struct.pack('<Q',cave+len(code))),
 (0x250874,word(0xa9448276),branch(0x250874,cave)),
 (cave,bytes(len(code)),code)],'c62b1317a7ffc1391eb20c1223118d7d5b1fcf868b2978b16e55354788ec5868')

dst='/usr/bin/camx-hal3-test'
scoped(dst,'haltest',[(0x33908,word(0x37f80300),word(0xd503201f)),(0x33914,word(0x540002a0),word(0xd503201f)),(0x23edc,word(0xb980daa8),word(0xd28001e8))],'36b81defe5f922431e8e7790e4e3663df1b0565b3ee2d142aa87048dd0d885a3')
(P/'scratch').mkdir(exist_ok=True);bind(P/'scratch','/data/misc/camera')
os.environ.update(LD_PRELOAD=str(P/'sink.so'),LD_LIBRARY_PATH='/usr/lib/camera/components:/usr/lib/camera',ADSP_LIBRARY_PATH='/usr/lib;/system/lib/rfsa/adsp;/system/vendor/lib/rfsa/adsp;/dsp;/usr/share/dsp-libs')
os.environ['DSP_LIBRARY_PATH']=os.environ['ADSP_LIBRARY_PATH']
# Optional startup test. The real camera services cannot see this bind.
if (P/'early-count').exists():
    count=int((P/'early-count').read_text());assert count in (2,3)
    path=Path('/usr/lib/camera/instasettings.config')
    previous=path.read_bytes();key=b'numPCRsBeforeStreamOn = 0;'
    assert previous.count(key)==1
    scoped(str(path),'startup.config',[(previous.index(key),key,key.replace(b'0',str(count).encode()))],hashlib.sha256(previous).hexdigest())
# RDI-only pipeline has no PIX resource for the OEM >30fps epoch override.
path=Path('/usr/lib/camera/instasettings.config')
previous=path.read_bytes();key=b'epochFactor = 50;'
assert previous.count(key)==1
scoped(str(path),'rdi.config',[(previous.index(key),key,b'epochFactor = -1;')],hashlib.sha256(previous).hexdigest())
# Sensor modifications exist only inside this test process namespace.
import json
for name,row in json.loads((P/'sensor-manifest.json').read_text())['candidate'].items():
    dst='/usr/lib/camera/'+name
    assert hashlib.sha256(Path(dst).read_bytes()).hexdigest()==row['base']
    assert hashlib.sha256((P/name).read_bytes()).hexdigest()==row['result']
    os.setxattr(P/name,'security.selinux',os.getxattr(dst,'security.selinux'))
    bind(P/name,dst)
# Register client inode probes before executing the test binary.
stage=P/'client-ready';stage.touch()
import time
for _ in range(500):
 if (P/'capture-go').exists():break
 time.sleep(.05)
else:sys.exit(6)
os.execv('/usr/bin/camx-hal3-test',['/usr/bin/camx-hal3-test','-f',str(P/'commands')])
