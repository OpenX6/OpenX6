"""Bind an automatic Holder change to the desktop's completed own build."""
import base64
import hashlib
import json
from pathlib import Path
from .install_assistant import inspect
from openx6.owner import validate_owner


def request_for_build(path,result,source_boot,holder_profile):
    package=inspect(path)
    if package.sha256!=result.get('sha256') or package.size!=result.get('bytes'):
        raise ValueError('Build changed before Holder transfer')
    with (Path(path).parent/'guard-config.json').open('rb') as f:guard=json.load(f)
    public=validate_owner(holder_profile)
    expected={key.lstrip('/'):base64.b64encode(value).decode() for key,value in public.items()}
    if guard.get('InitialKeys')!=expected:
        raise ValueError('Build belongs to a different local Holder')
    return dict(schema=1,release=result['release'],seed=guard['TargetSeed'],package_sha256=package.sha256,
                source_boot=source_boot,keys={Path(key).name:value for key,value in expected.items()})


def finish_on_camera(session,plan,progress):
    import http.server,secrets,threading,time
    from . import assistant_transport as a,transport
    token=secrets.token_hex(16);payload=json.dumps(plan).encode();worker=a.bundle()
    done=threading.Event();answer=[]
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def reply(self,data):
            self.send_response(200);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
        def do_GET(self):
            if self.path==f'/{token}/worker':return self.reply(worker)
            if self.path==f'/{token}/holder':return self.reply(payload)
            self.send_error(404)
        def do_POST(self):
            n=self.headers.get('Content-Length','')
            if not n.isdigit() or not 0<int(n)<=16384 or self.path not in (f'/{token}/result',f'/{token}/error'):return self.send_error(400)
            b=self.rfile.read(int(n))
            answer.append(json.loads(b) if self.path.endswith('/result') else RuntimeError(b.decode()))
            self.reply(b'OK');done.set()
    class Server(http.server.HTTPServer):
        def verify_request(self,request,address):request.settimeout(30);return address[0]==transport.CAMERA
    with Server((session.host,0),H) as server:
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            checksum=hashlib.sha256(worker).hexdigest()
            cmd=(f'f=$(mktemp /run/x6ht.XXXXXX) || exit 1; '
                 f'if wget -q -T 15 -O "$f" http://{session.host}:{server.server_port}/{token}/worker && '
                 f'echo "{checksum}  $f" | sha256sum -c - >/dev/null; then '
                 f'(python3 -IB "$f" holder {session.host} {server.server_port} {token}; rm -f "$f") </dev/null >/dev/null 2>&1 & '
                 'else rm -f "$f"; exit 1; fi')
            transport.execute(session,cmd)
            until=time.monotonic()+100
            while not done.wait(.2):
                if time.monotonic()>until:raise TimeoutError('Holder completion pending; reconnect to resume, do not reinstall')
                session.tick(.05)
            if isinstance(answer[0],Exception):raise answer[0]
            expected={k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in plan['keys'].items()}
            if answer[0].get('status')!='HOLDER_COMMITTED' or answer[0].get('pins')!=expected:raise RuntimeError('Holder readback differs')
            return 'INSTALLED_HOLDER_CHANGED'
        finally:server.shutdown();thread.join()


def validate_pending_holder(plan,holder_profile):
    public=validate_owner(holder_profile)
    expected={Path(k).name:base64.b64encode(v).decode() for k,v in public.items()}
    if plan.get('keys')!=expected:
        raise ValueError('Local Holder changed; resume with the Holder that built this package')


def resume_after_boot(path,identity,progress,timeout=600):
    """Resume a recorded handoff; never retransmit or dispatch firmware here."""
    import time
    from contextlib import closing
    from . import transport
    path=Path(path);state=json.loads(path.read_text());plan=state['plan']
    if state['serial']!=identity[0]:raise RuntimeError('Different camera; Holder transfer not attempted')
    deadline=time.monotonic()+timeout;last=''
    while time.monotonic()<deadline:
        try:
            with closing(transport.Session()) as s:
                if s.identity(None)[0]!=identity[0]:raise RuntimeError('Connected to another camera')
                boot=transport.execute(s,'cat /proc/sys/kernel/random/boot_id').decode().strip()
                if boot==plan['source_boot']:
                    time.sleep(2);continue
                # Inspect startup without mutating it. A mismatched new release
                # is a failure, not permission to take over a different build.
                text=transport.execute(s,'cat /usr/share/x6-release-id; cat /data/x6-slot-state/status.json').decode()
                release,_,status=text.partition('\n')
                if release.strip()!=plan['release']:raise RuntimeError('Unexpected firmware after reboot; keep pending record')
                mark=json.loads(status)
                if mark.get('boot')!=boot or mark.get('result') not in ('marked','already-successful'):
                    time.sleep(2);continue
                slot=transport.execute(s,'/sbin/abctl --boot_slot').decode().strip()
                if plan.get('source_slot') not in ('_a','_b') or slot not in ('_a','_b') or slot==plan['source_slot']:
                    raise RuntimeError('Installation not confirmed: camera returned to the source slot. Holder not changed; inspect recovery result before retrying')
                progress('New firmware boot verified; transferring Holder public keys')
                result=finish_on_camera(s,plan,progress)
                state['status']='complete';path.write_text(json.dumps(state,indent=2)+'\n')
                path.rename(path.with_name(path.name+'.completed'))
                return result
        except (OSError,EOFError,TimeoutError,ValueError) as e:
            if type(e).__name__!=last:
                progress('Waiting for camera Wi-Fi to return; installation will not be repeated')
                last=type(e).__name__
        time.sleep(3)
    return 'HANDOFF_HOLDER_PENDING'
