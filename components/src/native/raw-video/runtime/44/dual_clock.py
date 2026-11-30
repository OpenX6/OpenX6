from pathlib import Path
import os,re,struct
P=Path.cwd();inst=Path('/sys/kernel/tracing/instances/openx6_dual_scaled')
with (P/'clockmap').open('w+b') as f:
 f.truncate(2*16384*32)
 with (inst/'trace_pipe').open() as pipe:
  (P/'clock-ready').touch();hardware={};pending={}
  for line in pipe:
   if len(hardware)>512:hardware.pop(next(iter(hardware)))
   if len(pending)>512:pending.pop(next(iter(pending)))
   if ': sof:' in line:
    hit=re.search(r'frame=(\d+) trigger=1 sof=(\d+)',line)
    if not hit:continue
    hw,clock=map(int,hit.groups());hardware[clock]=hw
   elif ': expo:' in line:
    hit=re.search(r'cam([01])" req=(\d+) clk=(\d+) exp=(\d+) dur=(\d+)',line)
    if not hit:continue
    eye,req,clock,exp,dur=map(int,hit.groups());pending[clock]=(eye,req,exp,dur)
   else:continue
   if clock in hardware and clock in pending:
    eye,req,exp,dur=pending.pop(clock);hw=hardware.pop(clock)
    if req>0:
     at=32*(eye*16384+req%16384)
     os.pwrite(f.fileno(),struct.pack('<QQQ',hw,exp,dur),at+8);os.pwrite(f.fileno(),struct.pack('<Q',req),at)
     (P/f'eye{eye}-ready').touch(exist_ok=True) if req==30 else None
