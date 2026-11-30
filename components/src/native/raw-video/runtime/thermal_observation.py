"""Attach a narrowly timed, stock thermal transition to a RAW diagnostic receipt."""
import datetime as dt
import re
import time
import subprocess

LINE = re.compile(r'^([0-9-]{5} [0-9:.]+).*?EvaluateTemperature@[^\n]*?new_status\s*:\s*(kThermalAbnormal\w+Level[12]High)\s+previous_status\s*:\s*\w+\s+thermal_id\s*:\s*(\w+)\s+current_temperature\s*:\s*(-?\d+)')

def transitions(lines, stop_wall_time):
    local = dt.datetime.fromtimestamp(stop_wall_time)
    result = []
    for line in lines:
        match = LINE.search(line)
        if not match:
            continue
        # logcat's threadtime has no year or timezone. Cross New Year safely.
        for year in (local.year,local.year-1,local.year+1):
            try:
                stamp = dt.datetime.strptime(f'{year}-{match[1]}','%Y-%m-%d %H:%M:%S.%f').timestamp()
            except ValueError:
                continue
            delta = stamp-stop_wall_time
            if -5 <= delta <= 1:
                result.append(dict(stock_status=match[2],source=match[3],
                                   temperature_mC=int(match[4]),relative_to_stop_ms=round(delta*1000)))
                break
    return result

def read(run):
    reason=run/'guard-stop-reason'
    try:
        value=reason.read_text().strip()
        if value!='stock-overheat-limit' and not value.startswith('stock-thermal-action-'):
            return None
        at=reason.stat().st_mtime_ns/1e9
        if abs(time.time()-at)>60:
            return dict(status='unavailable',events=[])
        since=dt.datetime.fromtimestamp(at-5).strftime('%m-%d %H:%M:%S.%f')[:-3]
        output=subprocess.check_output(['logcat','-d','-v','threadtime','-t',since,'-s','ins_bla:I'],
                                       timeout=2,stderr=subprocess.DEVNULL)
        events=transitions(output.decode('utf8','replace').splitlines(),at)
        return dict(status='observed' if events else 'unavailable',events=events)
    except FileNotFoundError:
        return None
    except (OSError,ValueError,subprocess.SubprocessError):
        return dict(status='unavailable',events=[])
