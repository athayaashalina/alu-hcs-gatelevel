# Gate-Level HCS-ALU 8-Bit dengan Selective Operand Isolation

**Perancangan dan Evaluasi Gate-Level ALU 8-Bit Menggunakan Hybrid Carry-Select Adder dan Selective Operand Isolation untuk Workload Pemrosesan Sensor Tepi**

Project Akhir Organisasi dan Arsitektur Komputer — Program Studi Informatika, Fakultas Teknik, Universitas Bengkulu (2026).

| Anggota | NPM | Peran |
|---|---|---|
| Athaya Ashalina Marpaung | G1A025008 | Architecture Designer |
| Keysa Angel Anandita | G1A025024 | Simulation Engineer |
| Rama Septa | G1A025114 | Performance Analyst |

Dosen pengampu: Ir. Arie Vatresia, S.T., M.T.I., Ph.D., IPM.

---

## 1. Ringkasan

Repositori ini memodelkan ALU mini 8-bit **tingkat gerbang** (NOT/AND/OR/XOR/MUX) dalam Python dan membandingkan tiga arsitektur:

| Desain | Mode di kode | Penjumlah | Isolasi operand |
|---|---|---|---|
| **Baseline** | `baseline` | Ripple Carry Adder (RCA) | Tidak ada |
| **V1** | `v1_zero_clamp` | Hybrid Carry-Select (HCS), blok 4-bit | Unit aritmetika, logika, **dan** shifter |
| **V2 (desain akhir)** | `v2_latch_hold` | Hybrid Carry-Select (HCS), blok 4-bit | Unit aritmetika dan logika; shifter **bebas** |

Isolasi operand memakai gerbang AND (*zero-clamp*): unit yang tidak dipilih opcode menerima operand nol sehingga tidak bertransisi. Nama mode `v2_latch_hold` dipertahankan agar konsisten dengan CSV dan laporan, tetapi mekanismenya tetap *clamp* AND, bukan *latch*.

Fungsi, biaya, delay, dan *switching* semuanya diturunkan dari netlist yang sama, sehingga angka metrik tidak dihitung manual.

## 2. Struktur Repositori

```
alu-hcs-gatelevel-v3/
├── alu/
│   ├── __init__.py
│   ├── netlist.py          # mesin netlist: gerbang, constant folding, delay, biaya, switching, cone()
│   ├── adders.py           # ripple_carry() dan hybrid_carry_select()
│   └── alu.py              # ALU8Bit (3 mode) + model referensi reference()
├── tests/
│   └── test_alu.py         # 10 kasus batas 8-bit + exhaustive 4-bit (3 mode)
├── tools/
│   ├── verify_8bit.py      # uji exhaustive 8-bit, cin 0/1 (3.145.728 vektor)
│   └── diag.py             # rincian gerbang, waktu tiba, dan switching per blok
├── results/
│   ├── exp1_workloads.csv        # switching per workload + metrik struktural
│   ├── exp2_per_op_latency.csv   # latensi relatif per operasi
│   ├── exp3_gate_breakdown.csv   # area, jumlah & jenis gerbang, critical path
│   ├── exp4_width_sweep.csv      # skalabilitas lebar 4, 8, 16 bit
│   ├── fig_results.png           # grafik ringkasan (4 panel)
│   ├── verify_8bit_log.txt       # log keluaran tools/verify_8bit.py
│   └── diag_output.txt           # log keluaran tools/diag.py
├── docs/
│   └── block_diagram.png   # diagram blok ALU
├── experiments.py          # menghasilkan 4 CSV + fig_results.png
├── make_diagram.py         # menghasilkan docs/block_diagram.png
├── calculator.py           # kalkulator interaktif (demo prototipe)
├── requirements.txt
├── CHANGELOG.md            # riwayat versi desain
└── README.md
```

## 3. Persyaratan

- Python **3.8 atau lebih baru** (sudah diuji pada Python 3.8 dan 3.13).
- `matplotlib` (hanya untuk `experiments.py`, `make_diagram.py`, dan `tools/diag.py`). Model ALU, unit test, kalkulator, dan `tools/verify_8bit.py` hanya memakai pustaka standar Python.

```bash
pip install -r requirements.txt
```

## 4. Cara Menjalankan

Semua perintah dijalankan dari **folder utama** project (folder yang berisi `README.md`). Di Windows, ganti `python` dengan `py` jika perlu.

