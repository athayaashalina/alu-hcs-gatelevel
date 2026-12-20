"""Verifikasi tambahan: exhaustive 8-bit.

Menguji seluruh 256 x 256 kombinasi operand untuk 8 opcode, cin = 0 dan 1,
pada ketiga mode (baseline, v1_zero_clamp, v2_latch_hold). Setiap keluaran
(hasil + flag Z, N, C, V) dibandingkan dengan model referensi reference().
Total 3 x 8 x 2 x 65.536 = 3.145.728 vektor.

Jalankan dari folder utama project:
    python tools/verify_8bit.py
Waktu jalan sekitar 1-3 menit (tergantung komputer).
"""
import os
import sys
import time

ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from alu.alu import ALU8Bit, reference, OPS  # noqa: E402


def main():
    t0 = time.time()
    grand = grand_bad = 0
    for mode in ("baseline", "v1_zero_clamp", "v2_latch_hold"):
        alu = ALU8Bit(width=8, mode=mode)
        n = bad = 0
        for op in OPS:
            for cin in (0, 1):
                for a in range(256):
                    for b in range(256):
                        if alu.run(op, a, b, cin)[:2] != reference(op, a, b, cin, W=8):
                            bad += 1
                            if bad <= 5:
                                print(f"  MISMATCH {mode} {op} a={a} b={b} cin={cin}")
                        n += 1
        grand += n
        grand_bad += bad
        print(f"{mode:<14} vektor={n} mismatch={bad}")
    print(f"total vektor={grand}, mismatch={grand_bad}, waktu={time.time() - t0:.1f} s")
    return 0 if grand_bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
