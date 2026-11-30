import csv,json,os,bisect
from pathlib import Path
from take_status import seal_take,error,update

def finalize(folder,run,profile):
 rows=list(csv.reader((run/'disk.csv').open()));stamps={(int(r[1]),int(r[2])):tuple(map(int,r[3:])) for r in rows if r and r[0]=='stamp'}
 writes=[r for r in rows if r and r[0]=='write'];summary=[r for r in rows if r and r[0]=='disk_summary'];assert len(summary)==1 and 'iofailed=0' in summary[0]
 total=0;eyes=[[],[]]
 with (folder/'frame-index.csv').open('w') as idx:
  w=csv.writer(idx);w.writerow(['eye','request','hardware_frame','exposure_start_ns','exposure_duration_ns','file_offset','record_bytes'])
  for seq,r in enumerate(writes):
   _,sq,e,q,off,n,enqueue,begin,end,depth,queued= r;e,q,off,n=int(e),int(q),int(off),int(n)
   assert int(sq)==seq and off==total;total+=n;hw,exp,dur=stamps[e,q];assert exp>0 and dur>0
   w.writerow([e,q+1,hw,exp,dur,off,n]);eyes[e].append(dict(request=q+1,hw=hw,exp=exp,dur=dur,off=off,size=n,begin=int(begin),end=int(end)))
  idx.flush();os.fsync(idx.fileno())
 assert total==(folder/'capture.x6b').stat().st_size and all(eyes)
 for rr in eyes:assert all(b['hw']>a['hw'] for a,b in zip(rr,rr[1:]))
 times=[x['exp'] for x in eyes[1]];pairs=[];seen=set()
 for a in eyes[0]:
  k=bisect.bisect_left(times,a['exp']);j=min([j for j in (k-1,k) if 0<=j<len(times)],key=lambda j:abs(times[j]-a['exp']))
  b=eyes[1][j]
  if abs(b['exp']-a['exp'])>1000000:continue
  assert j not in seen;seen.add(j);pairs.append((a,b))
 assert pairs
 with (folder/'exposure.csv').open('w') as out,(folder/'frame-times.csv').open('w') as timing:
  w=csv.writer(out);w.writerow(['request','cam0_exposure_ns','cam1_exposure_ns','cam0_request','cam1_request']);t=csv.writer(timing);t.writerow(['request','cam0_hardware_frame','cam1_hardware_frame','cam0_exposure_start_ns','cam1_exposure_start_ns','delta_ns'])
  for a,b in pairs:
   w.writerow([a['hw'],a['dur'],b['dur'],a['request'],b['request']]);t.writerow([a['hw'],a['hw'],b['hw'],a['exp'],b['exp'],b['exp']-a['exp']])
  out.flush();os.fsync(out.fileno());timing.flush();os.fsync(timing.fileno())
 lo,hi=pairs[0][0]['hw'],pairs[-1][0]['hw'];gaps=[rr[-1]['hw']-rr[0]['hw']+1-len(rr) for rr in eyes]
 seal_take(folder,run,dict(fps_setting=30,layout='paired-bayer-eye-records-v2',profile_id=profile['id'],request_window=[lo,hi],received_pairs=len(pairs),pairs=len(pairs),bytes=total,eye_frames=[len(x) for x in eyes],eye_hardware_gaps=gaps,unpaired_eye_frames=[len(eyes[0])-len(pairs),len(eyes[1])-len(pairs)],exposure_status='ok',pairing='actual exposure start within 1 ms; request column is CAM0 hardware frame',queue_peak=int(next(x.split('=')[1] for x in summary[0] if x.startswith('peak_frames=')))))
