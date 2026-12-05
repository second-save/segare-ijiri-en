"""Build the English Track 1: patch the EXE (ASCII text hook + strings) and the font texture, write the files
back into a copy of the original raw track (same sectors, EDC/ECC redone).
Usage: build.py [--marker] [OUT_BIN]   (default build/Segare Ijiri (English) (Track 1).bin)"""
import os, shutil, struct, sys
sys.path.insert(0, os.path.dirname(__file__))
import cdsector, lzw, pack, mips, asciifont
from disc import Disc, RAW

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(ROOT, 'rom', 'Segare Ijiri (Japan) (Track 1).bin')
OUT = os.path.join(ROOT, 'build', 'Segare Ijiri (English) (Track 1).bin')
EXE_NAME = 'SLPM_862.30'
EXE_BASE = 0x80010000 - 0x800   # file offset 0 = this address

CAVE = 0x80013FC4               # MIDI debug strings, dead once the debug printf below is gone
CAVE_END = 0x800143CC
LOOKUP, STOREIMAGE = 0x8002BF2C, 0x8001C364

GLYPH_ASM = """
# glyph(a0 = 2-byte text unit, a1 = 4x16 halfword buffer): fill a1 with the unit's 16x16 4bpp glyph.
# Shift-JIS unit: the game's own lookup + VRAM fetch. ASCII pair (first byte < 0x80): two 8x16 half glyphs
# from the ASCII bands at the top of the font texture (asciifont.py), merged side by side.
glyph:
    addiu $sp, $sp, -0x28
    sw $ra, 0x24($sp)
    sw $s0, 0x20($sp)
    sw $s1, 0x1c($sp)
    sw $s2, 0x18($sp)
    move $s0, $a0
    move $s1, $a1
    lbu $t0, 0($s0)
    nop
    sltiu $v0, $t0, 0x80
    bne $v0, $zero, ascii
    nop
    jal LOOKUP
    nop
    andi $a1, $v0, 15
    sll $a1, $a1, 2
    addiu $a1, $a1, 0x2c0
    srl $a2, $v0, 4
    sll $a2, $a2, 4
    addiu $v0, $zero, 16
    sw $v0, 0x10($sp)
    move $a0, $s1
    jal STOREIMAGE
    addiu $a3, $zero, 4
    b out
    nop
ascii:
    move $s2, $zero               # half: 0 = left byte, 1 = right byte
half:
    addu $t0, $s0, $s2
    lbu $t0, 0($t0)
    nop
    addiu $t0, $t0, -0x20
    bgez $t0, inrange
    nop
    move $t0, $zero               # control bytes (NUL padding) draw as space
inrange:
    andi $a1, $t0, 31
    sll $a1, $a1, 1
    addiu $a1, $a1, 0x2c0
    srl $a2, $t0, 5
    sll $a2, $a2, 4
    addiu $v0, $zero, 16
    sw $v0, 0x10($sp)
    lui $a0, %hi(HALFBUF)
    addiu $a0, $a0, %lo(HALFBUF)
    sll $v0, $s2, 6
    addu $a0, $a0, $v0
    jal STOREIMAGE
    addiu $a3, $zero, 2
    addiu $s2, $s2, 1
    slti $v0, $s2, 2
    bne $v0, $zero, half
    nop
    lui $t1, %hi(HALFBUF)
    addiu $t1, $t1, %lo(HALFBUF)
    move $t2, $s1
    addiu $t3, $zero, 16
merge:
    lw $t4, 0($t1)
    lw $t5, 0x40($t1)
    sw $t4, 0($t2)
    sw $t5, 4($t2)
    addiu $t1, $t1, 4
    addiu $t3, $t3, -1
    bne $t3, $zero, merge
    addiu $t2, $t2, 8
out:
    lw $ra, 0x24($sp)
    lw $s0, 0x20($sp)
    lw $s1, 0x1c($sp)
    lw $s2, 0x18($sp)
    jr $ra
    addiu $sp, $sp, 0x28
"""

# both glyph renderers: replace "lookup + StoreImage" with one call to glyph, then jump to their pixel loop
RENDERER_ASM = """
    lui $s0, 0x8019
    addiu $s0, $s0, 0x51a0
    sll $a0, $s1, 1
    move $a1, $s0
    jal GLYPH
    addu $a0, $s5, $a0
    j CONVERT
    nop
"""
RENDERERS = [(0x8002BFD0, 0x8002C01C), (0x8002C5C0, 0x8002C60C)]
DEBUG_PRINTF = 0x8002EA20    # jal printf in the MIDI debug printer -> nop


def exe_put(exe, addr, data):
    o = addr - EXE_BASE
    exe[o:o + len(data)] = data


