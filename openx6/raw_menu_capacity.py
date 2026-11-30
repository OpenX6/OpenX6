"""Check the factory array ABI used by the appended RAW menu."""
import struct
from .common import require


def verify(gui, menu):
    require(gui[:5] == b'\x7fELF\x02', 'RAW menu requires ELF64')
    phoff = struct.unpack_from('<Q', gui, 32)[0]
    entsize, count = struct.unpack_from('<HH', gui, 54)
    loads = [struct.unpack_from('<II6Q', gui, phoff+i*entsize) for i in range(count)]

    def read(address, length):
        for kind, flags, off, va, pa, size, memsize, align in loads:
            if kind == 1 and va <= address and address+length <= va+size:
                return gui[off+address-va:off+address-va+length]
        require(False, 'RAW array ABI address outside image')

    needed = menu['max_resolution_options']
    require(type(needed) is int and needed >= 6, 'RAW resolution count missing')
    result = {}
    for name, width, setter in [('int_list', 4, 'set_option_int'), ('str_list', 8, 'set_option_str')]:
        cls = menu['symbols'][name]
        object_size = struct.unpack('<I', read(cls+0x20, 4))[0]
        cap_func = struct.unpack('<Q', read(cls+0x58, 8))[0]
        instructions = struct.unpack('<III', read(cap_func, 12))
        require(instructions[0] == 0xd503245f and instructions[2] == 0xd65f03c0,
                'Unexpected native RAW array capacity function')
        mov = instructions[1]
        require(mov & ~0x1fffe0 == 0x52800000, 'Unexpected RAW array capacity encoding')
        capacity = (mov >> 5) & 0xffff
        require(capacity >= needed, 'RAW menu exceeds native array capacity')
        require(object_size >= 0x28+capacity*width, 'RAW array allocation too small')
        require(struct.unpack('<Q', read(cls+0x68, 8))[0] == menu['symbols'][setter],
                'RAW array setter does not match its native class')
        result[name] = capacity
    return result
