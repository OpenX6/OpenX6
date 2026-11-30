"""Source-built native hint and face controls; bounded to verified inputs."""
from pathlib import Path
import tempfile,sys,json,shutil,hashlib,runpy
# Explicit imports keep the source-build dependencies in frozen desktop apps.
import capstone
from elftools.elf.elffile import ELFFile

def build(gui,core,face,src,clang,lld,expected):
    values={'gui':gui,'core':core,'face':face}
    assert {k:hashlib.sha256(v).hexdigest() for k,v in values.items()}==expected
    with tempfile.TemporaryDirectory(prefix='openx6-ai-') as tmp:
        p=Path(tmp);(p/'live-gui').write_bytes(gui)
        shutil.copyfile(src/'toggle.c',p/'toggle.c')
        (p/'input/camera/components').mkdir(parents=True)
        (p/'input/com.insta.algo.core.so').write_bytes(core)
        (p/'input/camera/components/com.insta.node.face.so').write_bytes(face)
        for script in ('build_gui.py','build_face.py'):
            previous=sys.argv
            try:
                sys.argv=[str(src/script),str(p),str(clang),str(lld),expected['gui']]
                runpy.run_path(str(src/script),run_name='__main__')
            finally:
                sys.argv=previous
        return {'gui':(p/'candidate-gui').read_bytes(),'core':(p/'core.so').read_bytes(),'face':(p/'face.so').read_bytes(),
                'patch':json.loads((p/'patch.json').read_text()),'core_plan':json.loads((p/'core.json').read_text()),'face_plan':json.loads((p/'face.json').read_text())}
