"""Optional streaming index. Never reads RAW or participates in RAW sealing.

Only the disk writer emits index records, after a complete writev. A separate
bounded-memory daemon tails its existing journal; a slow/broken index never
holds a camera buffer, blocks the writer or delays teardown beyond the budget.
"""
import csv
import json
import os
from pathlib import Path
import threading

COLUMNS = ('request', 'file_offset', 'record_bytes', 'eye_mask',
           'cam0_exposure_start_ns', 'cam1_exposure_start_ns',
           'cam0_hardware_frame', 'cam1_hardware_frame')
SCHEMA = 'openx6-record-index-v1'


class IndexCapture:
    def __init__(self, folder, log, eye_mask):
        self.folder, self.log = Path(folder), Path(log)
        self.eye_mask = eye_mask
        self.cancelled = threading.Event()
        self.finishing = threading.Event()
        self.done = threading.Event()
        self.expected = None
        self.failure = None
        self.receipt = None
        self.thread = None

    def __enter__(self):
        try:
            if self.eye_mask not in (1, 2, 3):
                raise ValueError('Invalid eye mask')
            self.thread = threading.Thread(target=self._run, name='raw-frame-index', daemon=True)
            self.thread.start()
        except Exception as exc:
            self.failure = exc
            self.done.set()
        return self

    def __exit__(self, kind, value, tb):
        if kind is not None:
            self.cancel()
        # Normal context exit precedes the mandatory RAW seal. finish() is called
        # only after that seal has independently passed.

    def cancel(self):
        self.cancelled.set()
        self.finishing.set()

    def _run(self):
        try:
            self._collect()
        except Exception as exc:
            self.failure = exc
        finally:
            self.done.set()

    def _collect(self):
        part = self.folder/'frame-index.csv.part'
        count = offset = 0
        pending = b''
        fd = os.open(part, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'w', buffering=65536, newline='') as out:
            writer = csv.writer(out, lineterminator='\n')
            writer.writerow(COLUMNS)
            while not self.cancelled.is_set():
                try:
                    src = self.log.open('rb', buffering=0)
                    break
                except FileNotFoundError:
                    if self.finishing.is_set():
                        raise ValueError('No writer journal')
                    self.finishing.wait(.25)
            else:
                return
            with src:
                while not self.cancelled.is_set():
                    data = src.read(131072)
                    if not data:
                        if self.finishing.is_set():
                            break
                        self.finishing.wait(.25)
                        continue
                    pending += data
                    lines = pending.split(b'\n')
                    pending = lines.pop()
                    if len(pending) > 1048576:
                        raise ValueError('Unterminated writer journal line')
                    for line in lines:
                        if not line.startswith(b'frame_index,'):
                            continue
                        fields = line.decode('ascii').split(',')[1:]
                        if len(fields) != len(COLUMNS):
                            raise ValueError('Wrong index column count')
                        req, pos, length, mask = map(int, fields[:4])
                        if req < 0 or pos != offset or length < 4096 or length % 4096 or mask != self.eye_mask:
                            raise ValueError('Invalid index offset, length or eye mask')
                        for eye in (0, 1):
                            start, hw = fields[4+eye], fields[6+eye]
                            if mask & (1 << eye):
                                if int(start) <= 0 or (hw and int(hw) < 0):
                                    raise ValueError('Invalid exposure start or hardware frame')
                                if mask != 3 and not hw:
                                    raise ValueError('Missing single-eye hardware frame')
                            elif start or hw:
                                raise ValueError('Inactive eye must be empty')
                        writer.writerow(fields)
                        count += 1
                        offset += length
            if self.cancelled.is_set():
                return
            if pending or self.expected != (count, offset) or not count:
                raise ValueError('Index does not match independently sealed RAW')
            # No per-record flush/fsync; optional index durability is not a RAW
            # prerequisite. A power-loss/truncated table is rejected by importer.
        if self.cancelled.is_set():
            return
        os.replace(part, self.folder/'frame-index.csv')
        self.receipt = dict(schema=SCHEMA, file='frame-index.csv', status='complete',
                            record_layout='paired' if self.eye_mask == 3 else 'single',
                            eye_mask=self.eye_mask, records=count, indexed_bytes=offset,
                            source_file='capture.x6b',
                            exposure_clock='device counter, nanoseconds',
                            order='physical file order', offset_origin='start of record header',
                            length_includes='header, payload and alignment padding')

    def finish(self, records, size, timeout=.5):
        self.expected = (records, size)
        self.finishing.set()
        if not self.done.wait(timeout):
            self.cancel()
            raise TimeoutError('Optional frame index exceeded finalization budget')
        if self.failure is not None:
            raise self.failure
        if self.receipt is None:
            raise ValueError('Optional frame index cancelled')
        return self.receipt


def publish_optional(folder, index, records, size):
    """Called after RAW seal. All failures are metadata-only, never re-raised."""
    from take_status import error, update, write_json
    if index is None:
        return
    try:
        receipt = index.finish(records, size)
        clip = json.loads((folder/'clip.json').read_text())
        clip['frame_index'] = 'frame-index.csv'
        clip['frame_index_info'] = receipt
        write_json(folder/'clip.json', clip)
        update(folder, frame_index_status='ok')
    except Exception as exc:
        index.cancel()
        error(folder, 'frame_index', exc)
        update(folder, frame_index_status='unavailable')
