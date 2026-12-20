import csv
import random
from pathlib import Path
import matplotlib.pyplot as plt
from alu.alu import ALU8Bit, OPS

def make_workloads(seed: int = 2026):
    rng = random.Random(seed)
    extremes = [0, 127, 128, 255]
    w1 = [(rng.choice(["ADD", "SUB", "CMP"]), rng.randrange(256), rng.randrange(256)) for _ in range(120)]
    w2 = [(rng.choice(["AND", "OR", "XOR", "SHL", "SHR"]), rng.randrange(256), rng.randrange(256)) for _ in range(120)]
    w3 = [
        (rng.choice(OPS),
         rng.choice(extremes) if i % 4 == 0 else rng.randrange(256),
         rng.choice(extremes) if i % 5 == 0 else rng.randrange(256))
        for i in range(120)
    ]
    return {"W1_Aritmetika": w1, "W2_Logika_Shift": w2, "W3_Campuran": w3}

def main():
    out_dir = Path("results")
    out_dir.mkdir(exist_ok=True)
    modes = ["baseline", "v1_zero_clamp", "v2_latch_hold"]
    labels = {"baseline": "Baseline (RCA)", "v1_zero_clamp": "V1 (Zero-Clamp)", "v2_latch_hold": "V2 (Shifter Bebas)"}
    alus = {m: ALU8Bit(width=8, mode=m, block=4) for m in modes}

    # CSV 1: Workload & Switching Activity
    workloads = make_workloads()
    w_rows = []
    with (out_dir / "exp1_workloads.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["workload", "mode", "area_rel", "gates", "critical_path_depth", "avg_gate_switching"])
        for wname, seq in workloads.items():
            for m, alu in alus.items():
                alu.reset()
                total_sw = sum(alu.run(op, x, y, 0, track_switching=True)[2] for op, x, y in seq)
                met = alu.metrics()
                row = [wname, m, met["area_rel"], met["gates"], met["critical_path_depth"], round(total_sw / len(seq), 2)]
                w_rows.append(row)
                w.writerow(row)

    # CSV 2: Per-Operation Latency
    with (out_dir / "exp2_per_op_latency.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["mode"] + OPS)
        for m, alu in alus.items():
            lat = alu.per_op_latency()
            w.writerow([m] + [lat[op] for op in OPS])

    # CSV 3: Gate Breakdown (NOT, AND, OR, XOR, MUX)
    with (out_dir / "exp3_gate_breakdown.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["mode", "width", "block", "area_rel", "gates", "critical_path_depth", "g_NOT", "g_AND", "g_OR", "g_XOR", "g_MUX"])
        for m, alu in alus.items():
            met = alu.metrics()
            w.writerow([met["mode"], met["width"], met["block"], met["area_rel"], met["gates"], met["critical_path_depth"],
                        met["g_NOT"], met["g_AND"], met["g_OR"], met["g_XOR"], met["g_MUX"]])

    # CSV 4: Width Sweep (4, 8, 16-bit)
    with (out_dir / "exp4_width_sweep.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["width", "mode", "area_rel", "gates", "critical_path_depth"])
        for width in (4, 8, 16):
            for m in modes:
                a = ALU8Bit(width=width, mode=m, block=4)
                met = a.metrics()
                w.writerow([width, m, met["area_rel"], met["gates"], met["critical_path_depth"]])

    print("Berhasil menulis 4 CSV ke results/")

    # Plot results/fig_results.png (2x2 dashboard)
    fig, axes = plt.subplots(2, 2, figsize=(11.2, 7.6), dpi=160)
    colors = ["#64748B", "#0284C7", "#16A34A"]

    # Panel 1: Area & Depth
    met_list = [alus[m].metrics() for m in modes]
    bars = axes[0, 0].bar(range(len(modes)), [m["area_rel"] for m in met_list], color=colors, width=0.55)
    axes[0, 0].set_xticks(range(len(modes)))
    axes[0, 0].set_xticklabels([labels[m] for m in modes], fontsize=8.5)
    axes[0, 0].set_ylabel("Area Relatif (unit COST)")
    axes[0, 0].set_title("1. Biaya Logika Relatif (8-bit)", fontsize=10, fontweight="bold")
    axes[0, 0].grid(axis="y", linestyle="--", alpha=0.4)
    for b, met in zip(bars, met_list):
        axes[0, 0].text(b.get_x() + b.get_width()/2, b.get_height() + 8,
                        f"{met['area_rel']}\n(d={met['critical_path_depth']})", ha="center", va="bottom", fontsize=7.8)

    # Panel 2: Switching Activity per Workload
    w_names = list(workloads.keys())
    bw = 0.25
    for idx, m in enumerate(modes):
        vals = [r[5] for r in w_rows if r[1] == m]
        xs = [i + (idx - 1) * bw for i in range(len(w_names))]
        axes[0, 1].bar(xs, vals, width=bw, color=colors[idx], label=labels[m])
    axes[0, 1].set_xticks(range(len(w_names)))
    axes[0, 1].set_xticklabels(w_names, fontsize=8.5)
    axes[0, 1].set_ylabel("Rata-rata Transisi Gerbang / Op")
    axes[0, 1].set_title("2. Switching Activity pada 3 Workload", fontsize=10, fontweight="bold")
    axes[0, 1].legend(fontsize=7.8, frameon=True)
    axes[0, 1].grid(axis="y", linestyle="--", alpha=0.4)

    # Panel 3: Gate Breakdown (Stacked Bar)
    gate_types = ["g_NOT", "g_AND", "g_OR", "g_XOR", "g_MUX"]
    g_colors = ["#94A3B8", "#38BDF8", "#34D399", "#F59E0B", "#A78BFA"]
    bottom = [0, 0, 0]
    for gt, gc in zip(gate_types, g_colors):
        vals = [met[gt] for met in met_list]
        axes[1, 0].bar(range(len(modes)), vals, bottom=bottom, width=0.5, color=gc, label=gt.replace("g_", ""))
        bottom = [b + v for b, v in zip(bottom, vals)]
    axes[1, 0].set_xticks(range(len(modes)))
    axes[1, 0].set_xticklabels([labels[m] for m in modes], fontsize=8.5)
    axes[1, 0].set_ylabel("Jumlah Gerbang Logika")
    axes[1, 0].set_title("3. Komposisi Jenis Gerbang (NOT/AND/OR/XOR/MUX)", fontsize=10, fontweight="bold")
    axes[1, 0].legend(fontsize=7.5, ncol=5, loc="upper center")
    axes[1, 0].grid(axis="y", linestyle="--", alpha=0.4)

    # Panel 4: Width Sweep (4, 8, 16-bit) Delay
    widths = [4, 8, 16]
    for idx, m in enumerate(modes):
        ds = [ALU8Bit(width=wd, mode=m, block=4).metrics()["critical_path_depth"] for wd in widths]
        axes[1, 1].plot(widths, ds, marker="o", lw=2, color=colors[idx], label=labels[m])
    axes[1, 1].set_xticks(widths)
    axes[1, 1].set_xlabel("Lebar Bit ALU")
    axes[1, 1].set_ylabel("Kedalaman Jalur Kritis (delay relatif)")
    axes[1, 1].set_title("4. Skalabilitas Delay (4, 8, 16-bit)", fontsize=10, fontweight="bold")
    axes[1, 1].legend(fontsize=7.8, frameon=True)
    axes[1, 1].grid(True, linestyle="--", alpha=0.4)

    plt.tight_layout()
    plt.savefig(out_dir / "fig_results.png", dpi=160, bbox_inches="tight")
    print("Wrote results/fig_results.png")

if __name__ == "__main__":
    main()
