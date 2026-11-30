"""Package inspection for the explicit installation assistant.

This is independent of the build-result/Holder/version policy. It deliberately
has no automatic deployment entry: the camera handoff adapter must supply the
normal updater transaction, including an unambiguous handoff receipt.
"""
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import stat
import struct


@dataclass(frozen=True)
class Package:
    path: Path
    size: int
    sha256: str
    device: int
    inode: int
    mtime_ns: int


def inspect(path, progress=lambda done,total: None):
    """Check transportable plaintext MWFI, not authorship or release policy.

    The camera's native integrity/model checks remain authoritative. We do not
    require OpenX6 metadata, a target version, a particular name or a Holder.
    """
    path=Path(path).absolute()
    flags=os.O_RDONLY | getattr(os,'O_NOFOLLOW',0) | getattr(os,'O_NONBLOCK',0)
    if path.is_symlink():raise ValueError('Select a regular firmware file')
    fd=os.open(path,flags)
    with os.fdopen(fd,'rb') as f:
        before=os.fstat(f.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size < 104:
            raise ValueError('Incomplete firmware header')
        header=f.read(104)
        if header[:4]!=b'MWFI' or struct.unpack_from('<I',header,96)[0]!=0:
            raise ValueError('Select a plaintext MWFI firmware package')
        digest=hashlib.sha256(header);done=len(header);progress(done,before.st_size)
        for block in iter(lambda:f.read(4<<20),b''):
            digest.update(block);done+=len(block);progress(done,before.st_size)
        after=os.fstat(f.fileno());live=os.stat(path,follow_symlinks=False)
        same=lambda a,b:(a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns)==(b.st_dev,b.st_ino,b.st_size,b.st_mtime_ns)
        if not same(before,after) or not same(after,live) or done!=before.st_size:
            raise ValueError('Firmware changed while reading')
        return Package(path,done,digest.hexdigest(),after.st_dev,after.st_ino,after.st_mtime_ns)


class PreparationRejected(RuntimeError):
    """The worker confirmed rejection before any native handoff event."""


class HandoffUncertain(RuntimeError):
    """Never automatically retry or terminate an updater after dispatch."""


def install(package, camera, progress=lambda text:None):
    """Transport-neutral transaction; adapter is responsible for camera effects.

    The adapter must use the current assistant worker, not a request to the old
    SD coordinator. It must retain its session lock and identity across calls.
    This function is also used by offline fault-injection tests.
    """
    sent=False
    acquired=False
    failed=False
    receipt=None
    try:
        camera.acquire()
        acquired=True
        identity=camera.identity()
        camera.require_idle()
        progress('Transferring firmware')
        receipt=camera.copy_verified(package)
        if receipt['bytes']!=package.size or receipt['sha256']!=package.sha256:
            raise ValueError('Camera copy differs from the selected package')
        if camera.identity()!=identity:raise RuntimeError('Camera changed')
        camera.require_idle()
        progress('Preparing native updater')
        camera.prepare(receipt)
        # Commit intent before the first command which can start an upgrade.
        # A network timeout is not evidence that the command failed to arrive.
        sent=True
        camera.record_handoff_intent(receipt)
        camera.dispatch(receipt)
        if not camera.confirm_handoff(receipt):raise HandoffUncertain('Check the camera before retrying')
        return 'HANDED_OFF'
    except Exception as exc:
        failed=True
        if sent:raise HandoffUncertain('Installation handoff may have started; do not retry automatically') from exc
        raise
    finally:
        # Adapter cleanup before handoff restores the old idle state. After
        # handoff it must only release the desktop connection, never cancel OTA.
        if acquired:
            try:
                camera.release(rollback=not sent)
            except Exception as exc:
                # Do not mask the original outcome or release a transaction we
                # never acquired. A cleanup error is never permission to retry.
                if not failed:
                    if sent:
                        raise HandoffUncertain('Updater handed off; connection cleanup failed, check the camera') from exc
                    raise
