import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.forward_chaining import ForwardChaining  # noqa: E402
from knowledge.penyakit import PENYAKIT  # noqa: E402


class TestForwardChaining(unittest.TestCase):
    def setUp(self):
        self.mesin = ForwardChaining()

    def ids(self, hasil):
        return [p["id"] for p in hasil.penyakit]

    def test_basis_pengetahuan_valid(self):
        # konstruktor memvalidasi semua kode; jika salah akan ValueError
        ForwardChaining()

    def test_semua_gejala_khas_mendiagnosa_penyakitnya(self):
        for id_p, data in PENYAKIT.items():
            hasil = self.mesin.diagnosa(data["gejala"])
            self.assertEqual(self.ids(hasil)[0], id_p, f"{id_p} tidak terdiagnosa")
            self.assertEqual(hasil.kecocokan[id_p], 1.0)

    def test_blast_daun_dan_leher_malai(self):
        hasil = self.mesin.diagnosa(["G01", "G02", "G16"])
        self.assertEqual(self.ids(hasil), ["P02"])
        self.assertIn("K01", hasil.fakta_akhir)

    def test_inferensi_berantai_urutan_aturan(self):
        hasil = self.mesin.diagnosa(["G06", "G07", "G08"])
        urutan = [l.id_aturan for l in hasil.jejak]
        self.assertLess(urutan.index("R09"), urutan.index("R10"))
        self.assertEqual(self.ids(hasil), ["P01"])

    def test_bercak_coklat_saja(self):
        hasil = self.mesin.diagnosa(["G03", "G04", "G05"])
        self.assertEqual(self.ids(hasil), ["P03"])

    def test_tungro_dari_wereng(self):
        hasil = self.mesin.diagnosa(["G11", "G12", "G15"])
        self.assertEqual(self.ids(hasil), ["P04"])

    def test_gejala_kurang_hanya_dugaan(self):
        hasil = self.mesin.diagnosa(["G01"])
        self.assertFalse(hasil.terdiagnosa)
        self.assertEqual(hasil.dugaan[0]["id"], "P02")

    def test_tanpa_gejala(self):
        hasil = self.mesin.diagnosa([])
        self.assertFalse(hasil.terdiagnosa)
        self.assertEqual(hasil.jejak, [])

    def test_gejala_tak_dikenal(self):
        with self.assertRaises(ValueError):
            self.mesin.diagnosa(["G99"])

    def test_masukan_ganda_diabaikan(self):
        hasil = self.mesin.diagnosa(["G11", "G11", "G12", "G15"])
        self.assertEqual(hasil.gejala_input, ["G11", "G12", "G15"])

    def test_kombinasi_dua_penyakit(self):
        hasil = self.mesin.diagnosa(["G01", "G02", "G16", "G06", "G07", "G08"])
        self.assertEqual(set(self.ids(hasil)), {"P01", "P02"})


if __name__ == "__main__":
    unittest.main()