| Langkah | Perintah | Hasil yang diharapkan |
|---|---|---|
| 1. Unit test | `python -m unittest discover -s tests -v` | `Ran 2 tests ... OK` |
| 2. Eksperimen | `python experiments.py` | 4 CSV + `fig_results.png` di `results/` |
| 3. Diagram blok | `python make_diagram.py` | `docs/block_diagram.png` |
| 4. Demo kalkulator | `python calculator.py` | 10 contoh demo lalu mode interaktif |
| 5. Uji 8-bit penuh | `python tools/verify_8bit.py` | `mismatch=0` untuk ketiga mode (±1–3 menit) |
| 6. Analisis per blok | `python tools/diag.py` | Tabel per blok + `SEMUA COCOK` dengan exp1 |

Hanya demo tanpa mode interaktif: `python calculator.py --demo-only`.

**Contoh mode interaktif kalkulator** (format: `<OP> <A> [B] [CIN]`, angka desimal atau heksadesimal):

```
ADD 255 1        -> Result=0,   Z=1 C=1 (carry unsigned)
ADD 127 1        -> Result=128, N=1 V=1 (overflow bertanda)
SUB 10 25        -> Result=241, N=1 C=0 (terjadi pinjam)
AND 0xAA 0x0F    -> Result=10
SHL 0x81         -> Result=2,   C=1 (bit 7 keluar)
q                -> keluar
```

## 5. Spesifikasi ALU

**Masukan:** A[7:0], B[7:0], opcode op[2:0], carry-in `cin`.
**Keluaran:** Result[7:0] dan flag Z, N, C, V.

| Opcode | Operasi | Fungsi | Flag C | Flag V |
|---|---|---|---|---|
| 000 | ADD | A + B + cin | carry-out bit 7 | overflow bertanda |
| 001 | SUB | A + ~B + 1 | 1 jika A ≥ B (tanpa pinjam) | overflow bertanda |
| 010 | AND | A & B | 0 | 0 |
| 011 | OR | A \| B | 0 | 0 |
| 100 | XOR | A ^ B | 0 | 0 |
| 101 | SHL | A << 1 (B diabaikan) | bit A[7] yang keluar | 0 |
| 110 | SHR | A >> 1 logis (B diabaikan) | bit A[0] yang keluar | 0 |
| 111 | CMP | A − B (hasil tetap dikeluarkan) | sama dengan SUB | sama dengan SUB |

Z = 1 jika Result = 0; N = Result[7]. Pada SUB/CMP, carry-in dipaksa 1 sehingga `cin` hanya berpengaruh pada ADD.

**Aliran data:** opcode → dekoder (`is_arith`, `is_logic`, `is_shift`, `is_sub_or_cmp`) → isolasi operand → unit aritmetika (adder), unit logika, shifter 1-bit (paralel) → MUX 8:1 tiga tingkat → Result → logika flag. Lihat `docs/block_diagram.png`.

## 6. Konfigurasi Eksperimen

Semua konfigurasi ditulis di `experiments.py` dan berlaku untuk ketiga desain:

| Parameter | Nilai |
|---|---|
| Lebar data | 8 bit (sweep: 4, 8, 16 bit) |
| Ukuran blok HCS | 4 bit |
| Seed generator acak | `random.Random(2026)` |
| Jumlah operasi per workload | 120 |
| Carry-in | 0 |
| Kondisi awal | `reset()` (semua simpul = 0) sebelum setiap pasangan workload–mode |

**Workload** (fungsi `make_workloads()`), sama untuk ketiga desain:

| Workload | Opcode | Operand | Contoh di sensor tepi |
|---|---|---|---|
| `W1_Aritmetika` | ADD, SUB, CMP | acak 0–255 | akumulasi sampel, selisih, perbandingan ambang |
| `W2_Logika_Shift` | AND, OR, XOR, SHL, SHR | acak 0–255 | masking bit status, deteksi perubahan, skala ×2/÷2 |
| `W3_Campuran` | 8 opcode | A ekstrem {0,127,128,255} tiap indeks kelipatan 4; B ekstrem tiap kelipatan 5 | program campuran + nilai jenuh/batas |

## 7. Metrik

| Metrik | Kolom CSV | Arti |
|---|---|---|
| Area relatif | `area_rel` | Jumlah biaya gerbang di *cone* keluaran (unit COST) |
| Jumlah gerbang | `gates`, `g_NOT` … `g_MUX` | Total dan komposisi jenis gerbang |
| Kedalaman jalur kritis | `critical_path_depth` | Waktu tiba terbesar di antara Result dan flag (delay relatif) |
| Latensi per operasi | `exp2_per_op_latency.csv` | Delay unit fungsional + 6 (tundaan MUX 3 tingkat), per kelompok operasi |
| *Switching activity* | `avg_gate_switching` | Rata-rata jumlah simpul yang berubah nilai antardua operasi berurutan (termasuk masukan primer) |