def exe_get(exe, addr, n):
    o = addr - EXE_BASE
    return bytes(exe[o:o + n])


def patch_code(exe):
    syms = {'LOOKUP': LOOKUP, 'STOREIMAGE': STOREIMAGE}
    halfbuf = (CAVE_END - 0x80) & ~3
    syms['HALFBUF'] = halfbuf
    code, s = mips.assemble(GLYPH_ASM, CAVE, syms)
    assert CAVE + len(code) <= halfbuf, 'glyph code overflows the cave'
    exe_put(exe, CAVE, code + bytes(CAVE_END - CAVE - len(code)))
    exe_put(exe, DEBUG_PRINTF, bytes(4))
    for start, convert in RENDERERS:
        code, _ = mips.assemble(RENDERER_ASM, start, {'GLYPH': CAVE, 'CONVERT': convert})
        assert start + len(code) <= convert
        exe_put(exe, start, code)


def load_strings(path):
    """text/exe.tsv: addr, capacity, japanese, english (tab-separated, # comments)."""
    rows = []
    for line in open(path, encoding='utf-8'):
        if line.startswith('#') or not line.strip():
            continue
        p = line.rstrip('\n').split('\t')
        rows.append((int(p[0], 16), int(p[1]), p[2], p[3] if len(p) > 3 else ''))
    return rows


def encode_en(s):
    b = s.encode('ascii')
    if len(b) % 2:
        b += b' '   # the renderers draw strlen/2 cells
    return b


def patch_strings(exe, rows, marker=False):
    errors = []
    for i, (addr, cap, jp, en) in enumerate(rows):
        orig = exe_get(exe, addr, len(jp.encode('cp932')))
        if orig != jp.encode('cp932'):
            errors.append(f'{addr:08x}: original bytes differ'); continue
        if marker:
            en = f'{i:03d}' + '*' * max(0, len(orig) - 4)
            en = en[:len(orig)]
        if not en:
            continue
        b = encode_en(en)
        if len(b) + 1 > cap:
            errors.append(f'{addr:08x}: "{en}" is {len(b)} bytes, slot holds {cap - 1}'); continue
        exe_put(exe, addr, b + bytes(cap - len(b)))
    return errors


def patch_font(disc_files):
    d = disc_files['SGRTIMAZ.BIN']
    ents = pack.entries(d)
    blobs = [lzw.decode(d[a:b])[0] for a, b in ents]
    blobs[1] = asciifont.patch_texture(blobs[1])
    return rebuild_pack([lzw.encode(b) for b in blobs], len(d))


def rebuild_pack(comp, orig_len):
    n = len(comp)
    out = bytearray(4 * n)
    for i, c in enumerate(comp):
        struct.pack_into('<I', out, 4 * i, len(out))
        out += c + bytes(-len(c) % 4)
    return bytes(out)


def write_file(f, disc, name, data):
    lba, size, dlba, doff = disc.files[name]
    old_secs, new_secs = (size + 2047) // 2048, (len(data) + 2047) // 2048
    assert new_secs <= old_secs, f'{name} grew past its sectors ({len(data)} > {old_secs * 2048})'
    for i in range(new_secs):
        f.seek((lba + i) * RAW)
        s = bytearray(f.read(RAW))
        chunk = data[i * 2048:(i + 1) * 2048]
        s[24:24 + 2048] = chunk + bytes(2048 - len(chunk))
        f.seek((lba + i) * RAW)
        f.write(cdsector.finish(s, lba + i))
    if len(data) != size:  # directory record: size both-endian at +10
        f.seek(dlba * RAW)
        s = bytearray(f.read(RAW))
        o = 24 + doff + 10
        s[o:o + 8] = struct.pack('<I', len(data)) + struct.pack('>I', len(data))
        f.seek(dlba * RAW)
        f.write(cdsector.finish(s, dlba))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    marker = '--marker' in sys.argv
    out = args[0] if args else OUT
    os.makedirs(os.path.dirname(out), exist_ok=True)
    disc = Disc(ORIG)
    exe = bytearray(disc.read_file(EXE_NAME))
    patch_code(exe)
    errors = patch_strings(exe, load_strings(os.path.join(ROOT, 'text', 'exe.tsv')), marker)
    if errors:
        print('\n'.join(errors)); sys.exit(1)
    font = patch_font({'SGRTIMAZ.BIN': disc.read_file('SGRTIMAZ.BIN')})
    shutil.copyfile(ORIG, out)
    with open(out, 'r+b') as f:
        write_file(f, disc, EXE_NAME, bytes(exe))
        write_file(f, disc, 'SGRTIMAZ.BIN', font)
    print('built', out)


if __name__ == '__main__':
    main()
