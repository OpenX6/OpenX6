"""Receive a plaintext package in a private, non-scanned transaction directory.

The caller supplies an already opened, authenticated transfer and its chosen
staging volume. This module does not change the OTA state or dispatch a flash.
"""
import hashlib
import os
from pathlib import Path
import re
import shutil
import struct
import tempfile

BLOCK = 1024 * 1024


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def receive(stream, volume, size, digest, progress=lambda phase, done, total: None):
    volume = Path(volume)
    if type(size) is not int or size < 104 or not re.fullmatch('[0-9a-f]{64}', digest):
        raise ValueError('Invalid transfer length or SHA-256')
    if not volume.is_dir() or volume != volume.resolve(strict=True):
        raise ValueError('Invalid staging volume')
    if shutil.disk_usage(volume).free < size:
        raise OSError('Not enough space to stage the firmware')
    directory = Path(tempfile.mkdtemp(prefix='.openx6-transfer-', dir=volume))
    temp = directory/'receiving.part'
    verified = directory/'verified.mwfi'
    try:
        received = 0
        header = bytearray()
        first_digest = hashlib.sha256()
        with temp.open('xb') as out:
            while received < size:
                chunk = stream.read(min(BLOCK, size-received))
                if not chunk or len(chunk) > size-received:
                    raise ValueError('Incorrect firmware transfer length')
                if len(header)<104:
                    header.extend(chunk[:104-len(header)])
                    if len(header)==104 and (header[:4]!=b'MWFI' or struct.unpack_from('<I',header,96)[0]):
                        raise ValueError('Expected a plaintext MWFI header')
                out.write(chunk)
                first_digest.update(chunk)
                received += len(chunk)
                progress('receive',received,size)
            if stream.read(1) or first_digest.hexdigest()!=digest:
                raise ValueError('Firmware transfer differs from selected file')
            out.flush()
            os.fsync(out.fileno())
        readback = hashlib.sha256()
        done = 0
        with temp.open('rb') as stored:
            for chunk in iter(lambda:stored.read(BLOCK),b''):
                readback.update(chunk)
                done += len(chunk)
                progress('verify',done,size)
        if done!=size or readback.hexdigest()!=digest:
            raise ValueError('Stored package failed readback')
        temp.rename(verified)
        sync_directory(directory)
        sync_directory(volume)
        return dict(bytes=size, sha256=digest, staging_path=str(verified))
    except BaseException:
        # Only paths allocated by this invocation can be removed, including if
        # the final parent fsync failed after the rename.
        temp.unlink(missing_ok=True)
        verified.unlink(missing_ok=True)
        directory.rmdir()
        raise
