"""Keep recorder lifecycle code and its native service activation in one contract."""
from pathlib import Path
import ast
import json
import unittest

ROOT=Path(__file__).resolve().parents[1]/'components'

def check(read):
    profile=json.loads(read('profile.json'))
    def asset(path):
        action=profile['actions'][path]
        return read(action['asset']).decode()
    runtime='src/native/raw-video/runtime/'
    for name in ('lifecycle_bridge.py','lifecycle_led.py','recording_guard.py',
                 'thermal_observation.py','capture_diagnostics.py','raw_delete.py'):
        ast.parse(read(runtime+name),filename=name)
    led=asset('/lib/systemd/system/x5-raw-led.service')
    if ('ExecStart=/usr/bin/python3 /run/x5-raw-mode/lifecycle_led.py' not in led or
        'ExecStopPost=/usr/bin/python3 /run/x5-raw-mode/lifecycle_led.py --clear' not in led or
        'After=x5-raw-prepare.service ins_bla.service' not in led):
        raise ValueError('RAW LED lifecycle is not connected')
    drop=asset('/lib/systemd/system/x5-raw-prepare.service.d/82-raw-led.conf')
    if 'Wants=x5-raw-led.service' not in drop:
        raise ValueError('RAW LED will not start on boot')
    power=asset('/lib/systemd/system/ins_bla.service.d/55-openx6-raw-power.conf')
    if 'x5-raw-power-prepare.service' not in power:
        raise ValueError('RAW native power lifecycle is disconnected')
    asset('/lib/systemd/system/x5-raw-power-prepare.service')

class RawFeatureContract(unittest.TestCase):
    def test_complete_source_distribution(self):
        check(lambda name:(ROOT/name).read_bytes())
    def test_missing_led_module_rejected(self):
        def read(name):
            if name.endswith('/lifecycle_led.py'):raise FileNotFoundError(name)
            return (ROOT/name).read_bytes()
        with self.assertRaises(FileNotFoundError):check(read)
    def test_script_without_activation_rejected(self):
        p=json.loads((ROOT/'profile.json').read_bytes())
        path=p['actions']['/lib/systemd/system/x5-raw-prepare.service.d/82-raw-led.conf']['asset']
        with self.assertRaisesRegex(ValueError,'will not start'):
            check(lambda name:b'[Unit]\n' if name==path else (ROOT/name).read_bytes())
    def test_power_prepare_dependency_missing_rejected(self):
        p=json.loads((ROOT/'profile.json').read_bytes())
        path=p['actions']['/lib/systemd/system/ins_bla.service.d/55-openx6-raw-power.conf']['asset']
        with self.assertRaisesRegex(ValueError,'power lifecycle'):
            check(lambda name:b'[Unit]\n' if name==path else (ROOT/name).read_bytes())

if __name__=='__main__':unittest.main()
