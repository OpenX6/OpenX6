"""Native class metadata, including the five-item regression (not growable lists)."""
import json,os,struct,unittest
from pathlib import Path
from openx6.raw_menu_capacity import verify
from openx6.common import Rejected
ROOT=Path(__file__).resolve().parents[1]
class CapacityTests(unittest.TestCase):
 def image(self,capacity=10):
  b=bytearray(4096);b[:5]=b'\x7fELF\x02';struct.pack_into('<Q',b,32,64);struct.pack_into('<HH',b,54,56,1)
  struct.pack_into('<II6Q',b,64,1,7,0,0,0,len(b),len(b),4096)
  m={'max_resolution_options':6,'symbols':{'int_list':0x200,'str_list':0x300,'set_option_int':0x700,'set_option_str':0x710}}
  for cls,width,capfn,setter in [(0x200,4,0x500,0x700),(0x300,8,0x520,0x710)]:
   struct.pack_into('<I',b,cls+32,0x28+capacity*width)
   struct.pack_into('<Q',b,cls+88,capfn);struct.pack_into('<Q',b,cls+104,setter)
   # Same BTI / MOV W0,#capacity / RET ABI as the actual factory classes.
   struct.pack_into('<III',b,capfn,0xd503245f,0x52800000|(capacity<<5),0xd65f03c0)
  return b,m
 def test_six_options_fit_ten(self):
  b,m=self.image();self.assertEqual(verify(b,m),{'int_list':10,'str_list':10})
 def test_old_five_slot_classes_reject_six(self):
  b,m=self.image(5)
  with self.assertRaisesRegex(Rejected,'capacity'):verify(b,m)
 def test_wrong_setter_rejected(self):
  b,m=self.image();m['symbols']['set_option_int']=0x578ea0
  with self.assertRaisesRegex(Rejected,'setter'):verify(b,m)
 def test_undersized_allocation_rejected(self):
  b,m=self.image();struct.pack_into('<I',b,0x300+32,0x70)
  with self.assertRaisesRegex(Rejected,'allocation'):verify(b,m)
 @unittest.skipUnless(os.environ.get('OPENX6_RAW_GUI'),'actual GUI supplied by artifact acceptance')
 def test_actual_factory_classes_and_negative_old_classes(self):
  b=Path(os.environ['OPENX6_RAW_GUI']).read_bytes();m=json.loads((ROOT/'components/src/native/raw-video/menu-edits.json').read_text())
  self.assertEqual(verify(b,m),{'int_list':10,'str_list':10})
  m['symbols'].update(int_list=0x7029998,str_list=0x7029d08,set_option_int=0x578ea0,set_option_str=0x579c80)
  with self.assertRaisesRegex(Rejected,'capacity'):verify(b,m)
