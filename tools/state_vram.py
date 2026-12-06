"""Pull GPU VRAM (1024x512 16-bit) and main RAM (first 2 MB) out of a PCSX-Redux savestate (protobuf).
Usage: state_vram.py STATE OUT_PREFIX [PNG]  -> OUT_PREFIX.vram.bin, OUT_PREFIX.ram.bin (+ 16-bit view PNG)"""
import sys
d = open(sys.argv[1], 'rb').read()
ram = d.find(b'\x0a\x80\x80\x80\x04')            # field 1, 8 MB: RAM buffer
vram, hdr = d.rfind(b'\x1a\x80\x80\x40'), 4     # field 3, 1 MB: the GPU's VRAM (last one in the file)
if vram < 0:                                     # native builds (state v5): field 3 is 2 MB, VRAM first
    vram, hdr = d.rfind(b'\x1a\x80\x80\x80\x01'), 5
assert ram >= 0 and vram >= 0
open(sys.argv[2] + '.ram.bin', 'wb').write(d[ram + 5:ram + 5 + (2 << 20)])
v = d[vram + hdr:vram + hdr + (1 << 20)]
open(sys.argv[2] + '.vram.bin', 'wb').write(v)
if len(sys.argv) > 3:
    from PIL import Image
    im = Image.frombytes('RGB', (1024, 512), bytes(
        b for i in range(0, len(v), 2) for c in [v[i] | v[i + 1] << 8]
        for b in ((c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3)))
    im.save(sys.argv[3])
