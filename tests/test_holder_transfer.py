import base64,hashlib,json,os,tempfile,unittest
from pathlib import Path
from camera_reader.worker.holder_transfer import apply,ROLES,pins_at
sha=lambda b:hashlib.sha256(b).hexdigest()
@unittest.skipUnless(os.name == 'posix' and hasattr(os, 'O_NOFOLLOW'), 'Camera-side POSIX worker: run on POSIX; no weakened O_NOFOLLOW fallback')
class HolderTransferTests(unittest.TestCase):
 def fixture(self,path):
  def put(n,b):
   p=path/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o600)
  seed=b'new generated seed';pin=sha(seed);release=sha(b'new release')
  put('proc/sys/kernel/random/boot_id',b'new-boot')
  put('usr/share/x6-release-id',release.encode())
  put('usr/share/x6-firstboot-seed/manifest.json',seed)
  put('data/x6-owner-features/complete.json',pin.encode())
  put('data/x6-slot-state/status.json',b'{"boot":"new-boot","result":"marked"}')
  put('data/x6-slot-state/state.json',b'{"slot":"_b","last":{"boot":"new-boot"}}')
  live=path/'data/x6-holder-v1';live.mkdir(mode=0o700)
  keys={};old={}
  for n in ROLES:
   b=('user public '+n).encode();keys[n]=base64.b64encode(b).decode()
   put('adb_keys' if n=='adb_keys' else 'ins/etc/'+n,b)
   b=('developer public '+n).encode();old[n]=sha(b);put('data/x6-holder-v1/'+n,b)
  put('data/x6-holder-v1/pins.json',json.dumps(old).encode())
  put('data/x6-owner-ssh/host_ed25519',b'device private host key: unchanged')
  put('data/settings.json',b'original settings')
  put('data/calibration',b'original lens calibration')
  return dict(schema=1,release=release,seed=pin,source_boot='old-boot',source_slot='_a',package_sha256=sha(b'package'),keys=keys),old
 def swap(self,a,b):
  temp=b.with_name('swap-temp');a.rename(temp);b.rename(a);temp.rename(b)
 def test_every_interruption_resumes_without_old_private_key(self):
  for point in ('journal','staged','archived','exchanged','committed'):
   with self.subTest(point=point),tempfile.TemporaryDirectory() as t:
    root=Path(t);req,old=self.fixture(root)
    def fault(step):
     if step==point:raise OSError('simulated interruption')
    with self.assertRaises(OSError):apply(req,root,self.swap,fault)
    result=apply(req,root,self.swap)
    self.assertEqual(result['status'],'HOLDER_COMMITTED')
    self.assertNotEqual(pins_at(root/'data/x6-holder-v1'),old)
    self.assertEqual(pins_at(Path(result['backup'])),old)
    self.assertEqual((root/'data/settings.json').read_bytes(),b'original settings')
    self.assertEqual((root/'data/calibration').read_bytes(),b'original lens calibration')
    self.assertEqual((root/'data/x6-owner-ssh/host_ed25519').read_bytes(),b'device private host key: unchanged')
 def test_wrong_target_or_failed_boot_never_changes_holder(self):
  for kind in ('boot','release','seed','keys','marked','complete'):
   with self.subTest(kind=kind),tempfile.TemporaryDirectory() as t:
    root=Path(t);req,old=self.fixture(root)
    if kind=='boot':req['source_boot']='new-boot'
    elif kind in ('release','seed'):req[kind]='0'*64
    elif kind=='keys':req['keys'][ROLES[0]]=base64.b64encode(b'wrong').decode()
    elif kind=='marked':(root/'data/x6-slot-state/status.json').write_text('{"boot":"new-boot","result":"unhealthy"}')
    elif kind=='complete':(root/'data/x6-owner-features/complete.json').write_text('old')
    with self.assertRaises(RuntimeError):apply(req,root,self.swap)
    self.assertEqual(pins_at(root/'data/x6-holder-v1'),old)
 def test_completed_inheritance_archived_for_next_upgrade(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);req,old=self.fixture(root)
   d=root/('data/x6-inherit-'+req['seed']);d.mkdir(mode=0o700)
   p=d/'previous.json';p.write_text(json.dumps({'Owners':{('adb_keys' if n=='adb_keys' else 'ins/etc/'+n):v for n,v in old.items()}}));p.chmod(0o600)
   apply(req,root,self.swap)
   self.assertFalse(d.exists())
   self.assertTrue((root/'data/x6-holder-transfer'/req['package_sha256']/'completed-inheritance/previous.json').exists())

 def test_migration_marker_and_reinstall_archive(self):
  for valid in (False, True):
   with self.subTest(valid=valid),tempfile.TemporaryDirectory() as t:
    root=Path(t);req,old=self.fixture(root)
    d=root/('data/.x6-firstboot-migrate-'+req['seed']);d.mkdir(mode=0o700)
    data=json.dumps({'Version':1,'To':req['seed']}).encode()
    for name,body in [('transaction.json',data),('cleanup.ready',(sha(data)+'\n'+(req['seed'] if valid else 'wrong')+'\n').encode())]:
     p=d/name;p.write_bytes(body);p.chmod(0o600)
    if not valid:
     with self.assertRaisesRegex(RuntimeError,'receipt'):apply(req,root,self.swap)
     self.assertEqual(pins_at(root/'data/x6-holder-v1'),old)
    else:
     apply(req,root,self.swap)
     self.assertFalse(d.exists())
     self.assertTrue((root/'data/x6-holder-transfer'/req['package_sha256']/'completed-migration/cleanup.ready').exists())

 def test_source_slot_reboot_is_not_install_success(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);req,old=self.fixture(root);req['source_slot']='_b'
   with self.assertRaisesRegex(RuntimeError,'slot did not change'):apply(req,root,self.swap)
   self.assertEqual(pins_at(root/'data/x6-holder-v1'),old)
 def test_pins_match_go_recovery_guard_exact_bytes(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);req,old=self.fixture(root);apply(req,root,self.swap)
   live=root/'data/x6-holder-v1';pins=pins_at(live)
   expected=json.dumps(pins,sort_keys=True,separators=(',',':')).encode()
   self.assertEqual((live/'pins.json').read_bytes(),expected)
   (live/'pins.json').write_text(json.dumps(pins,sort_keys=True))
   apply(req,root,self.swap)
   self.assertEqual((live/'pins.json').read_bytes(),expected)
