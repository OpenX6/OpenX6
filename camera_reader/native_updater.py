"""Use the native updater from the selected OpenX6 build, not the old camera.

No vendor binary is bundled in source or required from a previous installation.
Third-party plaintext packages without this component still go to the camera's
native updater; their format/model checks belong to that updater.
"""
import hashlib
from pathlib import Path
import shutil
import tempfile
import zipfile
import stat
import struct

MAINTENANCE_UPDATERS = frozenset({
    '7a66e650cd7c64000b63a3a971f633cd7ea91fd5205460133527aff5103466ec',
    'e539288113454db726afdd982ec5e57caef8b413be8279baa0fd2e769a258365',
})

def from_package(path):
    """Best-effort helper extraction, never a target-package acceptance policy."""
    if not zipfile.is_zipfile(path):return None
    try:
        with zipfile.ZipFile(path) as z:
            members=[m for m in z.infolist() if m.filename=='system.new.dat']
            if len(members)!=1 or not 0<members[0].file_size<=4<<30:return None
            with tempfile.TemporaryDirectory(prefix='openx6-install-native-') as t:
                image=Path(t)/'system.img'
                with z.open(members[0]) as src,image.open('xb') as out:
                    shutil.copyfileobj(src,out,4<<20)
                updater=read_file(image,'/usr/bin/ins_otad')
    except (ValueError,FileNotFoundError,zipfile.BadZipFile,NotImplementedError,RuntimeError):
        # Unknown/encrypted ZIP members are for the selected package/native
        # updater to interpret. They do not authorize us to rewrite the input.
        return None
    if updater is None:return None
    if hashlib.sha256(updater).hexdigest() not in MAINTENANCE_UPDATERS:return None
    return updater


def read_file(image, path):
    """Bounded read-only ext4 extent reader; no debugfs/Homebrew dependency.

    This reads only the selected image's native updater. The returned executable
    must still match the expected target digest above before it can be bundled.
    """
    with Path(image).open('rb') as stream:
        size=Path(image).stat().st_size
        def at(offset,n):
            if offset<0 or n<0 or offset+n>size:raise ValueError('Ext4 read outside image')
            stream.seek(offset);b=stream.read(n)
            if len(b)!=n:raise ValueError('Short ext4 read')
            return b
        def u16(b,o):return struct.unpack_from('<H',b,o)[0]
        def u32(b,o):return struct.unpack_from('<I',b,o)[0]
        sb=at(1024,1024)
        if u16(sb,56)!=0xef53:raise ValueError('Expected ext4 image')
        block=1024<<u32(sb,24);ipg=u32(sb,40);isize=u16(sb,88)
        desc=max(32,u16(sb,254)) if u32(sb,96)&0x80 else 32
        if block not in (1024,2048,4096) or not ipg or not 128<=isize<=block or desc not in (32,64):raise ValueError('Unsupported ext4 geometry')
        gdt=(u32(sb,20)+1)*block
        def inode(number):
            if not 1<=number<=u32(sb,0):raise ValueError('Invalid inode')
            group,index=divmod(number-1,ipg);d=at(gdt+group*desc,desc)
            table=u32(d,8)+(u32(d,40)<<32 if desc>=64 else 0)
            return at(table*block+index*isize,isize)
        def contents(number):
            ino=inode(number);mode=u16(ino,0);length=u32(ino,4)|(u32(ino,108)<<32)
            if not (stat.S_ISREG(mode) or stat.S_ISDIR(mode)) or length>32<<20:raise ValueError('Unexpected ext4 file')
            if not u32(ino,32)&0x80000:raise ValueError('Expected extent-mapped file')
            output=bytearray(length);visited=set()
            def extents(b,level=0):
                if len(b)<12 or u16(b,0)!=0xf30a or u16(b,6)>5 or level>5:raise ValueError('Invalid extent tree')
                count=u16(b,2);depth=u16(b,6)
                if count>(len(b)-12)//12:raise ValueError('Invalid extent count')
                for i in range(count):
                    o=12+i*12;logical=u32(b,o)
                    if depth:
                        child=u32(b,o+4)|(u16(b,o+8)<<32)
                        if child in visited:raise ValueError('Extent cycle')
                        visited.add(child);extents(at(child*block,block),level+1)
                    else:
                        n=u16(b,o+4)
                        if n>32768:continue # unwritten extents read as zero
                        physical=u32(b,o+8)|(u16(b,o+6)<<32)
                        offset=logical*block;amount=min(n*block,max(0,length-offset))
                        if amount:output[offset:offset+amount]=at(physical*block,amount)
            extents(ino[40:100]);return mode,bytes(output)
        current=2
        for part in Path(path).parts[1:]:
            mode,data=contents(current)
            if not stat.S_ISDIR(mode):raise ValueError('Non-directory in updater path')
            found=None;off=0
            while off<len(data):
                if off+8>len(data):raise ValueError('Short directory entry')
                number=u32(data,off);length=u16(data,off+4);n=data[off+6]
                if length<8 or length%4 or off+length>len(data) or n>length-8:raise ValueError('Invalid directory entry')
                if number and data[off+8:off+8+n]==part.encode():found=number;break
                off+=length
            if found is None:return None
            current=found
        mode,data=contents(current)
        if not stat.S_ISREG(mode):raise ValueError('Updater is not a regular file')
        return data
