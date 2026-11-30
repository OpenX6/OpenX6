"""Check the paired writer's per-record receipts in physical write order."""
from array import array

PAGE = 512

class Journal:
    def __init__(self):
        self.pages = {}
        self.total = self.count = 0
        self.low = self.high = None
        self.flushed = None
        self.input_observations = {}
        self.max_write_ns = 0

    def add(self, line):
        if line.startswith(b'in,'):
            fields = line.rstrip().split(b',')
            if len(fields) == 7 and fields[1].isdigit() and fields[2] in (
                    b'ok', b'sparefull', b'fd', b'late', b'copylate', b'readlate'):
                reason = fields[2].decode('ascii')
                self.input_observations[reason] = self.input_observations.get(reason, 0) + 1
            return
        if line.startswith(b'disk,'):
            _, request, pos, size, started, finished = line.rstrip().split(b',')
            req, offset, length = int(request), int(pos), int(size)
            if (self.flushed is not None or req < 0 or req > 0xffffffff
                    or offset != self.total or length <= 0 or length % 4096
                    or int(finished) < int(started)):
                raise ValueError('Invalid RAW disk record')
            page, slot = divmod(req, PAGE)
            if page not in self.pages:
                self.pages[page] = array('Q',[0])*PAGE, array('I',[0])*PAGE
            offsets, lengths = self.pages[page]
            if lengths[slot]:
                raise ValueError('Duplicate written RAW request')
            offsets[slot], lengths[slot] = offset, length
            self.count += 1
            self.total += length
            self.max_write_ns = max(self.max_write_ns, int(finished) - int(started))
            self.low = req if self.low is None else min(self.low, req)
            self.high = req if self.high is None else max(self.high, req)
        elif line.startswith(b'flushed,'):
            _, count, size, time_ns = line.rstrip().split(b',')
            if self.flushed is not None or int(time_ns)<=0:
                raise ValueError('Invalid RAW flush receipt')
            self.flushed = int(count), int(size)

    def validate(self, size, first, last, received):
        if (self.flushed != (self.count, self.total) or self.total != size
                or not 0 < self.count <= received <= last-first+1
                or not first <= self.low <= self.high <= last):
            raise ValueError('RAW disk records disagree with window, flush or file')

    def rows(self):
        for page in sorted(self.pages):
            positions, lengths = self.pages[page]
            for slot, length in enumerate(lengths):
                if length:
                    yield page*PAGE+slot, positions[slot], length

def read_journal(path):
    result = Journal()
    with path.open('rb') as f:
        for line in f:
            if line.startswith((b'disk,', b'flushed,', b'in,')):
                if not line.endswith(b'\n'):
                    if line.startswith(b'in,'):
                        continue
                    raise ValueError('Partial RAW writer receipt')
                result.add(line)
    return result

class FollowingJournal:
    """Follow the actual writer in the background; finalization needs only its tail."""
    def __init__(self, path):
        import threading
        self.path = path
        self.done = threading.Event()
        self.ledger = Journal()
        self.error = None
        self.reader = threading.Thread(target=self.follow, daemon=True)

    def __enter__(self):
        self.reader.start()
        return self

    def __exit__(self, *args):
        self.done.set()

    def follow(self):
        try:
            while not self.path.exists():
                if self.done.wait(.1) and not self.path.exists():
                    raise ValueError('Missing RAW writer journal')
            with self.path.open('rb') as source:
                pending = b''
                while True:
                    ended = self.done.is_set()
                    block = source.read(128*1024)
                    if block:
                        lines = (pending+block).split(b'\n')
                        pending = lines.pop()
                        if len(pending)>65536:
                            raise ValueError('Unterminated writer log entry')
                        for line in lines:
                            if line.startswith((b'disk,', b'flushed,', b'in,')):
                                self.ledger.add(line)
                    elif ended:
                        if pending:
                            raise ValueError('Partial final writer log entry')
                        return
                    else:
                        self.done.wait(.25)
        except Exception as exc:
            self.error = exc

    def finish(self):
        self.done.set()
        self.reader.join(3)
        if self.reader.is_alive():
            raise TimeoutError('Writer journal could not be confirmed')
        if self.error is not None:
            raise self.error
        return self.ledger
