"""Mesin inferensi Forward Chaining (data-driven) untuk diagnosa penyakit daun padi.

Alur:
1. Gejala yang dipilih pengguna menjadi fakta awal (working memory).
2. Setiap aturan diperiksa; jika seluruh premisnya ada di working memory,
   aturan "terpicu" dan kesimpulannya ditambahkan sebagai fakta baru.
3. Pemeriksaan diulang sampai tidak ada fakta baru yang dihasilkan.
4. Fakta berkode `P..` pada working memory adalah penyakit hasil diagnosa.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from knowledge.aturan import ATURAN, FAKTA_ANTARA
from knowledge.gejala import GEJALA
from knowledge.penyakit import PENYAKIT


@dataclass
class LangkahInferensi:
    """Satu aturan yang terpicu selama proses inferensi."""

    urutan: int
    putaran: int
    id_aturan: str
    premis: tuple
    kesimpulan: str
    jenis: str  # "antara" atau "penyakit"


@dataclass
class HasilDiagnosa:
    gejala_input: list
    fakta_akhir: set
    penyakit: list = field(default_factory=list)  # penyakit terdiagnosa, terurut
    dugaan: list = field(default_factory=list)  # kecocokan sebagian (tanpa aturan terpicu)
    jejak: list = field(default_factory=list)  # list[LangkahInferensi]
    kecocokan: dict = field(default_factory=dict)  # id penyakit -> 0.0..1.0

    @property
    def terdiagnosa(self) -> bool:
        return bool(self.penyakit)


class ForwardChaining:
    def __init__(self, aturan=None, gejala=None, penyakit=None, fakta_antara=None):
        self.aturan = list(ATURAN if aturan is None else aturan)
        self.gejala = GEJALA if gejala is None else gejala
        self.penyakit = PENYAKIT if penyakit is None else penyakit
        self.fakta_antara = FAKTA_ANTARA if fakta_antara is None else fakta_antara
        self._validasi_basis_pengetahuan()

    # ------------------------------------------------------------------
    # Validasi
    # ------------------------------------------------------------------
    def _validasi_basis_pengetahuan(self) -> None:
        dikenal = set(self.gejala) | set(self.fakta_antara) | set(self.penyakit)
        id_terlihat = set()
        for aturan in self.aturan:
            if aturan["id"] in id_terlihat:
                raise ValueError(f"ID aturan ganda: {aturan['id']}")
            id_terlihat.add(aturan["id"])
            if not aturan["jika"]:
                raise ValueError(f"Aturan {aturan['id']} tidak punya premis")
            for kode in [*aturan["jika"], aturan["maka"]]:
                if kode not in dikenal:
                    raise ValueError(f"Aturan {aturan['id']} memakai kode tak dikenal: {kode}")
            if aturan["maka"] in self.gejala:
                raise ValueError(f"Aturan {aturan['id']} tidak boleh menyimpulkan gejala")
        for id_penyakit, data in self.penyakit.items():
            for kode in data["gejala"]:
                if kode not in self.gejala:
                    raise ValueError(f"Penyakit {id_penyakit} memakai gejala tak dikenal: {kode}")

    # ------------------------------------------------------------------
    # Inferensi
    # ------------------------------------------------------------------
    def diagnosa(self, gejala_terpilih) -> HasilDiagnosa:
        masukan = self._bersihkan_masukan(gejala_terpilih)
        fakta = set(masukan)
        sudah_terpicu = set()
        jejak = []
        putaran = 0
        ada_fakta_baru = True

        while ada_fakta_baru:
            ada_fakta_baru = False
            putaran += 1
            for aturan in self.aturan:
                if aturan["id"] in sudah_terpicu:
                    continue
                if not set(aturan["jika"]).issubset(fakta):
                    continue
                sudah_terpicu.add(aturan["id"])
                kesimpulan = aturan["maka"]
                if kesimpulan not in fakta:
                    fakta.add(kesimpulan)
                    ada_fakta_baru = True
                jejak.append(
                    LangkahInferensi(
                        urutan=len(jejak) + 1,
                        putaran=putaran,
                        id_aturan=aturan["id"],
                        premis=tuple(aturan["jika"]),
                        kesimpulan=kesimpulan,
                        jenis="penyakit" if kesimpulan in self.penyakit else "antara",
                    )
                )

        kecocokan = self._hitung_kecocokan(masukan)
        penyakit_terdiagnosa = self._susun_penyakit(fakta, jejak, kecocokan)
        ids_terdiagnosa = {p["id"] for p in penyakit_terdiagnosa}
        dugaan = [
            {"id": id_p, "nama": self.penyakit[id_p]["nama"], "kecocokan": nilai}
            for id_p, nilai in sorted(
                kecocokan.items(),
                key=lambda x: (-x[1], -len(set(self.penyakit[x[0]]["gejala"]) & set(masukan)), x[0]),
            )
            if nilai > 0 and id_p not in ids_terdiagnosa
        ]
        return HasilDiagnosa(
            gejala_input=masukan,
            fakta_akhir=fakta,
            penyakit=penyakit_terdiagnosa,
            dugaan=dugaan,
            jejak=jejak,
            kecocokan=kecocokan,
        )

    def jelaskan(self, hasil: HasilDiagnosa) -> list:
        """Ubah jejak inferensi menjadi kalimat yang mudah dibaca."""
        baris = []
        for langkah in hasil.jejak:
            premis = " DAN ".join(f"{k} ({self._nama(k)})" for k in langkah.premis)
            baris.append(
                f"[Putaran {langkah.putaran}] {langkah.id_aturan}: JIKA {premis} "
                f"MAKA {langkah.kesimpulan} ({self._nama(langkah.kesimpulan)})"
            )
        return baris

    # ------------------------------------------------------------------
    # Pembantu internal
    # ------------------------------------------------------------------
    def _bersihkan_masukan(self, gejala_terpilih) -> list:
        masukan = []
        for kode in gejala_terpilih or []:
            if kode not in self.gejala:
                raise ValueError(f"Kode gejala tidak dikenal: {kode}")
            if kode not in masukan:
                masukan.append(kode)
        return sorted(masukan)

    def _hitung_kecocokan(self, masukan) -> dict:
        dipilih = set(masukan)
        hasil = {}
        for id_p, data in self.penyakit.items():
            khas = set(data["gejala"])
            hasil[id_p] = len(khas & dipilih) / len(khas) if khas else 0.0
        return hasil

    def _susun_penyakit(self, fakta, jejak, kecocokan) -> list:
        daftar = []
        for id_p in self.penyakit:
            if id_p not in fakta:
                continue
            aturan_terpicu = [l.id_aturan for l in jejak if l.kesimpulan == id_p]
            daftar.append(
                {
                    "id": id_p,
                    "nama": self.penyakit[id_p]["nama"],
                    "aturan_terpicu": aturan_terpicu,
                    "kecocokan": kecocokan[id_p],
                }
            )
        daftar.sort(key=lambda p: (-len(p["aturan_terpicu"]), -p["kecocokan"], p["id"]))
        return daftar

    def _nama(self, kode: str) -> str:
        if kode in self.gejala:
            return self.gejala[kode]["nama"]
        if kode in self.fakta_antara:
            return self.fakta_antara[kode]
        if kode in self.penyakit:
            return self.penyakit[kode]["nama"]
        return kode
