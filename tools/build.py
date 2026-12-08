"""Build the English Track 1: patch the EXE (ASCII text hook + strings) and the font texture, write the files
back into a copy of the original raw track (same sectors, EDC/ECC redone).
Usage: build.py [--marker] [--no-gfx] [OUT_BIN]   (--no-gfx: skip the image redraws, for quick text tests)   (default build/Segare Ijiri (English) (Track 1).bin)"""
import glob, hashlib, json, os, shutil, struct, sys
sys.path.insert(0, os.path.dirname(__file__))
import cdsector, lzw, pack, mips, asciifont, gfx, doodle, uisheet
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

# Thin-font renderer (0x8002BC4C, help bars): at its per-character loop top, ASCII pairs go to ascii32.
hash_hook:
    lbu $v1, 0($s0)
    nop
    sltiu $v0, $v1, 0x80
    bne $v0, $zero, hash_ascii
    nop
    move $a2, $zero
    lbu $v0, 0($s1)
    j 0x8002BCA4
    nop
hash_ascii:
    move $a0, $s0
    move $a1, $s2
    andi $a2, $s5, 15
    sll $v0, $a2, 4
    or $a2, $a2, $v0
    move $t9, $zero
    jal ascii32
    addiu $a3, $s3, 16
    j 0x8002BDE0
    nop

# Plane renderer (0x8002C238, thin font drawn as one bit-plane into an existing image): same, but each
# output byte keeps its other planes.
plane_hook:
    lbu $v1, 0($s1)
    nop
    sltiu $v0, $v1, 0x80
    bne $v0, $zero, plane_ascii
    nop
    move $a2, $zero
    lbu $v0, 0($s2)
    j 0x8002C2C4
    nop
plane_ascii:
    addiu $v0, $zero, 3
    subu $v0, $v0, $s4
    addiu $a2, $zero, 1
    sllv $a2, $a2, $v0
    sll $v0, $a2, 4
    or $a2, $a2, $v0
    nor $t9, $zero, $a2
    andi $t9, $t9, 0xff
    move $a0, $s1
    move $a1, $s3
    jal ascii32
    addiu $a3, $s5, 16
    j 0x8002C420
    nop

# ascii32(a0 = ASCII pair, a1 = out, a2 = ink byte, a3 = line stride, t9 = keep mask): the thin fonts' cell is
# 32x32 4bpp (16 bytes x 32 lines); draw the pair's 16x16 glyph from glyph() at 2x, one byte (2 px) per
# source pixel: byte = (byte & keep) | (ink if the pixel is set).
ascii32:
    addiu $sp, $sp, -0x28
    sw $ra, 0x24($sp)
    sw $s0, 0x20($sp)
    sw $s1, 0x1c($sp)
    sw $s2, 0x18($sp)
    sw $s3, 0x14($sp)
    move $s0, $a1
    move $s1, $t9
    move $s2, $a2
    move $s3, $a3
    lui $a1, 0x8019
    jal glyph
    addiu $a1, $a1, 0x51a0
    lui $t0, 0x8019
    addiu $t0, $t0, 0x51a0
    addiu $t1, $zero, 16
a32_row:
    move $t2, $zero
a32_px:
    srl $v0, $t2, 1
    addu $v0, $t0, $v0
    lbu $v1, 0($v0)
    andi $v0, $t2, 1
    sll $v0, $v0, 2
    srlv $v1, $v1, $v0
    andi $v1, $v1, 15
    beq $v1, $zero, a32_put
    move $v0, $zero
    move $v0, $s2
a32_put:
    addu $t3, $s0, $t2
    lbu $v1, 0($t3)
    nop
    and $v1, $v1, $s1
    or $v1, $v1, $v0
    sb $v1, 0($t3)
    addu $t3, $t3, $s3
    lbu $v1, 0($t3)
    nop
    and $v1, $v1, $s1
    or $v1, $v1, $v0
    sb $v1, 0($t3)
    addiu $t2, $t2, 1
    slti $v1, $t2, 16
    bne $v1, $zero, a32_px
    nop
    addiu $t0, $t0, 8
    sll $v0, $s3, 1
    addu $s0, $s0, $v0
    addiu $t1, $t1, -1
    bne $t1, $zero, a32_row
    nop
    lw $ra, 0x24($sp)
    lw $s0, 0x20($sp)
    lw $s1, 0x1c($sp)
    lw $s2, 0x18($sp)
    lw $s3, 0x14($sp)
    jr $ra
    addiu $sp, $sp, 0x28
