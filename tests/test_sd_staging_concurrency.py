"""Exercise production SD-copy bodies with real files and injected I/O faults.
This is not a Linux bind-mount or physical card-removal test.
"""
import pathlib, shutil, subprocess, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
class SDStagingConcurrency(unittest.TestCase):
    @unittest.skipUnless(shutil.which("go"), "Go unavailable")
    def test_native_copy_and_failure_order(self):
        source = ROOT / "components/src/verifier"
        def extract(file, name):
            text = (source / file).read_text()
            start = text.index("func " + name)
            return text[start:text.index("\n}", start)+2]
        bodies = [extract(f,n) for f,n in [
            ("install_v2.go", "(s InstallCopy) directory"),
            ("install_v2.go", "chooseInstallStorage"),
            ("install_v2.go", "performInstall"),
            ("install_v2_linux.go", "prepareInstallCopy("),
            ("stage_progress.go", "copyProgress")]]
        body = "\n\n".join(bodies).replace('"/data"', 'root+"/data"').replace('"/mnt/sdcard"', 'root+"/mnt/sdcard"')
        with tempfile.TemporaryDirectory() as tmp:
            path=pathlib.Path(tmp)
            (path/"stage.go").write_text(ADAPTERS+body+"\n")
            (path/"go.mod").write_text("module openx6-staging-regression\n\ngo 1.23\n")
            shutil.copyfile(ROOT/"tests/fixtures/sd_staging_concurrency_test.go", path/"stage_test.go")
            p=subprocess.run(["go","test","-race","-v","."],cwd=path,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=180)
            self.assertEqual(p.returncode,0,p.stdout)
ADAPTERS = 'package main\nimport("crypto/rand";"crypto/sha256";"encoding/hex";"fmt";"io";"os";"path/filepath")\nvar root string\nvar spaceHook func(string)\nfunc freeBytes(p string)(uint64,error){if spaceHook!=nil{spaceHook(p)};if p==root+"/data"{return 0,nil};return 1<<30,nil}\nfunc fail(s string)error{return fmt.Errorf("%s",s)}\nfunc readAt(f *os.File,o int64,n int)([]byte,error){b:=make([]byte,n);_,e:=f.ReadAt(b,o);return b,e}\nfunc syncDir(p string)error{f,e:=os.Open(p);if e!=nil{return e};defer f.Close();return f.Sync()}\ntype InstallCopy struct{Token,Boot,Backend,Digest,Source,Card string;Size int64}\ntype InstallActions struct{Idle func()bool;Prepare,Publish func()error;Dispatch func(func())error;Release func()}\ntype stageNotice struct{file *os.File}\nfunc(n *stageNotice)set(b byte){}\nconst noticeCopy byte=128\nconst noticeVerifying byte=3\n'
