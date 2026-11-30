"""Own-build transfer, retry and post-boot ownership without old private keys."""
import base64,hashlib,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
from camera_reader import deploy,transport,holder_transfer as h,assistant_transport as a
from camera_reader.install_assistant import HandoffUncertain,PreparationRejected

class HolderDeployment(unittest.TestCase):
 def fixture(self,d):
  p=Path(d)/deploy.FINAL;b=bytearray(512);b[:4]=b'MWFI';p.write_bytes(b)
  result=dict(candidate=p.name,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),install_allowed=True,owner_authorization_embedded=True,release='a'*64)
  plan=dict(schema=1,source_boot='old',source_slot='_a',release='a'*64,seed='b'*64,package_sha256=result['sha256'],keys={})
  return p,result,plan
 def test_handoff_and_resume_never_reinstall(self):
  for outcome in ('ok','lost','rejected'):
   with self.subTest(outcome=outcome),tempfile.TemporaryDirectory() as d:
    p,res,plan=self.fixture(d);s=Mock();ident=('SERIAL','future display')
    s.identity.return_value=ident;s.authorized.return_value=True
    send=Mock(return_value='HANDED_OFF')
    if outcome=='lost':send.side_effect=HandoffUncertain('lost after dispatch')
    if outcome=='rejected':send.side_effect=PreparationRejected('busy')
    with (patch.object(transport,'Session',return_value=s),
          patch.object(transport,'execute',side_effect=[b'0\n',b'old',b'_a']),
          patch.object(h,'request_for_build',return_value=plan),patch.object(a,'transfer',send),
          patch.object(h,'resume_after_boot',return_value='INSTALLED_HOLDER_CHANGED') as resume):
     if outcome=='rejected':
      with self.assertRaises(PreparationRejected):deploy.to_card(p,res,ident,Mock(),Mock(),holder_profile=Path(d)/'public.json')
     else:
      result=deploy.to_card(p,res,ident,Mock(),Mock(),holder_profile=Path(d)/'public.json')
      self.assertEqual(result,'HANDOFF_HOLDER_PENDING' if outcome=='lost' else 'INSTALLED_HOLDER_CHANGED')
    self.assertEqual(send.call_count,1)
    pending=p.parent/'.openx6-holder-pending.json'
    self.assertEqual(pending.exists(),outcome!='rejected')
    if outcome=='lost':
     with (patch.object(h,'validate_pending_holder') as validate,
           patch.object(h,'resume_after_boot',return_value='INSTALLED_HOLDER_CHANGED') as resume,
           patch.object(transport,'Session') as no_connect,patch.object(a,'transfer') as no_send):
      self.assertEqual(deploy.to_card(p,res,ident,Mock(),Mock(),holder_profile=Path(d)/'public.json'),'INSTALLED_HOLDER_CHANGED')
      validate.assert_called_once();resume.assert_called_once();no_connect.assert_not_called();no_send.assert_not_called()
 def test_public_binding_and_local_holder_change(self):
  with tempfile.TemporaryDirectory() as d:
   p,res,plan=self.fixture(d);public={'/ins/etc/test.pub':b'new user public'}
   guard={'InitialKeys':{'ins/etc/test.pub':base64.b64encode(b'new user public').decode()},'TargetSeed':'b'*64}
   (p.parent/'guard-config.json').write_text(json.dumps(guard))
   with patch.object(h,'validate_owner',return_value=public):
    request=h.request_for_build(p,res,'old',Path('public.json'))
    h.validate_pending_holder(request,Path('public.json'))
   with patch.object(h,'validate_owner',return_value={'/ins/etc/test.pub':b'another user'}):
    with self.assertRaises(ValueError):h.request_for_build(p,res,'old',Path('public.json'))
    with self.assertRaises(ValueError):h.validate_pending_holder(request,Path('public.json'))
 def test_boot_readback_precedes_public_key_change(self):
  with tempfile.TemporaryDirectory() as d:
   p,res,plan=self.fixture(d);pending=p.parent/'pending.json';ident=('SERIAL','v1.2.36')
   pending.write_text(json.dumps(dict(serial=ident[0],plan=plan)))
   s=Mock();s.identity.return_value=ident
   responses=[b'old',b'new',b'a'*64+b'\n{"boot":"new","result":"starting"}',b'new',b'a'*64+b'\n{"boot":"new","result":"marked"}',b'_b']
   with (patch.object(transport,'Session',return_value=s),patch.object(transport,'execute',side_effect=responses),
         patch('time.sleep'),patch.object(h,'finish_on_camera',return_value='INSTALLED_HOLDER_CHANGED') as finish):
    self.assertEqual(h.resume_after_boot(pending,ident,Mock()),'INSTALLED_HOLDER_CHANGED')
    finish.assert_called_once();self.assertFalse(pending.exists());self.assertTrue(Path(str(pending)+'.completed').exists())
 def test_wrong_reboot_target_preserves_pending_and_owner(self):
  with tempfile.TemporaryDirectory() as d:
   p,res,plan=self.fixture(d);pending=p.parent/'pending.json';ident=('SERIAL','v1.2.36')
   pending.write_text(json.dumps(dict(serial=ident[0],plan=plan)))
   s=Mock();s.identity.return_value=ident
   with (patch.object(transport,'Session',return_value=s),patch.object(transport,'execute',side_effect=[b'new',b'c'*64+b'\n{}']),patch.object(h,'finish_on_camera') as finish):
    with self.assertRaisesRegex(RuntimeError,'Unexpected'):h.resume_after_boot(pending,ident,Mock())
    finish.assert_not_called();self.assertTrue(pending.exists())

 def test_same_release_reboot_in_source_slot_never_completes(self):
  with tempfile.TemporaryDirectory() as d:
   p,res,plan=self.fixture(d);pending=p.parent/'pending.json';ident=('SERIAL','v1.2.36')
   pending.write_text(json.dumps(dict(serial=ident[0],plan=plan)));s=Mock();s.identity.return_value=ident
   with (patch.object(transport,'Session',return_value=s),patch.object(transport,'execute',side_effect=[b'new',b'a'*64+b'\n{"boot":"new","result":"marked"}',b'_a']),patch.object(h,'finish_on_camera') as finish):
    with self.assertRaisesRegex(RuntimeError,'source slot'):h.resume_after_boot(pending,ident,Mock())
    finish.assert_not_called();self.assertTrue(pending.exists());self.assertFalse(Path(str(pending)+'.completed').exists())
