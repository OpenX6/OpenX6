import hashlib,http.client,io,re,tempfile,threading,time,unittest,zipfile
from pathlib import Path
from unittest.mock import Mock,patch
from camera_reader import assistant_transport as a,deploy,transport
from camera_reader.install_assistant import inspect,HandoffUncertain
BOOT='12345678-1234-1234-1234-123456789abc'
class AssistantTransportTests(unittest.TestCase):
 def test_bootstrap_fits_real_camera_command_envelope(self):
  cmd=a.bootstrap('192.168.42.254',65535,'a'*32,'b'*64,1779249102,'c'*64,BOOT)
  encoded=transport.gui_request(transport.completed_command(cmd,'X6_DONE_'+'d'*24),'192.168.42.254',65535)
  self.assertLess(len(encoded),1000)
 def test_fresh_worker_contains_native_helper(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)
   for n in ('assistant.py','deploy.py','install_spool.py','holder_transfer.py','holder_finish.py','handoff'):(p/n).write_bytes(n.encode())
   with patch.object(a,'resources',return_value=p):b=a.bundle()
   with zipfile.ZipFile(io.BytesIO(b)) as z:
    self.assertIn('handoff',z.namelist());self.assertIn('assistant',z.read('__main__.py').decode())
 def test_actual_http_transfer_and_handoff_uncertainty(self):
  for failure in (None,'after-approval','after-intent'):
   with self.subTest(failure=failure),tempfile.TemporaryDirectory() as t:
    p=Path(t)/'any-name'
    payload=io.BytesIO(b'MWFI'+bytes(200000))
    payload.seek(0,2)
    with zipfile.ZipFile(payload,'a') as z:
     z.writestr('META-INF/com/google/android/updater-script','abort("target installer deliberately rejects");')
     z.writestr('x6-install-guard',b'original target guard; must remain unchanged')
    data=payload.getvalue();p.write_bytes(data);package=inspect(p);errors=[];tasks=[]
    def launch(session,cmd):
     port=int(re.search(r'http://127.0.0.1:(\d+)/',cmd)[1]);token=re.search(r'/([0-9a-f]{32})/worker',cmd)[1]
     def camera():
      try:
       c=http.client.HTTPConnection('127.0.0.1',port,timeout=4)
       def get(path):
        c.request('GET','/'+token+'/'+path);r=c.getresponse();self.assertEqual(r.status,200);return r.read()
       def post(path,value):
        c.request('POST','/'+token+'/'+path,str(value));r=c.getresponse();self.assertEqual(r.status,200);return r.read()
       self.assertEqual(get('worker'),b'fresh-worker');self.assertEqual(get('package'),data)
       post('readback',len(data));self.assertEqual(post('verified',package.sha256),b'INSTALL')
       if failure=='after-approval':post('error','connection lost before intent receipt');return
       post('phase','INTENT')
       if failure=='after-intent':post('uncertain','native event response lost');return
       post('phase','HANDED_OFF');post('done','HANDED_OFF');c.close()
      except BaseException as e:errors.append(e)
     th=threading.Thread(target=camera);th.start();tasks.append(th)
    s=Mock(host='127.0.0.1');s.tick=lambda *args:time.sleep(.005)
    with patch.object(a,'bundle',return_value=b'fresh-worker'),patch.object(transport,'execute',side_effect=launch),patch.object(transport,'CAMERA','127.0.0.1'),p.open('rb') as f:
     if failure:
      with self.assertRaises(HandoffUncertain):a.transfer(s,f,package,BOOT,Mock(),Mock())
     else:self.assertEqual(a.transfer(s,f,package,BOOT,Mock(),Mock()),'HANDED_OFF')
    for th in tasks:th.join(5)
    self.assertFalse(errors,errors)
 def test_own_build_uses_root_not_version_or_old_coordinator(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/deploy.FINAL;data=b'MWFI'+bytes(10000);p.write_bytes(data)
   receipt=dict(candidate=p.name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),install_allowed=True,owner_authorization_embedded=True)
   identity=('EXAMPLE123456','1.2.36 OpenX6 1.0');s=Mock();s.identity.return_value=identity;s.authorized.return_value=True
   with patch.object(transport,'Session',return_value=s),patch.object(transport,'execute',side_effect=[b'0\n',BOOT.encode()]),patch.object(a,'transfer',return_value='HANDED_OFF') as direct,patch.object(deploy,'transfer') as old:
    self.assertEqual(deploy.to_card(p,receipt,identity,Mock(),Mock()),'HANDED_OFF');old.assert_not_called();direct.assert_called_once()
    self.assertTrue(all(c.args==(None,) for c in s.identity.call_args_list))
