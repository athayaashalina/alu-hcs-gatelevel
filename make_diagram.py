"""Menghasilkan diagram blok arsitektur ALU 8-Bit HCS + Selective Operand Isolation."""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

def draw_box(ax, x, y, w, h, title, subtitle="", fc="#EBF3FA", ec="#1E3A5F", lw=1.6, title_size=9.5, title_color="#0F172A"):
    box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                         facecolor=fc, edgecolor=ec, linewidth=lw)
    ax.add_patch(box)
    if subtitle:
        ax.text(x + w/2, y + h*0.65, title, ha="center", va="center",
                fontsize=title_size, fontweight="bold", color=title_color)
        ax.text(x + w/2, y + h*0.28, subtitle, ha="center", va="center",
                fontsize=7.6, color="#334155")
    else:
        ax.text(x + w/2, y + h/2, title, ha="center", va="center",
                fontsize=title_size, fontweight="bold", color=title_color)

def arrow(ax, x1, y1, x2, y2, label="", color="#334155", ls="-"):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="->", color=color, lw=1.4, linestyle=ls))
    if label:
        ax.text((x1+x2)/2, (y1+y2)/2 + 0.06, label, ha="center", va="bottom",
                fontsize=7.2, color="#1E293B")

def main():
    fig, ax = plt.subplots(figsize=(10.5, 5.4), dpi=180)
    ax.set_xlim(0, 10.5)
    ax.set_ylim(0, 5.4)
    ax.axis("off")

    ax.text(5.25, 5.05, "Diagram Blok ALU Mini 8-Bit: HCS-ALU + Selective Operand Isolation",
            ha="center", va="center", fontsize=13, fontweight="bold", color="#0F172A")
    ax.text(5.25, 4.72, "Perbandingan Baseline (RCA) vs V1 (Zero-Clamp Penuh) vs V2 (Isolasi Aritmetika & Logika; Shifter Bebas)",
            ha="center", va="center", fontsize=8.8, color="#475569")

    draw_box(ax, 0.3, 3.2, 1.5, 0.85, "Operand A [7:0]", "Input 8-bit", fc="#F1F5F9", ec="#475569")
    draw_box(ax, 0.3, 2.0, 1.5, 0.85, "Operand B [7:0]", "Input 8-bit", fc="#F1F5F9", ec="#475569")
    draw_box(ax, 0.3, 0.7, 1.5, 0.90, "Opcode [2:0]", "Cin [0] | 000..111", fc="#FEF3C7", ec="#B45309")

    draw_box(ax, 2.3, 0.7, 1.8, 0.90, "Decoder Opcode", "is_arith / is_logic\nis_shift / is_sub_cmp", fc="#FEF3C7", ec="#B45309")
    draw_box(ax, 2.3, 2.1, 1.8, 1.95, "Selective Operand\nIsolation", "V1: Clamp ke 0 (semua)\nV2: Arith & Logic saja\n(Shifter langsung)", fc="#E0F2FE", ec="#0369A1")

    draw_box(ax, 4.7, 3.25, 2.4, 0.95, "Hybrid Carry-Select", "4b Bawah + Dual 4b Atas\n(ADD, SUB, CMP)", fc="#DCFCE7", ec="#15803D")
    draw_box(ax, 4.7, 2.05, 2.4, 0.90, "Unit Logika Bitwise", "AND, OR, XOR\n(8-bit paralel)", fc="#E0E7FF", ec="#3730A3")
    draw_box(ax, 4.7, 0.85, 2.4, 0.90, "Shifter 1-Bit", "SHL (<<1), SHR (>>1)\n(Tanpa isolasi di V2)", fc="#FCE7F3", ec="#9D174D")

    draw_box(ax, 7.65, 1.9, 1.35, 1.85, "MUX 8:1", "Pilih hasil\nOpcode[2:0]", fc="#F1F5F9", ec="#1E3A5F")
    draw_box(ax, 9.3, 2.45, 0.95, 1.0, "Result\n[7:0]", "", fc="#1E3A5F", ec="#0F172A", title_color="white")
    draw_box(ax, 9.15, 0.9, 1.1, 1.1, "Flags", "Z, N, C, V\n(4-bit status)", fc="#FEE2E2", ec="#B91C1C")

    arrow(ax, 1.8, 3.6, 2.3, 3.6)
    arrow(ax, 1.8, 2.4, 2.3, 2.4)
    arrow(ax, 1.8, 1.15, 2.3, 1.15)
    arrow(ax, 3.2, 1.6, 3.2, 2.1, "enable", color="#B45309", ls="--")

    arrow(ax, 4.1, 3.7, 4.7, 3.7)
    arrow(ax, 4.1, 2.5, 4.7, 2.5)
    arrow(ax, 4.1, 2.25, 4.7, 1.3)

    arrow(ax, 7.1, 3.7, 7.65, 3.25)
    arrow(ax, 7.1, 2.5, 7.65, 2.8)
    arrow(ax, 7.1, 1.3, 7.65, 2.3)

    arrow(ax, 9.0, 2.95, 9.3, 2.95)
    arrow(ax, 8.32, 1.9, 9.15, 1.45, color="#B91C1C")

    ax.text(5.25, 0.25, "Catatan: biaya gerbang, kedalaman jalur kritis, dan switching activity dihitung otomatis dari netlist Python (unit relatif).",
            ha="center", va="center", fontsize=7.6, color="#64748B", style="italic")

    plt.tight_layout()
    plt.savefig("docs/block_diagram.png", dpi=180, bbox_inches="tight")
    print("Wrote docs/block_diagram.png")

if __name__ == "__main__":
    main()
