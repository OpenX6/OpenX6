"""One-shot desktop installation worker; no dependency on old SD coordination."""
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import zipfile

from deploy import card_identity, shared_state, check
from install_spool import receive


from contextlib import contextmanager

@contextmanager
def _runtime_directory():
    path=tempfile.mkdtemp(prefix="x6-assistant-",dir="/run")
    yield path  # updater/helper bind mounts remain valid through handoff; reboot cleans /run

def run(host,port,token,size,digest,boot):
    check(re.fullmatch('[0-9a-f]{32}',token) and re.fullmatch('[0-9a-f]{64}',digest), 'Invalid transaction')
    prefix='/'+token+'/'
    def report(action,value):
        c=http.client.HTTPConnection(host,int(port),timeout=20)
        try:
            c.request('POST',prefix+action,str(value).encode())
            r=c.getresponse();check(r.status==200,'Desktop disconnected')
            return r.read(4096)
        finally:c.close()
    def idle():
        m=shared_state('media')
        check(m['record']['record_status']=='RecordIdle' and m['capture']['capture_status']=='CaptureIdle','Camera is busy')
        p=Path('/run/x5-raw-mode/busy')
        check(not p.exists() or p.read_text().strip()=='0','RAW recording is active')
        check(shared_state('otad')['update_status']=='Idle','Native updater is busy')
        check(Path('/proc/sys/kernel/random/boot_id').read_text().strip()==boot,'Camera rebooted')
    lock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
    fd=None;receipt=None;sent=False;started=False;rejected=False
    try:
        lock.bind('\0openx6-install-assistant')
        idle()
        fd=os.open('/mnt/sdcard',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        card=card_identity(fd)
        # Keep enough space for the verified input AND an installation copy.
        v=os.fstatvfs(fd)
        check(v.f_bavail*v.f_frsize>=int(size)*2+(256<<20),'SD needs room for transfer and private staging')
        c=http.client.HTTPConnection(host,int(port),timeout=45)
        try:
            c.request('GET',prefix+'package');r=c.getresponse()
            check(r.status==200 and r.getheader('Content-Length')==str(size),'Unexpected transfer')
            receipt=receive(r,Path('/mnt/sdcard'),int(size),digest,
                            lambda phase,n,total:report('readback',n) if phase=='verify' and (n%(64<<20)==0 or n==total) else None)
        finally:c.close()
        # install_spool uses a random suffix; normalize only our own directory
        # to the exact token bound to this command and native helper.
        receipt['path']=receipt['staging_path']
        original=Path(receipt['staging_path']).parent
        directory=original.with_name('.openx6-transfer-'+token)
        check(not directory.exists(),'Transaction path already exists')
        original.rename(directory);receipt['path']=str(directory/'verified.mwfi')
        check(card_identity(fd)==card,'SD card changed')
        idle()
        check(report('verified',digest)==b'INSTALL','Desktop installation confirmation absent')
        # The native helper pins and verifies the selected file/card itself.
        # The transfer is finished; close our directory handle before handoff.
        # The new installer does not freeze or exclusively reserve the SD card.
        os.close(fd)
        fd=None
        # An executable helper from the same hash-verified zipapp. No card code.
        with _runtime_directory() as t:
            helper=Path(t)/'handoff'
            with zipfile.ZipFile(sys.argv[0]) as z:
                helper.write_bytes(z.read('handoff'))
                if 'native-updater' in z.namelist():
                    updater=Path(t)/'native-updater';updater.write_bytes(z.read('native-updater'));updater.chmod(0o700)
            helper.chmod(0o700)
            p=subprocess.Popen([str(helper),'assistant',receipt['path'],digest,boot],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
            started=True
            log=[]
            for line in p.stdout:
                log.append(line[-1024:]);log=log[-20:]
                if line.startswith('ASSISTANT '):
                    state=line.strip().split(' ',1)[1]
                    if state=='INTENT':sent=True
                    if state=='REJECTED':rejected=True;continue
                    try:report('phase',state)
                    except Exception:
                        # Never terminate a native handoff because Wi-Fi went away.
                        pass
            code=p.wait()
            check(code==0,'Native installation assistant: '+''.join(log)[-700:])
            sent=True
            report('done','HANDED_OFF')
    except Exception as exc:
        try:report('uncertain' if sent or (started and not rejected) else 'rejected',str(exc)[:900])
        except Exception:pass
    finally:
        if fd is not None:os.close(fd)
        lock.close()
        # Only an unconsumed transfer can be removed here. Never remove native
        # staging, receipts, or a helper that is still used by the OTA process.
        if receipt and not sent and (not started or rejected):
            path=Path(receipt.get('path',receipt['staging_path']))
            if path.is_file():
                path.unlink()
                try:path.parent.rmdir()
                except OSError:pass

if __name__=='__main__':run(*sys.argv[1:])
