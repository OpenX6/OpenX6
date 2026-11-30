"""Link the tested connection menus against this build's live GUI layout."""
from pathlib import Path
import json,struct,subprocess
from elftools.elf.elffile import ELFFile
from .common import require,sha,canonical
from .panel_patch import SYMS,SITE
H=struct.Struct('<II6Q')
FLAGS=['--target=aarch64-linux-gnu','-Oz','-ffreestanding','-fpie','-fno-builtin','-fno-stack-protector','-fno-asynchronous-unwind-tables','-fno-jump-tables','-mgeneral-regs-only','-mbranch-protection=bti+pac-ret']

def patch(data,src,out,feature,clang,lld):
    out.mkdir(parents=True,exist_ok=True);b=bytearray(data)
    heads=[list(H.unpack_from(b,64+i*56)) for i in range(struct.unpack_from('<H',b,56)[0])]
    rx,rw,ext=heads[3],heads[4],heads[6]
    require(rx[:2]==[1,5] and rw[:2]==[1,6] and ext[:2]==[1,5] and ext[2]+ext[5]==len(b) and ext[5]==ext[6],'Connection GUI segment mismatch')
    def offset(a):
        for h in heads:
            if h[0]==1 and h[3]<=a<h[3]+h[5]:return h[2]+a-h[3]
        raise ValueError('Unmapped native GUI address')
    def branch(a,kind):
        n=struct.unpack_from('<I',b,offset(a))[0];require(n>>26==kind,'Connection hook branch changed')
        dest=a+4*(((n&0x3ffffff)^0x2000000)-0x2000000)
        require(any(h[0]==1 and h[1]&1 and h[3]<=dest<h[3]+h[5] for h in heads),'Previous GUI target outside executable segment')
        return dest
    base=(ext[3]+ext[5]+15)&~15;state=(rw[3]+rw[6]+15)&~15
    if feature=='x6-wifi-client':
        require(state+4096<ext[3],'Wi-Fi state overlaps code')
        symbols=SYMS|dict(previous=branch(SITE,0x25),previous_wifi=branch(0x8e33cc,5),state=state,root_id=SYMS['global_obj'],root_class=SYMS['global_class'],button_class=0x7157278,key_text=0x9587b0,key_font=0x9588a0,key_color=0x9586e0,key_bg=0x958770,key_fg=0x958950,key_height=0x958680,key_width=0x969710,new_slot=0x4e1830,arrow_class=0x715c318,arrow_title=0x963270,key_bitmap_set=0x9586b0,key_bitmap=0x701ed40,bitmap_class=0x712a5e0,list_class=0x702af78,slide_class=0x702a6f8,list_slide=0x5935b0,list_height=0x5937c0,list_count=0x593950,list_item_class=0x593cd0,list_offset=0x587690,clip_views=0x58abb0,restack_behind=0x58b2f0)
        sources=['menu.c'];flags=FLAGS+['-ffunction-sections']
    else:
        require(feature=='x6-trust-usb','Unknown connection feature')
        symbols=dict(previous=branch(0x7009414,5),switch_class=0x715cf38,switch_title=0x964030,switch_checked=0x9640f0,new_object=0x4db3b0,new_string=0x4e3e80,new_slot=0x4e1830,group_add=0x58b350)
        sources=['menu.c','bridge.S'];flags=FLAGS
    (out/'link.ld').write_text('\n'.join(f'{k} = {v};' for k,v in symbols.items())+f'\nSECTIONS {{ . = {base}; .payload : {{ *(.text*) *(.rodata*) }} .bad : {{ *(.got*) *(.data*) *(.bss*) }} ASSERT(SIZEOF(.bad)==0,"unexpected relocations") /DISCARD/ : {{ *(.note*) *(.eh_frame*) }} }}')
    objects=[]
    for name in sources:
        dest=out/(name+'.o');objects.append(dest)
        subprocess.run([clang,*flags,'-c',src/name,'-o',dest],check=True)
    subprocess.run([lld,'-flavor','gnu','--no-relax','--pic-veneer','-T',out/'link.ld',*objects,'-o',out/'menu.elf'],check=True)
    with (out/'menu.elf').open('rb') as f:
        e=ELFFile(f);code=e.get_section_by_name('.payload').data();sy={s.name:s['st_value'] for s in e.get_section_by_name('.symtab').iter_symbols()}
    edits=[]
    def edit(at,old,new):
        require(b[at:at+len(old)]==old,'Connection edit overlap');b[at:at+len(old)]=new;edits.append([at,old.hex(),new.hex()])
    if feature=='x6-wifi-client':
        relay=(rx[3]+rx[5]+15)&~15
        require(relay+24<(rw[3]&~4095),'Wi-Fi relay space occupied')
        for i,(site,name,link) in enumerate([(SITE,'tick_entry',True),(0x8e33cc,'wifi_entry',False)]):
            target=relay+i*12;dest=sy[name];pages=(dest>>12)-(target>>12)
            require(0<=pages<1<<20,'Wi-Fi relay page range')
            stub=struct.pack('<III',0x90000010|((pages&3)<<29)|((pages>>2)<<5),0x91000210|((dest&4095)<<10),0xd61f0200)
            at=rx[2]+target-rx[3];edit(at,bytes(12),stub)
            require(abs(target-site)<1<<27,'Wi-Fi branch range')
            at=offset(site);edit(at,bytes(b[at:at+4]),struct.pack('<I',(0x94000000 if link else 0x14000000)|(((target-site)//4)&0x3ffffff)))
        old=H.pack(*rx);rx[5]=rx[6]=relay+24-rx[3];edit(64+3*56,old,H.pack(*rx))
        old=H.pack(*rw);rw[6]=state+4096-rw[3];edit(64+4*56,old,H.pack(*rw))
    else:
        site=0x7009414;d=sy['row_bridge']-site;require(abs(d)<1<<27,'Trust USB branch range')
        at=offset(site);edit(at,bytes(b[at:at+4]),struct.pack('<I',0x14000000|((d//4)&0x3ffffff)))
    edit(len(b),b'',bytes(base-ext[3]-ext[5])+code)
    old=H.pack(*ext);ext[5]=ext[6]=len(b)-ext[2];edit(64+6*56,old,H.pack(*ext))
    result=dict(base=sha(data),sha256=sha(b),edits=edits)
    (out/'build.json').write_bytes(canonical(dict(symbols=sy,state=state,base=sha(data),sha256=sha(b),size=len(code))))
    (out/'candidate-gui').write_bytes(b)
    return bytes(b),result
