import unittest
from camera_reader.worker.install_handoff import NativeHandoff,Uncertain,PACKAGE
class Journal:
 def __init__(self,old=None):self.value=old or {};self.history=[]
 def load(self):return self.value
 def save(self,value):self.value=value;self.history.append(value['phase'])
class Api:
 def __init__(self):self.current='Idle';self.events=[];self.checks=0;self.bad='';self.journal=None
 def verify_prepared(self,r):
  self.checks+=1
  if self.bad=='copy':raise RuntimeError('copy changed')
 def media_idle(self):return self.bad!='busy'
 def state(self):return self.current
 def set_path(self,p):return 'wrong' if self.bad=='path' else p
 def event(self,name,value):
  assert self.journal.value['phase']=='intent'
  self.events.append((name,value))
  if self.bad==name:raise TimeoutError('response lost')
  if name=='OtaEventRecvSdFwRequest':self.current='PreProcess'
class HandoffTests(unittest.TestCase):
 def make(self,old=None):
  a=Api();j=Journal(old);a.journal=j;return a,j,NativeHandoff(a,j)
 def test_success_has_durable_intent_and_no_sd_scan(self):
  a,j,h=self.make();r={'path':PACKAGE,'sha256':'selected-bytes','bytes':123}
  self.assertEqual(h.run(r),'HANDED_OFF');self.assertEqual(a.checks,2)
  self.assertEqual(j.history,['prepared','intent','dispatched'])
  self.assertEqual(a.events,[('OtaEventRecvSdFwRequest','""'),('OtaEventStoragePkgFind',PACKAGE)])
 def test_busy_or_changed_copy_never_dispatches(self):
  for bad in ('busy','copy','path'):
   a,j,h=self.make();a.bad=bad
   with self.assertRaises(RuntimeError):h.run({'path':PACKAGE})
   self.assertFalse(a.events);self.assertFalse(h.intent)
 def test_both_event_timeout_locations_are_uncertain(self):
  for bad in ('OtaEventRecvSdFwRequest','OtaEventStoragePkgFind'):
   a,j,h=self.make();a.bad=bad
   with self.assertRaises(Uncertain):h.run({'path':PACKAGE})
   n=len(a.events);a.current='Idle'
   with self.assertRaisesRegex(RuntimeError,'Previous handoff'):h.run({'path':PACKAGE})
   self.assertEqual(len(a.events),n)
 def test_failed_intent_journal_never_sends(self):
  a,j,h=self.make();save=j.save
  def failing(v):
   if v['phase']=='intent':raise OSError('data volume full')
   save(v)
  j.save=failing
  with self.assertRaises(OSError):h.run({'path':PACKAGE})
  self.assertFalse(a.events)
if __name__=='__main__':unittest.main()
