"""Exact-kernel query snapshot loader; no power settings are written."""
from pathlib import Path
import hashlib,json,os,subprocess
HERE=Path(__file__).resolve().parent
READY=Path('/sys/module/x6_query_snapshot/parameters/ready')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 m=json.loads((HERE/'manifest.json').read_text())
 assert os.uname().release==m['release'],'kernel release mismatch'
 for n,h in m['files'].items():assert digest(Path(n))==h,n
 assert digest(HERE/'x6_query_snapshot.ko')==m['module'],'module mismatch'
 assert Path('/sys/module/qti_battery_charger').is_dir(),'native driver unavailable'
 if not READY.exists():
  subprocess.run(['insmod',str(HERE/'x6_query_snapshot.ko')],check=True,timeout=15)
 assert READY.read_text().strip()=='Y','snapshot not ready'
 print('Query snapshot ready; original power thresholds unchanged',flush=True)
if __name__=='__main__':main()
