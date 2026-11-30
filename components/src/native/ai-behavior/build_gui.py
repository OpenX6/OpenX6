from pathlib import Path
import hashlib, json, struct, subprocess as sp
from elftools.elf.elffile import ELFFile
import capstone

import sys
P = Path(sys.argv[1]).resolve()
sha = lambda b: hashlib.sha256(b).hexdigest()
data = bytearray((P/'live-gui').read_bytes())
assert sha(data) == sys.argv[4]
H = struct.Struct('<II6Q')
headers = [list(H.unpack_from(data, 64+i*56)) for i in range(8)]
def offset(addr):
    for h in headers:
        if h[0] == 1 and h[3] <= addr < h[3]+h[5]: return addr-h[3]+h[2]
    raise ValueError(hex(addr))

# Verified native RAW selector reads in both the shutter and HUD.
assert data[offset(0xb361d10):offset(0xb361d18)].hex() == 'c8ffffb008a941b9'
raw_state = 0xb35a1a8
with (P/'live-gui').open('rb') as f:
    elf = ELFFile(f)
    symbols = {s.name: s['st_value'] for s in elf.get_section_by_name('.dynsym').iter_symbols()}

hooks = [
    ('GlobalGlobalClass_HandleShowLowLightToast', 'return'),
    ('GlobalGlobalClass_CheckAutoNightRecordConfirmCondition', 'false'),
    ('GlobalGlobalClass_CheckAutoNightRevertConfirmCondition', 'false'),
    ('GlobalGlobalClass_CheckShowAutoNightMoonIcon', 'false'),
    ('GlobalGlobalClass_CheckShowNightEnhanceMoonIcon', 'false'),
    ('ApplicationRootLevelPageManagerClass_OnSetLowLightPureVideoModeConfirmPageVisible', 'hide'),
    ('ApplicationRootLevelPageManagerClass_OnSetAutoPureVideoSwitchConfirmPageVisible', 'hide'),
    ('InsDevClassSwitchMode_RequestAutoNightSwitchPureVideoMode', 'request'),
    ('LiveviewFaceInfoManager_onEvent', 'face_manager'),
    ('LiveviewVirtualPtzFaceRecognitionManager_onEvent', 'ptz_manager'),
    ('LiveviewFaceInfoPage_onObjectInfoUpdate', 'face_frames'),
]
ext = headers[6]
assert ext[:2] == [1, 5] and ext[5] == ext[6] and len(data) == ext[2]+ext[5]
start = (ext[3]+ext[5]+15)&~15
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
relay = headers[3]
relay_start = (relay[3]+relay[5]+15)&~15
assert relay_start+len(hooks)*8 <= 0x7018000
rw = headers[4]
state = (rw[3]+rw[6]+15)&~15
assert state+16 < ext[3]
row_site=0x7009414
old_row=struct.unpack('<I',data[offset(row_site):offset(row_site)+4])[0]
assert old_row>>26==5
delta=old_row&0x3ffffff
if delta&(1<<25):delta-=1<<26
previous_row=row_site+delta*4
source = ['.text', '.p2align 2']
ld = [f'raw_state = {raw_state};',f'global_state = {state};',f'face_state = {state+4};',f'previous_row = {previous_row};']
ld += [f'{k} = {v};' for k,v in dict(switch_class=0x715cf38,switch_title=0x964030,switch_checked=0x9640f0,new_object=0x4db3b0,new_string=0x4e3e80,new_slot=0x4e1830,group_add=0x58b350,create_component=0x75f8b0,frame_visible=0x91d1e0,get_auto=0x4db7a0,app_id=0x702d108,app_class=0x70f97c8,load_font=0x4df4d0,title_font=0x955910,small_title=0x702cc48,font_class=0x712a580,page_title=0x761eb0,arrow_title=0x963270,create_subpage=0x7522b0,page_class=0x710bff8,arrow_class=0x715c318).items()]
records = []
for i, (name, kind) in enumerate(hooks):
    site = symbols[name]
    before = bytes(data[offset(site):offset(site)+8])
    instructions = list(md.disasm(before, site))
    assert len(instructions) == 2 and instructions[0].mnemonic == 'paciasp'
    key = f'gate_{i}'
    cache = 'face_state' if kind in ('face_manager','ptz_manager','face_frames') else 'global_state'
    source += [f'.global {key}', f'{key}:', f'adrp x16, {cache}',f'ldr w17, [x16, :lo12:{cache}]',f'cbnz w17, {key}_loaded','stp x18,x30,[sp,#-16]!']
    for n in range(0,16,2):source += [f'stp x{n},x{n+1},[sp,#-16]!']
    source += ['bl load_global']
    for n in reversed(range(0,16,2)):source += [f'ldp x{n},x{n+1},[sp],#16']
    source += ['ldp x18,x30,[sp],#16',f'adrp x16, {cache}',f'ldr w17, [x16, :lo12:{cache}]',f'{key}_loaded:','cmp w17,#2',f'b.eq {key}_raw','adrp x16, raw_state',
               'ldr w17, [x16, :lo12:raw_state]']
    for profile in (() if kind in ('face_manager','ptz_manager','face_frames') else (30,31,32,50,60)):
        source += [f'cmp w17, #{profile}', f'b.eq {key}_raw']
    source += [f'b {key}_stock', f'{key}_raw:']
    if kind in ('face_manager','ptz_manager','face_frames'):
        source += ['stp x0,x30,[sp,#-16]!',f'bl hide_{kind}','ldp x0,x30,[sp],#16','autiasp','ret']
    elif kind == 'hide': source += ['mov w1, wzr', f'b {key}_stock']
    elif kind == 'request': source += ['strb wzr, [x0, #0xa6]', 'autiasp', 'ret']
    elif kind == 'false': source += ['mov w0, wzr', 'autiasp', 'ret']
    else: source += ['autiasp', 'ret']
    source += [f'{key}_stock:']
    for j, ins in enumerate(instructions[1:]):
        if ins.mnemonic == 'adrp':
            reg, value = ins.op_str.split(', ')
            target = int(value.lstrip('#'), 16)
            ld.append(f'page_{i}_{j} = {target};')
            source += [f'adrp {reg}, page_{i}_{j}']
        else:
            assert ins.mnemonic in ('paciasp', 'stp', 'sub', 'mov'), ins
            source += [f'.inst 0x{struct.unpack("<I", ins.bytes)[0]:08x}']
    ld.append(f'back_{i} = {relay_start+i*8+4};')
    source += [f'b back_{i}']
    records.append(dict(name=name, site=site, kind=kind, key=key, before=before.hex()))
