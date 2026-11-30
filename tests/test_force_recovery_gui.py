"""Execute the Windows dialog/reader boundary without connecting a camera."""
import ctypes, os, runpy, sys, unittest
from pathlib import Path
from unittest.mock import Mock, patch
from camera_reader.install_assistant import PreparationRejected, HandoffUncertain

class ForceRecoveryGUI(unittest.TestCase):
 def test_cancel_success_and_original_error(self):
  root=Path(__file__).resolve().parents[1]
  main=runpy.run_path(str(root/'desktop-runtime/windows/reader/install_firmware.py'))['main']
  for allow, error in [(False,None),(True,None),(True,PreparationRejected('target refused original check')),(True,HandoffUncertain('connection lost'))]:
   with self.subTest(allow=allow,error=error):
    api=Mock();api.user32.MessageBoxExW.return_value=6 if allow else 7
    adapter=Mock();adapter.discover.return_value=('EXAMPLE123456','arbitrary-old-version');adapter.install_file.side_effect=error
    with patch.object(ctypes,'windll',api,create=True),patch.object(sys,'argv',['install_firmware.py','user-selected.bin']),patch.dict(os.environ,OPENX6_UI_LANG='en'),patch.dict(main.__globals__,assistant_transport=adapter):
     if allow and error:
      with self.assertRaises(type(error)) as caught:main()
      self.assertIs(caught.exception,error)
     else:main()
    self.assertEqual(adapter.install_file.call_count,int(allow))
    text=api.user32.MessageBoxExW.call_args.args[1]
    self.assertIn('package and its own installation checks remain unchanged',text)
    self.assertIn('does not transfer Holder ownership automatically',text)
    if allow:self.assertEqual(adapter.install_file.call_args.args[0],Path('user-selected.bin'))
if __name__=='__main__':unittest.main()