## 8. Hasil Utama (dari `results/`)

| Metrik (8-bit) | Baseline | V1 | V2 |
|---|---|---|---|
| Area relatif (COST) | 416 | 542 | 526 |
| Jumlah gerbang | 151 | 210 | 202 |
| Critical path depth | 32 | 30 | 30 |
| Latensi ADD/SUB/CMP | 30 | 26 | 26 |
| Latensi AND/OR/XOR | 8 | 14 | 14 |
| Latensi SHL/SHR | 6 | 11 | 6 |
| Switching W1 | 72,16 | 65,50 | 70,59 |
| Switching W2 | 73,43 | 54,39 | 54,33 |
| Switching W3 | 76,53 | 68,50 | 69,37 |

Critical path depth pada sweep lebar bit: 4-bit 24 / 26 / 26; 8-bit 32 / 30 / 30; 16-bit 48 / 34 / 34 (baseline / V1 / V2).

Interpretasi singkat: HCS hanya sedikit mempercepat pada 8-bit, lebih lambat pada 4-bit, dan baru unggul jelas pada 16-bit. Isolasi menurunkan *switching* hingga ±26% pada W2, tetapi hanya ±2% (V2) pada W1, dan menaikkan latensi operasi logika 8 → 14. Pembahasan lengkap ada di laporan.

## 9. Verifikasi dan Reproduksibilitas

| Pengujian | Cakupan | Hasil |
|---|---|---|
| `test_boundary_cases` | 10 kasus batas 8-bit × 3 mode (hasil + Z, N, C, V) | Lulus |
| `test_exhaustive_4bit` | 8 opcode × 16 × 16 operand × 3 mode = 6.144 vektor | Lulus |
| `tools/verify_8bit.py` | 8 opcode × 256 × 256 × cin {0,1} × 3 mode = 3.145.728 vektor | 0 mismatch (`results/verify_8bit_log.txt`) |
| Reproduksi eksperimen | `python experiments.py` dijalankan ulang | Keempat CSV identik bit demi bit |
| `tools/diag.py` | Total switching per blok vs `exp1_workloads.csv` | Semua cocok (`results/diag_output.txt`) |

Setiap keluaran netlist dibandingkan dengan `reference()`, model perilaku berbasis aritmetika bilangan bulat yang tidak bergantung pada struktur gerbang (*differential testing*).

Catatan: gambar PNG yang dibuat ulang bisa berbeda beberapa piksel karena versi matplotlib/font, tetapi angkanya sama.

## 10. Asumsi dan Batas Model

- Delay relatif: NOT = AND = OR = 1, XOR = MUX = 2. Biaya relatif: NOT = 1, AND = OR = 2, XOR = 4, MUX = 3 (≈ ekuivalen NAND2).
- Netlist melipat konstanta dan berbagi gerbang identik; jumlah gerbang adalah hasil setelah penyederhanaan dan hanya menghitung *cone* keluaran.
- Evaluasi *zero-delay*: *glitch* tidak dihitung. *Switching* adalah **proxy** daya dinamis, bukan konsumsi daya aktual.
- Seluruh angka adalah **unit relatif model**, bukan nanodetik (ns) atau miliwatt (mW). Model belum divalidasi dengan sintesis/FPGA.
- Workload bersifat sintetis (120 operasi acak), bukan *trace* sensor nyata.
- `per_op_latency()` memakai tundaan MUX tetap (6 unit), sehingga merupakan pendekatan per kelompok operasi.

## 11. Dokumen Terkait (dikumpulkan terpisah)

- Laporan kelompok (DOCX/PDF, 8 halaman isi).
- Lampiran A (lembar proposal dan logbook) dan Lampiran B (refleksi individu dan penilaian sejawat).
- Dokumen pendukung: dokumentasi pengujian, peer review, dan penggunaan AI.

## 12. Penggunaan AI Generatif

AI generatif (Claude, Anthropic) dipakai sebagai pendukung untuk draf naskah laporan, skrip `tools/verify_8bit.py` dan `tools/diag.py`, serta penelusuran referensi. Semua angka berasal dari eksekusi kode di repositori ini dan dapat diulang dengan perintah di atas. Keputusan desain dan pertanggungjawaban akhir berada pada anggota kelompok.
