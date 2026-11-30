"""Bounded, low-rate RAW diagnostics, independent of the RAW/SSD callback.

No HAL/ADC reads and no per-frame work. Keep a local journal if the removable
volume disappears. Observations are evidence, not an inferred failure cause.
"""
import json
import os
from pathlib import Path
import threading
import time

ROOT = Path('/data/x5-raw-diagnostics')
LIMIT = 512 * 1024
TAIL = 48 * 1024


def tail(path, limit=TAIL):
    try:
        with path.open('rb') as f:
            f.seek(max(0, os.fstat(f.fileno()).st_size-limit))
            return f.read(limit).decode('utf-8', 'replace')
    except OSError:
        return None


def writer_observation(text):
    """Read only complete CSV records from the bounded tail, never guess a cause."""
    values = {}
    for line in (text or '').splitlines(keepends=True):
        if not line.endswith('\n'):
            continue
        fields = line.rstrip('\r\n').split(',')
        try:
            if fields[0] == 'write' and len(fields) == 11:
                seq, eye, request, offset, size, queued_at, begin, end, depth, queued = map(int, fields[1:])
                if eye in (0, 1) and 0 <= queued_at <= begin <= end and size > 0:
                    values['last_completed_write'] = dict(sequence=seq, eye=eye, request=request,
                        end_offset=offset + size, queue_wait_us=(begin-queued_at)//1000,
                        write_us=(end-begin)//1000, depth=depth, queued_bytes=queued)
            elif fields[0] == 'disk' and len(fields) == 6:
                request, offset, size, begin, end = map(int, fields[1:])
                if request >= 0 and offset >= 0 and size > 0 and 0 <= begin <= end:
                    values['last_paired_write'] = dict(request=request, end_offset=offset+size,
                                                       write_us=(end-begin)//1000)
            elif fields[0] == 'in' and len(fields) == 7 and fields[2] in (
                    'sparefull', 'late', 'copylate', 'readlate', 'fd'):
                values['observed_input_rejection'] = dict(request=int(fields[1]), reason=fields[2])
            elif fields[0] == 'flushed' and len(fields) == 4:
                records, size, stamp = map(int, fields[1:])
                if records >= 0 and size >= 0 and stamp > 0:
                    values['paired_flush'] = dict(records=records, bytes=size, monotonic_ns=stamp)
            elif fields[0] == 'queue_drop' and len(fields) == 5:
                eye, request, stamp, depth = map(int,fields[1:])
                values['observed_queue_drop'] = dict(eye=eye, request=request, monotonic_ns=stamp, depth=depth)
            elif fields[0] == 'io_error' and len(fields) == 3:
                values['writer_error'] = dict(errno=int(fields[1]), result=int(fields[2]))
            elif fields[0] == 'disk_summary':
                items = dict(pair.split('=', 1) for pair in fields[1:])
                values['final_writer_receipt'] = dict(peak_frames=int(items['peak_frames']),
                    peak_bytes=int(items['peak_bytes']), total_bytes=int(items['total_bytes']),
                    drain_ms=float(items['drain_ms']), flush_ms=float(items['flush_ms']),
                    io_failed=int(items['iofailed']))
        except (KeyError, ValueError):
            continue
    return values


def snapshot(run):
    result = {'monotonic_ns': time.monotonic_ns(), 'unix_ns': time.time_ns()}
    for name in ('capturing', 'stop', 'codec-stop', 'failure', 'stop-reason', 'guard-stop-reason', 'writer-receipt'):
        p = run/name
        try:
            result[name] = {'bytes': p.stat().st_size, 'text': tail(p, 1024)}
        except OSError:
            pass
    seen_logs = {}
    for name in ('disk.csv', 'card-data/bench.log', 'capture.log'):
        try:
            p=run/name
            st = p.stat()
            key = st.st_dev, st.st_ino
            if key in seen_logs:
                result[name] = {'same_file_as': seen_logs[key]}
                continue
            seen_logs[key] = name
            text = tail(p, 1536)
            result[name] = {'bytes':st.st_size, 'tail':text}
            if name != 'capture.log':
                result[name].update(writer_observation(text))
        except OSError:
            pass
    try:
        folder=Path((run/'destination').read_text())
        result['destination']=str(folder)
        result['raw_bytes']=(folder/'capture.x6b').stat().st_size
        v=os.statvfs(folder)
        result['free_bytes']=v.f_bavail*v.f_frsize
    except OSError as e:
        result['destination_error']={'errno':e.errno, 'message':str(e)}
    try:
        result['memory']={k:int(v.strip().split()[0]) for k,v in
                          (line.split(':',1) for line in Path('/proc/meminfo').read_text().splitlines())
                          if k in ('MemAvailable','Dirty','Writeback','SwapFree')}
    except (OSError, ValueError):
        pass
    result['cpu_khz']={}
    for p in Path('/sys/devices/system/cpu/cpufreq').glob('policy*/scaling_cur_freq'):
        try:result['cpu_khz'][p.parent.name]=int(p.read_text())
        except (OSError,ValueError):pass
    # Reuse Stats' cached temperature text; never race the shared ADC selector.
    try:
        b=Path('/run/x6-stats-overlay/status').read_bytes()
        result['stats_timestamp']=int.from_bytes(b[:8],'little')
        result['stats_text']=b[16:].split(b'\0',1)[0].decode('ascii','replace')
    except OSError:pass
    return result


class Recorder:
    def __init__(self, run, profile, root=ROOT, interval=2):
        self.run=run;self.profile=profile;self.root=root;self.interval=interval
        self.quit=threading.Event();self.count=0;self.last=None;self.error=None
        self.returncode=None;self.summary=None
        self.id=run.name;self.thread=threading.Thread(target=self.loop,daemon=True)
        self.thread.start()

    def append(self, row):
        self.root.mkdir(parents=True,exist_ok=True,mode=0o700)
        p=self.root/'current.jsonl'
        if p.exists() and p.stat().st_size>=LIMIT:
            p.replace(self.root/'previous.jsonl')
        with p.open('a',encoding='utf-8') as f:
            f.write(json.dumps({**row,'take':self.id,'profile':self.profile},separators=(',',':'))+'\n')
            f.flush()
            if self.count%5==0:os.fsync(f.fileno())

    def loop(self):
        try:boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
        except OSError:boot=None
        try:self.append({'event':'start','boot_id':boot})
        except Exception as e:self.error=repr(e)
        while not self.quit.is_set():
            try:
                self.last=snapshot(self.run)
                self.append(dict(event='sample',**self.last));self.count+=1
            except Exception as e:
                # A transient full/internal volume or unavailable observation
                # must not disable evidence for the rest of the take.
                self.error=repr(e)
            self.quit.wait(self.interval)
        # Read final reasons from RAM even if they appeared after the last
        # periodic sample. Never infer a card/CPU cause from a generic timeout.
        last=dict(self.last or {})
        for name in ('failure','stop-reason','guard-stop-reason','writer-receipt'):
            p=self.run/name
            try:last[name]={'bytes':p.stat().st_size,'text':tail(p,1024)}
            except OSError:pass
        summary={'schema':'openx6-capture-diagnostics-v1','profile':self.profile,
                 'process_returncode':self.returncode,'sample_interval_s':self.interval,
                 'samples':self.count,'last_observation':last,
                 'diagnostic_error':self.error,'cause':'not_inferred',
                 'monotonic_ns':time.monotonic_ns()}
        self.summary=summary
        try:self.append(dict(event='capture_process_exited',**summary))
        except Exception as e:self.error=repr(e)
        from thermal_observation import read as read_thermal
        try:
            observed=read_thermal(self.run)
            if observed is not None:
                summary['stock_thermal']=observed
                self.append(dict(event='stock_thermal',**observed))
        except Exception as exc:
            summary['thermal_observation_error']=str(exc)
        try:
            journal = self.run/'disk.csv'
            if not journal.exists():journal = self.run/'card-data/bench.log'
            summary['writer_at_exit'] = writer_observation(tail(journal, 4096))
        except OSError:pass
        # All removable-volume operations stay on this daemon worker. A stalled
        # USB filesystem must not block the controller, shutter or UI on finish.
        try:
            folder=Path((self.run/'destination').read_text())
            p=folder/'capture-diagnostics-summary.json'
            t=p.with_suffix(p.suffix+'.tmp');t.write_text(json.dumps(summary,indent=2));t.replace(p)
            records=[]
            for name in ('previous.jsonl','current.jsonl'):
                for line in (tail(self.root/name,TAIL) or '').splitlines():
                    try:r=json.loads(line)
                    except ValueError:continue
                    if r.get('take')==self.id:records.append(line)
            (folder/'capture-diagnostics.jsonl').write_text('\n'.join(records)+'\n')
        except Exception as e:self.error=repr(e)

    def finish(self, returncode):
        self.returncode=returncode
        self.quit.set();self.thread.join(timeout=.2)
        if self.summary is not None:return self.summary
        return {'schema':'openx6-capture-diagnostics-v1','profile':self.profile,
                'process_returncode':returncode,'sampler_still_running':True,
                'cause':'not_inferred','diagnostic_error':self.error}


def record_start_failure(profile, exc, root=ROOT):
    """Startup failures have no clip directory; retain a bounded local receipt."""
    try:
        r=Recorder.__new__(Recorder);r.root=root;r.id='start-'+str(time.monotonic_ns())
        r.profile=profile;r.count=0
        r.append({'event':'start_failed','monotonic_ns':time.monotonic_ns(),
                  'error_type':type(exc).__name__,'message':str(exc)[:2048]})
    except Exception:pass
