"""Build checked kernel helpers and bind saved Wi-Fi/USB-power GUI overlays."""
from pathlib import Path
import os,struct,json,hashlib,subprocess,shutil
from .common import require,sha,canonical

def sections(blob):
 eh=struct.unpack_from('<16sHHIQQQIHHHHHH',blob);off,sz,num,idx=eh[6],eh[11],eh[12],eh[13]
 sh=[struct.unpack_from('<IIQQQQIIQQ',blob,off+i*sz) for i in range(num)];strings=blob[sh[idx][4]:sh[idx][4]+sh[idx][5]]
 def cstr(b,i):return b[i:b.index(0,i)].decode()
 names=[cstr(strings,s[0]) for s in sh];out={}
 for i,s in enumerate(sh):
  name=names[i]
  if s[2]&2 and name!='.note.gnu.build-id':out[name]=dict(type=s[1],flags=s[2],align=s[8],size=s[5],sha256=hashlib.sha256(blob[s[4]:s[4]+s[5]] if s[1]!=8 else b'').hexdigest())
  if s[1]==4 and sh[s[7]][2]&2:
   symtab=sh[s[6]];st=sh[symtab[6]];text=blob[st[4]:st[4]+st[5]];rel=[]
   for at in range(s[4],s[4]+s[5],s[9]):
    ro,info,add=struct.unpack_from('<QQq',blob,at);sy=struct.unpack_from('<IBBHQQ',blob,symtab[4]+(info>>32)*symtab[9]);sn=cstr(text,sy[0]);sn=sn or (names[sy[3]] if sy[3]<num else str(sy[3]));rel.append([ro,info&0xffffffff,sn,sy[4],add])
   out[name]=rel
 return out

def module(native,out,name,clang):
    src=native/'kernel-source'/name
    provenance=json.loads((src/'sources.json').read_bytes())
    original=native/('query-snapshot' if name=='x6_query_snapshot' else 'power-wifi/module')
    for filename,pin in provenance['generated_from'].items():
        require(sha((original/filename).read_bytes())==pin,'Kernel source changed: '+filename)
    work=out/'kernel-compiled'/name;work.mkdir(parents=True)
    for filename,pin in provenance['assembly'].items():
        require(sha((src/filename).read_bytes())==pin,'Kernel assembly changed')
        subprocess.run([clang,'--target=aarch64-linux-gnu','-march=armv8.5-a','-c','-x','assembler','-o',str(work/(filename[:-2]+'.o')),str(src/filename)],check=True)
    linker=os.environ.get('OPENX6_KERNEL_LLD') or shutil.which('kernel-lld')
    require(linker is not None,'Exact-kernel linker missing from desktop runtime')
    dest=work/(name+'.ko')
    subprocess.run([linker,'-flavor','gnu','-r','-EL','-maarch64elf','-z','norelro','-z','noexecstack','--build-id=sha1','-T',str(src/'module.lds'),'-o',str(dest),str(work/(name+'.o')),str(work/(name+'.mod.o'))],check=True)
    data=dest.read_bytes()
    require(sections(data)==json.loads((src/'loadable.json').read_bytes()),'Kernel code/data/imports/relocations differ from tested module')
    return data

def build(native,out,clang,lld,gui,setup,put):
    query=module(native,out,'x6_query_snapshot',clang)
    qm=json.loads((native/'query-snapshot/manifest-template.json').read_bytes());qm['module']=sha(query)
    put('/usr/share/x6-query-snapshot/x6_query_snapshot.ko',query)
    put('/usr/share/x6-query-snapshot/manifest.json',canonical(qm))
    trust=module(native,out,'x6_trust_usb',clang)
    put('/usr/share/x6-trust-usb/x6_trust_usb.ko',trust)
    evidence=[]
    for feature in ('x6-wifi-client','x6-trust-usb'):
        src=native/'power-wifi'/feature
        from .connected_gui import patch as compile_menu
        manifest=json.loads((src/'manifest.json').read_bytes())
        before=sha(gui)
        gui,patch=compile_menu(gui,src,out/'connected-build'/feature,feature,clang,lld)
        manifest['base_setup']=sha(setup)
        require(setup.count(before.encode())==1,'GUI helper pin missing')
        patchbytes=canonical(patch);manifest['files']['patch.json']=sha(patchbytes)
        if feature=='x6-trust-usb':manifest['files']['x6_trust_usb.ko']=sha(trust)
        for name,pin in manifest['files'].items():
            if name not in ('patch.json','x6_trust_usb.ko'):require(sha((src/name).read_bytes())==pin,'Connected feature source differs')
        put('/usr/share/'+feature+'/patch.json',patchbytes)
        put('/usr/share/'+feature+'/manifest.json',canonical(manifest))
        setup=setup.replace(before.encode(),sha(gui).encode())
        evidence.append(dict(feature=feature,base=before,gui=sha(gui),setup=sha(setup)))
    (out/'connected-gui').write_bytes(gui);(out/'connected-setup').write_bytes(setup)
    (out/'power-wifi-build.json').write_bytes(canonical(evidence))
