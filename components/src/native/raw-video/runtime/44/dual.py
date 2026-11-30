"""Two full-area sensor-scaled RAW eyes, scoped headless capture with independent restore."""
from pathlib import Path
import os,sys,json,time,subprocess as sp,re,signal,shutil,errno,traceback
RUN=Path.cwd();TR=Path('/sys/kernel/tracing');NAME='openx6_dual_scaled';INSTANCE=TR/'instances'/NAME;CARD=Path('/mnt/quickreader')
from deferred_meta import recording,put
from image_circle import for_take
from storage import selected_external
from take_status import save_stop_reason,finish_optional,error,update
from dual_finalize import finalize
from scaled_index import LiveIndex
from take_status import seal_take

def system(*args):sp.run(['systemctl',*args],check=True,timeout=45)
def event(kind,text):
 fd=os.open(TR/(kind+'probe_events'),os.O_APPEND|os.O_WRONLY)
 try:os.write(fd,(text+'\n').encode())
 finally:os.close(fd)
def restore():
 if INSTANCE.exists():(INSTANCE/'events/enable').write_text('0');INSTANCE.rmdir()
 for kind,n in [('u','expo'),('k','sof')]:
  if (TR/'events'/NAME/n).exists():event(kind,'-:'+NAME+'/'+n)
 if (RUN/'media-paused').exists():system('start','qmmf-server','ins_mediad','pulseaudio')
def stop_child(p):
 if p and p.poll() is None:
  p.terminate()
  try:p.wait(4)
  except sp.TimeoutExpired:p.kill();p.wait()
def ae_snapshot():
 text=sp.check_output(['ins_ibus_cli','--run','call-method','kCamera','kMediad','Image','ImageGetAEParam'],text=True,timeout=4)
 def f(n):return re.search(r'^\s*'+n+r':\s*(-?\d+|kAuto|kManual)',text,re.M)[1]
 shutter=int(f('shutter'));iso=int(f('iso'));assert shutter and iso>0
 ms=max(1,min(32,round(shutter if shutter>0 else 1e6/abs(shutter))))
 return dict(shutter_readback=shutter,iso=iso,requested_exposure_ms=ms,shutter_mode=f('shutter_auto_switch'),iso_mode=f('iso_auto_switch'),policy='snapshot at shutter; fixed during these experimental headless profiles')
