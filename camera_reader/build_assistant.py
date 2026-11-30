"""Build the desktop's independent ARM64 handoff helper from reviewed sources."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def build(root, output, go='go', sources=None, test_host=False):
    root=Path(root);output=Path(output)
    sources=Path(sources or root/'components/src')
    with tempfile.TemporaryDirectory(prefix='openx6-assistant-') as tmp:
        tree=Path(tmp)
        for name in ('verifier','holder','vendor'):
            shutil.copytree(sources/name,tree/name)
        for name in ('go.mod','go.sum'):shutil.copyfile(sources/name,tree/name)
        main=tree/'verifier/main.go'
        code=main.read_text();assert code.count('func main() {')==1
        main.write_text(code.replace('func main() {','func verifierMain() {'))
        for path in (root/'camera_reader/assistant_source').glob('*.go'):
            shutil.copyfile(path,tree/'verifier'/('assistant_'+path.name))
        (tree/'verifier/coordinator-policy.json').write_text('{}\n')
        env=dict(os.environ,GO111MODULE='on',GOPROXY='off',GOSUMDB='off',GOWORK='off',GOTOOLCHAIN='local',
                 GOOS='linux',GOARCH='arm64',CGO_ENABLED='0',GOFLAGS='')
        if test_host:
            (tree/'verifier/assistant_other_test.go').write_text('//go:build !linux\npackage main\nfunc assistantInstall(string,string,string)error{panic("device entry must not run in host tests")}\n')
            host=dict(env)
            for k in ('GOOS','GOARCH'):host.pop(k,None)
            subprocess.run([go,'test','-mod=vendor','-count=1','./verifier','./holder'],cwd=tree,env=host,check=True)
        output.parent.mkdir(parents=True,exist_ok=True)
        subprocess.run([go,'build','-mod=vendor','-trimpath','-ldflags=-s -w -buildid=','-o',str(output.resolve()),'./verifier'],cwd=tree,env=env,check=True)
        return hashlib.sha256(output.read_bytes()).hexdigest()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--go',default='go');p.add_argument('--sources',type=Path)
    p.add_argument('--test-host',action='store_true')
    a=p.parse_args();print(build(Path(__file__).resolve().parents[1],a.out,a.go,a.sources,a.test_host))