"""
HASH_LOOP_TOP = 0x8002BC9C   # "move a2, zero; lbu v0, (s1)" -> "j hash_hook; nop"
PLANE_LOOP_TOP = 0x8002C2BC  # "move a2, zero; lbu v0, (s2)" -> "j plane_hook; nop"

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

# News ticker renderer (0x800357AC, a0 = text, a1 = 256x32 4bpp buffer), rewritten in place: the original
# drew 16-px BIOS kanji (Krom2RawAdd) and full-width digits. Now every 2-byte unit (ASCII pair or Shift-JIS)
# goes through glyph(), ink -> colour 1. 0x0A = second line (+0x800), as before.
TICKER = 0x800357AC
TICKER_END = 0x800358E0
TICKER_ASM = """
    addiu $sp, $sp, -0x20
    sw $ra, 0x1c($sp)
    sw $s0, 0x18($sp)
    sw $s1, 0x14($sp)
    sw $s2, 0x10($sp)
    sw $s3, 0x0c($sp)
    move $s1, $a0
    move $s2, $a1
    move $s3, $a1
    addiu $v1, $zero, 0x3ff
    addiu $v0, $a1, 0xffc
clear:
    sw $zero, 0($v0)
    addiu $v1, $v1, -1
    bgez $v1, clear
    addiu $v0, $v0, -4
next:
    lbu $a0, 0($s1)
    addiu $v0, $zero, 10
    beq $a0, $zero, done
    nop
    bne $a0, $v0, chr
    nop
    addiu $s2, $s3, 0x800
    b next
    addiu $s1, $s1, 1
chr:
    lui $s0, 0x8019
    addiu $s0, $s0, 0x51a0
    move $a0, $s1
    jal GLYPH
    move $a1, $s0
    lbu $v0, 1($s1)
    addiu $s1, $s1, 1
    sltiu $v0, $v0, 0x20
    bne $v0, $zero, copy
    nop
    addiu $s1, $s1, 1
copy:
    move $t1, $s2
    addiu $t2, $zero, 128
cbyte:
    lbu $t4, 0($s0)
    addiu $s0, $s0, 1
    andi $t5, $t4, 0xf0
    sltu $t5, $zero, $t5
    sll $t5, $t5, 4
    andi $t4, $t4, 0x0f
    sltu $t4, $zero, $t4
    or $t4, $t4, $t5
    sb $t4, 0($t1)
    addiu $t2, $t2, -1
    andi $v0, $t2, 7
    bne $v0, $zero, cbyte
    addiu $t1, $t1, 1
    bne $t2, $zero, cbyte
    addiu $t1, $t1, 0x78
    b next
    addiu $s2, $s2, 8
done:
    lw $ra, 0x1c($sp)
    lw $s0, 0x18($sp)
    lw $s1, 0x14($sp)
    lw $s2, 0x10($sp)
    lw $s3, 0x0c($sp)
    jr $ra
    addiu $sp, $sp, 0x20
