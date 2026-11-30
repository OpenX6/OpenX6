"""Explicit plaintext installation assistant, independent of build output state."""
import ctypes
import os
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from camera_reader import assistant_transport
from openx6.ui_language import render


def main():
    tr=lambda s:render(s,os.environ.get('OPENX6_UI_LANG','en'))
    path=Path(sys.argv[1])
    identity=assistant_transport.discover()
    message=f'X6 {identity[1]} · SN …{identity[0][-6:]}\n{path.name}\n\n'+tr('Deploy this plaintext firmware through the native updater? Keep the camera idle, powered, and its SD card inserted. This bypasses the old SD coordinator only. The package and its own installation checks remain unchanged. This mode does not transfer Holder ownership automatically.')
    lang=0x0804 if os.environ.get('OPENX6_UI_LANG')=='zh' else 0x0409
    if ctypes.windll.user32.MessageBoxExW(None,message,tr('Force deployment / Recovery'),0x124,lang)!=6:
        print(tr('Cancelled. Nothing was sent.'),flush=True);return
    info=lambda s:print(tr(s),flush=True)
    assistant_transport.install_file(path,identity,info,lambda label,n,total:info(f'{label}: {100*n//total}%'))
    info('Native updater accepted the handoff. Keep power and SD connected until the camera finishes. This is not yet boot confirmation.')
if __name__=='__main__':
    try:main()
    except Exception as e:
        print(render(str(e),os.environ.get('OPENX6_UI_LANG','en')),file=sys.stderr,flush=True)
        raise SystemExit(1)
