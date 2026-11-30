import json,tempfile,unittest
from pathlib import Path
from openx6.install import verify_installer
class ForwardGuardPolicy(unittest.TestCase):
 def test_old_or_missing_mode_cannot_be_shipped(self):
  for c in ({},{"NativeInstallV2":False}):
   with self.subTest(c=c),tempfile.TemporaryDirectory() as t:
    d=Path(t)/"installer";d.mkdir();(d/"build.json").write_text("{}")
    (d/"guard-config.json").write_text(json.dumps(c))
    with self.assertRaisesRegex(ValueError,"legacy source-version"):
     verify_installer(t,allow_install=True)
