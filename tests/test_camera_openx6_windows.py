"""Exercise the native Windows reader entry with an installed OpenX6 camera."""
import ctypes
import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch


class WindowsOpenX6ReaderTests(unittest.TestCase):
    def test_confirmation_exports_from_installed_camera(self):
        entry = Path(__file__).resolve().parents[1]/'desktop-runtime/windows/reader/export_modules.py'
        main = runpy.run_path(str(entry))['main']
        for allow in (False, True):
            with self.subTest(allow=allow), tempfile.TemporaryDirectory() as tmp:
                api = Mock()
                api.user32.MessageBoxExW.return_value = 6 if allow else 7
                export = Mock(return_value=Path(tmp)/'verified')
                with (patch.dict(os.environ, {'LOCALAPPDATA': tmp, 'OPENX6_FORM': ''}),
                      patch.object(sys, 'argv', ['export_modules.py', 'official.bin']),
                      patch.object(ctypes, 'windll', api, create=True),
                      patch.dict(main.__globals__, {'inspect': Mock(),
                          'discover': lambda: ('EXAMPLE123456', 'v1.2.36'),
                          'export_to_cache': export})):
                    result = main()
                self.assertEqual(result, export.return_value if allow else None)
                self.assertEqual(export.call_count, int(allow))
                self.assertIn('123456', api.user32.MessageBoxExW.call_args.args[1])
                if allow:
                    self.assertEqual(export.call_args.args[2], 'EXAMPLE123456')
