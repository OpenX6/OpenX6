import tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
from camera_reader import native_updater as n

class NativeUpdaterTests(unittest.TestCase):
 def test_no_old_updater_requirement_for_plaintext(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'firmware.bin';p.write_bytes(b'MWFI'+bytes(104))
   self.assertIsNone(n.from_package(p))
 def test_only_known_target_binary_is_run(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'firmware.bin'
   with zipfile.ZipFile(p,'w') as z:z.writestr('system.new.dat',b'image')
   with patch.object(n,'read_file',return_value=b'unknown modified executable'):
    self.assertIsNone(n.from_package(p))
   import hashlib
   data=b'target executable'
   with patch.object(n,'read_file',return_value=data),patch.object(n,'MAINTENANCE_UPDATERS',frozenset({hashlib.sha256(data).hexdigest()})):
    self.assertEqual(n.from_package(p),data)
 def test_malformed_filesystem_is_not_executed(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'image';p.write_bytes(bytes(4096))
   with self.assertRaises(ValueError):n.read_file(p,'/usr/bin/ins_otad')
   p.write_bytes(b'')
   with self.assertRaises(ValueError):n.read_file(p,'/usr/bin/ins_otad')

class OptionalUpdaterExtraction(unittest.TestCase):
 def test_unknown_zip_encoding_does_not_reject_selected_package(self):
  for error in (zipfile.BadZipFile('CRC'),NotImplementedError('compression'),RuntimeError('password required')):
   with self.subTest(error=error), tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)/'firmware.bin'
    with zipfile.ZipFile(p,'w') as z:z.writestr('system.new.dat',b'image')
    original=p.read_bytes()
    with patch.object(zipfile.ZipFile,'open',side_effect=error):self.assertIsNone(n.from_package(p))
    self.assertEqual(p.read_bytes(),original)