source += ['.global row_bridge','row_bridge:','bti c','stp x29,x30,[sp,#-16]!','mov x0,x19','bl hint_row','ldp x29,x30,[sp],#16','b previous_row']
ld += [f'SECTIONS {{ . = {start}; .text : {{ *(.text*) *(.rodata*) }} /DISCARD/ : {{ *(.note*) *(.eh_frame*) }} }}']
(P/'gate.S').write_text('\n'.join(source)+'\n')
(P/'gate.ld').write_text('\n'.join(ld)+'\n')
llvm = str(Path(sys.argv[2]).resolve().parent)+'/'
sp.run([llvm+'clang', '--target=aarch64-linux-gnu', '-c', P/'gate.S', '-o', P/'gate.o'], check=True)
sp.run([llvm+'clang','--target=aarch64-linux-gnu','-Oz','-ffreestanding','-fpie','-fno-builtin','-fno-stack-protector','-fno-asynchronous-unwind-tables','-fno-jump-tables','-mgeneral-regs-only','-mbranch-protection=bti+pac-ret','-c',P/'toggle.c','-o',P/'toggle.o'],check=True)
sp.run([sys.argv[3], '-flavor', 'gnu','--no-relax','--pic-veneer', '-T', P/'gate.ld', P/'gate.o',P/'toggle.o', '-o', P/'gate.elf'], check=True)
sp.run([llvm+'llvm-objcopy', '-O', 'binary', '--only-section=.text', P/'gate.elf', P/'gate.bin'], check=True)
with (P/'gate.elf').open('rb') as f:
    syms = {s.name:s['st_value'] for s in ELFFile(f).get_section_by_name('.symtab').iter_symbols()}
def jump(site, target):
    delta=target-site
    assert delta%4==0 and -(1<<27)<=delta<(1<<27)
    return struct.pack('<I',0x14000000|((delta//4)&0x3ffffff))
edits=[]
def edit(at, before, after):
    assert bytes(data[at:at+len(before)]) == before
    edits.append([at,before.hex(),after.hex()])
    data[at:at+len(before)] = after
for r in records:
    r['target']=syms[r['key']]
    r['stock']=syms[r['key']+'_stock']
    r['relay']=relay_start+records.index(r)*8
    edit(offset(r['site']+4),bytes.fromhex(r['before'])[4:],jump(r['site']+4,r['relay']))
relay_bytes=b''.join(jump(r['relay'],r['target'])+jump(r['relay']+4,r['site']+8) for r in records)
relay_off=relay[2]+relay_start-relay[3]
edit(relay_off,bytes(len(relay_bytes)),relay_bytes)
old_relay=H.pack(*relay)
relay[5]=relay[6]=relay_start+len(relay_bytes)-relay[3]
edit(64+3*56,old_relay,H.pack(*relay))
edit(offset(row_site),struct.pack('<I',old_row),jump(row_site,syms['row_bridge']))
old_rw=H.pack(*rw);rw[6]=state+16-rw[3];edit(64+4*56,old_rw,H.pack(*rw))
tail=bytes(start-(ext[3]+ext[5]))+(P/'gate.bin').read_bytes()
old_header=H.pack(*ext)
ext[5]+=len(tail);ext[6]+=len(tail)
edit(64+6*56,old_header,H.pack(*ext));edit(len(data),b'',tail)
(P/'candidate-gui').write_bytes(data)
(P/'patch.json').write_text(json.dumps(dict(base=sha((P/'live-gui').read_bytes()),gui=sha(data),raw_state=raw_state,global_state=state,face_state=state+4,load_global=syms['load_global'],hint_row=syms['hint_row'],clicked=syms['hint_clicked'],face_clicked=syms['face_clicked'],open_choices=syms['open_choices'],hooks=records,edits=edits),indent=2))
print('Built',sha(data),'bytes',len(data),'hooks',len(records))
