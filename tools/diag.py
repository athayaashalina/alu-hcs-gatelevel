"""Analisis diagnostik tambahan (tidak mengubah model ALU).

Menghasilkan tiga hal dari netlist yang sama dengan experiments.py:
  1. Jumlah gerbang per blok fungsional (hanya gerbang di cone keluaran,
     sehingga totalnya sama dengan kolom `gates` pada exp3_gate_breakdown.csv).
  2. Waktu tiba (delay relatif) setiap bit Result dan flag -> jalur kritis.
  3. Rata-rata transisi (switching) per blok untuk workload W1-W3.
     Total per mode/workload dicek otomatis terhadap results/exp1_workloads.csv.

Blok: input (masukan primer), decoder, isolation (AND isolasi operand),
adder (termasuk XOR inversi B dan MUX carry-in), logic, out_mux (MUX 8:1
keluaran), flags (logika Z/N/C/V).

Jalankan dari folder utama project:
    python tools/diag.py
"""
import csv
import os
import sys

ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import alu.alu as A  # noqa: E402
from alu.alu import ALU8Bit  # noqa: E402
from experiments import make_workloads  # noqa: E402

MODES = ["baseline", "v1_zero_clamp", "v2_latch_hold"]
REGIONS = ["input", "decoder", "isolation", "adder", "logic", "out_mux", "flags"]
GATES = ("NOT", "AND", "OR", "XOR", "MUX")

# Catat rentang indeks simpul yang dibuat oleh fungsi adder (tanpa mengubah perilakunya).
_span = {}


def _wrap(fn):
    def wrapped(N, *args, **kwargs):
        _span["start"] = len(N.kind)
        result = fn(N, *args, **kwargs)
        _span["end"] = len(N.kind)
        return result
    return wrapped


A.ripple_carry = _wrap(A.ripple_carry)
A.hybrid_carry_select = _wrap(A.hybrid_carry_select)


def classify(alu):
    """Kelompokkan setiap simpul netlist ke dalam blok fungsional."""
    N = alu.N
    start, end = _span["start"], _span["end"]
    names = {idx: name for name, idx in N.names.items()}
    op_inputs = {N.names[f"op{i}"] for i in range(3)}
    logic_cone = N.cone(alu.units["logic"])
    region = {}
    for i, kind in enumerate(N.kind):
        if kind == "CONST":
            region[i] = "const"
        elif kind == "IN":
            region[i] = "input"
        elif i < start:
            leaves = {x for x in N.cone([i]) if N.kind[x] == "IN"}
            if leaves <= op_inputs:
                region[i] = "decoder"
            elif kind == "AND" and any(N.kind[x] == "IN" and names[x][0] in "ab" for x in N.ins[i]):
                region[i] = "isolation"
            else:
                region[i] = "adder"
        elif i < end:
            region[i] = "adder"
        elif kind == "MUX" and N.ins[i][0] in op_inputs:
            region[i] = "out_mux"
        elif i in logic_cone:
            region[i] = "logic"
        else:
            region[i] = "flags"
    return region


def table(title, header, rows):
    print(f"\n{title}")
    widths = [max(len(str(x)) for x in col) for col in zip(header, *rows)]
    line = lambda r: "  " + " | ".join(str(x).rjust(w) if j else str(x).ljust(w) for j, (x, w) in enumerate(zip(r, widths)))
    print(line(header))
    print("  " + "-+-".join("-" * w for w in widths))
    for r in rows:
        print(line(r))


def main():
    workloads = make_workloads()
    exp1 = {}
    exp1_path = os.path.join(ROOT, "results", "exp1_workloads.csv")
    if os.path.exists(exp1_path):
        with open(exp1_path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                exp1[(r["workload"], r["mode"])] = float(r["avg_gate_switching"])

    gate_rows, arr_rows, sw = [], [], {}
    all_ok = True
    for m in MODES:
        alu = ALU8Bit(width=8, mode=m, block=4)
        N = alu.N
        region = classify(alu)
        cone = N.cone(alu.all_outputs)

        counts = {r: 0 for r in REGIONS if r != "input"}
        for i in cone:
            if N.kind[i] in GATES:
                counts[region[i]] += 1
        gate_rows.append([m] + [counts[r] for r in REGIONS if r != "input"] + [sum(counts.values())])

        arr_rows.append([m] + [N.arr[o] for o in alu.out] + [N.arr[alu.flags[k]] for k in "ZNCV"])

        for wname, seq in workloads.items():
            N.reset_state()
            per_region = {r: 0 for r in REGIONS}
            for op, x, y in seq:
                before = list(N._prev_state)
                inp = {"cin": 0}
                for bit in range(8):
                    inp[f"a{bit}"] = (x >> bit) & 1
                    inp[f"b{bit}"] = (y >> bit) & 1
                opc = A.OPC[op]
                for bit in range(3):
                    inp[f"op{bit}"] = (opc >> bit) & 1
                values, _ = N.evaluate(inp, track_switching=True)
                for i, (p, q) in enumerate(zip(before, values)):
                    if p != q:
                        per_region[region[i]] += 1
            avg = {r: per_region[r] / len(seq) for r in REGIONS}
            total = round(sum(per_region.values()) / len(seq), 2)
            ref = exp1.get((wname, m))
            ok = ref is None or abs(ref - total) < 1e-9
            all_ok &= ok
            sw[(wname, m)] = (avg, total, ref, ok)

    table("1) Jumlah gerbang per blok (cone keluaran, 8-bit)",
          ["mode"] + [r for r in REGIONS if r != "input"] + ["TOTAL"], gate_rows)
    table("2) Waktu tiba relatif per keluaran (jalur kritis = nilai terbesar)",
          ["mode"] + [f"R{i}" for i in range(8)] + ["Z", "N", "C", "V"], arr_rows)
    for wname in workloads:
        rows = []
        for m in MODES:
            avg, total, ref, ok = sw[(wname, m)]
            rows.append([m] + [f"{avg[r]:.2f}" for r in REGIONS] + [f"{total:.2f}", "-" if ref is None else ("OK" if ok else f"BEDA ({ref})")])
        table(f"3) Rata-rata transisi per operasi per blok - {wname}",
              ["mode"] + REGIONS + ["TOTAL", "cek exp1"], rows)
    print("\nCek total switching terhadap exp1_workloads.csv:", "SEMUA COCOK" if all_ok else "ADA YANG BERBEDA")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
