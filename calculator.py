"""Kalkulator Interaktif ALU 8-Bit (ADD, SUB, AND, OR, XOR, SHL, SHR, CMP)
Menampilkan hasil desimal, heksadesimal, biner, flags (Z, N, C, V), serta perbandingan
switching activity & metrik struktural antara Baseline, V1, dan V2.
"""
from alu.alu import ALU8Bit, OPS, OPC


def fmt8(val: int) -> str:
    return f"{val:3d} (0x{val:02X} | {val:08b})"


def demo_examples(alus: dict):
    samples = [
        ("ADD", 15, 10, 0),
        ("ADD", 255, 1, 0),
        ("ADD", 127, 1, 0),
        ("SUB", 50, 50, 0),
        ("CMP", 10, 25, 0),
        ("AND", 0xAA, 0x0F, 0),
        ("OR", 0xA0, 0x0F, 0),
        ("XOR", 0xFF, 0xAA, 0),
        ("SHL", 0x81, 0, 0),
        ("SHR", 0x03, 0, 0),
    ]
    print("=== DEMO KALKULATOR ALU 8-BIT (PERBANDINGAN 3 ARSITEKTUR) ===")
    for op, a, b, cin in samples:
        print(f"\n[{op} | opcode={OPC[op]:03b}] A={fmt8(a)} | B={fmt8(b)} | Cin={cin}")
        for m, alu in alus.items():
            res, fl, sw = alu.run(op, a, b, cin, track_switching=True)
            print(f"  {m:<14}: Result={fmt8(res)} | Z={fl['Z']} N={fl['N']} C={fl['C']} V={fl['V']} | sw={sw}")


def interactive_loop(alus: dict):
    print("\n=== MODE KALKULATOR INTERAKTIF (ketik 'q' untuk keluar) ===")
    print("Operasi tersedia:", ", ".join(OPS))
    while True:
        try:
            raw = input("\nMasukkan perintah (contoh: ADD 25 17 atau AND 170 15): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nKeluar dari kalkulator.")
            break
        if raw.lower() in ("q", "quit", "exit"):
            break
        parts = raw.split()
        if len(parts) < 2:
            print("Format: <OP> <A> [B] [CIN]")
            continue
        op = parts[0].upper()
        if op not in OPS:
            print("Operasi tidak dikenal. Pilih:", ", ".join(OPS))
            continue
        try:
            a_raw = int(parts[1], 0)
            b_raw = int(parts[2], 0) if len(parts) >= 3 else 0
            cin_raw = int(parts[3], 0) if len(parts) >= 4 else 0
        except ValueError:
            print("Input angka harus desimal (mis. 15) atau hex (mis. 0x0F).")
            continue
        for label, val in (("A", a_raw), ("B", b_raw)):
            if not 0 <= val <= 0xFF:
                print(f"Peringatan: {label}={val} di luar rentang 0-255, dipotong ke 8-bit menjadi {val & 0xFF}.")
        if cin_raw not in (0, 1):
            print(f"Peringatan: Cin={cin_raw} bukan 0/1, dipakai bit terendah = {cin_raw & 1}.")
        a, b, cin = a_raw & 0xFF, b_raw & 0xFF, cin_raw & 1

        print(f"\nOperasi: {op} (opcode {OPC[op]:03b}) | A={fmt8(a)} | B={fmt8(b)} | Cin={cin}")
        for m, alu in alus.items():
            res, fl, sw = alu.run(op, a, b, cin, track_switching=True)
            print(f"  {m:<14}: Result={fmt8(res)} | Z={fl['Z']} N={fl['N']} C={fl['C']} V={fl['V']} | sw={sw}")


if __name__ == "__main__":
    import sys
    alus = {m: ALU8Bit(width=8, mode=m) for m in ("baseline", "v1_zero_clamp", "v2_latch_hold")}
    for alu in alus.values():
        alu.reset()
    demo_examples(alus)
    if "--demo-only" not in sys.argv:
        interactive_loop(alus)