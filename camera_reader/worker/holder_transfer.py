"""Post-boot, root-authorized transfer of public Holder roles only.

No prior Holder private key is consumed. Ordinary card installation never calls
this module. The desktop passes a request bound to its just-built target image.
"""
import base64
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile

ROLES=('x6_owner_authorized_keys','x6_owner_gui_ed25519.pub','x6_owner_factory_ed25519.pub','x6_owner_update_ed25519.pub','adb_keys')

def require(ok,text):
    if not ok:raise RuntimeError(text)

def read(path,limit=16384):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        s=os.fstat(fd)
        require(stat.S_ISREG(s.st_mode) and s.st_uid==os.geteuid() and s.st_nlink==1 and not s.st_mode&0o022 and s.st_size<=limit,'Unsafe Holder record')
        b=os.read(fd,limit+1);require(len(b)==s.st_size,'Holder record changed');return b
    finally:os.close(fd)

def sync(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)

def atomic(path,data):
    fd,tmp=tempfile.mkstemp(prefix='.holder-',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path);sync(path.parent)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def exchange(a,b):
    libc=ctypes.CDLL(None,use_errno=True)
    fn=libc.renameat2;fn.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];fn.restype=ctypes.c_int
    if fn(-100,os.fsencode(a),-100,os.fsencode(b),2):
        n=ctypes.get_errno();raise OSError(n,os.strerror(n))
    sync(a.parent);sync(b.parent)

def pins_at(path):
    s=path.lstat();require(stat.S_ISDIR(s.st_mode) and s.st_uid==os.geteuid() and stat.S_IMODE(s.st_mode)==0o700,'Unsafe Holder directory')
    require({p.name for p in path.iterdir()}==set(ROLES)|{'pins.json'},'Incomplete Holder directory')
    pins=json.loads(read(path/'pins.json'))
    require(set(pins)==set(ROLES),'Incomplete Holder pins')
    for role in ROLES:require(pins[role]==hashlib.sha256(read(path/role,4096)).hexdigest(),'Holder digest mismatch')
    return pins

