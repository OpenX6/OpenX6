"""Map the two offset_v6 lens centres into the active mode-83 RAW windows."""
import json
import math

def for_take(folder, side):
    radius = {5760: 2921, 6000: 3060}[side]
    try:
        offset = json.loads((folder / 'calibration.json').read_bytes())['eis_calib']['offset_v6']
        if not isinstance(offset, str):
            raise ValueError('missing offset_v6 calibration')
        cal = offset.split('_')
        eyes = json.loads((folder / 'sensor-metadata.json').read_bytes())['eyes']
        if cal[0] != '2':
            raise ValueError('unsupported calibration')
        centers = []
        for index, eye in enumerate(('CAM0', 'CAM1')):
            pos = index * 27
            if [int(cal[pos+k]) for k in (25, 26)] != [15488, 7744]:
                raise ValueError('unsupported calibration canvas')
            spec = eyes[eye]
            if (spec['sensor_mode_index'], spec['bayer_output_wh'], spec['binning_xy']) != (83, [side, side], [1,1]):
                raise ValueError('unsupported readout')
            ax, ay = spec['analog_roi_register_xyxy_inclusive'][:2]
            x, y, w, h = spec['digital_crop_after_binning_xywh']
            scale = spec['scaling_registers']['0x405']/16
            if scale != {5760:22/16,6000:21/16}[side] or w != h or not 0 <= w-side*scale <= 5:
                raise ValueError('unsupported scaler')
            margin = (w-side*scale)/2
            cx = (float(cal[pos+4])-index*7744+224-ax-x-margin)/scale
            cy = (float(cal[pos+5])+224-ay-y-margin)/scale
            if not all(math.isfinite(v) and abs(v-side/2) < side/10 for v in (cx,cy)):
                raise ValueError('invalid principal point')
            centers.append([cx,cy])
        return dict(enabled=True, radius_px=radius, centers_xy_px=centers, eyes=['CAM0','CAM1'],
                    coordinate_origin='pixel center at (0,0)', outside_code=64)
    except (ValueError, IndexError, KeyError, OSError, TypeError, OverflowError) as exc:
        return dict(enabled=False, reason=str(exc))