def run():
 profile=json.loads((RUN/'profile.json').read_text());size=profile['size'];state,dev=selected_external(CARD);exposure=ae_snapshot();client=clock=None;fifo=None
 folder=CARD/time.strftime('RAWVIDEO-%Y%m%d-%H%M%S');assert selected_external(CARD)==(state,dev);folder.mkdir();(RUN/'destination').write_text(str(folder));(RUN/'target.txt').write_text(str(folder));(RUN/'card-data').mkdir();(RUN/'card-data/bench.log').symlink_to(folder/'.writer.log');(RUN/'disk.csv').symlink_to(folder/'.writer.log')
 initial=''
 for eye in (0,1):initial+=f'A:id={eye},psize={size}x{size},pformat=raw10,fpsrange=30-30,sensor_mode=83\nU:manualaemode=0,manual_exp={exposure["requested_exposure_ms"]},manual_iso={exposure["iso"]}\nW:3\nP:2147483647\nW:1\n'
 live_index=LiveIndex(folder,RUN,profile['id'])
 os.mkfifo(RUN/'commands',0o600)
 def interrupt(*args):raise InterruptedError('Capture interrupted')
 signal.signal(signal.SIGTERM,interrupt)
 try:
  with recording(folder,30,audio=True):
   mask=for_take(folder,size)
   centers=mask.get("centers_xy_px",[])
   center_env=",".join(repr(v) for pair in centers for v in pair)
   clip=json.loads((folder/'clip.json').read_text());clip.update(layout='paired-bayer-eye-records-v2',size=[size,size],encoded_bayer_size=[size,size],sensor_bits=10,black_level=64,white_level=1023,cfa_pattern=[1,2,0,1],codec=profile['magic'],compression=profile['compression'],max_error_codes=profile['max_error'],protected_code_ranges=[[0,84],[896,1023]] if profile['max_error'] else [[0,1023]],image_circle_mask=mask,max_error_scope='inside retained circle',profile_id=profile['id'],exposure_settings=exposure,source_sensor_mode=83,frame_index='frame-index.csv',frame_times='frame-times.csv',exposure_clock='device counter, nanoseconds',experimental=True);put(folder/'clip.json',clip)
   pulse=sp.check_output(['pidof','pulseaudio']).strip();(RUN/'media-paused').touch();system('stop','--job-mode=ignore-dependencies','ins_mediad','qmmf-server');assert pulse==sp.check_output(['pidof','pulseaudio']).strip()
   live_index.thread.start()
   client=sp.Popen([sys.executable,str(RUN/'client.py')],env=dict(os.environ,CARD_DEVICE=dev,OPENX6_RAW_CENTERS=center_env),stdout=(RUN/'client.log').open('wb'),stderr=sp.STDOUT)
   for _ in range(300):
    if (RUN/'client-ready').exists():break
    if client.poll() is not None:raise RuntimeError('RAW client failed')
    time.sleep(.05)
   else:raise RuntimeError('RAW client readiness timeout')
   INSTANCE.mkdir();(INSTANCE/'buffer_percent').write_text('0');event('k',f'p:{NAME}/sof camera:__cam_req_mgr_process_req frame=+8($arg2):s64 trigger=+16($arg2):u32 sof=+24($arg2):u64');event('u',f'p:{NAME}/expo {RUN}/hal:0x108af7c node=+72(%x19):string req=+8(%x20):u64 clk=+24(%x20):u64 exp=%x0:u64 dur=%x22:u64')
   for n in ['sof','expo']:(INSTANCE/'events'/NAME/n/'enable').write_text('1')
   clock=sp.Popen([sys.executable,str(RUN/'dual_clock.py')])
   for _ in range(100):
    if (RUN/'clock-ready').exists():break
    if clock.poll() is not None:raise RuntimeError('Clock failed')
    time.sleep(.03)
   else:raise RuntimeError('Clock startup timeout')
   (RUN/'capture-go').touch()
   for _ in range(300):
    if client.poll() is not None:raise RuntimeError('RAW client exited before command input')
    try:fifo=os.open(RUN/'commands',os.O_WRONLY|os.O_NONBLOCK);break
    except OSError as exc:
     if exc.errno!=errno.ENXIO:raise
     time.sleep(.05)
   else:raise RuntimeError('RAW command input timeout')
   os.set_blocking(fifo,True);os.write(fifo,initial.encode())
   deadline=time.monotonic()+30;ready=None;lastsize=0;stopping=None
   while client.poll() is None:
    now=time.monotonic()
    if clock.poll() is not None:raise RuntimeError('Exposure clock stopped')
    if (RUN/'eye0-ready').exists() and (RUN/'eye1-ready').exists() and ready is None:ready=now
    if ready and now-ready>1 and not (RUN/'codec-go').exists() and stopping is None:(RUN/'codec-go').touch()
    if stopping is None:
     if selected_external(CARD)!=(state,dev):raise RuntimeError('External SSD changed')
     from capture_window import RESERVE
     free=shutil.disk_usage(folder).free
     if (RUN/'stop').exists() or free<RESERVE:
      save_stop_reason(RUN,'card-space' if free<RESERVE else 'shutter');(RUN/'codec-stop').touch();os.write(fifo,b'D\nQ\n');stopping=now
     size_now=(folder/'capture.x6b').stat().st_size if (folder/'capture.x6b').exists() else 0
     if size_now>lastsize:
      lastsize=size_now;deadline=now+5;(RUN/'capturing').touch(exist_ok=True)
     if now>deadline:raise RuntimeError('Timed out waiting for RAW frames')
    elif now-stopping>35:raise RuntimeError('Stop timeout')
    time.sleep(.12)
   if client.returncode:raise RuntimeError('RAW writer failed')
  stop_child(clock);clock=None
  try:receipt=live_index.finish()
  except Exception as index_error:
   guard=RUN/'guard-stop-reason'
   if guard.exists() and guard.read_text().startswith(('stock-thermal','stock-overheat')):
    error(folder,'thermal_index',index_error)
    update(folder,phase='recovery-needed',raw_status='unsealed')
    raise RuntimeError('Thermal stop - writer journal retained') from index_error
   finalize(folder,RUN,profile)
  else:seal_take(folder,RUN,dict(receipt,index_method='incremental-v1'))
 except Exception as exc:
  (RUN/'failure-trace.txt').write_text(traceback.format_exc());save_stop_reason(RUN,(RUN/'guard-stop-reason').read_text().strip() if (RUN/'guard-stop-reason').exists() else str(exc));raise
 finally:
  live_index.abort.set()
  if fifo is not None:os.close(fifo)
  stop_child(client);stop_child(clock);restore()
if __name__=='__main__':
 if sys.argv[1:]==['restore']:restore()
 else:
  try:run()
  except Exception as exc:(RUN/'failure').write_text(str(exc) or 'RAW take incomplete');raise
