"""Direct Wi-Fi installation using this desktop release's fresh native helper."""
from contextlib import closing
import hashlib
import http.server
import io
import json
import os
from pathlib import Path
import secrets
import sys
import threading
import time
import zipfile

from . import transport
from .install_assistant import inspect, HandoffUncertain, PreparationRejected


def resources():
    if getattr(sys,'frozen',False):
        return Path(sys.executable).resolve().parents[1]/'Resources/camera-worker'
    return Path(__file__).parent/'worker'


def bundle(package_path=None):
    root=resources()
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for name in ('assistant.py','deploy.py','install_spool.py','holder_transfer.py','holder_finish.py','handoff'):
            z.writestr(name,(root/name).read_bytes())
        if package_path is not None:
            from .native_updater import from_package
            updater=from_package(package_path)
            if updater is not None:z.writestr('native-updater',updater)
        z.writestr('__main__.py','import sys\nif sys.argv[1]=="holder":\n from holder_finish import run\n run(*sys.argv[2:])\nelse:\n from assistant import run\n run(*sys.argv[1:])\n')
    return out.getvalue()


def discover():
    with closing(transport.Session()) as s:return s.identity(None)


def bootstrap(host,port,token,digest,size,checksum,boot):
    import re
    if not re.fullmatch('[0-9a-f-]{36}',boot):raise ValueError('Invalid camera boot identity')
    return (f'f=$(mktemp /run/x6ai.XXXXXX) || exit 1; '
            f'if wget -q -T 15 -O "$f" http://{host}:{port}/{token}/worker && '
            f'echo "{digest}  $f" | sha256sum -c - >/dev/null; then '
            f'(python3 -IB "$f" {host} {port} {token} {size} {checksum} {boot}; rm -f "$f") </dev/null >/dev/null 2>&1 & '
            'else rm -f "$f"; exit 1; fi')


def transfer(session, source, package, boot, progress, byte_progress):
    progress('Preparing native updater')
    worker=bundle(package.path);token=secrets.token_hex(16)
    complete=threading.Event();result=[]
    offered=False;approved=False;sent=False;finished=False
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def reply(self,value=b'OK'):
            self.send_response(200);self.send_header('Content-Length',str(len(value)));self.end_headers();self.wfile.write(value)
        def do_GET(self):
            nonlocal offered
            if self.path==f'/{token}/worker':return self.reply(worker)
            if offered or self.path!=f'/{token}/package':return self.send_error(404)
            offered=True
            self.send_response(200);self.send_header('Content-Length',str(package.size));self.end_headers()
            n=0
            while n<package.size:
                b=source.read(min(1<<20,package.size-n))
                if not b:return
                self.wfile.write(b);n+=len(b);byte_progress('Sending firmware',n,package.size)
        def do_POST(self):
            nonlocal approved,sent,finished
            prefix=f'/{token}/';length=self.headers.get('Content-Length','')
            if not self.path.startswith(prefix) or not length.isdigit() or not 0<int(length)<=2048:return self.send_error(400)
            text=self.rfile.read(int(length)).decode();action=self.path[len(prefix):]
            if action=='readback' and offered and text.isdigit() and 0<int(text)<=package.size:
                byte_progress('Verifying camera copy',int(text),package.size)
            elif action=='verified' and offered and not approved and text==package.sha256:
                # This is the user's earlier explicit Install confirmation,
                # bound to the selected bytes and pinned camera connection.
                approved=True;return self.reply(b'INSTALL')
            elif action=='phase' and approved and text in ('STAGING','PREPARED','INTENT','HANDED_OFF'):
                if text in ('INTENT','HANDED_OFF'):sent=True
                progress({'STAGING':'Preparing private firmware copy','PREPARED':'Verified; handing off to native updater',
                          'INTENT':'Installation handoff started; keep power connected','HANDED_OFF':'Native updater accepted the handoff'}[text])
            elif action=='done' and approved and text=='HANDED_OFF':
                finished=True;result.append(text);complete.set()
            elif action in ('error','uncertain','rejected'):
                if action=='uncertain':sent=True
                result.append(PreparationRejected(text) if action=='rejected' and not sent else HandoffUncertain(text));complete.set()
            else:return self.send_error(409)
            self.reply()
    class Server(http.server.HTTPServer):
        def verify_request(self,request,address):
            request.settimeout(60);return address[0]==transport.CAMERA
    with Server((session.host,0),Handler) as server:
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            transport.execute(session,bootstrap(session.host,server.server_port,token,hashlib.sha256(worker).hexdigest(),package.size,package.sha256,boot))
            deadline=time.monotonic()+2400
            while not complete.wait(.15):
                if time.monotonic()>deadline:raise TimeoutError('Installation assistant timed out')
                session.tick(.05)
            if isinstance(result[0],Exception):raise result[0]
            return result[0]
        except Exception as e:
            # Approval can precede a lost INTENT report. Never infer no handoff
            # from a broken Wi-Fi connection; never resend automatically.
            if isinstance(e,PreparationRejected):raise
            if approved and not finished:
                raise HandoffUncertain('Installation outcome unknown. Check the camera; do not repeat the upload automatically.') from e
            raise
        finally:
            server.shutdown();thread.join()


def install_file(path, identity, progress=lambda s:None, byte_progress=lambda label,n,total:None):
    package=inspect(path,lambda n,total:byte_progress('Checking selected firmware',n,total))
    with closing(transport.Session()) as s:
        if s.identity(None)!=identity:raise RuntimeError('Camera changed')
        client='x6-owner-'+secrets.token_hex(12)
        if not s.authorized(client):
            s.query(0x56);progress('Tap Allow on the camera')
            end=time.monotonic()+60
            while not s.authorized(client):
                if time.monotonic()>end:raise TimeoutError('Camera approval timed out')
                time.sleep(.5)
        if s.identity(None)!=identity:raise RuntimeError('Camera changed')
        if transport.execute(s,'id -u').strip()!=b'0':raise RuntimeError('Root access required')
        boot=transport.execute(s,'cat /proc/sys/kernel/random/boot_id').decode().strip()
        with package.path.open('rb') as f:
            st=os.fstat(f.fileno())
            if (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)!=(package.device,package.inode,package.size,package.mtime_ns):
                raise ValueError('Selected firmware changed')
            return transfer(s,f,package,boot,progress,byte_progress)
