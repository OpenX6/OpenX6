from io import BytesIO
import hashlib,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from camera_reader.worker.install_spool import receive
class ShortReads(BytesIO):
    def read(self,n=-1):return super().read(min(n,13))
class Spool(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name).resolve()
        self.other=self.root/'Insta360X6FW.bin';self.other.write_bytes(b'user file')
        self.data=b'MWFI'+bytes(100)+bytes(range(160));self.sha=hashlib.sha256(self.data).hexdigest()
    def call(self, data, digest=None):
        return receive(ShortReads(data), self.root, len(self.data), digest or self.sha)
    def test_verified_and_independent_of_existing_file_and_version(self):
        r=self.call(self.data);self.assertEqual(Path(r['staging_path']).read_bytes(),self.data)
        self.assertEqual(r['sha256'],self.sha);self.assertEqual(r['bytes'],len(self.data))
        r2=self.call(self.data);self.assertNotEqual(r2['staging_path'],r['staging_path'])
        self.assertEqual(self.other.read_bytes(),b'user file')
    def test_truncated_extra_wrong_and_encrypted_clean_only_this_transaction(self):
        for body in [self.data[:-1],self.data+b'x',b'ZZZZ'+self.data[4:],self.data[:96]+b'\1'+self.data[97:],self.data[::-1]]:
            with self.assertRaises(ValueError):self.call(body)
            self.assertEqual(list(self.root.iterdir()),[self.other])
        with self.assertRaises(ValueError):self.call(self.data,'0'*64)
    def test_readback_detects_change(self):
        # Change the staged bytes after fsync, before the fresh read.
        def diskfault(fd):
            path=next(self.root.glob('*/receiving.part'))
            with path.open('r+b') as f:f.write(b'X')
        with patch('camera_reader.worker.install_spool.os.fsync',side_effect=diskfault):
            with self.assertRaisesRegex(ValueError,'readback'):self.call(self.data)
        self.assertEqual(list(self.root.iterdir()),[self.other])
    def test_rename_before_failed_fsync_is_cleaned(self):
        with patch('camera_reader.worker.install_spool.sync_directory',side_effect=OSError('media gone')):
            with self.assertRaises(OSError):self.call(self.data)
        self.assertEqual(list(self.root.iterdir()),[self.other])
if __name__=='__main__':unittest.main()
