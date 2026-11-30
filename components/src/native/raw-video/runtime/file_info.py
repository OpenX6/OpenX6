"""Prepare the native info-page fields for one selected, sealed X6B take."""
from datetime import datetime
import json
from pathlib import Path
import re
import sys

def fields(folder, storage):
    folder = Path(folder)
    if not re.fullmatch(r'RAWVIDEO-\d{8}-\d{6}', folder.name):
        raise ValueError('Invalid take name')
    clip = json.loads((folder/'clip.json').read_text())
    seal = json.loads((folder/'seal.json').read_text())
    size = (folder/'capture.x6b').stat().st_size
    fps = clip['fps_setting']
    if clip['layout']=='single-bayer-v1':
        first,last=seal['hardware_window']
        frames=seal['frames']
        if not (clip['eye']==seal['eye'] and clip['size']==[7680,7680] and fps==30 and size==seal['bytes'] and 0<frames<=last-first+1):
            raise ValueError('Incomplete single-eye take')
        shot=datetime.strptime(folder.name,'RAWVIDEO-%Y%m%d-%H%M%S')
        return ['RAW Video', '7680x7680 '+clip['lens'], '30 fps','10-bit Bayer',
                folder.name+'/capture.x6b',shot.strftime('%Y/%m/%d  %H:%M:%S'),
                f'{(last-first+1)/29.969:.2f} sec',f'{size/1048576:.1f} MiB',storage,
                f'{frames} frames / {seal["gaps"]} gaps']
    if clip['layout']=='paired-bayer-eye-records-v2':
        valid_profile={49:([5504,5504],30),44:([5760,5760],30),45:([6000,6000],30),46:([5120,5120],30)}
        if valid_profile.get(clip.get('profile_id')) != (clip['size'],fps) or fps!=seal['fps_setting'] or size!=seal['bytes'] or seal['pairs']<=0:
            raise ValueError('Incomplete scaled RAW take')
        lo,hi=seal['request_window'];shot=datetime.strptime(folder.name,'RAWVIDEO-%Y%m%d-%H%M%S')
        return ['RAW Video', str(clip['size'][0])+'x'+str(clip['size'][1])+'/eye', f'{fps} fps',
                '10-bit Bayer',folder.name+'/capture.x6b',shot.strftime('%Y/%m/%d  %H:%M:%S'),
                f'{(hi-lo+1)*1.00104/fps:.2f} sec', f'{size/1048576:.1f} MiB',storage,
                f'{seal["pairs"]} pairs / {hi-lo+1-seal["pairs"]} gaps']
    valid = {(3840,30,14),(3840,50,14),(3840,60,14),(5504,30,10),(4912,30,14),(3840,50,10),(3840,60,10)}
    if (clip['size'][0],fps,clip.get('sensor_bits',14)) not in valid or clip['size'][0]!=clip['size'][1]:
        raise ValueError('Unsupported size, bit depth or frame rate')
    lo, hi = seal['request_window']
    count = hi-lo+1
    saved = seal['pairs']
    if not (clip['layout']=='paired-bayer-v1' and clip['size'] in ([3840,3840],[5504,5504],[4912,4912])
            and fps in (30,50,60) and fps==seal['fps_setting'] and size==seal['bytes']>0
            and hi>=lo>=0 and 0<saved<=seal['received_pairs']<=count):
        raise ValueError('Incomplete or unsupported RAW take')
    duration = count*(1 if fps==50 else 1.001)/fps
    shot = datetime.strptime(folder.name,'RAWVIDEO-%Y%m%d-%H%M%S')
    return ['RAW Video', str(clip['size'][0])+'x'+str(clip['size'][1])+'/eye', f'{fps} fps', str(clip.get('sensor_bits',14))+'-bit Bayer',
            folder.name+'/capture.x6b', shot.strftime('%Y/%m/%d  %H:%M:%S'),
            f'{duration:.2f} sec', f'{size/1048576:.1f} MiB', storage,
            f'{saved} pairs / {count-saved} gaps']

def request_info(folder, storage, destination):
    record = b''
    for value in fields(folder,storage):
        text = value.encode('ascii')
        if len(text)>=80:
            raise ValueError('Info field too long')
        record += text.ljust(80,b'\0')
    pending = destination.with_suffix('.tmp')
    pending.write_bytes(record)
    pending.replace(destination)

if __name__ == '__main__':
    request_info(sys.argv[1],sys.argv[2],Path('/run/x5-raw-mode/selected-info'))
