"""Temporary test index, derived from sensor exposure/SOF events and written records."""
import csv,json,re,os
EXPOSURE=re.compile(r': primary: .*_Sensor0_cam([01])" req=(\d+) clk=(\d+) exp=(\d+)')
def frames(run,folder):
 hw={};ex=[{},{}];clock=[{},{}]
 with (run/'timing-trace.log').open() as trace:
  for line in trace:
   m=re.search(r': sof: .*link=(\d+) frame=(\d+) trigger=1 sof=(\d+)',line)
   if m:
    link,n,t=map(int,m.groups());hw[t]=(link,n)
   m=EXPOSURE.search(line)
   if m:
    eye,req,c,t=map(int,m.groups());ex[eye][req]=t;clock[eye][req]=c
 written=[]
 for row in csv.reader((folder/'.writer.log').open()):
  if row and row[0]=='disk':written.append(tuple(map(int,row[1:4])))
 with (folder/'frames.csv.tmp').open('x') as f:
  w=csv.writer(f);w.writerow(['request','file_offset','record_bytes','cam0_hardware_frame','cam1_hardware_frame','cam0_exposure_start_ns','cam1_exposure_start_ns','cam0_sof_ns','cam1_sof_ns'])
  for req,off,size in sorted(written):
   if not all(req in ex[e] and clock[e][req] in hw for e in (0,1)):raise ValueError('Missing hardware metadata '+str(req))
   w.writerow([req,off,size,hw[clock[0][req]][1],hw[clock[1][req]][1],ex[0][req],ex[1][req],clock[0][req],clock[1][req]])
  f.flush();os.fsync(f.fileno())
 (folder/'frames.csv.tmp').replace(folder/'frames.csv')
 from deferred_meta import put
 clip=json.loads((folder/'clip.json').read_text());clip.update(frames_file='frames.csv',capture_file='capture.x6b',exposure_clock='device counter, nanoseconds',eye_roles={'CAM0':'Back','CAM1':'Front'})
 put(folder/'clip.json',clip)