def _apply(request,root=Path('/'),swap=exchange,hit=lambda step:None):
    # This endpoint is invoked only after owner-authorized root connection.
    # Request content must also agree with all five keys in the booted image.
    root=Path(root)
    require(request.get('schema')==1 and set(request.get('keys',{}))==set(ROLES),'Invalid Holder transfer request')
    for key in ('release','seed','package_sha256'):require(bool(re.fullmatch('[0-9a-f]{64}',request.get(key,''))),'Invalid target identity')
    current=(root/'proc/sys/kernel/random/boot_id').read_text().strip()
    require(current!=request['source_boot'],'Target has not rebooted')
    require(read(root/'usr/share/x6-release-id').decode().strip()==request['release'],'Unexpected target image')
    require(hashlib.sha256(read(root/'usr/share/x6-firstboot-seed/manifest.json',1<<20)).hexdigest()==request['seed'],'Target seed differs')
    require(read(root/'data/x6-owner-features/complete.json').decode().strip()==request['seed'],'Target startup migration incomplete')
    marked=json.loads(read(root/'data/x6-slot-state/status.json'))
    require(marked.get('boot')==current and marked.get('result') in ('marked','already-successful'),'New boot not confirmed successful')
    slot=json.loads(read(root/'data/x6-slot-state/state.json'))
    require(request.get('source_slot') in ('_a','_b'),'Source slot missing; installation cannot be confirmed')
    require(slot.get('slot') in ('_a','_b') and slot['slot']!=request['source_slot'] and slot.get('last',{}).get('boot')==current,'Target slot did not change; installation not confirmed')
    keys={};new={}
    for role in ROLES:
        b=base64.b64decode(request['keys'][role],validate=True)
        require(0<len(b)<=4096 and b'PRIVATE KEY' not in b,'Public roles only')
        embedded=root/('adb_keys' if role=='adb_keys' else 'ins/etc/'+role)
        require(read(embedded,4096)==b,'Public role differs from built target')
        keys[role]=b;new[role]=hashlib.sha256(b).hexdigest()
    live=root/'data/x6-holder-v1'
    parent=root/'data/x6-holder-transfer';parent.mkdir(mode=0o700,exist_ok=True)
    s=parent.lstat();require(stat.S_ISDIR(s.st_mode) and s.st_uid==os.geteuid() and stat.S_IMODE(s.st_mode)==0o700,'Unsafe transfer directory')
    tx=parent/request['package_sha256'];tx.mkdir(mode=0o700,exist_ok=True)
    s=tx.lstat();require(stat.S_ISDIR(s.st_mode) and s.st_uid==os.geteuid() and stat.S_IMODE(s.st_mode)==0o700,'Unsafe transaction directory')
    journal=tx/'state.json';stage=tx/'public-roles'
    current_pins=pins_at(live)
    if journal.exists():
        state=json.loads(read(journal));require(state['new']==new and state['release']==request['release'],'Different pending Holder change')
        require(current_pins in (state['old'],new),'Holder changed independently')
    else:
        state=dict(schema=1,release=request['release'],old=current_pins,new=new,phase='prepared')
        atomic(journal,json.dumps(state,sort_keys=True).encode());hit('journal')
    if current_pins!=new:
        if not stage.exists():stage.mkdir(mode=0o700)
        st=stage.lstat();require(stat.S_ISDIR(st.st_mode) and st.st_uid==os.geteuid() and stat.S_IMODE(st.st_mode)==0o700,'Unsafe public staging')
        require({p.name for p in stage.iterdir()}<=set(ROLES)|{'pins.json'},'Unknown staged files')
        for role,b in keys.items():atomic(stage/role,b)
        atomic(stage/'pins.json',json.dumps(new,sort_keys=True,separators=(',',':')).encode())
        require(pins_at(stage)==new,'Staged Holder differs');hit('staged')
        # Exact current-target completed migration journals contain the old
        # Owner pins. Archive those completed records before key exchange so
        # the next same-package reinstall cannot fail on stale Holder pins.
        migration=root/('data/.x6-firstboot-migrate-'+request['seed'])
        inheritance=root/('data/x6-inherit-'+request['seed'])
        if migration.exists():
            require(not migration.is_symlink() and migration.is_dir(),'Unsafe migration directory')
            require(not (migration/'old').exists() and not (migration/'new').exists() and (migration/'cleanup.ready').is_file(),'Migration cleanup still pending')
            require({p.name for p in migration.iterdir()} <= {'transaction.json','cleanup.ready'},'Unknown migration files')
            raw=read(migration/'transaction.json',4096)
            transaction=json.loads(raw)
            require(transaction.get('Version')==1 and transaction.get('To')==request['seed'],'Migration target differs')
            marker=(hashlib.sha256(raw).hexdigest()+'\n'+request['seed']+'\n').encode()
            require(read(migration/'cleanup.ready',256)==marker,'Migration cleanup receipt differs')
        for name,path in (('completed-migration',migration),('completed-inheritance',inheritance)):
            dest=tx/name
            if path.exists():
                require(not path.is_symlink() and not dest.exists(),'Ambiguous migration archive')
                if name=='completed-inheritance':
                    require({p.name for p in path.iterdir()}=={'previous.json'},'Pending inheritance update')
                    prior=json.loads(read(path/'previous.json'))
                    expected={('adb_keys' if k=='adb_keys' else 'ins/etc/'+k):v for k,v in current_pins.items()}
                    require(prior.get('Owners')==expected,'Inheritance Holder differs')
                path.rename(dest);sync(path.parent);sync(tx)
        hit('archived')
        require(pins_at(live)==state['old'],'Holder changed before commit')
        swap(live,stage);hit('exchanged')
    require(pins_at(live)==new,'New Holder readback failed')
    # Match encoding/json.Marshal used by the installed recovery guard.
    # The guard compares exact bytes even though the role hashes are unchanged.
    canonical=json.dumps(new,sort_keys=True,separators=(',',':')).encode()
    if read(live/'pins.json')!=canonical:
        atomic(tx/'previous-pins-format.json',read(live/'pins.json'))
        atomic(live/'pins.json',canonical)
    state['phase']='committed';state['boot']=current
    atomic(journal,json.dumps(state,sort_keys=True).encode());hit('committed')
    return {'status':'HOLDER_COMMITTED','pins':new,'backup':str(stage)}


def apply(request,root=Path('/'),swap=exchange,hit=lambda step:None):
    root=Path(root)
    fd=os.open(root/'data/.x6-holder-transfer.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        st=os.fstat(fd)
        require(stat.S_ISREG(st.st_mode) and st.st_uid==os.geteuid() and st.st_nlink==1 and stat.S_IMODE(st.st_mode)==0o600,'Unsafe transfer lock')
        libc=ctypes.CDLL(None,use_errno=True)
        if libc.flock(fd,2|4)!=0:raise RuntimeError('Another Holder transfer is active')
        return _apply(request,root,swap,hit)
    finally:os.close(fd)
