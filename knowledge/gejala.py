"""Basis pengetahuan: daftar gejala (fakta awal) penyakit daun padi.

Setiap gejala memiliki kode unik (G01, G02, ...) yang dipakai oleh
aturan produksi di `knowledge/aturan.py`. Sistem ini fokus pada gejala
yang tampak pada daun dan tanaman (tidak memakai gejala gabah/malai).
"""

KATEGORI = [
    "Bercak dan kerusakan pada daun",
    "Warna dan pertumbuhan tanaman",
    "Kondisi lingkungan",
    "Hama pembawa penyakit",
]

GEJALA = {
    # --- Bercak dan kerusakan pada daun ---
    "G01": {"nama": "Bercak berbentuk belah ketupat (mata) dengan pusat abu-abu keputihan dan tepi coklat kemerahan", "kategori": KATEGORI[0]},
    "G02": {"nama": "Bercak membesar dan menyatu sehingga daun mengering", "kategori": KATEGORI[0]},
    "G03": {"nama": "Bercak bulat atau oval kecil berwarna coklat pada daun", "kategori": KATEGORI[0]},
    "G04": {"nama": "Bercak dikelilingi lingkaran (halo) berwarna kuning", "kategori": KATEGORI[0]},
    "G05": {"nama": "Bercak tersebar merata di permukaan daun", "kategori": KATEGORI[0]},
    "G06": {"nama": "Bercak berair/garis kuning kehijauan di tepi daun", "kategori": KATEGORI[0]},
    "G07": {"nama": "Garis bergelombang kuning hingga putih keabuan memanjang dari tepi atau ujung daun", "kategori": KATEGORI[0]},
    "G08": {"nama": "Daun mengering dari ujung ke pangkal seperti terbakar", "kategori": KATEGORI[0]},
    "G09": {"nama": "Cairan bakteri kuning seperti embun madu pada daun sakit di pagi hari", "kategori": KATEGORI[0]},
    "G10": {"nama": "Tanaman muda layu dan daun menggulung (kresek)", "kategori": KATEGORI[0]},
    "G16": {"nama": "Bercak awal berupa titik kecil keabu-abuan atau kehijauan yang membesar", "kategori": KATEGORI[0]},
    # --- Warna dan pertumbuhan tanaman ---
    "G11": {"nama": "Daun menguning hingga oranye, dimulai dari ujung daun", "kategori": KATEGORI[1]},
    "G12": {"nama": "Tanaman kerdil", "kategori": KATEGORI[1]},
    "G13": {"nama": "Jumlah anakan berkurang", "kategori": KATEGORI[1]},
    "G14": {"nama": "Daun berbercak karat (coklat keoranyean) tidak beraturan", "kategori": KATEGORI[1]},
    # --- Kondisi lingkungan ---
    "G17": {"nama": "Gejala muncul saat cuaca lembap, berkabut, atau malam hari dingin", "kategori": KATEGORI[2]},
    # --- Hama pembawa penyakit ---
    "G15": {"nama": "Ditemukan wereng hijau di pertanaman", "kategori": KATEGORI[3]},
}


def nama_gejala(kode: str) -> str:
    """Kembalikan nama gejala berdasarkan kodenya."""
    return GEJALA[kode]["nama"]


def gejala_per_kategori() -> dict:
    """Kelompokkan kode gejala per kategori (urut kode) untuk tampilan form."""
    hasil = {kategori: [] for kategori in KATEGORI}
    for kode in sorted(GEJALA):
        hasil[GEJALA[kode]["kategori"]].append(kode)
    return hasil
