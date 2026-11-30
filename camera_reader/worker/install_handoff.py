"""Assistant native handoff, independent of the installed SD coordinator.

Caller must prepare the verified private copy and current verifier. Target
Holder/version/release metadata are not policy. Native integrity/model checks
remain enabled. Preparation, transport and UI are separate: NOT an installer
by itself, and intentionally no CLI entry that can accidentally start a flash.
"""
import json
import time
PACKAGE='/data/x6-owner-update/package.bin'
class Uncertain(RuntimeError):pass

def require(ok,message):
    if not ok:raise RuntimeError(message)

class NativeHandoff:
    def __init__(self,api,journal,sleep=time.sleep,clock=time.monotonic):
        self.api=api;self.journal=journal;self.sleep=sleep;self.clock=clock
        self.intent=False
    def wait(self,wanted,seconds=20):
        end=self.clock()+seconds
        while True:
            state=self.api.state()
            if state==wanted:return
            require(state not in ('Failure','Failed','Error'),'Native updater rejected the package')
            if self.clock()>=end:raise TimeoutError('Native updater did not reach '+wanted)
            self.sleep(.2)
    def run(self,receipt):
        # Check current boot/device, exact selected copy, storage and fresh
        # verifier. An old coordinator approval is not a substitute.
        self.api.verify_prepared(receipt)
        require(self.api.media_idle(),'Camera is recording or taking a photo')
        require(self.api.state()=='Idle','Native updater is not idle')
        require(receipt['path']==PACKAGE,'Unexpected private handoff path')
        require(self.journal.load().get('phase') not in ('intent','dispatched','uncertain'),
                'Previous handoff needs outcome verification; no automatic retry')
        self.journal.save(dict(phase='prepared',receipt=receipt))
        require(self.api.set_path(PACKAGE)==PACKAGE,'Native updater did not accept the selected path')
        self.api.verify_prepared(receipt)
        require(self.api.media_idle(),'Camera became busy before handoff')
        self.journal.save(dict(phase='intent',receipt=receipt))
        self.intent=True
        try:
            self.api.event('OtaEventRecvSdFwRequest',json.dumps(''))
            self.wait('PreProcess')
            self.api.event('OtaEventStoragePkgFind',PACKAGE)
            self.journal.save(dict(phase='dispatched',receipt=receipt))
            return 'HANDED_OFF' # Not installed or boot verified.
        except Exception as exc:
            try:self.journal.save(dict(phase='uncertain',receipt=receipt,error=type(exc).__name__))
            except Exception:pass
            raise Uncertain('Native handoff may have started; retain files and do not retry') from exc
