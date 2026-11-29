"""Basis pengetahuan: daftar penyakit daun padi beserta informasi pendukungnya.

Kunci `folder_dataset` merujuk ke subfolder di `data/dataset/`.
Daftar `gejala` adalah gejala khas tiap penyakit dan dipakai untuk
menghitung persentase kecocokan, bukan untuk menarik kesimpulan
(kesimpulan murni berasal dari aturan di `knowledge/aturan.py`).
"""

PENYAKIT = {
    "P01": {
        "nama": "Hawar Daun Bakteri (Bacterial Leaf Blight)",
        "nama_latin": "Xanthomonas oryzae pv. oryzae",
        "jenis_penyebab": "Bakteri",
        "folder_dataset": "Bacterialblight",
        "penularan": "Melalui air irigasi, percikan hujan dan angin, benih terinfeksi, serta luka pada daun.",
        "fase_rawan": "Dapat menyerang sejak persemaian hingga fase generatif; paling mencolok saat anakan maksimum.",
        "kondisi_pendukung": [
            "Kelembapan tinggi dan hujan disertai angin",
            "Pemupukan nitrogen berlebihan",
            "Genangan air terus-menerus dan tanam terlalu rapat",
        ],
        "dampak": "Pada serangan berat daun mengering dan hasil panen dapat turun cukup besar.",
        "pembeda": "Garis kuning keputihan bergelombang memanjang dari tepi atau ujung daun, bukan bercak belah ketupat seperti blas; sering ada embun bakteri kuning pada pagi hari.",
        "deskripsi": (
            "Penyakit yang menyerang daun mulai dari tepi atau ujung daun. "
            "Pada serangan berat tanaman muda dapat layu (kresek) dan daun "
            "mengering seperti terbakar."
        ),
        "gejala": ["G06", "G07", "G08", "G09", "G10"],
        "penanganan": [
            "Kurangi dan atur pemupukan nitrogen; tambahkan kalium secara berimbang.",
            "Keringkan atau atur pengairan sawah agar tidak menggenang terus-menerus.",
            "Gunakan bakterisida sesuai anjuran penyuluh pertanian setempat bila serangan meluas.",
        ],
        "pencegahan": [
            "Tanam varietas tahan hawar daun bakteri.",
            "Gunakan benih sehat dan jarak tanam teratur (mis. jajar legowo).",
            "Bersihkan gulma dan sisa tanaman sakit di sekitar pertanaman.",
        ],
    },
    "P02": {
        "nama": "Blas (Blast)",
        "nama_latin": "Pyricularia oryzae (Magnaporthe oryzae)",
        "jenis_penyebab": "Jamur",
        "folder_dataset": "Blast",
        "penularan": "Spora jamur terbawa angin; bertahan pada sisa tanaman dan benih terinfeksi.",
        "fase_rawan": "Dari persemaian hingga fase pengisian; bercak daun banyak muncul pada fase vegetatif.",
        "kondisi_pendukung": [
            "Kelembapan udara tinggi, kabut, dan embun tebal",
            "Malam hari dingin dengan siang hari hangat",
            "Pemupukan nitrogen berlebihan",
        ],
        "dampak": "Bercak yang menyatu mengurangi luas daun yang aktif berfotosintesis sehingga hasil dapat menurun.",
        "pembeda": "Bercak berbentuk belah ketupat dengan pusat abu-abu keputihan dan tepi coklat kemerahan; bercak coklat justru bulat atau oval kecil.",
        "deskripsi": (
            "Penyakit jamur yang menyerang daun dengan bercak berbentuk belah ketupat "
            "berpusat abu-abu keputihan. Berkembang cepat saat cuaca lembap dan malam dingin."
        ),
        "gejala": ["G01", "G02", "G16", "G17"],
        "penanganan": [
            "Aplikasikan fungisida yang direkomendasikan penyuluh (mis. berbahan aktif trisiklazol atau isoprotiolan).",
            "Hentikan pemupukan nitrogen berlebih selama serangan.",
            "Buang dan musnahkan bagian tanaman yang terserang berat.",
        ],
        "pencegahan": [
            "Tanam varietas tahan blas.",
            "Pupuk nitrogen dengan dosis berimbang dan bertahap.",
            "Hindari tanam terlambat dan lahan dengan kelembapan terlalu tinggi.",
        ],
    },
    "P03": {
        "nama": "Bercak Coklat (Brown Spot)",
        "nama_latin": "Bipolaris oryzae (Helminthosporium oryzae)",
        "jenis_penyebab": "Jamur",
        "folder_dataset": "Brownspot",
        "penularan": "Spora jamur terbawa angin dan benih terinfeksi; bertahan pada sisa tanaman.",
        "fase_rawan": "Semua fase tumbuh; sering terlihat pada tanaman yang kekurangan hara atau air.",
        "kondisi_pendukung": [
            "Tanah miskin hara (terutama kalium dan silika)",
            "Kekurangan air atau tanaman stres kekeringan",
            "Benih tidak sehat dan kelembapan tinggi",
        ],
        "dampak": "Bercak yang banyak menurunkan kemampuan daun dan kualitas hasil, terutama pada lahan kurang subur.",
        "pembeda": "Bercak bulat atau oval kecil berwarna coklat, tersebar merata dan sering berhalo kuning; tidak berpusat abu-abu keputihan seperti blas.",
        "deskripsi": (
            "Penyakit jamur dengan bercak oval coklat tersebar merata pada daun, "
            "sering dikaitkan dengan tanah miskin hara."
        ),
        "gejala": ["G03", "G04", "G05"],
        "penanganan": [
            "Perbaiki kesuburan tanah dengan pemupukan NPK dan kalium berimbang.",
            "Semprot fungisida sesuai anjuran bila bercak terus meluas.",
            "Perbaiki pengairan agar tanaman tidak mengalami kekeringan.",
        ],
        "pencegahan": [
            "Gunakan benih sehat dan lakukan perlakuan benih.",
            "Tambahkan bahan organik dan pupuk dasar pada lahan miskin hara.",
            "Gunakan varietas yang toleran bercak coklat.",
        ],
    },
    "P04": {
        "nama": "Tungro",
        "nama_latin": "Rice tungro bacilliform virus (RTBV) dan Rice tungro spherical virus (RTSV)",
        "jenis_penyebab": "Virus (ditularkan wereng hijau)",
        "folder_dataset": "Tungro",
        "penularan": "Ditularkan oleh wereng hijau yang menghisap tanaman sakit lalu berpindah ke tanaman sehat.",
        "fase_rawan": "Paling rentan pada fase vegetatif awal; tanaman muda yang terinfeksi tumbuh sangat kerdil.",
        "kondisi_pendukung": [
            "Populasi wereng hijau tinggi",
            "Tanam padi sepanjang tahun tanpa jeda dan tidak serempak",
            "Varietas yang tidak tahan tungro",
        ],
        "dampak": "Serangan dini dapat menyebabkan kehilangan hasil yang besar karena tanaman kerdil dan anakan sedikit.",
        "pembeda": "Daun menguning hingga oranye mulai dari ujung disertai tanaman kerdil, tanpa bercak yang jelas; berkaitan dengan keberadaan wereng hijau.",
        "deskripsi": (
            "Penyakit virus yang ditularkan wereng hijau. Tanaman kerdil, "
            "daun menguning hingga oranye, dan anakan berkurang."
        ),
        "gejala": ["G11", "G12", "G13", "G14", "G15"],
        "penanganan": [
            "Cabut dan benamkan tanaman sakit (eradikasi) sedini mungkin.",
            "Kendalikan wereng hijau sesuai anjuran penyuluh pertanian setempat.",
            "Hindari penanaman padi sepanjang tahun tanpa jeda.",
        ],
        "pencegahan": [
            "Tanam serempak dan atur pola tanam dengan jeda antar musim.",
            "Gunakan varietas tahan tungro yang direkomendasikan dinas pertanian setempat.",
            "Pantau populasi wereng hijau secara rutin, terutama pada fase vegetatif.",
        ],
    },
}
