"""Run the patched scene-text decoder (MIPS, from the built EXE) on every script string and compare with
script_codec.emulate: check_decoder.py [EXE] (default: the EXE inside the built disc). Exit 1 on a mismatch.
A tiny interpreter for the instructions the decoder uses (capstone decodes them)."""
import os, struct, sys
sys.path.insert(0, os.path.dirname(__file__))
import capstone
import script_codec as sc, extract_script as xs, build

R = {n: i for i, n in enumerate('zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split())}


def run(mem, ram, f, ptr_src, ptr_dst):
    """Call decoder(a0=&src, a1=&dst) once; memory = EXE image + a small RAM dict for the two pointers/out."""
    def rd(a, n):
        if a in ram or a + n - 1 in ram:
            return bytes(ram.get(a + i, 0) for i in range(n))
        return bytes(mem[a - sc.FILE0:a - sc.FILE0 + n])

    def wr(a, b):
        for i, x in enumerate(b):
            ram[a + i] = x
    r = [0] * 32
    r[R['a0']], r[R['a1']], r[R['ra']] = ptr_src, ptr_dst, 0xDEAD0000
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 + capstone.CS_MODE_LITTLE_ENDIAN)
    pc, delay = sc.DECODER, None
    for _ in range(2000):
        word = mem[pc - sc.FILE0:pc - sc.FILE0 + 4]
        ins = next(md.disasm(bytes(word), pc))
        ops = [o.strip().lstrip('$') for o in ins.op_str.split(',')] if ins.op_str else []
        m, npc, target = ins.mnemonic, pc + 4, None
        g = lambda o: r[R[o]] & 0xFFFFFFFF
        imm = lambda o: int(o, 0)

        def mem_op(o):
            off, base = o.split('(')
            return (int(off or '0', 0) + g(base.rstrip(')').lstrip('$'))) & 0xFFFFFFFF
        if m in ('addiu', 'addi'):
            r[R[ops[0]]] = (g(ops[1]) + imm(ops[2])) & 0xFFFFFFFF
        elif m == 'addu':
            r[R[ops[0]]] = (g(ops[1]) + g(ops[2])) & 0xFFFFFFFF
        elif m == 'or':
            r[R[ops[0]]] = g(ops[1]) | g(ops[2])
        elif m == 'andi':
            r[R[ops[0]]] = g(ops[1]) & imm(ops[2])
        elif m == 'sll':
            r[R[ops[0]]] = (g(ops[1]) << imm(ops[2])) & 0xFFFFFFFF
        elif m == 'lui':
            r[R[ops[0]]] = (imm(ops[1]) << 16) & 0xFFFFFFFF
        elif m == 'move':
            r[R[ops[0]]] = g(ops[1])
        elif m == 'nop':
            pass
        elif m == 'lbu':
            r[R[ops[0]]] = rd(mem_op(ops[1]), 1)[0]
        elif m == 'lhu':
            r[R[ops[0]]] = struct.unpack('<H', rd(mem_op(ops[1]), 2))[0]
        elif m == 'lw':
            r[R[ops[0]]] = struct.unpack('<I', rd(mem_op(ops[1]), 4))[0]
        elif m == 'sb':
            wr(mem_op(ops[1]), bytes([g(ops[0]) & 0xFF]))
        elif m == 'sw':
            wr(mem_op(ops[1]), struct.pack('<I', g(ops[0])))
        elif m in ('beq', 'bne'):
            if (g(ops[0]) == g(ops[1])) == (m == 'beq'):
                target = imm(ops[2])
        elif m in ('beqz', 'bnez'):
            if (g(ops[0]) == 0) == (m == 'beqz'):
                target = imm(ops[1])
        elif m in ('b', 'j'):
            target = imm(ops[0])
        elif m == 'jr':
            target = g(ops[0])
        else:
            raise SystemExit(f'{pc:08x}: unhandled {m} {ins.op_str}')
        r[0] = 0
        if delay is not None:
            pc, delay = delay, None
        else:
            pc = npc
            if target is not None:
                delay = target  # the next instruction (delay slot) runs first
        if pc == 0xDEAD0000:
            return
    raise RuntimeError('decoder did not return')


def decode_string(exe, addr):
    SRC, DST, OUT = 0x1F800000, 0x1F800004, 0x1F800100
    ram = {}
    out = bytearray()
    for i, x in enumerate(struct.pack('<II', addr, OUT)):
        ram[SRC + i] = x
    for _ in range(4096):  # a broken decoder may never advance
        p = struct.unpack('<I', bytes(ram[SRC + i] for i in range(4)))[0]
        if exe[p - sc.FILE0] == 0:
            break
        run(exe, ram, None, SRC, DST)
    else:
        return b'<no end>'
    end = struct.unpack('<I', bytes(ram[DST + i] for i in range(4)))[0]
    return bytes(ram.get(OUT + i, 0) for i in range(end - OUT))


def main():
    if len(sys.argv) > 1:
        exe = bytearray(open(sys.argv[1], 'rb').read())
    else:
        from build import Disc
        exe = bytearray(Disc(build.OUT).read_file(build.EXE_NAME))
    bad = n = 0
    # walk the blocks as laid out: start at each head, follow next_string
    heads = sorted({h for a, h, *_ in xs.rows()})
    for h in heads:
        try:
            got = decode_string(exe, h)
        except RuntimeError as e:
            got = str(e).encode()
        want = sc.emulate(exe, h)
        n += 1
        if got != want:
            bad += 1
            if bad < 10:
                print(f'{h:08x}: cpu {got[:40]} vs ref {want[:40]}')
    print(f'{n} strings, {bad} differ')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