"""
DEBUG_PRINTF = 0x8002EA20    # jal printf in the MIDI debug printer -> nop


# Debug/error printf formats no code points at (sound library errors, debug dumps): free space for text.
DEAD_STRINGS = [(0x80013E34, 0x80013E5C), (0x80013E60, 0x80013E90), (0x80014764, 0x8001476C), (0x800147C8, 0x800147D0),
                (0x80014800, 0x8001480C), (0x80014838, 0x80014840), (0x80016370, 0x80016378)]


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
    glyph_code, s = mips.assemble(GLYPH_ASM, CAVE, syms)
    assert CAVE + len(glyph_code) <= halfbuf, 'glyph code overflows the cave'
    exe_put(exe, CAVE, glyph_code + bytes(CAVE_END - CAVE - len(glyph_code)))
    exe_put(exe, DEBUG_PRINTF, bytes(4))
    assert exe_get(exe, HASH_LOOP_TOP, 8) == bytes.fromhex('2130000000002292')
    exe_put(exe, HASH_LOOP_TOP, mips.assemble('j HOOK\nnop', HASH_LOOP_TOP, {'HOOK': s['hash_hook']})[0])
    assert exe_get(exe, PLANE_LOOP_TOP, 8) == bytes.fromhex('2130000000004292')
    exe_put(exe, PLANE_LOOP_TOP, mips.assemble('j HOOK\nnop', PLANE_LOOP_TOP, {'HOOK': s['plane_hook']})[0])
    for start, convert in RENDERERS:
        code, _ = mips.assemble(RENDERER_ASM, start, {'GLYPH': CAVE, 'CONVERT': convert})
        assert start + len(code) <= convert
        exe_put(exe, start, code)
    assert exe_get(exe, TICKER, 4) == bytes.fromhex('d8ffbd27')
    code, _ = mips.assemble(TICKER_ASM, TICKER, {'GLYPH': CAVE})
    assert TICKER + len(code) <= TICKER_END
    exe_put(exe, TICKER, code + bytes(TICKER_END - TICKER - len(code)))
    return [(CAVE + len(glyph_code) + 3) & ~3, halfbuf]   # free pool for moved strings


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
    """English text -> bytes. ASCII letters pair up into 16-px cells; a Shift-JIS symbol (○, ♥=鳩...) must
    start a cell, so a space goes before it when needed. {xx} = control byte (01 = new line); each line is
    padded to an even length, since the renderers draw strlen/2 cells."""
    out, seg = bytearray(), bytearray()

    def flush():
        if len(seg) % 2:
            seg.append(0x20)
        out.extend(seg); seg.clear()
    i = 0
    while i < len(s):
        c = s[i]
        if c == '{' and s[i + 3:i + 4] == '}':
            flush(); out.append(int(s[i + 1:i + 3], 16)); i += 4; continue
        if ord(c) < 0x80:
            seg.append(ord(c))
        else:
            if len(seg) % 2:
                seg.append(0x20)
            seg.extend(c.encode('cp932'))
        i += 1
    flush()
    return bytes(out)


def decode_jp(s):
    """TSV Japanese column -> original bytes ({xx} = control byte)."""
    out, i = bytearray(), 0
    while i < len(s):
        if s[i] == '{' and s[i + 3:i + 4] == '}':
            out.append(int(s[i + 1:i + 3], 16)); i += 4
        else:
            out.extend(s[i].encode('cp932')); i += 1
    return bytes(out)


def find_refs(exe, addr):
    """Places that point at addr: aligned pointer words, and lui/addiu (or ori) pairs within 16 instructions.
    Returns [('ptr', off)] / [('pair', lui_off, lo_off)] as EXE file offsets."""
    refs = []
    word = struct.pack('<I', addr)
    i = exe.find(word)
    while i >= 0:
        if i % 4 == 0:
            refs.append(('ptr', i))
        i = exe.find(word, i + 1)
    hi = ((addr + 0x8000) >> 16) & 0xFFFF
    lo = addr & 0xFFFF
    for o in range(0x800, len(exe) - 4, 4):
        w = struct.unpack_from('<I', exe, o)[0]
        if w >> 26 != 15 or w & 0xFFFF != hi:
            continue
        rt = (w >> 16) & 31
        for k in range(1, 17):
            w2 = struct.unpack_from('<I', exe, o + 4 * k)[0]
            op = w2 >> 26
            if op in (9, 13) and (w2 >> 21) & 31 == rt and w2 & 0xFFFF == lo:
                refs.append(('pair', o, o + 4 * k)); break
            if op in (9, 13, 15, 0x23, 0x21, 0x25) and (w2 >> 16) & 31 == rt and op != 0x2b:
                break  # rt overwritten first
    return refs


def relocate(exe, old, new):
    refs = find_refs(exe, old)
    assert refs, f'no reference to {old:08x}: cannot move it'
    for r in refs:
        if r[0] == 'ptr':
            struct.pack_into('<I', exe, r[1], new)
        else:
            _, lo_off, lo2 = r
            w = struct.unpack_from('<I', exe, lo_off)[0]
            struct.pack_into('<I', exe, lo_off, (w & 0xFFFF0000) | ((new + 0x8000) >> 16 & 0xFFFF))
            w2 = struct.unpack_from('<I', exe, lo2)[0]
            struct.pack_into('<I', exe, lo2, (w2 & 0xFFFF0000) | (new & 0xFFFF))
    return len(refs)


def patch_strings(exe, rows, pool, marker=False):
    """Write each string in its slot. One that outgrows its slot moves (references rewritten) into free
    space: the unused tail of other slots, the old slots of moved strings, then the code cave pool
    ([next_free, end])."""
    errors, gaps, movers = [], [], []
    for i, (addr, cap, jp, en) in enumerate(rows):
        jb = decode_jp(jp)
        orig = exe_get(exe, addr, len(jb))
        if orig != jb:
            errors.append(f'{addr:08x}: original bytes differ'); continue
        if marker:
            en = f'{i:03d}' + '*' * max(0, len(orig) - 4)
            en = en[:len(orig)]
        if not en:
            continue
        b = encode_en(en)
        if len(b) + 1 > cap:
            movers.append((addr, cap, en, b)); continue
        exe_put(exe, addr, b + bytes(cap - len(b)))
        gaps.append([addr + len(b) + 1, addr + cap])
    for addr, cap, en, b in sorted(movers, key=lambda m: -len(m[3])):
        need = len(b) + 1
        fit = [g for g in gaps if g[1] - g[0] >= need]
        if fit:
            g = min(fit, key=lambda g: g[1] - g[0])
            new = g[0]; g[0] += need
        else:
            need = (need + 3) & ~3
            if pool[0] + need > pool[1]:
                errors.append(f'{addr:08x}: "{en}" is {len(b)} bytes, slot holds {cap - 1}, no free space'); continue
            new = pool[0]; pool[0] += need
        relocate(exe, addr, new)
        exe_put(exe, addr, bytes(cap))
        exe_put(exe, new, b + b'\0')
        gaps.append([addr, addr + cap])
    gaps += [list(g) for g in DEAD_STRINGS]
    pool.append(sum(g[1] - g[0] for g in gaps))
    pool.append(gaps)
    return errors


def patch_font(disc_files):
    d = disc_files['SGRTIMAZ.BIN']
    ents = pack.entries(d)
    blobs = [lzw.decode(d[a:b])[0] for a, b in ents]
    blobs[1] = asciifont.patch_texture(blobs[1])
    blobs[7] = asciifont.patch_ui_sheet(blobs[7])
    blobs = uisheet.apply(blobs)  # small labels: text/gfx/UI.tsv
    return rebuild_pack([lzw.encode(b) for b in blobs], len(d))


def rebuild_pack(comp, orig_len):
    n = len(comp)
    out = bytearray(4 * n)
    for i, c in enumerate(comp):
        struct.pack_into('<I', out, 4 * i, len(out))
        out += c + bytes(-len(c) % 4)
    return bytes(out)


DATA_END = 280881      # first sector after the last data file; then the 150-sector postgap, then CD-DA
TRACK1_END = 281031
POSTGAP = 150


class Writer:
    """Writes files into a copy of track 1 in place; a file that outgrows its sectors moves to the end of the
    data area (the game opens files by name, CdSearchFile), and the CD-DA file records follow the shift."""

    def __init__(self, f, disc):
        self.f, self.disc, self.free = f, disc, DATA_END

    def _sector(self, lba, chunk, sub):
        s = bytearray(RAW)
        s[0:12] = b'\x00' + b'\xff' * 10 + b'\x00'
        s[15] = 2
        s[16:24] = sub
        s[24:24 + 2048] = chunk + bytes(2048 - len(chunk))
        self.f.seek(lba * RAW)
        self.f.write(cdsector.finish(s, lba))

    def write(self, name, data):
        lba, size, dlba, doff = self.disc.files[name]
        old_secs, new_secs = (size + 2047) // 2048, (len(data) + 2047) // 2048
        if new_secs > old_secs:
            mid, last = self.disc.raw(lba)[16:24], self.disc.raw(lba + old_secs - 1)[16:24]
            lba = self.free
            self.free += new_secs
            for i in range(new_secs):
                self._sector(lba + i, data[i * 2048:(i + 1) * 2048], last if i == new_secs - 1 else mid)
        else:
            for i in range(new_secs):
                self.f.seek((lba + i) * RAW)
                s = bytearray(self.f.read(RAW))
                chunk = data[i * 2048:(i + 1) * 2048]
                s[24:24 + 2048] = chunk + bytes(2048 - len(chunk))
                self.f.seek((lba + i) * RAW)
                self.f.write(cdsector.finish(s, lba + i))
        self._record(dlba, doff, lba, len(data))

    def _record(self, dlba, doff, lba, size):
        self.f.seek(dlba * RAW)
        s = bytearray(self.f.read(RAW))
        o = 24 + doff
        s[o + 2:o + 10] = struct.pack('<I', lba) + struct.pack('>I', lba)
        s[o + 10:o + 18] = struct.pack('<I', size) + struct.pack('>I', size)
        self.f.seek(dlba * RAW)
        self.f.write(cdsector.finish(s, dlba))

    def finish(self):
        """Close the track: postgap after the data, shift the CD-DA records, fix the volume size."""
        end = max(TRACK1_END, self.free + POSTGAP)
        shift = end - TRACK1_END
        for lba in range(self.free, end):
            self._sector(lba, b'', bytes(8))
        self.f.truncate(end * RAW)
        for name, (lba, size, dlba, doff) in self.disc.files.items():
            if lba >= TRACK1_END and shift:
                self._record(dlba, doff, lba + shift, size)
        self.f.seek(16 * RAW)
        s = bytearray(self.f.read(RAW))
        vol = struct.unpack_from('<I', s, 24 + 80)[0] + shift
        s[24 + 80:24 + 88] = struct.pack('<I', vol) + struct.pack('>I', vol)
        self.f.seek(16 * RAW)
        self.f.write(cdsector.finish(s, 16))
        return shift


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    marker = '--marker' in sys.argv
    out = args[0] if args else OUT
    os.makedirs(os.path.dirname(out), exist_ok=True)
    disc = Disc(ORIG)
    exe = bytearray(disc.read_file(EXE_NAME))
    pool = patch_code(exe)
    errors = patch_strings(exe, load_strings(os.path.join(ROOT, 'text', 'exe.tsv')), pool, marker)
    print(f'free: cave {pool[1] - pool[0]} bytes, slot gaps {pool[2]} bytes')
    if not marker:
        import script_codec
        low = [g for g in pool[3] if g[1] <= 0x80020000] + [[pool[0], pool[1]]]
        serr, sstats = script_codec.apply(exe, encode_en, low)
        print(f"script: {sstats['translated']} strings, {sstats['tails']} overflow tails, {sstats['free']} bytes free, "
              f"{sstats['low_free']} low bytes free")
        errors += serr
    if '--no-gfx' not in sys.argv:
        errors += doodle.exe_patch(exe)
    if errors:
        print('\n'.join(errors)); sys.exit(1)
    font = patch_font({'SGRTIMAZ.BIN': disc.read_file('SGRTIMAZ.BIN')})
    shutil.copyfile(ORIG, out)
    packs = {} if '--no-gfx' in sys.argv else patch_graphics(disc)
    bdm, errs = patch_bdm(disc)
    if errs:
        print('\n'.join(errs)); sys.exit(1)
    packs.update(bdm)
    with open(out, 'r+b') as f:
        w = Writer(f, disc)
        w.write(EXE_NAME, bytes(exe))
        w.write('SGRTIMAZ.BIN', font)
        for name, data in packs.items():
            w.write(name, data)
        shift = w.finish()
    print(f'graphics: {len(packs)} packs; track 1 grew {shift} sectors')
    if '--no-fmv' not in sys.argv:
        import fmv  # frames come from `fmv.py render` (work/fmv/out); jPSXdec patches them in place
        fmv.apply(out)
    print('built', out)


FULLWIDTH_BDM = ('BAL', 'INBE')  # these overlays draw their own way: give them full-width Shift-JIS


def patch_bdm(disc):
    """text/bdm.tsv -> {disc file: patched overlay}, errors."""
    rows = {}
    for line in open(os.path.join(ROOT, 'text', 'bdm.tsv'), encoding='utf-8'):
        p = line.rstrip('\n').split('\t')
        if line.startswith('#') or len(p) < 5 or not p[4]:
            continue
        rows.setdefault(p[0], []).append(p)
    out, errs = {}, []
    for f, rs in rows.items():
        name = f'BDGAME/{f}.BDM'
        d = bytearray(disc.read_file(name))
        for _, off, cap, jp, en in rs:
            o, cap = int(off, 16), int(cap)
            if d[o:o + len(decode_jp(jp))] != decode_jp(jp):
                errs.append(f'{name} {off}: original bytes differ'); continue
            b = en.encode('cp932') if f in FULLWIDTH_BDM else encode_en(en)
            if len(b) + 1 > cap:
                errs.append(f'{name} {off}: "{en}" is {len(b)} bytes, slot holds {cap - 1}'); continue
            d[o:o + cap] = b + bytes(cap - len(b))
        out[name] = bytes(d)
    return out, errs


GFX_VERSION = b''.join(open(os.path.join(ROOT, 'tools', f), 'rb').read() for f in ('gfx.py', 'doodle.py'))  # cache is void when a generator changes


def patch_graphics(disc):
    """Redraw every image named in text/gfx/<DIR>.tsv -> {disc file: new pack bytes}."""
    out, errors = {}, []
    for tsv in sorted(glob.glob(os.path.join(ROOT, 'text', 'gfx', '*.tsv'))):
        d = os.path.splitext(os.path.basename(tsv))[0]
        if d in ('EXE', 'UI'):  # EXE: doodle.exe_patch; UI: SGRTIMAZ labels, uisheet.apply in patch_font
            continue
        by_pack = {}
        for image in gfx.load_spec(d):
            p, _, n = image.partition('/')
            by_pack.setdefault(p, []).append(image)
        for p, images in sorted(by_pack.items()):
            name = f'{d}/{p}'
            src = disc.read_file(name)
            whole = p.endswith('.TAZ') or p.startswith('TOD') and p.endswith('.AZ')  # one LZW stream, not a pack
            comp = [src] if whole else [src[a:b] for a, b in pack.entries(src)]
            changed = False
            for image in images:
                i = int(image.partition('/')[2])
                rows = [r for r in gfx.load_spec(d)[image] if r['en']]
                if not rows:
                    continue
                key = hashlib.sha1(comp[i] + json.dumps([{k: v for k, v in r.items() if k != 'line'} for r in rows],
                                                        sort_keys=True).encode() + GFX_VERSION).hexdigest()
                cpath = os.path.join(ROOT, 'work', 'cache', 'gfx', key)
                if os.path.exists(cpath):
                    comp[i] = open(cpath, 'rb').read(); changed = True
                    continue
                b, used = lzw.decode(comp[i])
                nb, probs = (doodle if doodle.is_doodle(b) else gfx).apply(d, image, b)
                errors += [f'{d}/{image}: {x}' for x in probs]
                if nb is not None:
                    comp[i] = lzw.encode(nb); changed = True
                    os.makedirs(os.path.dirname(cpath), exist_ok=True)
                    open(cpath, 'wb').write(comp[i])
            if changed:
                out[name] = comp[0] if whole else rebuild_pack(comp, len(src))
    for e in errors:
        print('gfx warning:', e)
    return out


if __name__ == '__main__':
    main()
