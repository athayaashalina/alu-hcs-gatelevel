# Riwayat Versi Desain

Catatan versi desain dan repositori, selaras dengan logbook kelompok (15–21 Desember 2026).

## Desain ALU

| Versi desain | Mode di kode | Tanggal | Perubahan | Alasan / bukti |
|---|---|---|---|---|
| Baseline | `baseline` | 17 Des 2026 | ALU 8-bit dengan Ripple Carry Adder, tanpa isolasi operand | Pembanding (desain awal di proposal) |
| V1 | `v1_zero_clamp` | 17 Des 2026 | Hybrid Carry-Select Adder blok 4-bit + isolasi operand (AND *zero-clamp*) pada unit aritmetika, logika, dan shifter | Memotong jalur carry dan meredam unit yang tidak dipakai |
| V2 (desain akhir) | `v2_latch_hold` | 19 Des 2026 | Sama dengan V1, tetapi shifter **tidak** diisolasi | Shifter 1-bit hanya berupa perkabelan, sehingga 8 AND penjaganya tidak melindungi gerbang apa pun. Hasil: biaya 542 → 526 COST, latensi SHL/SHR 11 → 6, jalur kritis tetap 30 (exp2, exp3) |

> Catatan nama: mode V2 bernama `v2_latch_hold` di kode, tetapi mekanismenya tetap *clamp* AND, bukan *latch*. Nama dipertahankan agar konsisten dengan CSV dan laporan.

## Repositori

### v3.1 — 20–21 Des 2026 (tindak lanjut peer review dan perapian)
- Ditambahkan `tools/verify_8bit.py`: uji exhaustive 8-bit, cin 0/1, ketiga mode (3.145.728 vektor, 0 mismatch). Tindak lanjut review Ignes Puspa Lestari.
- Ditambahkan `tools/diag.py`: rincian gerbang dan *switching* per blok fungsional. Tindak lanjut review Dini Kayla Putri Rahmawati.
- Ditambahkan log bukti `results/verify_8bit_log.txt` dan `results/diag_output.txt`.
- `alu/adders.py`: ditambahkan `from __future__ import annotations` agar berjalan di Python 3.8 (Windows 7). Logika tidak berubah.
- `calculator.py`: tidak lagi *crash* saat ditutup dengan Ctrl+Z/Ctrl+D/Ctrl+C; memberi peringatan untuk angka di luar 0–255 dan Cin selain 0/1.
- Ditambahkan `requirements.txt`, `.gitignore`, `CHANGELOG.md`; README dilengkapi (konfigurasi, metrik, hasil, verifikasi).
- Dihapus file sampah macOS (`.DS_Store`, `__MACOSX/`) dan folder `templates/` (logbook dan refleksi sudah diisi pada dokumen Lampiran A dan B).
- **Tidak ada perubahan** pada model ALU, workload, maupun hasil: keempat CSV identik dengan v3.

### v3 — 19 Des 2026
- Model gate-level lengkap (baseline, V1, V2), unit test, 4 CSV eksperimen, grafik, diagram blok, kalkulator interaktif.
