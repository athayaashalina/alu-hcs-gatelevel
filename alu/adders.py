"""Dua arsitektur penjumlah n-bit: Ripple-Carry (RCA) dan Hybrid Carry-Select (HCS)."""
# Agar anotasi list[int] juga berjalan di Python 3.8 (versi terakhir untuk Windows 7).
from __future__ import annotations


def _full_adder(N, a: int, b: int, cin: int):
    p = N.XOR(a, b)
    s = N.XOR(p, cin)
    g = N.AND(a, b)
    cout = N.OR(g, N.AND(p, cin))
    return s, cout


def ripple_carry(N, a: list[int], b: list[int], cin: int):
    c = [cin]
    s = []
    for i in range(len(a)):
        si, ci = _full_adder(N, a[i], b[i], c[-1])
        s.append(si)
        c.append(ci)
    return {"sum": s, "c": c, "c_out": c[-1]}


def hybrid_carry_select(N, a: list[int], b: list[int], cin: int, block: int = 4):
    """Blok pertama ripple biasa; blok berikutnya menghitung paralel untuk cin=0 dan cin=1."""
    n = len(a)
    s = []
    c_blocks = [cin]
    carry = cin
    for lo in range(0, n, block):
        hi = min(lo + block, n)
        if lo == 0:
            for i in range(lo, hi):
                si, carry = _full_adder(N, a[i], b[i], carry)
                s.append(si)
            c_blocks.append(carry)
            continue
        s0, c0 = [], 0
        s1, c1 = [], 1
        for i in range(lo, hi):
            si0, c0 = _full_adder(N, a[i], b[i], c0)
            si1, c1 = _full_adder(N, a[i], b[i], c1)
            s0.append(si0)
            s1.append(si1)
        for i in range(hi - lo):
            s.append(N.MUX(carry, s0[i], s1[i]))
        carry = N.MUX(carry, c0, c1)
        c_blocks.append(carry)
    return {"sum": s, "c_out": carry, "c_blocks": c_blocks}
