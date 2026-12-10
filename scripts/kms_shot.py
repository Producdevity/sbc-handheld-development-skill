#!/usr/bin/env python3
"""Write the DRM scan-out buffer to a raw file. Run as root: kms_shot.py OUT.raw
Prints width, height, pitch and bits per pixel. Linear RGB buffers only."""
import ctypes
import fcntl
import mmap
import os
import struct
import sys

def request(number, size):
    return 3 << 30 | size << 16 | ord('d') << 8 | number

def call(fd, number, layout, *values):
    data = bytearray(struct.pack(layout, *values))
    fcntl.ioctl(fd, request(number, len(data)), data)
    return struct.unpack(layout, data)

fd = os.open('/dev/dri/card0', os.O_RDWR | os.O_CLOEXEC)
try:
    # An open with no other master becomes the master and would lock the next game out.
    fcntl.ioctl(fd, ord('d') << 8 | 0x1f)
except OSError:
    pass

counts = call(fd, 0xA0, '=4Q8I', *[0] * 12)
ids = (ctypes.c_uint32 * counts[5])()
call(fd, 0xA0, '=4Q8I', 0, ctypes.addressof(ids), 0, 0, 0, counts[5], 0, 0, 0, 0, 0, 0)
frame = 0
for crtc in ids:
    frame = frame or call(fd, 0xA1, '=Q7I68s', 0, 0, crtc, 0, 0, 0, 0, 0, b'')[3]
if not frame:
    sys.exit('no active frame')
_, width, height, pitch, bits, _, handle = call(fd, 0xAD, '=7I', frame, 0, 0, 0, 0, 0, 0)
if not handle:
    sys.exit('no buffer handle (not root?)')
try:
    offset = call(fd, 0xB3, '=IIQ', handle, 0, 0)[2]
    with mmap.mmap(fd, pitch * height, mmap.MAP_SHARED, mmap.PROT_READ, offset=offset) as view:
        pixels = view[:]
finally:
    call(fd, 0x09, '=II', handle, 0)
    os.close(fd)
with open(sys.argv[1], 'wb') as out:
    out.write(pixels)
print(width, height, pitch, bits)
