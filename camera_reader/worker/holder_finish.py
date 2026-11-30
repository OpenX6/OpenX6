"""Complete a root-authorized Holder transfer after verified target startup."""
import http.client,json,subprocess,sys,time
from pathlib import Path
from holder_transfer import apply
from deploy import shared_state,check

def run(host,port,token):
    def request(method,name,data=None):
        c=http.client.HTTPConnection(host,int(port),timeout=20)
        try:
            c.request(method,'/'+token+'/'+name,data);r=c.getresponse();check(r.status==200,'Desktop disconnected');return r.read(32768)
        finally:c.close()
    plan=json.loads(request('GET','holder'))
    try:
        check(Path('/proc/sys/kernel/random/boot_id').read_text().strip()!=plan['source_boot'],'Camera has not rebooted')
        check(Path('/usr/share/x6-release-id').read_text().strip()==plan['release'],'Different target firmware booted; Holder not changed')
        m=shared_state('media')
        check(m['record']['record_status']=='RecordIdle' and m['capture']['capture_status']=='CaptureIdle','Camera is busy')
        busy=Path('/run/x5-raw-mode/busy');check(not busy.exists() or busy.read_text().strip()=='0','RAW is busy')
        result=apply(plan)
        # Restart cached authentication endpoints only after the atomic role
        # exchange. No sensor, media, GUI rendering, Wi-Fi or USB mode changes.
        for unit in ('x6-owner-maintenance.service','x6-owner-gui-auth.service','x6-owner-auth.service'):
            subprocess.run(['/bin/systemctl','try-restart',unit],check=True,timeout=20)
        subprocess.run(['/usr/local/sbin/x6-owner-maintenance','--probe-root','--listen','127.0.0.1:2222'],check=True,timeout=10,stdout=subprocess.DEVNULL)
        request('POST','result',json.dumps(result).encode())
    except Exception as e:
        request('POST','error',str(e).encode()[:1024])
