#!/usr/bin/env python3
"""Split a universal Mach-O into thin slices and print section tables.

Runs on Windows (no macOS tools needed):
    python split.py RCAstroSuite-pxm.dylib [outdir]
"""
import os
import struct
import sys

MAGIC_FAT = 0xCAFEBABE
MAGIC_64 = 0xFEEDFACF

CPU = {0x01000007: "x86_64", 0x0100000C: "arm64", 0x00000007: "i386", 0x0000000C: "arm"}


def sections(sl):
    magic, cputype, cpusub, ft, ncmds, sizeofcmds, flags, res = struct.unpack("<IiiIIIII", sl[:32])
    q = 32
    out = []
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack("<II", sl[q:q + 8])
        if cmd == 0x19:  # LC_SEGMENT_64
            seg = sl[q + 8:q + 24].rstrip(b"\x00").decode("latin1")
            nsects = struct.unpack("<I", sl[q + 64:q + 68])[0]
            r = q + 72
            for _ in range(nsects):
                sname = sl[r:r + 16].rstrip(b"\x00").decode("latin1")
                sg = sl[r + 16:r + 32].rstrip(b"\x00").decode("latin1")
                addr, sz, off, align, reloff, nreloc, fl = struct.unpack("<QQIIIII", sl[r + 32:r + 68])
                out.append((sg, sname, addr, sz, off))
                r += 80
        q += cmdsize
    return cputype, out


def main():
    path = sys.argv[1]
    outdir = sys.argv[2] if len(sys.argv) > 2 else "slices"
    data = open(path, "rb").read()
    os.makedirs(outdir, exist_ok=True)

    magic = struct.unpack(">I", data[:4])[0]
    if magic != MAGIC_FAT:
        print("not a fat Mach-O (magic %08x), copying as-is" % magic)
        open(os.path.join(outdir, os.path.basename(path)), "wb").write(data)
        return

    n = struct.unpack(">I", data[4:8])[0]
    off = 8
    for i in range(n):
        cpu, sub, o, sz, align = struct.unpack(">IIIII", data[off:off + 20])
        off += 20
        sl = data[o:o + sz]
        name = CPU.get(cpu, "cpu%x" % cpu)
        dst = os.path.join(outdir, "%s_%s" % (name, os.path.basename(path)))
        open(dst, "wb").write(sl)
        print("\n=== %s : %s (%d bytes) -> %s" % (name, hex(cpu), sz, dst))
        cputype, sects = sections(sl)
        for sg, sn, addr, ssz, so in sects:
            print("  %-14s %-18s addr=0x%-9X size=0x%-9X off=0x%X" % (sg, sn, addr, ssz, so))


if __name__ == "__main__":
    main()
