from pathlib import Path
import struct,hashlib,json,subprocess as sp
from elftools.elf.elffile import ELFFile
import sys
P=Path(sys.argv[1]).resolve()
S=P/'input'
llvm=str(Path(sys.argv[2]).resolve().parent)+'/'
H=struct.Struct('<II6Q')
def sha(b):return hashlib.sha256(b).hexdigest()
def build(name,source,hooks):
 data=bytearray(source.read_bytes());basehash=sha(data)
 hs=[list(H.unpack_from(data,64+56*i)) for i in range(9)]
 rx=hs[0];rw=hs[1];start=(rx[5]+15)&~15;counter=(rw[3]+rw[6]+15)&~15
 # Use only unmapped file padding before the next segment's page, preserve notes/sections.
 limit=hs[1][2]&~4095
 assert not any(data[start:limit])
 a=['.text','.p2align 2'];ld=[f'counts = {counter};'];records=[]
 for i,(site,kind) in enumerate(hooks):
  before=bytes(data[site:site+4]);key=f'g{i}'
  if kind=='core':a += [f'.global {key}',f'{key}:','cmp w1,#4',f'b.ne {key}_stock']
  else:a += [f'.global {key}',f'{key}:']
  a += ['stp x18,x30,[sp,#-16]!']
  for n in range(0,18,2):a += [f'stp x{n},x{n+1},[sp,#-16]!']
  a += ['mrs x16,nzcv','stp x16,xzr,[sp,#-16]!','bl disabled','cmp w0,#0',f'b.eq {key}_normal_saved']
  # Diagnostic counters are per-hook normal/blocked and do not control behavior.
  for label,idx in [('blocked',i*2+1),('normal',i*2)]:
   if label=='normal':a += [f'{key}_normal_saved:']
   a += ['adrp x16,counts','add x16,x16,:lo12:counts',f'ldr x17,[x16,#{idx*8}]','add x17,x17,#1',f'str x17,[x16,#{idx*8}]','ldp x16,xzr,[sp],#16','msr nzcv,x16']
   for n in reversed(range(0,18,2)):a += [f'ldp x{n},x{n+1},[sp],#16']
   a += ['ldp x18,x30,[sp],#16']
   if label=='normal':a += [f'b {key}_stock']
   elif kind in ('publish','grid'):
    field=0x428 if kind=='publish' else 0x978
    a += [f'strb wzr,[x20,#{field}]','mov w8,wzr',f'b resume{i}']
   elif kind=='grid_route':a += ['mov w8,wzr',f'.inst 0x{struct.unpack("<I",before)[0]:08x}',f'b resume{i}']
   else:a += ['mov w0,wzr','autiasp','ret']
  a += [f'{key}_stock:',f'.inst 0x{struct.unpack("<I",before)[0]:08x}',f'b resume{i}']
  ld += [f'resume{i} = {site+4};']
  records.append(dict(site=site,kind=kind,before=before.hex(),key=key))
 a += ['disabled:','mov x0,#-100','adrp x1,path','add x1,x1,:lo12:path','mov x2,#0x800','movk x2,#0xa,lsl#16','mov x3,xzr','mov x8,#56','svc #0','tbnz x0,#63,absent','mov x8,#57','svc #0','mov w0,#1','ret','absent:','mov w0,wzr','ret','path:','.asciz "/data/x6-owner-features/disable-face-detection"']
 ld += [f'SECTIONS {{ . = {start}; .text : {{ *(.text*) }} /DISCARD/ : {{ *(.note*) *(.eh_frame*) }} }}']
 (P/(name+'.S')).write_text('\n'.join(a));(P/(name+'.ld')).write_text('\n'.join(ld))
 sp.run([llvm+'clang','--target=aarch64-linux-gnu','-c',P/(name+'.S'),'-o',P/(name+'.o')],check=True)
 sp.run([sys.argv[3],'-flavor','gnu','--no-relax','-T',P/(name+'.ld'),P/(name+'.o'),'-o',P/(name+'.elf')],check=True)
 sp.run([llvm+'llvm-objcopy','-O','binary','--only-section=.text',P/(name+'.elf'),P/(name+'.bin')],check=True)
 with (P/(name+'.elf')).open('rb') as f:syms={s.name:s['st_value'] for s in ELFFile(f).get_section_by_name('.symtab').iter_symbols()}
 code=(P/(name+'.bin')).read_bytes();assert start+len(code)<=limit,(name,hex(start+len(code)),hex(limit))
 data[start:start+len(code)]=code
 for r in records:
  r['target']=syms[r['key']];r['stock']=syms[r['key']+'_stock']
  struct.pack_into('<I',data,r['site'],0x14000000|(((r['target']-r['site'])//4)&0x3ffffff))
 rx[5]=rx[6]=start+len(code);rw[6]=counter+16*len(hooks)-rw[3]
 for i,h in [(0,rx),(1,rw)]:H.pack_into(data,64+56*i,*h)
 (P/(name+'.so')).write_bytes(data)
 plan=dict(source=str(source),original=basehash,sha256=sha(data),counter=counter,hooks=records,range=[start,start+len(code)])
 (P/(name+'.json')).write_text(json.dumps(plan,indent=2));print(name,sha(data),len(code))
build('face',S/'camera/components/com.insta.node.face.so',[(0x10354,'schedule'),(0x11204,'detect'),(0x11b98,'publish'),(0x11d40,'grid_route'),(0x11e44,'grid')])
build('core',S/'com.insta.algo.core.so',[(0x7504,'core')])
