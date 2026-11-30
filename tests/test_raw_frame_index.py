import csv, importlib, json, os, sys, tempfile, threading, time, unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'components/src/native/raw-video/runtime/30'))
from frame_index import IndexCapture, COLUMNS, publish_optional
import take_status as status

def line(req=10,offset=0,size=4096,mask=3):
    values=[req,offset,size,mask,1000000 if mask&1 else '',1000017 if mask&2 else '',101 if mask==1 else '',102 if mask==2 else '']
    return 'frame_index,'+','.join(map(str,values))+'\n'

class Tests(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
    self.log=self.root/'.writer.log';self.log.write_text('ready\n')
    (self.root/'clip.json').write_text('{}')
    self.instances=[]
 def tearDown(self):
    for index in self.instances:
      index.cancel()
      if index.thread and index.thread.ident:index.thread.join(2)
    self.tmp.cleanup()
 def start(self,mask=3):
    i=IndexCapture(self.root,self.log,mask).__enter__();self.instances.append(i);return i
 def write(self,text):
    with self.log.open('a') as f:f.write(text)
 def rows(self):
    with (self.root/'frame-index.csv').open() as f:return list(csv.DictReader(f))
 def test_paired_out_of_request_order_no_fake_hardware(self):
    i=self.start();self.write(line(12)+line(10,4096))
    r=i.finish(2,8192);self.assertEqual(r['record_layout'],'paired')
    rows=self.rows();self.assertEqual([x['request'] for x in rows],['12','10'])
    self.assertEqual(rows[0]['cam0_hardware_frame'],'');self.assertEqual(rows[0]['cam1_exposure_start_ns'],'1000017')
 def test_single_both_eyes(self):
    for mask in (1,2):
      with self.subTest(mask=mask):
        (self.root/'frame-index.csv').unlink(missing_ok=True);self.log.write_text(line(mask=mask))
        i=self.start(mask);self.assertEqual(i.finish(1,4096)['eye_mask'],mask)
        r=self.rows()[0];self.assertEqual(r['cam%d_exposure_start_ns'%(mask==1)],'')
 def test_above_four_gib(self):
    n=5*1024**3;i=self.start();self.write(line(size=n)+line(11,n))
    i.finish(2,n+4096);self.assertEqual(int(self.rows()[1]['file_offset']),n)
 def test_stream_chunk_boundaries(self):
    i=self.start();a=line();self.write(a[:19]);time.sleep(.3);self.write(a[19:]);i.finish(1,4096)
    self.assertEqual(len(self.rows()),1)
 def test_no_raw_open(self):
    original=Path.open
    def checked(p,*a,**k):
      if p.name=='capture.x6b':raise AssertionError('Must never open RAW')
      return original(p,*a,**k)
    with patch.object(Path,'open',checked):
      i=self.start();self.write(line());i.finish(1,4096)
 def test_invalid_rows_unavailable(self):
    for text in (line(offset=4096),line(size=4097),line(mask=1),line()[:-1],line().replace('1000000','0'),'frame_index,1\n'):
      with self.subTest(text=text):
        (self.root/'frame-index.csv.part').unlink(missing_ok=True);self.log.write_text(text)
        i=self.start()
        with self.assertRaises(ValueError):i.finish(1,4096)
        self.assertFalse((self.root/'frame-index.csv').exists())
 def test_missing_and_count_mismatch(self):
    for n in (0,2):
      (self.root/'frame-index.csv.part').unlink(missing_ok=True);self.log.write_text(line())
      i=self.start()
      with self.assertRaises(ValueError):i.finish(n,4096)
 def test_thread_start_failure(self):
    with patch.object(threading.Thread,'start',side_effect=RuntimeError('thread failure')):
      i=self.start()
      with self.assertRaises(RuntimeError):i.finish(1,4096)
 def test_timeout_does_not_wait_for_io(self):
    release=threading.Event()
    def blocked(_):release.wait(2)
    with patch.object(IndexCapture,'_collect',blocked):
      i=self.start();t=time.monotonic()
      with self.assertRaises(TimeoutError):i.finish(1,4096,timeout=.02)
      self.assertLess(time.monotonic()-t,.2);self.assertTrue(i.cancelled.is_set());release.set();i.thread.join()
 def test_faults_do_not_unseal_raw(self):
    for stage in ('create','write','close','rename'):
      with self.subTest(stage=stage):
        for name in ('frame-index.csv.part','frame-index.csv'):(self.root/name).unlink(missing_ok=True)
        (self.root/'recording-status.json').unlink(missing_ok=True)
        status.seal_take(self.root,self.root,dict(bytes=4096,pairs=1))
        self.log.write_text(line())
        if stage=='create':
          original=os.open
          def failopen(path,*a,**k):
            if str(path).endswith('frame-index.csv.part'):raise OSError('ENOSPC')
            return original(path,*a,**k)
          ctx=patch('frame_index.os.open',side_effect=failopen)
        elif stage=='rename':
          original=os.replace
          def failrename(a,b,*args,**kwargs):
            if str(b).endswith('frame-index.csv'):raise OSError('EIO')
            return original(a,b,*args,**kwargs)
          ctx=patch('frame_index.os.replace',side_effect=failrename)
        else:
          real=csv.writer
          if stage=='write':
            class BadWriter:
              def writerow(self,row):raise OSError('index write failed')
            ctx=patch('frame_index.csv.writer',return_value=BadWriter())
          else:
            from contextlib import contextmanager
            realfd=os.fdopen
            @contextmanager
            def badclose(*a,**k):
              with realfd(*a,**k) as stream:yield stream
              raise OSError('index close failed')
            ctx=patch('frame_index.os.fdopen',badclose)
        with ctx:
          i=self.start();publish_optional(self.root,i,1,4096)
        self.assertEqual(status.read_status(self.root)['raw_status'],'sealed')
        self.assertEqual(status.read_status(self.root)['phase'],'complete')
        self.assertEqual(status.read_status(self.root)['frame_index_status'],'unavailable')
 def test_native_record_headers(self):
    import struct
    native=HERE/'fixtures/raw-frame-index'
    for profile in ('30','50','60','single0','single1'):
      with self.subTest(profile=profile):
        for name in ('frame-index.csv.part','frame-index.csv'):(self.root/name).unlink(missing_ok=True)
        self.log.write_bytes((native/(profile+'.log')).read_bytes())
        raw=(native/(profile+'.x6b')).read_bytes()
        mask=3 if not profile.startswith('single') else 1<<int(profile[-1])
        i=self.start(mask);i.finish(2,len(raw));rows=self.rows()
        offset=0
        for row in rows:
          self.assertEqual(int(row['file_offset']),offset)
          if mask==3:
            req=struct.unpack_from('<I',raw,offset+12)[0]
            times=struct.unpack_from('<QQ',raw,offset+32)
            sizes=struct.unpack_from('<48I',raw,offset+48)
            self.assertEqual([int(row[f'cam{e}_exposure_start_ns']) for e in (0,1)],list(times))
          else:
            req=struct.unpack_from('<I',raw,offset+8)[0]
            hw,start=struct.unpack_from('<QQ',raw,offset+24)
            eye=int(profile[-1]);self.assertEqual(int(row[f'cam{eye}_hardware_frame']),hw)
            self.assertEqual(int(row[f'cam{eye}_exposure_start_ns']),start)
            sizes=struct.unpack_from('<24I',raw,offset+48)
          length=4096+sum((s+4095)//4096*4096 for s in sizes)
          self.assertEqual(int(row['record_bytes']),length);self.assertEqual(int(row['request']),req)
          offset+=length
        self.assertEqual(offset,len(raw))

if __name__=='__main__':unittest.main()
