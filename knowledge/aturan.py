"""Basis pengetahuan: aturan produksi (IF ... THEN ...) untuk Forward Chaining.

Format aturan:
    {"id": "R01", "jika": ["G01", "G02"], "maka": "K01"}

- Kode `G..` = gejala (fakta awal dari pengguna).
- Kode `K..` = fakta antara (hasil inferensi tahap pertama).
- Kode `P..` = penyakit (kesimpulan akhir).

Seluruh premis pada `jika` dihubungkan dengan AND. Aturan boleh memakai
fakta antara sebagai premis sehingga terjadi inferensi berantai.
"""

FAKTA_ANTARA = {
    "K01": "Pola bercak khas blas pada daun",
    "K02": "Bercak awal blas pada kondisi lembap",
    "K03": "Pola bercak coklat berhalo kuning pada daun",
    "K04": "Pola hawar dari tepi daun",
    "K05": "Menguning dan kerdil akibat infeksi virus",
}

ATURAN = [
    # --- Blas (P02) ---
    {"id": "R01", "jika": ["G01", "G02"], "maka": "K01"},
    {"id": "R02", "jika": ["G16", "G17"], "maka": "K02"},
    {"id": "R03", "jika": ["K01", "G16"], "maka": "P02"},
    {"id": "R04", "jika": ["K01", "G17"], "maka": "P02"},
    {"id": "R05", "jika": ["K02", "G01"], "maka": "P02"},
    # --- Bercak Coklat (P03) ---
    {"id": "R06", "jika": ["G03", "G04"], "maka": "K03"},
    {"id": "R07", "jika": ["K03", "G05"], "maka": "P03"},
    {"id": "R08", "jika": ["G03", "G05"], "maka": "P03"},
    # --- Hawar Daun Bakteri (P01) ---
    {"id": "R09", "jika": ["G06", "G07"], "maka": "K04"},
    {"id": "R10", "jika": ["K04", "G08"], "maka": "P01"},
    {"id": "R11", "jika": ["K04", "G09"], "maka": "P01"},
    {"id": "R12", "jika": ["G10", "G09"], "maka": "P01"},
    # --- Tungro (P04) ---
    {"id": "R13", "jika": ["G11", "G12"], "maka": "K05"},
    {"id": "R14", "jika": ["K05", "G13"], "maka": "P04"},
    {"id": "R15", "jika": ["K05", "G15"], "maka": "P04"},
    {"id": "R16", "jika": ["K05", "G14"], "maka": "P04"},
    {"id": "R17", "jika": ["G11", "G14", "G15"], "maka": "P04"},
]
