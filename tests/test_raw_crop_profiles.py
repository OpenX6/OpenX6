"""Catch a selectable RAW mode missing its compile or per-eye metadata route."""
from pathlib import Path
import ast,json,unittest
R=Path(__file__).resolve().parents[1]/'components/src/native/raw-video'
def check(read):
 tree=ast.parse(read('build_runtime.py'))
 builds=set()
 for n in ast.walk(tree):
  if isinstance(n,ast.For) and isinstance(n.target,ast.Name) and n.target.id=='p':
   try:builds.update(ast.literal_eval(n.iter))
   except (ValueError,TypeError):pass
 if not {46,49}<=builds:raise ValueError('Crop compile route missing')
 tree=ast.parse(read('runtime/controller.py'))
 profiles=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PROFILES' for t in n.targets))
 for p,size in [(46,5120),(49,5504)]:
  if profiles[p][0]!=30 or json.loads(read(f'runtime/{p}/profile.json'))['size']!=size:raise ValueError('Crop dimensions/rate mismatch')
  for name in ['client.py','dual.py','deferred_meta.py','white_balance.py','motion_stream.py','raw_audio.py','accel_retry.py','take_status.py']:
   ast.parse(read(f'runtime/{p}/{name}'))
  read(f'{p}/sink.c');read(f'{p}/verify_extract.c')
class CropContract(unittest.TestCase):
 def test_source_complete(self):check(lambda n:(R/n).read_bytes())
 def test_missing_compile_route(self):
  with self.assertRaisesRegex(ValueError,'compile route'):check(lambda n:(R/n).read_bytes().replace(b'(44,45,46,47,48,49)',b'(44,45,46,47,48)') if n=='build_runtime.py' else (R/n).read_bytes())
 def test_missing_metadata(self):
  def read(n):
   if n=='runtime/49/white_balance.py':raise FileNotFoundError(n)
   return (R/n).read_bytes()
  with self.assertRaises(FileNotFoundError):check(read)
if __name__=='__main__':unittest.main()
