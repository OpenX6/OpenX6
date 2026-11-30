import tempfile
import unittest
from pathlib import Path

from openx6.build import build_workspace


class BuildDiagnosticsTests(unittest.TestCase):
    def test_failure_keeps_bounded_log_and_removes_sensitive_workspace(self):
        with tempfile.TemporaryDirectory() as parent:
            with self.assertRaisesRegex(RuntimeError, 'Build diagnostics:'):
                with build_workspace(parent) as work:
                    (work / 'component-build.log').write_bytes(b'x' * (2 << 20) + b'compiler error')
                    (work / 'private-key').write_text('must not be retained')
                    (work / 'system.img').write_text('large firmware')
                    raise ValueError('Source compilation failed')
            self.assertFalse(work.exists())
            saved, = Path(parent).iterdir()
            self.assertEqual({p.name for p in saved.iterdir()}, {'component-build.log', 'error.txt'})
            self.assertEqual((saved / 'component-build.log').stat().st_size, 1 << 20)
            self.assertTrue((saved / 'component-build.log').read_bytes().endswith(b'compiler error'))

    def test_success_leaves_no_diagnostics(self):
        with tempfile.TemporaryDirectory() as parent:
            with build_workspace(parent) as work:
                (work / 'component-build.log').write_text('success')
            self.assertEqual(list(Path(parent).iterdir()), [])

    def test_log_symlink_is_not_copied(self):
        with tempfile.TemporaryDirectory() as parent:
            secret = Path(parent) / 'secret'
            secret.write_text('secret')
            with self.assertRaises(RuntimeError):
                with build_workspace(parent) as work:
                    (work / 'component-build.log').symlink_to(secret)
                    raise ValueError('failed')
            saved, = Path(parent).glob('OpenX6-build-failed-*')
            self.assertEqual({p.name for p in saved.iterdir()}, {'error.txt'})


if __name__ == '__main__':
    unittest.main()
