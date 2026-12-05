"""List NUL-terminated strings made only of characters the main font has (EXE charset at 0x80012924; the lookup stops at 256
codes) - the only text the game's renderer can draw. Usage: scan_font.py FILE [BASE_HEX] [MIN]"""
import struct, sys

EXE = 'work/disc/SLPM_862.30'


def charset(exe=EXE):
    d = open(exe, 'rb').read()
    o = 0x80012924 - 0x8000F800
    return {d[o + 2 * i:o + 2 * i + 2] for i in range(256)} - {b"\0\0"}


def scan(d, cs, minc=2):
    i, n = 0, len(d)
    while i < n - 1:
        j = i
        while j < n - 1 and d[j:j + 2] in cs:
            j += 2
        if j - i >= 2 * minc and j < n and d[j] == 0:
            yield i, d[i:j]
            i = j + 1
        else:
            i += 1 if j == i else (j - i)


if __name__ == '__main__':
    f = sys.argv[1]
    base = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0
    minc = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    cs = charset()
    for off, s in scan(open(f, 'rb').read(), cs, minc):
        print(f'{base + off:08x}\t{s.decode("cp932", "replace")}')
