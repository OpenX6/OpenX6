"""Expiring native recording lease and vendor protection-event bridge."""
import struct
import time

THERMAL_ACTIONS = (33, 35, 37, 39)

def refresh(root, now=None):
    stamp = time.monotonic_ns() if now is None else now
    temp = root/'recording-lease.tmp'
    temp.write_bytes(struct.pack('<Q', stamp))
    temp.replace(root/'recording-lease')

def clear(root):
    for name in ('recording-lease', 'recording-lease.tmp'):
        try:(root/name).unlink()
        except FileNotFoundError:pass

def consume_protection(root, run):
    # The native writer may still be writing its four bytes. Leave a short or
    # malformed read for the next iteration; it must never kill the controller.
    path = root/'stock-stop'
    try:data=path.read_bytes()
    except FileNotFoundError:return False
    if len(data) != 4:return False
    action, = struct.unpack('<I', data)
    if action not in THERMAL_ACTIONS:
        path.unlink(missing_ok=True)
        return False
    (run/'guard-stop-reason').write_text('stock-thermal-action-'+str(action))
    (run/'stop').touch()
    path.unlink(missing_ok=True)
    return True
