"""Join native SOFs and applied exposures in memory as the Crop recorder receives them."""
from array import array
from collections import OrderedDict
import csv
import os
import re

SOF = re.compile(rb': sof: .*\bframe=(\d+) trigger=1 sof=(\d+)')
PAGE = 512
HISTORY = 4096

class Timing:
    def __init__(self):
        self.sof = OrderedDict()
        self.waiting = OrderedDict()
        self.pages = {}
        self.error = None

    def save(self, eye, req, hw, start, clock):
        page, slot = divmod(req, PAGE)
        key = (eye, page)
        if key not in self.pages:
            self.pages[key] = array('Q',[0])*(3*PAGE)
        table = self.pages[key]
        base = 3*slot
        if table[base+2] and (table[base],table[base+1],table[base+2]) != (hw,start,clock):
            self.error = 'Contradictory hardware timestamps'
        table[base],table[base+1],table[base+2] = hw,start,clock

    def on_sof(self, clock, hw):
        self.sof[clock] = hw
        if len(self.sof)>HISTORY:
            self.sof.popitem(last=False)
        for eye,req,start in self.waiting.pop(clock,()):
            self.save(eye,req,hw,start,clock)

    def on_exposure(self, eye, req, clock, start):
        if clock in self.sof:
            self.save(eye,req,self.sof[clock],start,clock)
        else:
            self.waiting.setdefault(clock,[]).append((eye,req,start))
            if len(self.waiting)>HISTORY:
                self.waiting.popitem(last=False)

    def row(self, eye, req):
        page, slot = divmod(req,PAGE)
        data = self.pages.get((eye,page))
        if data is None or not data[3*slot+2]:
            raise ValueError('No matching SOF for written request '+str(req))
        return data[3*slot:3*slot+3]

def write_frame_index(folder, journal):
    target = folder/'frame-index.csv'
    with target.with_suffix('.csv.part').open('w', newline='') as stream:
        w = csv.writer(stream)
        w.writerow(['request','file_offset','record_bytes'])
        w.writerows(journal.rows())
        stream.flush()
        os.fsync(stream.fileno())
    target.with_suffix('.csv.part').replace(target)

def frames(folder, journal, timing):
    from deferred_meta import put
    import json
    if timing.error:
        raise ValueError(timing.error)
    with (folder/'frames.csv.tmp').open('x', newline='') as f:
        w = csv.writer(f)
        w.writerow(['request','file_offset','record_bytes','cam0_hardware_frame','cam1_hardware_frame','cam0_exposure_start_ns','cam1_exposure_start_ns','cam0_sof_ns','cam1_sof_ns'])
        for req,offset,size in journal.rows():
            h0,e0,s0 = timing.row(0,req)
            h1,e1,s1 = timing.row(1,req)
            w.writerow((req,offset,size,h0,h1,e0,e1,s0,s1))
        f.flush()
        os.fsync(f.fileno())
    (folder/'frames.csv.tmp').replace(folder/'frames.csv')
    clip = json.loads((folder/'clip.json').read_text())
    clip.update(frames_file='frames.csv',capture_file='capture.x6b',exposure_clock='device counter, nanoseconds',eye_roles={'CAM0':'Back','CAM1':'Front'})
    put(folder/'clip.json',clip)
