"""Prepare the three paired-eye CSVs during capture, away from the RAW callback."""
import csv
import os
import threading
import time
from collections import deque
from contextlib import ExitStack
from pathlib import Path

TABLES = {
    'frame-index.csv': 'eye request hardware_frame exposure_start_ns exposure_duration_ns file_offset record_bytes',
    'exposure.csv': 'request cam0_exposure_ns cam1_exposure_ns cam0_request cam1_request',
    'frame-times.csv': 'request cam0_hardware_frame cam1_hardware_frame cam0_exposure_start_ns cam1_exposure_start_ns delta_ns',
}


class Index:
    def __init__(self, folder, stack):
        self.folder = folder
        self.files = {}
        self.writers = {}
        for name, header in TABLES.items():
            stream = stack.enter_context((folder/(name+'.part')).open('x', newline=''))
            self.files[name] = stream
            self.writers[name] = csv.writer(stream)
            self.writers[name].writerow(header.split())
        self.stamps = {}
        self.pending = [deque(), deque()]
        self.frames = [0, 0]
        self.first = [None, None]
        self.last = [None, None]
        self.time = [None, None]
        self.lo = self.hi = None
        self.pairs = self.total = 0
        self.summary = None

    def feed(self, line):
        row = line.rstrip(b'\r\n').split(b',')
        kind = row[0]
        if self.summary is not None:
            raise ValueError('Data after disk summary')
        if kind == b'stamp':
            eye, req, hw, start, duration = map(int, row[1:])
            if eye not in (0, 1) or min(start, duration)<=0 or (eye, req) in self.stamps:
                raise ValueError('Invalid exposure stamp')
            self.stamps[eye, req] = (hw, start, duration)
            if len(self.stamps)>256: raise ValueError('Unmatched writer stamps')
        elif kind == b'write':
            seq, eye, req, offset, size = map(int,row[1:6])
            if eye not in (0, 1) or seq!=sum(self.frames) or offset!=self.total or size<=0:
                raise ValueError('Discontinuous writer receipt')
            hw, start, duration = self.stamps.pop((eye, req))
            # Each eye is far more than 2 ms apart; this makes the 1 ms match unique.
            if self.last[eye] is not None and (hw<=self.last[eye] or start-self.time[eye]<=2_000_000):
                raise ValueError('Nonmonotonic or ambiguous eye')
            self.writers['frame-index.csv'].writerow((eye,req+1,hw,start,duration,offset,size))
            if not self.frames[eye]: self.first[eye]=hw
            self.frames[eye]+=1
            self.last[eye],self.time[eye]=hw,start
            self.total+=size
            self.pending[eye].append((req+1,hw,start,duration))
            while all(self.pending):
                a,b=self.pending[0][0],self.pending[1][0]
                diff=b[2]-a[2]
                if abs(diff)<=1_000_000:
                    self.writers['frame-times.csv'].writerow((a[1],a[1],b[1],a[2],b[2],diff))
                    self.writers['exposure.csv'].writerow((a[1],a[3],b[3],a[0],b[0]))
                    if not self.pairs:self.lo=a[1]
                    self.hi=a[1];self.pairs+=1
                    self.pending[0].popleft();self.pending[1].popleft()
                else:self.pending[int(diff<0)].popleft()
            if max(map(len,self.pending))>512:raise ValueError('Eyes diverged')
        elif kind==b'io_error':raise ValueError('Writer I/O error')
        elif kind==b'disk_summary':
            self.summary=dict(field.split(b'=',1) for field in row[1:])

    def checkpoint(self):
        for stream in self.files.values():
            stream.flush()
            os.fdatasync(stream.fileno()) if hasattr(os,'fdatasync') else os.fsync(stream.fileno())

    def receipt(self, profile):
        s=self.summary
        if (not s or s.get(b'iofailed')!=b'0' or not self.pairs or self.stamps
                or list(map(int,s[b'written'].split(b'/')))!=self.frames
                or int(s[b'total_bytes'])!=self.total
                or (self.folder/'capture.x6b').stat().st_size!=self.total):
            raise ValueError('Cannot seal incomplete RAW')
        return dict(fps_setting=30,layout='paired-bayer-eye-records-v2',profile_id=profile,
                    request_window=[self.lo,self.hi],received_pairs=self.pairs,pairs=self.pairs,
                    bytes=self.total,eye_frames=self.frames,
                    eye_hardware_gaps=[self.last[e]-self.first[e]+1-self.frames[e] for e in (0,1)],
                    unpaired_eye_frames=[n-self.pairs for n in self.frames],exposure_status='ok',
                    pairing='actual exposure start within 1 ms; request column is CAM0 hardware frame',
                    queue_peak=int(s[b'peak_frames']))


class LiveIndex:
    def __init__(self, folder, run, profile):
        self.folder,self.run,self.profile=folder,run,profile
        self.done=threading.Event()
        self.abort=threading.Event()
        self.error=self.result=None
        self.thread=threading.Thread(target=self.collect,daemon=True)

    def collect(self):
        try:
            path=self.run/'disk.csv'
            while not path.exists():
                if self.done.wait(.15) or self.abort.is_set():raise ValueError('Missing writer journal')
            with ExitStack() as stack, path.open('rb') as log:
                idx=Index(self.folder,stack)
                partial=b''
                checkpoint=time.monotonic()
                while not self.abort.is_set():
                    ended=self.done.is_set()
                    block=log.read(128*1024)
                    if block:
                        lines=(partial+block).split(b'\n')
                        partial=lines.pop()
                        if len(partial)>4096:raise ValueError('Invalid journal line')
                        for line in lines:idx.feed(line)
                    elif ended:
                        if partial:raise ValueError('Partial final journal line')
                        idx.checkpoint();self.result=idx.receipt(self.profile);return
                    else:self.done.wait(.15)
                    if time.monotonic()-checkpoint>=5:
                        idx.checkpoint();checkpoint=time.monotonic()
        except Exception as exc:self.error=exc

    def finish(self, budget=3):
        self.done.set();self.thread.join(budget)
        if self.thread.is_alive():raise TimeoutError('Timed out waiting for live indexes')
        if self.error:raise self.error
        if self.result is None:raise ValueError('No validated writer receipt')
        for name in TABLES:(self.folder/(name+'.part')).replace(self.folder/name)
        fd=os.open(self.folder,os.O_RDONLY|getattr(os,'O_DIRECTORY',0))
        try:os.fsync(fd)
        finally:os.close(fd)
        return self.result
