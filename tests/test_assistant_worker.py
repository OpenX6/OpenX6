"""The transfer parent must not hold the SD directory during native staging."""
import errno
import importlib.util
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
from camera_reader.worker import deploy, install_spool

class AssistantWorker(unittest.TestCase):
    def test_release_real_directory_fd_before_handoff(self):
        spec=importlib.util.spec_from_file_location('assistant_worker_test',Path(__file__).parents[1]/'camera_reader/worker/assistant.py')
        worker=importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules,deploy=deploy,install_spool=install_spool):spec.loader.exec_module(worker)
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); held=[]; events=[]
            real_open=os.open; real_read=Path.read_text
            def opened(path,flags,*args,**kwargs):
                if path=='/mnt/sdcard':
                    fd=real_open(root,flags);held.append(fd);return fd
                return real_open(path,flags,*args,**kwargs)
            def identify(fd):
                os.fstat(fd);events.append('identity');return (1,2,'card')
            def receive(*args):
                d=root/'.openx6-transfer-incoming';d.mkdir();p=d/'verified.mwfi';p.write_bytes(b'input')
                return {'staging_path':str(p)}
            def helper(*args,**kwargs):
                # FD reuse by helper extraction may occur; reject any live FD
                # referencing the card directory, not just the numeric value.
                try: st=os.fstat(held[0])
                except OSError as e:self.assertEqual(e.errno,errno.EBADF)
                else:self.assertFalse(os.path.samestat(st,root.stat()))
                events.append('handoff')
                return Mock(stdout=io.StringIO('ASSISTANT STAGING\nASSISTANT INTENT\nASSISTANT HANDED_OFF\n'),wait=Mock(return_value=0))
            response=Mock(status=200,getheader=Mock(return_value='104'),read=Mock(return_value=b'INSTALL'))
            http=Mock(getresponse=Mock(return_value=response))
            archive=Mock();archive.__enter__=Mock(return_value=Mock(read=Mock(return_value=b'helper'),namelist=Mock(return_value=['handoff'])));archive.__exit__=Mock(return_value=False)
            original_temp=tempfile.TemporaryDirectory
            def temporary(**kw):return original_temp(prefix='helper-',dir=root)
            def read(path,*a,**kw):
                if str(path)=='/proc/sys/kernel/random/boot_id':return 'boot'
                return real_read(path,*a,**kw)
            def state(kind):return {'media':{'record':{'record_status':'RecordIdle'},'capture':{'capture_status':'CaptureIdle'}},'otad':{'update_status':'Idle'}}[kind]
            with (patch.object(worker.os,'open',side_effect=opened),patch.object(worker,'card_identity',side_effect=identify),
                  patch.object(worker,'shared_state',side_effect=state),patch.object(Path,'read_text',read),
                  patch.object(worker,'receive',side_effect=receive),patch.object(worker.socket,'socket',return_value=Mock()),
                  patch.object(worker.http.client,'HTTPConnection',return_value=http),
                  patch.object(worker,'_runtime_directory',side_effect=temporary),
                  patch.object(worker.zipfile,'ZipFile',return_value=archive),
                  patch.object(worker.subprocess,'Popen',side_effect=helper)):
                worker.run('host',1,'a'*32,104,'b'*64,'boot')
            self.assertEqual(events,['identity','identity','handoff'])
            self.assertTrue(any(c.args[1].endswith('/done') for c in http.request.call_args_list))

if __name__=='__main__':unittest.main()
