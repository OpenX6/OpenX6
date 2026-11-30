"""Read a fresh native AWB snapshot before RAW capture; never alter Bayer data."""
import json,math,os,re,struct,subprocess,time
from pathlib import Path
SCHEMA='openx6-white-balance-v1'
OFFSET=0x114f82c
INSTRUCTION=bytes.fromhex('c0008052ec9d0d94f603002a60018052')

def parse(trace):
    eyes={}
    for line in trace.splitlines():
        if ': awb:' not in line:continue
        v={k:int(n,0) for k,n in re.findall(r'(\w+)=(0x[0-9a-fA-F]+|\d+)',line)}
        if not all(k in v for k in ('eye','req','r','g','b','cct')) or v['eye'] not in (0,1):continue
        gain=[struct.unpack('<f',struct.pack('<I',v[k]))[0] for k in ('r','g','b')]
        if not all(math.isfinite(x) and .01<=x<=64 for x in gain):continue
        if not 1000<=v['cct']<=30000:continue
        stamp=re.search(r'\s(\d+\.\d+): awb:',line)
        if not stamp:continue
        r,g,b=gain
        eyes['CAM'+str(v['eye'])]=dict(status='ok',request=v['req'],observation_monotonic_ns=round(float(stamp[1])*1e9),rgb_gains=gain,as_shot_neutral=[g/r,1.0,g/b],color_temperature_kelvin=v['cct'])
    return eyes

def capture(timeout=.6):
    result=dict(schema=SCHEMA,status='unavailable',source='CamX native AWBFrameControl',scope='pre-recording snapshot; not per-frame recording AWB',channel_order=['R','G','B'],gain_application='metadata only; no multiplication of stored Bayer samples',eyes={})
    trace=Path('/sys/kernel/tracing');group='x6raw_wb_'+str(os.getpid());instance=trace/'instances'/group;registered=False
    def event(s):
        fd=os.open(trace/'uprobe_events',os.O_WRONLY|os.O_APPEND)
        try:os.write(fd,(s+'\n').encode())
        finally:os.close(fd)
    try:
        pid=int(subprocess.check_output(['pidof','qmmf-server'],timeout=2).strip())
        library=Path('/proc')/str(pid)/'root/usr/lib/hw/camera.qcom.so'
        with library.open('rb') as f:f.seek(OFFSET);assert f.read(16)==INSTRUCTION,'unsupported AWB hook'
        instance.mkdir();(instance/'tracing_on').write_text('0');(instance/'trace_clock').write_text('mono');(instance/'buffer_size_kb').write_text('64')
        event(f'p:{group}/awb {library}:{hex(OFFSET)} req=+8(%x20):u64 eye=+860(%x20):u32 r=+0(%x19):u32 g=+4(%x19):u32 b=+8(%x19):u32 cct=+12(%x19):u32');registered=True
        (instance/'events'/group/'awb/enable').write_text('1');(instance/'tracing_on').write_text('1')
        deadline=time.monotonic()+max(.1,min(timeout,1.0));eyes={}
        while time.monotonic()<deadline:
            time.sleep(.06);eyes=parse((instance/'trace').read_text())
            if len(eyes)==2:break
        result['eyes']=eyes;result['status']='ok' if len(eyes)==2 else 'partial' if eyes else 'unavailable'
        if not eyes:result['error']='No fresh valid native AWB sample; do not substitute a development neutral'
    except Exception as exc:result['error']=str(exc)
    finally:
        try:
            if instance.exists():(instance/'events/enable').write_text('0');instance.rmdir()
            if registered:event('-:'+group+'/awb')
        except OSError as exc:result['cleanup_error']=str(exc)
    result['snapshot_monotonic_ns']=time.monotonic_ns()
    return result

if __name__=='__main__':print(json.dumps(capture(),indent=2))
