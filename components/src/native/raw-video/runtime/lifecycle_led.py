"""Native recording LED event, with an expiring RAW lease and crash cleanup.

Run independently of the recorder. Never publish a fake media RecordStatus or
set a HAL light directly: the native resolver retains priorities and LED Off.
"""
import json
import signal
import struct
import subprocess as sp
import time
from pathlib import Path

ROOT=Path('/run/x5-raw-mode')

def active(root,now=None):
    try:
        stamp,=struct.unpack('<Q',(root/'recording-lease').read_bytes())
    except (OSError,struct.error):return False
    now=time.monotonic_ns() if now is None else now
    return bool(stamp and 0<=now-stamp<=3_000_000_000)

def command(category):
    data=sp.check_output(['/usr/bin/ins_ibus_cli','--run','call-method','kCamera',
                         'kBla','Misc','MiscDebugCall',category,'[15]'],timeout=2)
    if b'Success(0)' not in data:raise RuntimeError('Native LED event not acknowledged')

def native_idle():
    data=json.loads(sp.check_output(['/usr/bin/ins_bll_cli',json.dumps(
        {'cmd':'share_state','action':'get','type':'media'})],timeout=2))
    if data.get('ret')!='ok':raise RuntimeError('Native recording state unavailable')
    return data['data']['record']['record_status']=='RecordIdle'

class Led:
    def __init__(self,root=ROOT,send=command,idle=native_idle):
        self.root=root;self.send=send;self.idle=idle;self.last=0
        self.marker=root/'raw-led-owned'
    def step(self,now=None,force_clear=False):
        now=time.monotonic_ns() if now is None else now
        if not force_clear and active(self.root,now):
            if not self.marker.exists() or now-self.last>=3_000_000_000:
                # Persist ownership first, so a supervisor restart can clean an
                # event whose acknowledgement was lost. Only RAM is written.
                self.marker.touch()
                self.send('CategoryLedSetEvent');self.last=now
        elif self.marker.exists():
            # A real stock recording may have started after RAW ended. Never
            # clear its shared recording event; hand ownership back instead.
            if self.idle():self.send('CategoryLedCleanEvent')
            self.marker.unlink(missing_ok=True);self.last=0

def main(clean=False):
    led=Led()
    if clean:
        led.step(force_clear=True);return
    done=False
    def stop(*_):
        nonlocal done
        done=True
    signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
    try:
        while not done:
            try:led.step()
            except Exception as e:print('RAW LED:',e,flush=True)
            time.sleep(.5)
    finally:led.step(force_clear=True)

if __name__=='__main__':
    import sys
    main(sys.argv[1:]==['--clear'])
