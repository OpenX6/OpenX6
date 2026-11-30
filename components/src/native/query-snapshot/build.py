"""Build the exact-kernel query helper from checked sources."""
from pathlib import Path
import os,subprocess,hashlib,json

def build(src,out):
 kernel=Path(os.environ['OPENX6_KERNEL_SRC']);obj=Path(os.environ['OPENX6_KERNEL_OUT']);llvm=Path(os.environ['OPENX6_KERNEL_LLVM'])
 subprocess.run([os.environ.get('OPENX6_MAKE','make'),'-C',str(kernel),'O='+str(obj),'M='+str(src),'ARCH=arm64','LLVM='+str(llvm)+'/', 'HOSTCC=/usr/bin/clang','HOSTCXX=/usr/bin/clang++','KBUILD_EXTRA_SYMBOLS='+str(src/'imports.symvers'),'modules'],check=True)
 data=(src/'x6_query_snapshot.ko').read_bytes()
 assert data[:4]==b'\x7fELF'
 m=json.loads((src/'manifest-template.json').read_text());m['module']=hashlib.sha256(data).hexdigest()
 return data,(json.dumps(m,sort_keys=True,separators=(',',':'))+'\n').encode()
