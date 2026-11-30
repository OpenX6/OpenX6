"""Compile RAW profiles and assemble the current runtime from pinned sources."""
import hashlib,io,json,subprocess,tarfile,tempfile,gzip
from pathlib import Path

def build(src,zig,strip,original,renderer):
    sha=lambda b:hashlib.sha256(b).hexdigest()
    plan=json.loads((src/'tap.json').read_bytes());assert sha(original)==plan['base'];tap=bytearray(original)
    for off,old,new in plan['edits']:
        old=bytes.fromhex(old);assert tap[off:off+len(old)]==old;tap[off:off+len(old)]=bytes.fromhex(new)
    assert sha(tap)==plan['result']
    files={str(p.relative_to(src/'runtime')):p.read_bytes() for p in sorted((src/'runtime').rglob('*')) if p.is_file()}
    assert not any(b.startswith(b'\x7fELF') for b in files.values())
    files['preview-render-original.so']=renderer
    with tempfile.TemporaryDirectory() as tmp:
        def binary(name,flags,target='aarch64-linux-gnu.2.35',do_strip=True):
            out=Path(tmp)/name
            subprocess.run([zig,'cc','-target',target,'-O3','-g0',*flags,'-o',out],check=True)
            if do_strip:subprocess.run([strip,'--strip-all',out],check=True)
            return out.read_bytes()
        anchor=binary('anchor',['-fPIC','-shared',src/'anchor.c'])
        single=binary('single',['-mcpu=cortex_a76','-fPIC','-shared','-I'+str(src/'30'),src/'single8k/compress.c','-lpthread','-ldl','-lm'])
        for p in (31,32):files[f'{p}/sink.so']=single;files[f'{p}/writer.so']=anchor
        for p in (30,50,60):
            inc=src/str(p);files[f'{p}/card']=binary('card',['-mcpu=baseline+dotprod+lse','-DFAST=1','-I'+str(inc),inc/'capture.c','-pthread'])
            dec=inc/'decoder';flags=json.loads((dec/'flags.json').read_text());files[f'{p}/extract{p}']=binary('extract',['-I'+str(dec),*flags,src/'extract.c'])
            files[f'{p}/writer.so']=anchor;files[f'{p}/rt-tap.so']=bytes(tap)
        for p in (40,41,42,43):
            inc=src/str(p)
            files[f'{p}/card']=binary('newcard',['-mcpu=cortex_a77','-static','-pthread',inc/'capture.c'],target='aarch64-linux-musl',do_strip=False)
            files[f'{p}/writer.so']=anchor
        for p in (44,45,46,47,48,49):
            inc=src/str(p);target='aarch64-linux-gnu.2.31' if p==48 else 'aarch64-linux-gnu.2.35';cpu='cortex_a77' if p==48 else ('cortex_a76' if p in (44,45) else 'cortex_a78')
            files[f'{p}/sink.so']=binary('sink',['-mcpu='+('cortex_a78' if p in (44,45) else cpu),inc/'sink.c','-shared','-fPIC','-pthread','-ldl','-lm'],target=target,do_strip=False)
            files[f'{p}/verify_extract']=binary('verify',['-mcpu='+cpu,inc/'verify_extract.c','-lm'],target=target,do_strip=False)
            files[f'{p}/writer.so']=anchor
    buf=io.BytesIO()
    with gzip.GzipFile(fileobj=buf,mode='wb',mtime=0,filename='') as gz,tarfile.open(fileobj=gz,mode='w') as archive:
        for n,b in sorted(files.items()):
            m=tarfile.TarInfo(n);m.mode=0o700;m.size=len(b);archive.addfile(m,io.BytesIO(b))
    return buf.getvalue()
