import hashlib,struct,tempfile,unittest
from pathlib import Path
from camera_reader.install_assistant import inspect, install, HandoffUncertain
class TestAssistant(unittest.TestCase):
 def test_lock_failure_never_releases_someone_elses_transaction(self):
  class Camera:
   released=False
   def acquire(self):raise RuntimeError('another installer owns this camera')
   def release(self,rollback):self.released=True
  camera=Camera()
  with self.assertRaisesRegex(RuntimeError,'another installer'):install(None,camera)
  self.assertFalse(camera.released)
 def test_symlink_rejected(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);p=root/'package';data=b'MWFI'+bytes(104);p.write_bytes(data)
   link=root/'alias'
   try:link.symlink_to(p)
   except OSError as e:
    if getattr(e,'winerror',None)==1314:self.skipTest('Windows symlink privilege unavailable; replacement test still runs')
    raise
   with self.assertRaises((OSError,ValueError)):inspect(link)
 def test_replacement_during_hash_rejected(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);p=root/'package';data=b'MWFI'+bytes(104);p.write_bytes(data)
   def replace(done,total):
    if done==total:
     p.rename(root/'original');p.write_bytes(data)
   try:
    inspect(p,replace)
   except OSError as e:
    # Windows denies renaming an open input. This is a successful prevention,
    # but only accept the exact sharing violation and verify no replacement.
    self.assertEqual(getattr(e,'winerror',None),32)
    self.assertEqual(p.read_bytes(),data)
    self.assertFalse((root/'original').exists())
   except ValueError as e:
    self.assertIn('changed',str(e))
   else:self.fail('Replacement was neither prevented nor detected')
 def test_in_place_mutation_during_hash_rejected(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'package';p.write_bytes(b'MWFI'+bytes(104))
   def mutate(done,total):
    if done==total:
     with p.open('ab') as f:f.write(b'changed')
   with self.assertRaisesRegex(ValueError,'changed'):inspect(p,mutate)
 def test_plaintext_no_release_or_version_policy(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'anything.dev';data=bytearray(300);data[:4]=b'MWFI';data[8:24]=b'foreign-project!';struct.pack_into('<I',data,96,0);p.write_bytes(data)
   r=inspect(p);self.assertEqual(r.sha256,hashlib.sha256(data).hexdigest())
 def test_encrypted_and_incomplete_rejected(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'test'
   for data in [b'MWFI',b'X'*104,b'MWFI'+bytes(92)+struct.pack('<I',1)+bytes(4)]:
    p.write_bytes(data)
    with self.assertRaises(ValueError):inspect(p)
 def test_handoff_never_cancelled_or_retried(self):
  class P:size=123;sha256='digest'
  class Camera:
   def __init__(self,where):self.where=where;self.dispatches=0;self.rollback=None
   def acquire(self):pass
   def identity(self):return 'serial'
   def require_idle(self):pass
   def copy_verified(self,p):return dict(bytes=123,sha256='digest')
   def prepare(self,r):
    if self.where=='prepare':raise RuntimeError('prepare failure')
   def record_handoff_intent(self,r):pass
   def dispatch(self,r):
    self.dispatches+=1
    if self.where=='dispatch':raise TimeoutError()
   def confirm_handoff(self,r):return self.where=='ok'
   def release(self,rollback):self.rollback=rollback
  for where in ('prepare','dispatch','confirm','ok'):
   c=Camera(where)
   if where=='ok':self.assertEqual(install(P,c),'HANDED_OFF')
   else:
    with self.assertRaises(RuntimeError):install(P,c)
   self.assertEqual(c.rollback,where=='prepare');self.assertEqual(c.dispatches,0 if where=='prepare' else 1)
  for where in ('dispatch','ok'):
   c=Camera(where)
   def broken_release(rollback):raise OSError('connection gone')
   c.release=broken_release
   with self.assertRaises(HandoffUncertain):install(P,c)
   self.assertEqual(c.dispatches,1)
if __name__=='__main__':unittest.main()
