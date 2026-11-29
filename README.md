# 🌾 Sistem Pakar Diagnosa Penyakit Daun Padi (Forward Chaining)

Aplikasi web Streamlit untuk mendiagnosa penyakit daun padi — **Hawar Daun Bakteri, Blas, Bercak Coklat, dan Tungro** — dengan metode Forward Chaining.

## Struktur

```
Sistem-Pakar-Padi/
├── app.py                      # antarmuka Streamlit
├── requirements.txt
├── .streamlit/config.toml      # tema warna
├── assets/favicon.png          # ikon tab browser
├── data/dataset/               # citra contoh: Bacterialblight, Blast, Brownspot, Tungro
├── knowledge/
│   ├── gejala.py               # fakta awal (G01..G17)
│   ├── penyakit.py             # penyakit, penanganan, pencegahan
│   └── aturan.py               # aturan JIKA-MAKA (R01..R17) + fakta antara (K01..K05)
├── engine/forward_chaining.py  # mesin inferensi
└── tests/test_forward_chaining.py
```

## Halaman

- **Mulai:** Beranda, Panduan
- **Diagnosa:** Diagnosa (cari gejala, contoh kasus, tingkat keyakinan, analisis gejala), Riwayat Diagnosa (unduh .csv)
- **Pengetahuan:** Tentang Penyakit, Gejala dan Aturan (termasuk matriks gejala-penyakit), Mesin Inferensi (simulasi dan graf aturan)
- **Data dan Evaluasi:** Galeri Dataset, Pengujian Sistem

## Menjalankan

```bash
pip install -r requirements.txt
streamlit run app.py
```

Jika `streamlit.exe` diblokir Windows (Application Control), pakai `python app.py` atau `python -m streamlit run app.py`.

Jika perintah `streamlit` tidak dikenali, jalankan dengan: `python -m streamlit run app.py`
(pastikan terminal berada di dalam folder `Sistem-Pakar-Padi`).

Tes mesin inferensi: `python -m unittest discover -s tests`

## Cara kerja Forward Chaining

1. Gejala yang dipilih menjadi *working memory*.
2. Aturan yang semua premisnya ada di working memory dipicu; kesimpulannya menjadi fakta baru.
3. Diulang sampai tidak ada fakta baru. Fakta berkode `P..` adalah hasil diagnosa.

## Fitur navigasi

- Setiap halaman (selain Beranda) punya tombol **Kembali** di bagian atas untuk kembali ke halaman sebelumnya.
- Foto penyakit pada Beranda dan Tentang Penyakit diambil otomatis dari `data/dataset/` (gambar pertama tiap folder); bila belum ada, tampil penanda warna.

## Dataset

Taruh gambar `.jpg/.png` ke folder penyakit yang sesuai di `data/dataset/`; gambar tampil otomatis pada hasil diagnosa dan tab Dataset.
