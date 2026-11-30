"""Observe the vendor's own recording limits; never set thermal thresholds.

Candidate bridge. Stock LED and idle-state integration are separate, pending
native-state verification. This module does not claim to register stock recording.
"""
import re
import subprocess
import threading
import time
from pathlib import Path

FIELDS=('is_record_limited_by_low_battery','is_record_limited_by_overheat')

def limits():
    out=subprocess.check_output(['ins_ibus_cli','--run','call-method','kCamera','kBla',
                                 'System','SystemGetRuntimeInfo'],timeout=3).decode('utf-8','replace')
    result={}
    for key in FIELDS:
        values=re.findall(r'(?m)^\s*'+key+r':\s*(true|false)\s*$',out)
        if len(values)!=1:raise RuntimeError('Stock recording limit unavailable: '+key)
        result[key]=values[0]=='true'
    return result

def reason(state):
    if state['is_record_limited_by_overheat']:return 'stock-overheat-limit'
    if state['is_record_limited_by_low_battery']:return 'stock-low-battery-limit'
    return None

def preflight(read=limits):
    state=read();why=reason(state)
    if why:raise RuntimeError(why)
    return state

class Guard:
    def __init__(self,run,read=limits,interval=1):
        self.run=run;self.read=read;self.interval=interval;self.done=threading.Event()
        self.thread=threading.Thread(target=self.loop,daemon=True);self.thread.start()
    def loop(self):
        while not self.done.is_set():
            try:
                state=self.read();why=reason(state)
                if why and not self.done.is_set():
                    # Request normal flushing/sealing, never stop the process or
                    # suppress stock shutdown or main power protection.
                    path=self.run/'guard-stop-reason';tmp=path.with_suffix('.tmp')
                    tmp.write_text(why);tmp.replace(path)
                    (self.run/'stop').touch()
                    return
            except Exception as e:
                print('RAW stock protection observation failed:',e,flush=True)
            self.done.wait(self.interval)
    def finish(self):
        self.done.set();self.thread.join(timeout=.1)
