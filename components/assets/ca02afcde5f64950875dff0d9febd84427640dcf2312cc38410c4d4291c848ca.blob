from pathlib import Path
import subprocess
m=Path('/sys/module/x6_trust_usb/parameters')
if m.exists():
 (m/'lease').write_text('0')
 subprocess.run(['rmmod','x6_trust_usb'],check=True)
