"""Antarmuka Streamlit: Sistem Pakar Diagnosa Penyakit Daun Padi (Forward Chaining).

Jalankan dengan:  streamlit run app.py
"""

import base64
import csv
import io
from datetime import datetime
from pathlib import Path

import streamlit as st

from engine.forward_chaining import ForwardChaining
from knowledge.aturan import ATURAN, FAKTA_ANTARA
from knowledge.gejala import GEJALA, KATEGORI, gejala_per_kategori
from knowledge.penyakit import PENYAKIT

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "data" / "dataset"
EKSTENSI_GAMBAR = {".jpg", ".jpeg", ".png"}

TAMPILAN = {
    "P01": {"singkat": "HDB", "warna": "#1B8A94"},
    "P02": {"singkat": "BLS", "warna": "#D9731F"},
    "P03": {"singkat": "BCK", "warna": "#C2493A"},
    "P04": {"singkat": "TGR", "warna": "#B98A0B"},
}
WARNA_KATEGORI = {
    "Bercak dan kerusakan pada daun": "#2F7A3E",
    "Warna dan pertumbuhan tanaman": "#B98A0B",
    "Kondisi lingkungan": "#1B8A94",
    "Hama pembawa penyakit": "#C2493A",
}
CONTOH_KASUS = {
    "Bercak belah ketupat saat cuaca lembap (mirip Blas)": ["G01", "G16", "G17"],
    "Bercak oval coklat berhalo kuning (mirip Bercak Coklat)": ["G03", "G04", "G05"],
    "Garis kuning dari tepi daun, ada embun bakteri (mirip Hawar)": ["G06", "G07", "G09"],
    "Daun oranye, tanaman kerdil, ada wereng (mirip Tungro)": ["G11", "G12", "G15"],
    "Gejala campuran (tidak jelas)": ["G01", "G03", "G06", "G12", "G15"],
}


def _ikon_halaman():
    try:
        from PIL import Image

        return Image.open(BASE_DIR / "assets" / "favicon.png")
    except Exception:  # noqa: BLE001 - ikon hanya hiasan
        return None


st.set_page_config(
    page_title="Sistem Pakar Penyakit Daun Padi",
    page_icon=_ikon_halaman(),
    layout="wide",
    initial_sidebar_state="expanded",
)

CSS = """
<style>
:root {
    --bg: #F7F3E6; --card: #FFFEF9; --soft: #F0EBD6; --line: #E2DABA; --teks: #26301F; --muted: #75785F;
    --hijau: #2F7A3E; --hijau2: #235F31; --lembut: #E4EFD5; --aksen: #D4A017;
}
.block-container {padding: 4.5rem 2.5rem 2rem; max-width: 1320px;}
@media (max-width: 900px) {.block-container {padding: 4.5rem 1rem 1.5rem;}}
h1, h2, h3, h4 {color: var(--teks); letter-spacing: -0.01em;}

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] {background: #E8EBD3; border-right: 1px solid var(--line);}
[data-testid="stSidebarNav"]::before {
    content: "Sistem Pakar Padi"; display: block; font-weight: 800; font-size: 1.1rem; color: var(--hijau2);
    padding: .9rem 1rem .5rem;
}
.side-info {font-size: .82rem; color: var(--muted); line-height: 1.5;}
section[data-testid="stSidebar"][aria-expanded="true"] {width: 17rem !important; min-width: 17rem !important;}
[data-testid="stSidebarHeader"] {padding: .6rem 1rem .2rem; height: auto; min-height: 0;}
[data-testid="stSidebarNav"] {padding-bottom: 0; margin-bottom: 0;}
[data-testid="stSidebarNav"] ul {padding-bottom: .2rem;}
[data-testid="stSidebarUserContent"] {padding-top: .4rem; padding-bottom: 1rem;}
[data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"] {gap: .5rem;}
.side-card {background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: .7rem .9rem;}
.side-card .t {font-size: .72rem; letter-spacing: .1em; text-transform: uppercase; color: var(--muted); font-weight: 700;}
.side-card .n {font-size: 1.5rem; font-weight: 800; line-height: 1.25; color: var(--teks);}
.side-card .n span {font-size: .85rem; font-weight: 600; color: var(--muted);}
.side-card .bar {height: 6px; background: #E2DABA; border-radius: 99px; margin-top: .4rem; overflow: hidden;}
.side-card .bar i {display: block; height: 100%; background: var(--hijau); border-radius: 99px;}
@media (max-width: 700px) {.hero-h {font-size: 1.9rem;} .ph h1 {font-size: 1.6rem;} .barrow .bl {width: 130px;}}

/* ---------- Header halaman ---------- */
.ph {margin: 0 0 1.5rem; padding-bottom: 1rem; border-bottom: 1px solid var(--line);}
.ph .k {font-size: .76rem; letter-spacing: .12em; text-transform: uppercase; font-weight: 700; color: var(--hijau);}
.ph h1 {margin: .15rem 0 .25rem; font-size: 2rem; font-weight: 800;}
.ph p {margin: 0; color: var(--muted); font-size: 1rem;}

/* ---------- Beranda ---------- */
.tag {display: inline-block; background: var(--lembut); color: var(--hijau2); border-radius: 999px; padding: .28rem .9rem;
    font-size: .8rem; font-weight: 700; margin-bottom: 1rem;}
.hero-h {font-size: 2.7rem; line-height: 1.15; font-weight: 800; margin: 0 0 .9rem; color: var(--teks);}
.hero-h span {color: var(--hijau);}
.hero-p {font-size: 1.08rem; line-height: 1.7; color: #4A4F3A; margin: 0 0 1.3rem; max-width: 560px;}
.ringkasan {background: var(--card); border: 1px solid var(--line); border-radius: 18px; padding: 1.1rem 1.5rem;
    box-shadow: 0 6px 18px rgba(31,45,36,.06);}
.ringkasan .t {font-size: .74rem; letter-spacing: .14em; font-weight: 800; color: var(--muted); margin-bottom: .3rem;}
.ringkasan .r {display: flex; justify-content: space-between; align-items: center; padding: .75rem 0; border-top: 1px solid var(--line); font-size: .95rem; color: #4A4F3A;}
.ringkasan .r:first-of-type {border-top: none;}
.ringkasan .r b {font-size: 1.5rem; color: var(--hijau2);}

.sek {margin: 2.4rem 0 .9rem;}
.sek h2 {margin: 0; font-size: 1.45rem; font-weight: 800; padding: 0;}
.sek span {color: var(--muted); font-size: .95rem;}

/* ---------- Komponen ---------- */
.lb {display: inline-flex; align-items: center; justify-content: center; min-width: 2.5rem; height: 1.6rem; padding: 0 .5rem;
    border-radius: 8px; color: #fff; font-size: .72rem; font-weight: 800; letter-spacing: .04em;}
.badge {display: inline-block; padding: .16rem .75rem; border-radius: 999px; font-size: .76rem; font-weight: 700; color: #fff;}
.stat {background: var(--card); border: 1px solid var(--line); border-left: 5px solid var(--hijau); border-radius: 14px; padding: .9rem 1.2rem;}
.stat .label {font-size: .85rem; color: var(--muted);}
.stat .angka {font-size: 2.1rem; font-weight: 800; line-height: 1.2; color: var(--teks);}
.callout {border: 1px solid var(--line); border-left: 5px solid var(--hijau); background: var(--card); border-radius: 12px;
    padding: 1rem 1.3rem; margin: 1rem 0;}
.callout .t {font-size: .72rem; letter-spacing: .14em; font-weight: 800; color: var(--hijau); margin-bottom: .25rem;}
.callout p {margin: 0; line-height: 1.65;}
.kartu {background: var(--card); border: 1px solid var(--line); border-radius: 16px; padding: 1.1rem 1.2rem; height: 100%;}
.kartu h4 {margin: .7rem 0 .1rem; font-size: 1.02rem;}
.kartu .latin {font-style: italic; font-size: .8rem; color: var(--muted); margin-bottom: .4rem;}
.kartu p {font-size: .88rem; color: #4A4F3A; margin: .5rem 0 0; line-height: 1.55;}
.pintas {background: var(--card); border: 1px solid var(--line); border-radius: 16px; padding: 1.1rem 1.2rem .6rem;}
.pintas b {display: block; font-size: 1.02rem; margin-bottom: .2rem;}
.pintas span {font-size: .88rem; color: var(--muted); line-height: 1.5; display: block; margin-bottom: .6rem;}
.chip {display: inline-block; background: var(--lembut); color: var(--hijau2); border: 1px solid #C9DDB0; border-radius: 999px;
    padding: .14rem .65rem; font-size: .8rem; font-weight: 700; margin: .15rem .2rem .15rem 0;}
.chip.k {background: #FBEBB8; color: #7A5600; border-color: #E3C873;}
.chip.p {background: var(--hijau); color: #fff; border-color: var(--hijau);}
.langkah {background: var(--card); border: 1px solid var(--line); border-radius: 16px; padding: 1.1rem 1.25rem; height: 100%;}
.langkah .no {display: inline-flex; width: 2rem; height: 2rem; border-radius: 50%; background: var(--lembut); color: var(--hijau2);
    align-items: center; justify-content: center; font-weight: 800; margin-bottom: .5rem;}
.langkah b {display: block; margin-bottom: .15rem;}
.langkah span {font-size: .88rem; color: #4A4F3A; line-height: 1.55;}
.alur {display: flex; flex-wrap: wrap; align-items: center; gap: .5rem; margin: .3rem 0 1rem;}
.alur .k {background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: .45rem .85rem; font-weight: 600; font-size: .88rem;}
.alur .p {color: var(--hijau); font-weight: 800;}

/* ---------- Hasil diagnosa ---------- */
.hasil {background: var(--card); border: 1px solid var(--line); border-left: 6px solid var(--hijau); border-radius: 14px;
    padding: 1rem 1.4rem; margin: .6rem 0 1rem;}
.hasil .s {font-size: .74rem; letter-spacing: .12em; text-transform: uppercase; font-weight: 800; color: var(--muted);}
.hasil h3 {margin: .1rem 0 .15rem; font-size: 1.5rem; font-weight: 800;}
.hasil .l {font-size: .88rem; color: var(--muted);}
.gauge {--p: 0; --c: #2F7A3E; width: 128px; height: 128px; border-radius: 50%; position: relative; margin: .2rem auto;
    background: conic-gradient(var(--c) calc(var(--p) * 1%), #E7E2C8 0); display: flex; align-items: center; justify-content: center;}
.gauge:before {content: ""; position: absolute; inset: 12px; border-radius: 50%; background: #fff;}
.gauge span {position: relative; font-size: 1.6rem; font-weight: 800; color: var(--teks);}
.ringkas {background: var(--card); border: 1px solid var(--line); border-radius: 16px; padding: 1.1rem 1.4rem; height: 100%;}
.ringkas .t {color: var(--muted); font-size: .76rem; text-transform: uppercase; letter-spacing: .1em;}
.ringkas .n {font-size: 1.5rem; font-weight: 800; margin: .1rem 0 .4rem;}
.barrow {display: flex; align-items: center; gap: .8rem; margin: .5rem 0;}
.barrow .bl {width: 270px; font-size: .9rem; display: flex; align-items: center; gap: .5rem;}
.barrow .track {flex: 1; height: 12px; background: #E7E2C8; border-radius: 99px; overflow: hidden;}
.barrow .fill {height: 100%; border-radius: 99px;}
.barrow .bv {width: 48px; text-align: right; font-weight: 700; font-size: .9rem;}
.jejak {border-left: 4px solid var(--hijau); padding: .45rem .9rem; margin: .4rem 0; background: var(--card); border-radius: 0 10px 10px 0; font-size: .88rem;}
.jejak code, .aturan code {background: var(--lembut); color: var(--hijau2); border-radius: 6px; padding: .05rem .35rem;}
.aturan {border: 1px solid var(--line); border-radius: 10px; padding: .6rem .95rem; margin: .35rem 0; background: var(--card); font-size: .9rem;}
.aturan b {color: #A56A00;}
.putaran {border: 1px solid var(--line); border-radius: 14px; background: var(--card); padding: .8rem 1.1rem; margin: .7rem 0;}
.putaran .h {font-weight: 800; color: var(--hijau); margin-bottom: .3rem;}
.cocok {color: #15803D;} .belum {color: #A56A00;}
table.mx {width: 100%; border-collapse: collapse; font-size: .84rem; background: var(--card);}
table.mx th, table.mx td {border: 1px solid var(--line); padding: .45rem .55rem; text-align: center;}
table.mx th {background: var(--soft);}
table.mx td.l {text-align: left;}
table.mx td.y {background: var(--lembut); font-weight: 800; color: var(--hijau2);}

.foot {text-align: center; color: var(--muted); font-size: .82rem; margin-top: 3rem; padding-top: 1rem; border-top: 1px solid var(--line);}
div.stButton > button, div.stDownloadButton > button {border-radius: 10px; font-weight: 700;}

/* ---------- Foto & kartu penyakit ---------- */
.fotokartu {background: var(--card); border: 1px solid var(--line); border-radius: 16px; overflow: hidden; height: 100%;
    box-shadow: 0 2px 8px rgba(60,60,20,.05);}
.fotokartu .foto {display: block; width: 100%; aspect-ratio: 4 / 3; object-fit: cover;}
.fotokartu .isi {padding: .9rem 1.05rem 1rem;}
.fotokartu h4 {margin: .55rem 0 .1rem; font-size: 1.05rem;}
.fotokartu .latin {font-style: italic; font-size: .8rem; color: var(--muted); margin-bottom: .45rem;}
.fotokartu p {font-size: .86rem; color: #4A4F3A; margin: 0 0 .5rem; line-height: 1.55;}
.fotokartu .meta {font-size: .78rem; color: var(--muted); border-top: 1px solid var(--line); padding-top: .5rem;}
.foto.kosong {display: flex; flex-direction: column; align-items: center; justify-content: center; aspect-ratio: 4 / 3; color: #fff;
    border-radius: 12px;}
.foto.kosong span {font-size: 1.9rem; font-weight: 800; letter-spacing: .06em;}
.foto.kosong small {opacity: .85; font-size: .75rem;}
.galeri {display: grid; grid-template-columns: 1fr 1fr; gap: .5rem;}
.galeri img {width: 100%; aspect-ratio: 4 / 3; object-fit: cover; border-radius: 12px; border: 1px solid var(--line);}
.galeri img:only-child {grid-column: 1 / -1;}
.infogrid {display: grid; grid-template-columns: 1fr 1fr; gap: .6rem;}
.infogrid div {background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: .7rem .9rem;}
.infogrid small {display: block; color: var(--muted); font-size: .72rem; letter-spacing: .08em; text-transform: uppercase; font-weight: 700;}
.infogrid span {font-size: .88rem; line-height: 1.5; color: #3A3F2C;}
.risiko {background: var(--card); border: 1px solid var(--line); border-top: 4px solid var(--hijau); border-radius: 14px; padding: .9rem 1.1rem; height: 100%;}
.risiko b {display: block; margin-bottom: .35rem;}
.risiko ul {margin: 0; padding-left: 1.1rem; font-size: .86rem; color: #4A4F3A; line-height: 1.6;}
div.stButton > button[kind="secondary"] {background: transparent;}

/* ---------- Grid kartu sama tinggi ---------- */
.grid {display: grid; gap: 1rem; align-items: stretch;}
.g3 {grid-template-columns: repeat(3, minmax(0, 1fr));}
.g4 {grid-template-columns: repeat(4, minmax(0, 1fr));}
@media (max-width: 900px) {.g4 {grid-template-columns: repeat(2, minmax(0, 1fr));} .g3 {grid-template-columns: 1fr;}}
.grid > div {height: 100%; box-sizing: border-box;}
.fotokartu {display: flex; flex-direction: column;}
.fotokartu .isi {display: flex; flex-direction: column; flex: 1;}
.fotokartu .meta {margin-top: auto;}
.fotokartu p {flex-grow: 1;}

/* ---------- Panel daftar & gejala ---------- */
.g2 {grid-template-columns: repeat(2, minmax(0, 1fr));}
@media (max-width: 900px) {.g2 {grid-template-columns: 1fr;}}
.sub {font-weight: 800; font-size: 1.15rem; margin: 1.6rem 0 .7rem; color: var(--teks);}
.sub span {font-weight: 500; font-size: .88rem; color: var(--muted); margin-left: .5rem;}
.panel {background: var(--card); border: 1px solid var(--line); border-radius: 16px; overflow: hidden; box-shadow: 0 2px 8px rgba(60,60,20,.05);}
.panel .hd {padding: .8rem 1.2rem; font-weight: 800; font-size: 1rem; color: #fff;}
.panel ol {list-style: none; margin: 0; padding: .5rem 1.2rem 1rem; counter-reset: n;}
.panel li {position: relative; padding: .7rem 0 .7rem 2.5rem; border-top: 1px dashed var(--line); font-size: .93rem; line-height: 1.6; counter-increment: n;}
.panel li:first-child {border-top: none;}
.panel li:before {content: counter(n); position: absolute; left: 0; top: .72rem; width: 1.7rem; height: 1.7rem; border-radius: 50%;
    background: var(--lembut); color: var(--hijau2); font-weight: 800; font-size: .82rem; display: flex; align-items: center; justify-content: center;}
.gejala-grid {display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .6rem;}
@media (max-width: 900px) {.gejala-grid {grid-template-columns: 1fr;}}
.gj {display: flex; gap: .75rem; align-items: flex-start; background: var(--card); border: 1px solid var(--line); border-left: 4px solid var(--hijau);
    border-radius: 12px; padding: .7rem .9rem; font-size: .9rem; line-height: 1.5;}
.gj b {flex: none; background: var(--lembut); color: var(--hijau2); border-radius: 8px; padding: .12rem .5rem; font-size: .78rem; font-weight: 800;}
.gj.belum {border-left-color: #D4A017; background: #FFFBEE;}
.gj.belum b {background: #FBEBB8; color: #7A5600;}
.pemicu {display: flex; flex-wrap: wrap; gap: .5rem;}
.pemicu span {background: #FFF4D6; border: 1px solid #E3C873; color: #7A5600; border-radius: 999px; padding: .38rem .9rem; font-size: .87rem; font-weight: 600;}

/* ---------- Tata letak ringkas (satu kartu, banyak baris) ---------- */
.jp {margin: .2rem 0 1rem;}
.jp h3 {margin: .5rem 0 .15rem; font-size: 1.8rem; font-weight: 800;}
.jp .l {color: var(--muted); font-size: .92rem;}
.detail, .daftar {background: var(--card); border: 1px solid var(--line); border-radius: 14px; padding: .2rem 1.2rem;}
.dr {display: grid; grid-template-columns: 8rem 1fr; gap: .8rem; padding: .75rem 0; border-top: 1px dashed var(--line); font-size: .92rem; line-height: 1.6;}
.dr:first-child {border-top: none;}
.dr b {font-size: .72rem; text-transform: uppercase; letter-spacing: .08em; color: var(--muted); padding-top: .2rem;}
.dg {display: flex; gap: .9rem; padding: .62rem 0; border-top: 1px dashed var(--line); font-size: .92rem; line-height: 1.55; align-items: baseline;}
.dg:first-child {border-top: none;}
.dg b {flex: none; min-width: 2.7rem; color: var(--hijau2); font-weight: 800; font-size: .82rem;}
.daftar.belum .dg b {color: #A56A00;}
.dua {display: grid; grid-template-columns: 1fr 1fr; background: var(--card); border: 1px solid var(--line); border-radius: 14px; overflow: hidden;}
.dua > div {padding: .95rem 1.3rem 1rem;}
.dua > div + div {border-left: 1px solid var(--line);}
.dua h5 {margin: 0 0 .2rem; font-size: 1.02rem; font-weight: 800;}
.dua ol {list-style: none; margin: 0; padding: 0; counter-reset: n;}
.dua li {position: relative; padding: .65rem 0 .65rem 2.2rem; border-top: 1px dashed var(--line); counter-increment: n; font-size: .92rem; line-height: 1.6;}
.dua li:first-child {border-top: none;}
.dua li:before {content: counter(n); position: absolute; left: 0; top: .7rem; width: 1.6rem; height: 1.6rem; border-radius: 50%;
    background: var(--lembut); color: var(--hijau2); font-weight: 800; font-size: .8rem; display: flex; align-items: center; justify-content: center;}
@media (max-width: 800px) {.dr {grid-template-columns: 1fr; gap: .1rem;} .dua {grid-template-columns: 1fr;} .dua > div + div {border-left: none; border-top: 1px solid var(--line);}}
</style>
"""

# ----------------------------------------------------------------------
# Tema baru: hero foto sawah, tombol pill gelap, kartu kaca (glass)
# ----------------------------------------------------------------------
CSS_BARU = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
:root {
    --navy: #15152B; --navy2: #26264A;
    --bg: #FAFBF7; --card: #FFFFFF; --soft: #F1F4EC; --line: #E3E8DC; --teks: #1A1F16; --muted: #6B7264;
    --hijau: #2F7A3E; --hijau2: #1F5C2E; --lembut: #E6F1DD;
}
html, body, .stApp {font-family: 'Plus Jakarta Sans', sans-serif;}
.stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5,
.stApp input, .stApp textarea, .stApp button p, .stApp td, .stApp th {font-family: 'Plus Jakarta Sans', sans-serif;}
.stApp {background: var(--bg); overflow-x: hidden;}

/* Header / navigasi atas: kaca putih */
header[data-testid="stHeader"] {background: rgba(255,255,255,.82); backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px); border-bottom: 1px solid rgba(0,0,0,.05);}

/* Tombol: pill, primer biru tua seperti contoh */
div.stButton > button, div.stDownloadButton > button {border-radius: 999px; font-weight: 700; padding: .55rem 1.4rem;
    transition: all .2s ease;}
div.stButton > button[kind="primary"], [data-testid="stBaseButton-primary"] {background: var(--navy); border: 1px solid var(--navy); color: #fff;}
div.stButton > button[kind="primary"]:hover, [data-testid="stBaseButton-primary"]:hover {background: var(--navy2); border-color: var(--navy2);
    transform: translateY(-1px); box-shadow: 0 10px 24px rgba(21,21,43,.25);}
div.stButton > button[kind="secondary"]:hover {border-color: var(--navy); color: var(--navy);}

/* ---------- HERO beranda ---------- */
.st-key-hero {position: relative; border-radius: 28px; overflow: hidden; padding: 6rem 2.5rem 2.6rem; min-height: 620px;
    justify-content: center; background-size: cover; background-position: center;
    box-shadow: 0 24px 60px rgba(15,30,20,.18);}
.hero2 {text-align: center; max-width: 900px; margin: 0 auto;}
.hero2 .tag2 {display: inline-block; padding: .4rem 1.1rem; border-radius: 999px; font-size: .82rem; font-weight: 600; color: #fff;
    background: rgba(255,255,255,.16); border: 1px solid rgba(255,255,255,.35); backdrop-filter: blur(8px); margin-bottom: 1.2rem;}
.hero2 h1 {color: #fff !important; font-size: 3.5rem; line-height: 1.15; font-weight: 800; margin: 0 0 1rem; padding: 0;
    letter-spacing: -0.02em; text-shadow: 0 2px 18px rgba(0,0,0,.25);}
.hero2 p {color: rgba(255,255,255,.88); font-size: 1.12rem; line-height: 1.65; margin: 0 auto 1.6rem; max-width: 640px;}
.st-key-hero div.stButton > button {height: 3.4rem; font-size: 1rem;}
.st-key-hero div.stButton > button[kind="primary"], .st-key-hero [data-testid="stBaseButton-primary"] {background: var(--navy); border-color: var(--navy);}
.st-key-hero div.stButton > button[kind="secondary"] {background: rgba(255,255,255,.14); color: #fff; border: 1px solid rgba(255,255,255,.55);
    backdrop-filter: blur(8px);}
.st-key-hero div.stButton > button[kind="secondary"]:hover {background: rgba(255,255,255,.26); color: #fff; border-color: #fff;}
.kaca-grid {display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1.1rem; margin-top: 3.2rem;}
.kaca {display: flex; align-items: center; gap: 1rem; padding: 1.5rem 1.4rem; border-radius: 20px; min-height: 120px;
    background: rgba(255,255,255,.14); border: 1px solid rgba(255,255,255,.38);
    backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px);}
.kaca b {font-size: 2.7rem; font-weight: 800; color: #fff; line-height: 1; letter-spacing: -0.03em;}
.kaca span {font-size: .9rem; color: rgba(255,255,255,.9); line-height: 1.45;}
@media (max-width: 900px) {
    .st-key-hero {padding: 5rem 1.2rem 1.6rem; min-height: 0;}
    .hero2 h1 {font-size: 2.2rem;}
    .kaca-grid {grid-template-columns: repeat(2, minmax(0, 1fr)); margin-top: 2rem;}
    .kaca {flex-direction: column; align-items: flex-start; gap: .4rem;}
    .kaca b {font-size: 2.1rem;}
}

/* ---------- Header halaman lain: banner foto kecil ---------- */
.ph {position: relative; border: none; border-radius: 24px; padding: 2.4rem 2.2rem; margin: .4rem 0 1.8rem;
    background-size: cover; background-position: center; box-shadow: 0 14px 40px rgba(15,30,20,.14);}
.ph .k {color: #D6EDB8; font-weight: 700;}
.ph h1 {color: #fff !important; font-size: 2.3rem; padding: 0;}
.ph p {color: rgba(255,255,255,.88);}

/* ---------- Bagian & kartu ---------- */
.sek {margin: 3.2rem 0 1.1rem;}
.sek h2 {font-size: 1.85rem; letter-spacing: -0.02em;}
.fotokartu, .kartu, .langkah, .pintas, .risiko, .ringkas, .stat, .callout, .panel, .detail, .daftar, .dua {
    border-radius: 20px; border-color: var(--line); box-shadow: 0 8px 26px rgba(20,35,20,.06);}
.fotokartu {transition: transform .2s ease, box-shadow .2s ease;}
.fotokartu:hover {transform: translateY(-4px); box-shadow: 0 18px 40px rgba(20,35,20,.12);}
.langkah .no {background: var(--navy); color: #fff;}
.chip.p {background: var(--navy); border-color: var(--navy);}

/* ---------- Footer gelap ---------- */
.foot {background: var(--navy); color: rgba(255,255,255,.75); border: none; border-radius: 24px; padding: 1.6rem 1rem; margin-top: 3.5rem;}

/* ---------- Sidebar gelap di atas foto sawah ---------- */
[data-testid="stSidebar"] {border-right: none;}
[data-testid="stSidebarNav"]::before {color: #fff;}
[data-testid="stSidebarNav"] span, [data-testid="stSidebarNav"] p,
[data-testid="stSidebarNav"] header, [data-testid="stSidebarNav"] div {color: rgba(255,255,255,.82);}
[data-testid="stSidebarNav"] a {border-radius: 999px; margin: 2px .4rem; padding-left: .9rem;}
[data-testid="stSidebarNav"] a:hover {background: rgba(255,255,255,.12);}
[data-testid="stSidebarNav"] a[aria-current="page"] {background: rgba(255,255,255,.18);
    border: 1px solid rgba(255,255,255,.28);}
[data-testid="stSidebarNav"] a[aria-current="page"] span {color: #fff; font-weight: 700;}
[data-testid="stSidebar"] [data-testid="stSidebarNavSeparator"] {border-color: rgba(255,255,255,.15);}
[data-testid="stSidebar"] button svg, [data-testid="stSidebarHeader"] svg {color: #fff; fill: #fff;}
[data-testid="stSidebarNavViewButton"] span {color: rgba(255,255,255,.8);}
.side-card {background: rgba(255,255,255,.12); border: 1px solid rgba(255,255,255,.3); border-radius: 18px;
    backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px);}
.side-card .t, .side-card .n span {color: rgba(255,255,255,.75);}
.side-card .n {color: #fff;}
.side-card .bar {background: rgba(255,255,255,.2);}
.side-card .bar i {background: #9FD27A;}
.side-info {color: rgba(255,255,255,.65);}
</style>
"""

# Letakkan foto sawah (lanskap) di assets/ dengan salah satu nama ini untuk latar hero.
HERO_KANDIDAT = ["hero.jpg", "hero.jpeg", "hero.png", "hero.webp"]

# Foto sawah (JPEG, base64) tertanam langsung di file ini sebagai latar hero & sidebar.
FOTO_SAWAH = (
    "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAcFBQYFBAcGBgYIBwcICxILCwoKCxYPEA0SGhYbGhkWGRgcICgiHB4mHhgZIzAkJior"
    "LS4tGyIyNTEsNSgsLSz/2wBDAQcICAsJCxULCxUsHRkdLCwsLCwsLCwsLCwsLCwsLCwsLCwsLCwsLCwsLCwsLCwsLCwsLCwsLCws"
    "LCwsLCwsLCz/wAARCAMKBwgDASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUF"
    "BAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVW"
    "V1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi"
    "4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAEC"
    "AxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVm"
    "Z2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq"
    "8vP09fb3+Pn6/9oADAMBAAIRAxEAPwDynNJRmlFegcglJ3p+M0baAEFFOC0uykJjRTsUAVIBQIiK0oFS7aTHNACClpwWl20hjRS4"
    "p22lC0ANApcU/ZSbcUXAbRipAhNAjOelO40MAp1P8sikIxSuMQClC0opw60EjGXAqFjVl/u1UcHNAEkZ5qfqKqRnBq0h4pgGKXFL"
    "mlpDEprNinEUhTNICPOTUqCmBMGpFpAOpaSlFIoUdadTRSk0wuL2pDmhTVa5vY4MhjzSSAsHGKj4J61l/wBpCWXGcCnvdeWM5qxM"
    "0SOKYRVe2v0m4PWrR5GaBETVExqR6hY0EiFqTdTCabmrEThqXdUAal3UWAmzSg1EGpd9IaJT0qM0b80maAFxRSZozQAUUUUwClFF"
    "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"
    "mmhqdvqLF3JE4qYTbRVYNQTVRjczlOxbS7YN1rRt7rIBzWEDzU8UxQ9acqaaFTqtM6iGcMOtOlmCjrWHFdkc5p0t4WHWuV09TvVb"
    "QuyXWOpqs18M/erNmuCx61X3nPWtVTRhKq+hvR3IboatxShhXORTlT1q9DdY71EqZcahtbhRuArNF5701rzjrWDizZTRcuJwinms"
    "C+vCSealurokHmsa4mLE1yVLo3hqRyNvbmkewiuIC5baVqFnwaikkb+8dvcVz6Gpc0zTbW9u5I3k2hFz1rHubd47iRYnyoJHHetS"
    "I28ds88RIcjBXPNZsaOwJqnZ7CVyJ0eNAW70qciriwi5hKk8rUXk7OKYxq1KOlMVeanRMijluS5WGUtS+UaBCfSjkYuZDVq7bMVY"
    "VEkNWoosVXI0Q6iNezuSoq+t1WNEdoqXzyKzlV5TJ1DX+005bisf7SacLsisvrdg5jaE4qVLgVhi9py31P64u5SZ0cc6nvUwkFc8"
    "l5noanW+P96rWKTNFI3QwpCaylvSB96lN6fWtFXiVc0iRTSazvtp9aX7ZVqvElmhmkZgoqkt5mke5zQ60bCLDTc9aia5APWqjzZ6"
    "VCzHNcU6z6EORe+0Z70olGaoK1DTbe9XTrW3Fe5qJIKf5maxhfBOppw1WMnAzXU8TC1rkNtGyOaXOKwv7fVWwFJpT4gT+4aj61FL"
    "c0UtDZlmWKMs3QVnTaoirlcfnWPfao91GUB2qazeema46uKvsO5oXt/LckjIA9qoY2jJNOBAHWmNhhjNee6jk9RpkMsyL3qsz7zV"
    "l7RW5zTFgReM81aaGQMvzDFP2EDNTrEpbmnmJdpGeadwK4k4xSb6mESqMmkKqelIOchBBNSIvfFIFCtUodQMUy1UIiu5sAVKVCDA"
    "pAQDkU4MDyaWrKUuYiKc5qZIgVpSVIp8RA70rMqzKkg2GojLkVaucPwDVM2zkEhhWkYmbiwD80pk4qIQsvU5pSnFVyC5GKbilFxx"
    "Ufk5Gc1JHEn8VPkDkYhmpizZfFWGjtwpA+960yOKONtzfNT5UP2bHGQoKZ9p3U6QrIemBUexM8Cp5UHs2NllxTVkyuakeNSOaYdq"
    "rjFaKKH7JiGYkYqPe3WpI1XpjOaf5Y2kYp8qH7JkSsxWlXefWrUMYCYxSuNvAosHsiAK22kRXzTyWVcnpUDXDKcClyD9kPnjYJmq"
    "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"
)

PAGES = {}
PAGES_JUDUL = {}


# ----------------------------------------------------------------------
# Data & pembantu
# ----------------------------------------------------------------------
@st.cache_resource
def muat_mesin() -> ForwardChaining:
    return ForwardChaining()


def _norm(nama: str) -> str:
    return "".join(c for c in nama.lower() if c.isalnum())


def folder_penyakit(folder: str):
    """Cari folder penyakit di data/dataset/ (juga ditemukan bila berada di dalam subfolder lain)."""
    if not DATASET_DIR.is_dir():
        return None
    langsung = DATASET_DIR / folder
    if langsung.is_dir():
        return langsung
    target = _norm(folder)
    kandidat = sorted(
        (p for p in DATASET_DIR.rglob("*") if p.is_dir() and _norm(p.name) == target),
        key=lambda p: len(p.parts),
    )
    return kandidat[0] if kandidat else None


@st.cache_data(show_spinner=False)
def daftar_gambar(folder: str) -> list:
    path = folder_penyakit(folder)
    if path is None:
        return []
    return sorted(str(p) for p in path.rglob("*") if p.is_file() and p.suffix.lower() in EKSTENSI_GAMBAR)


def contoh_gambar(folder: str, maksimal: int = 3) -> list:
    return daftar_gambar(folder)[:maksimal]


def jumlah_gambar(folder: str) -> int:
    return len(daftar_gambar(folder))


def gambar_utama(folder: str):
    daftar = daftar_gambar(folder)
    return daftar[0] if daftar else None


@st.cache_data(show_spinner=False)
def gambar_data_uri(path: str, lebar: int = 560, tinggi: int = 380) -> str:
    """Ubah gambar menjadi thumbnail JPEG (data URI) dengan rasio seragam untuk kartu HTML."""
    try:
        from PIL import Image, ImageOps

        with Image.open(path) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            im = ImageOps.fit(im, (lebar, tinggi), method=Image.LANCZOS)
            buf = io.BytesIO()
            im.save(buf, "JPEG", quality=82)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:  # noqa: BLE001 - gambar rusak tidak boleh menghentikan halaman
        return ""


def foto_html(folder: str, id_p: str, kelas: str = "foto") -> str:
    """Foto pertama dari dataset penyakit, atau penanda warna bila dataset belum ada."""
    path = gambar_utama(folder)
    uri = gambar_data_uri(path) if path else ""
    if uri:
        return f'<img class="{kelas}" src="{uri}" alt="Contoh daun {nama_pendek(PENYAKIT[id_p]["nama"])}">'
    t = TAMPILAN[id_p]
    return f'<div class="{kelas} kosong" style="background:{t["warna"]}"><span>{t["singkat"]}</span><small>Foto belum tersedia</small></div>'


def galeri_html(folder: str, id_p: str, jumlah: int = 4) -> str:
    uris = [gambar_data_uri(p) for p in contoh_gambar(folder, jumlah)]
    uris = [u for u in uris if u]
    if not uris:
        return foto_html(folder, id_p, "foto")
    return '<div class="galeri">' + "".join(f'<img src="{u}" alt="Contoh daun">' for u in uris) + "</div>"


def gejala_terpilih() -> list:
    """Pilihan gejala; tetap tersimpan walau pengguna pindah halaman."""
    pilihan = st.session_state.get("pilihan", [])
    return [k for k in sorted(GEJALA) if st.session_state.get(f"chk_{k}", k in pilihan)]


def reset_pilihan() -> None:
    for kode in GEJALA:
        st.session_state[f"chk_{kode}"] = False
    st.session_state["pilihan"] = []
    st.session_state.pop("hasil", None)


def muat_contoh() -> None:
    kode_list = CONTOH_KASUS[st.session_state["contoh_pilih"]]
    for kode in GEJALA:
        st.session_state[f"chk_{kode}"] = kode in kode_list
    st.session_state["pilihan"] = list(kode_list)
    st.session_state.pop("hasil", None)


def nama_pendek(nama: str) -> str:
    return nama.split(" (")[0]


def lencana(id_p: str) -> str:
    t = TAMPILAN[id_p]
    return f'<span class="lb" style="background:{t["warna"]}">{t["singkat"]}</span>'


def tombol_kembali() -> None:
    """Tombol kembali ke halaman sebelumnya (atau Beranda bila belum ada riwayat)."""
    riwayat = st.session_state.get("_riwayat_hal", [])
    tujuan = riwayat[-1] if riwayat else "beranda"
    if tujuan not in PAGES:
        tujuan = "beranda"
    nama = PAGES_JUDUL.get(tujuan, "Beranda")
    if st.button(f"← Kembali ke {nama}", key="tombol_kembali", help="Kembali ke halaman sebelumnya"):
        if riwayat:
            riwayat.pop()
        st.session_state["_via_kembali"] = True
        st.switch_page(PAGES[tujuan])


@st.cache_data(show_spinner=False)
def latar_hero() -> str:
    """Nilai CSS background-image: foto assets/hero.* dengan lapisan gelap, atau gradasi 'langit + sawah'."""
    lapisan = "linear-gradient(180deg, rgba(8,18,14,.42) 0%, rgba(8,18,14,.30) 45%, rgba(8,18,14,.62) 100%)"
    for nama in HERO_KANDIDAT:  # foto pengganti opsional di assets/
        path = BASE_DIR / "assets" / nama
        if path.is_file():
            uri = gambar_data_uri(str(path), 1800, 1000)
            if uri:
                return f"{lapisan}, url('{uri}')"
    return f"{lapisan}, url('data:image/jpeg;base64,{FOTO_SAWAH}')"


def gaya_global() -> None:
    """Sidebar memakai foto sawah yang sama dengan lapisan gelap agar menyatu dengan hero."""
    st.markdown(
        "<style>[data-testid='stSidebar'] {background-image: "
        "linear-gradient(180deg, rgba(10,22,16,.86), rgba(10,22,16,.93)), "
        f"url('data:image/jpeg;base64,{FOTO_SAWAH}'); background-size: cover; background-position: 60% center;}}</style>",
        unsafe_allow_html=True,
    )


def judul_halaman(bagian: str, judul: str, sub: str) -> None:
    tombol_kembali()
    st.markdown(
        f'<div class="ph" style="background-image:{latar_hero()}"><div class="k">{bagian}</div><h1>{judul}</h1><p>{sub}</p></div>',
        unsafe_allow_html=True,
    )


def sub_judul(judul: str, ket: str = "") -> None:
    st.markdown(f'<div class="sub">{judul}<span>{ket}</span></div>', unsafe_allow_html=True)


def panel_html(judul: str, items: list, warna: str) -> str:
    butir = "".join(f"<li>{i}</li>" for i in items)
    return f'<div class="panel"><div class="hd" style="background:{warna}">{judul}</div><ol>{butir}</ol></div>'


def gejala_grid_html(kodes: list, kelas: str = "") -> str:
    baris = "".join(f'<div class="dg"><b>{k}</b><span>{GEJALA[k]["nama"]}</span></div>' for k in kodes)
    return f'<div class="daftar {kelas}">{baris}</div>'


def detail_html(baris: list) -> str:
    isi = "".join(f'<div class="dr"><b>{label}</b><span>{teks}</span></div>' for label, teks in baris if teks)
    return f'<div class="detail">{isi}</div>'


def dua_panel_html(j1: str, items1: list, w1: str, j2: str, items2: list, w2: str) -> str:
    def kolom(j, items, w):
        return f'<div><h5 style="color:{w}">{j}</h5><ol>' + "".join(f"<li>{i}</li>" for i in items) + "</ol></div>"

    return f'<div class="dua">{kolom(j1, items1, w1)}{kolom(j2, items2, w2)}</div>'


def judul_penyakit(id_p: str) -> None:
    data, t = PENYAKIT[id_p], TAMPILAN[id_p]
    st.markdown(
        f'<div class="jp">{lencana(id_p)} <span class="badge" style="background:{t["warna"]}">{data["jenis_penyebab"]}</span>'
        f'<h3>{data["nama"]}</h3><div class="l"><i>{data["nama_latin"]}</i></div></div>',
        unsafe_allow_html=True,
    )


def pemicu_html(items: list) -> str:
    return '<div class="pemicu">' + "".join(f"<span>{i}</span>" for i in items) + "</div>"


def seksi(judul: str, sub: str = "") -> None:
    st.markdown(f'<div class="sek"><h2>{judul}</h2><span>{sub}</span></div>', unsafe_allow_html=True)


def kepala_hasil(id_p: str, status: str, keterangan: str) -> None:
    data = PENYAKIT[id_p]
    st.markdown(
        f'<div class="hasil" style="border-left-color:{TAMPILAN[id_p]["warna"]}">'
        f'<div class="s">{status}</div><h3>{data["nama"]}</h3>'
        f'<div class="l"><i>{data["nama_latin"]}</i> · {keterangan}</div></div>',
        unsafe_allow_html=True,
    )


def stat_kartu(label: str, angka, warna: str = "#2F7A3E") -> str:
    return (
        f'<div class="stat" style="border-left-color:{warna}"><div class="label">{label}</div>'
        f'<div class="angka">{angka}</div></div>'
    )


def callout(judul: str, isi: str) -> None:
    st.markdown(f'<div class="callout"><div class="t">{judul.upper()}</div><p>{isi}</p></div>', unsafe_allow_html=True)


def chip_kode(kode: str) -> str:
    kelas = {"G": "", "K": " k", "P": " p"}.get(kode[0], "")
    return f'<span class="chip{kelas}" title="{_nama_kode(kode)}">{kode}</span>'


def _nama_kode(kode: str) -> str:
    if kode in GEJALA:
        return GEJALA[kode]["nama"]
    if kode in FAKTA_ANTARA:
        return FAKTA_ANTARA[kode]
    if kode in PENYAKIT:
        return PENYAKIT[kode]["nama"]
    return kode


def bar_html(label: str, nilai: float, warna: str, id_p: str = "") -> str:
    awal = lencana(id_p) if id_p else ""
    return (
        f'<div class="barrow"><div class="bl">{awal}<span>{label}</span></div><div class="track">'
        f'<div class="fill" style="width:{nilai * 100:.0f}%;background:{warna}"></div></div>'
        f'<div class="bv">{nilai:.0%}</div></div>'
    )


def gauge_html(persen: float, warna: str) -> str:
    return f'<div class="gauge" style="--p:{persen * 100:.0f};--c:{warna}"><span>{persen:.0%}</span></div>'


def penyakit_utama(hasil):
    """(id, kecocokan, status) penyakit teratas, atau None."""
    if hasil.terdiagnosa:
        p = hasil.penyakit[0]
        return p["id"], p["kecocokan"], "Terdiagnosa"
    if hasil.dugaan:
        d = hasil.dugaan[0]
        return d["id"], d["kecocokan"], "Prediksi"
    return None


def tingkat_keyakinan(hasil) -> tuple:
    """Kembalikan (label, warna) berdasarkan jumlah aturan terpicu dan kecocokan gejala khas."""
    if hasil.terdiagnosa:
        p = hasil.penyakit[0]
        if len(p["aturan_terpicu"]) >= 2 or p["kecocokan"] >= 0.8:
            return "Tinggi", "#2F7A3E"
        return "Sedang", "#B98A0B"
    if hasil.dugaan:
        return "Rendah", "#D9731F"
    return "Tidak ada", "#C2493A"


def putaran_memori(hasil) -> list:
    """Susun isi working memory setelah setiap putaran inferensi."""
    memori = list(hasil.gejala_input)
    hasil_putaran = []
    for no in sorted({l.putaran for l in hasil.jejak}):
        aturan = [l for l in hasil.jejak if l.putaran == no]
        for l in aturan:
            if l.kesimpulan not in memori:
                memori.append(l.kesimpulan)
        hasil_putaran.append({"putaran": no, "aturan": aturan, "memori": list(memori)})
    return hasil_putaran


def tampil_jejak(mesin: ForwardChaining, hasil) -> None:
    langkah = putaran_memori(hasil)
    if not langkah:
        st.write("Tidak ada aturan yang terpicu; hasil berasal dari kecocokan gejala.")
        return
    st.markdown("**Fakta awal:** " + "".join(chip_kode(k) for k in hasil.gejala_input), unsafe_allow_html=True)
    for p in langkah:
        baris = ""
        for l in p["aturan"]:
            premis = " <b>DAN</b> ".join(f"<code>{k}</code>" for k in l.premis)
            baris += (
                f'<div class="jejak"><b>{l.id_aturan}</b>: JIKA {premis} MAKA <code>{l.kesimpulan}</code> '
                f"({mesin._nama(l.kesimpulan)})</div>"
            )
        st.markdown(
            f'<div class="putaran"><div class="h">Putaran {p["putaran"]}</div>{baris}'
            f'<div style="margin-top:.4rem"><span class="belum">Working memory:</span> '
            f'{"".join(chip_kode(k) for k in p["memori"])}</div></div>',
            unsafe_allow_html=True,
        )
    st.caption("Inferensi berhenti ketika tidak ada aturan baru yang dapat dipicu.")


def buat_laporan(mesin: ForwardChaining, hasil) -> str:
    baris = [
        "LAPORAN DIAGNOSA PENYAKIT DAUN PADI (Forward Chaining)",
        f"Waktu: {datetime.now():%d-%m-%Y %H:%M}",
        "",
        "Gejala dipilih:",
        *[f"  - {k}: {GEJALA[k]['nama']}" for k in hasil.gejala_input],
        "",
    ]
    if hasil.terdiagnosa:
        for p in hasil.penyakit:
            data = PENYAKIT[p["id"]]
            baris += [
                f"Hasil: {data['nama']} ({data['nama_latin']})",
                f"Aturan terpicu: {', '.join(p['aturan_terpicu'])}",
                f"Kecocokan gejala khas: {p['kecocokan']:.0%}",
                "Penanganan:",
                *[f"  - {t}" for t in data["penanganan"]],
                "Pencegahan:",
                *[f"  - {t}" for t in data["pencegahan"]],
                "",
            ]
    else:
        baris.append("Hasil: belum ada aturan yang terpenuhi penuh (prediksi berdasarkan kecocokan gejala).")
        baris += [f"  Prediksi: {d['nama']} ({d['kecocokan']:.0%})" for d in hasil.dugaan]
        baris.append("")
    label, _ = tingkat_keyakinan(hasil)
    baris += [f"Tingkat keyakinan: {label}", "", "Jejak inferensi:", *[f"  {t}" for t in mesin.jelaskan(hasil)]]
    baris += ["", "Catatan: konfirmasikan dengan penyuluh pertanian setempat."]
    return "\n".join(baris)


def sidebar_info() -> None:
    n = len(gejala_terpilih())
    persen = int(n / len(GEJALA) * 100)
    st.sidebar.markdown(
        f'<div class="side-card"><div class="t">Gejala dipilih</div>'
        f'<div class="n">{n} <span>/ {len(GEJALA)}</span></div>'
        f'<div class="bar"><i style="width:{persen}%"></i></div></div>'
        '<div class="side-info" style="margin-top:.7rem">Sistem Pakar Diagnosa Penyakit Daun Padi</div>',
        unsafe_allow_html=True,
    )


def footer_situs() -> None:
    st.markdown(
        '<div class="foot">Sistem Pakar Diagnosa Penyakit Daun Padi · Forward Chaining</div>',
        unsafe_allow_html=True,
    )


def _aturan_ke_penyakit(aturan: dict):
    """Penyakit yang pada akhirnya dituju oleh sebuah aturan (mengikuti fakta antara)."""
    tujuan = aturan["maka"]
    dilihat = set()
    while tujuan in FAKTA_ANTARA and tujuan not in dilihat:
        dilihat.add(tujuan)
        lanjut = [a["maka"] for a in ATURAN if tujuan in a["jika"]]
        if not lanjut:
            return None
        tujuan = lanjut[0]
    return tujuan if tujuan in PENYAKIT else None


# ----------------------------------------------------------------------
# Halaman: Pengantar
# ----------------------------------------------------------------------
def gaya_beranda() -> None:
    """CSS khusus Beranda: latar hero, hero selebar layar, header kaca gelap di atas foto."""
    st.markdown(f"<style>.st-key-hero {{background-image: {latar_hero()};}}</style>", unsafe_allow_html=True)


def halaman_beranda() -> None:
    gaya_beranda()
    with st.container(key="hero"):
        st.markdown(
            '<div class="hero2"><div class="tag2">Sistem Pakar · Forward Chaining</div>'
            "<h1>Diagnosa penyakit daun padi dari gejala yang Anda amati</h1>"
            "<p>Pilih gejala yang tampak pada tanaman. Sistem menelusuri aturan untuk menyimpulkan "
            "penyakit, lengkap dengan saran penanganan dan pencegahan.</p></div>",
            unsafe_allow_html=True,
        )
        _, b1, b2, _ = st.columns([1.3, 1, 1, 1.3])
        if b1.button("Mulai Diagnosa  →", type="primary", use_container_width=True, key="hero_mulai"):
            st.switch_page(PAGES["diagnosa"])
        if b2.button("Baca Panduan", use_container_width=True, key="hero_panduan"):
            st.switch_page(PAGES["panduan"])
        statistik = [
            (len(PENYAKIT), "Jenis penyakit daun padi yang dapat didiagnosa."),
            (len(GEJALA), "Gejala teramati sebagai fakta awal penalaran."),
            (len(ATURAN), "Aturan produksi JIKA–MAKA di basis pengetahuan."),
            (len(FAKTA_ANTARA), "Fakta antara untuk inferensi berantai."),
        ]
        st.markdown(
            '<div class="kaca-grid">'
            + "".join(f'<div class="kaca"><b>{angka}</b><span>{ket}</span></div>' for angka, ket in statistik)
            + "</div>",
            unsafe_allow_html=True,
        )

    seksi("Jenis penyakit daun padi", "Empat penyakit yang dapat didiagnosa sistem")
    kartu = []
    for id_p, data in PENYAKIT.items():
        t = TAMPILAN[id_p]
        ringkas = data["deskripsi"].split(". ")[0].rstrip(".") + "."
        kartu.append(
            f'<div class="fotokartu">{foto_html(data["folder_dataset"], id_p)}<div class="isi">'
            f'<div>{lencana(id_p)} <span class="badge" style="background:{t["warna"]}">{data["jenis_penyebab"].split(" (")[0]}</span></div>'
            f'<h4>{nama_pendek(data["nama"])}</h4><div class="latin">{data["nama_latin"].split(" (")[0].split(" dan ")[0]}</div>'
            f'<p>{ringkas}</p><div class="meta">{len(data["gejala"])} gejala khas</div></div></div>'
        )
    st.markdown('<div class="grid g4">' + "".join(kartu) + "</div>", unsafe_allow_html=True)
    if not any(gambar_utama(d["folder_dataset"]) for d in PENYAKIT.values()):
        st.caption("Foto penyakit akan tampil otomatis setelah dataset diletakkan di folder data/dataset/.")
    if st.button("Lihat detail semua penyakit"):
        st.switch_page(PAGES["penyakit"])

    seksi("Cara kerja", "Tiga langkah sederhana")
    langkah = [
        ("Pilih gejala", "Centang gejala yang terlihat pada daun atau tanaman padi Anda."),
        ("Sistem menalar", "Gejala menjadi fakta awal; aturan dipicu berulang sampai tidak ada fakta baru."),
        ("Terima hasil", "Penyakit, tingkat keyakinan, penanganan, dan pencegahan ditampilkan."),
    ]
    st.markdown(
        '<div class="grid g3">'
        + "".join(
            f'<div class="langkah"><div class="no">{no}</div><b>{judul}</b><span>{isi}</span></div>'
            for no, (judul, isi) in enumerate(langkah, 1)
        )
        + "</div>",
        unsafe_allow_html=True,
    )

    seksi("Kondisi yang memicu penyakit", "Waspadai faktor berikut di lahan Anda")
    risiko = []
    for id_p, data in PENYAKIT.items():
        poin = "".join(f"<li>{k}</li>" for k in data.get("kondisi_pendukung", []))
        risiko.append(f'<div class="risiko" style="border-top-color:{TAMPILAN[id_p]["warna"]}"><b>{nama_pendek(data["nama"])}</b><ul>{poin}</ul></div>')
    st.markdown('<div class="grid g4">' + "".join(risiko) + "</div>", unsafe_allow_html=True)

    seksi("Mulai dari mana?", "Pilih sesuai kebutuhan Anda")
    pintas = [
        ("Diagnosa tanaman", "Pilih gejala dan dapatkan hasil beserta saran penanganan.", "diagnosa", "Buka Diagnosa"),
        ("Pelajari penyakit", "Ciri, penyebab, penanganan, dan pencegahan tiap penyakit.", "penyakit", "Lihat Penyakit"),
        ("Basis pengetahuan", "Gejala dan aturan yang dipakai sistem untuk menalar.", "gejala", "Lihat Pengetahuan"),
    ]
    st.markdown(
        '<div class="grid g3">'
        + "".join(f'<div class="pintas"><b>{judul}</b><span>{isi}</span></div>' for judul, isi, _, _ in pintas)
        + "</div>",
        unsafe_allow_html=True,
    )
    for kol, (_, _, tujuan, tombol) in zip(st.columns(3), pintas):
        if kol.button(tombol, key=f"pintas_{tujuan}", use_container_width=True):
            st.switch_page(PAGES[tujuan])

    seksi("Pertanyaan umum")
    with st.expander("Apa itu Forward Chaining?"):
        st.write("Metode penalaran maju (data-driven): mulai dari fakta yang diketahui (gejala), lalu aturan JIKA–MAKA dipicu berantai sampai menghasilkan kesimpulan (penyakit).")
    with st.expander("Apakah sistem ini mengenali foto daun?"):
        st.write("Tidak. Diagnosa memakai gejala yang Anda pilih. Foto pada website hanya contoh visual untuk membantu mengenali gejala.")
    with st.expander("Seberapa dapat dipercaya hasilnya?"):
        st.write("Hasil adalah pendukung keputusan. Lihat halaman Pengujian Sistem, dan konfirmasikan dengan penyuluh pertanian sebelum bertindak di lapangan.")
    with st.expander("Bagaimana jika gejala saya tidak cocok dengan aturan mana pun?"):
        st.write("Sistem tetap menampilkan prediksi berdasarkan kecocokan gejala, dengan tingkat keyakinan rendah. Tambahkan gejala lain agar hasil lebih pasti.")


def halaman_panduan() -> None:
    judul_halaman("Mulai", "Panduan", "Cara memakai sistem, tips pengamatan, istilah penting, dan pertanyaan umum.")
    t1, t2, t3, t4, t5 = st.tabs(["Cara pakai", "Tips pengamatan", "Istilah", "FAQ", "Tentang sistem"])
    with t1:
        for no, (judul, isi) in enumerate(
            [
                ("Amati tanaman", "Periksa daun dan tanaman padi. Catat bentuk bercak, warna daun, kondisi cuaca, dan ada tidaknya wereng."),
                ("Buka halaman Diagnosa", "Pilih menu Diagnosa di sidebar. Anda juga bisa memuat contoh kasus untuk mencoba."),
                ("Centang gejala", "Pilih semua gejala yang sesuai. Gunakan kolom pencarian untuk menemukan gejala dengan cepat."),
                ("Tekan Diagnosa", "Sistem menjalankan Forward Chaining dan menampilkan hasil, tingkat keyakinan, dan jejak inferensi."),
                ("Periksa gejala tambahan", "Lihat daftar gejala yang belum dipilih pada tab Analisis gejala untuk memastikan hasil."),
                ("Simpan hasil", "Unduh laporan (.txt) atau lihat riwayat dan unduh sebagai .csv."),
            ],
            1,
        ):
            st.markdown(f'<div class="langkah" style="margin-bottom:.6rem"><div class="no">{no}</div><b>{judul}</b><span>{isi}</span></div>', unsafe_allow_html=True)
    with t2:
        st.markdown(
            """
**Agar pengamatan lebih akurat**
- Amati di pagi hari saat cahaya cukup, dan periksa beberapa rumpun, bukan satu tanaman saja.
- Perhatikan **bentuk dan warna bercak** (belah ketupat, bulat, atau garis memanjang dari tepi daun).
- Catat **kondisi cuaca**: lembap, berkabut, malam dingin, atau habis hujan disertai angin.
- Periksa **tanaman secara keseluruhan**: kerdil, anakan berkurang, atau daun menguning-oranye.
- Cari **wereng hijau** di pangkal tanaman bila daun menguning dan tanaman kerdil.
- Bandingkan dengan **foto contoh** pada halaman Galeri Dataset.
- Bila gejala tampak campuran, pilih semua yang terlihat lalu cek analisis pada hasil.
"""
        )
    with t3:
        for istilah, arti in [
            ("Gejala (G)", "Ciri yang teramati pada tanaman. Menjadi fakta awal bagi mesin inferensi."),
            ("Fakta antara (K)", "Kesimpulan sementara hasil sebuah aturan, dipakai aturan lain."),
            ("Penyakit (P)", "Kesimpulan akhir sistem."),
            ("Aturan produksi", "Pernyataan JIKA–MAKA. Semua premis harus terpenuhi (DAN)."),
            ("Working memory", "Kumpulan fakta yang sedang diketahui sistem; bertambah setiap aturan terpicu."),
            ("Forward Chaining", "Penalaran maju: dari fakta menuju kesimpulan."),
            ("Kecocokan gejala khas", "Persentase gejala khas sebuah penyakit yang Anda pilih."),
            ("Tingkat keyakinan", "Tinggi bila ≥2 aturan terpicu atau kecocokan ≥80%; Sedang bila ada aturan terpicu; Rendah bila hanya prediksi."),
            ("Terdiagnosa", "Minimal satu aturan terpenuhi penuh."),
            ("Prediksi", "Belum ada aturan terpenuhi; hasil diurutkan dari kecocokan gejala khas."),
        ]:
            st.markdown(f"**{istilah}** — {arti}")
    with t4:
        with st.expander("Apa bedanya Terdiagnosa dan Prediksi?"):
            st.write("Terdiagnosa: minimal satu aturan terpenuhi penuh. Prediksi: belum ada aturan terpenuhi, hasil diurutkan dari kecocokan gejala khas.")
        with st.expander("Apakah sistem mengenali foto daun?"):
            st.write("Tidak. Diagnosa memakai gejala yang dipilih. Foto pada Galeri Dataset hanya contoh visual.")
        with st.expander("Mengapa hasil bisa lebih dari satu penyakit?"):
            st.write("Jika gejala yang dipilih memenuhi aturan dari beberapa penyakit, semuanya ditampilkan, diurutkan dari aturan terpicu terbanyak.")
        with st.expander("Seberapa akurat sistem ini?"):
            st.write("Lihat halaman Pengujian Sistem. Basis pengetahuan masih perlu divalidasi pakar sebelum dipakai di lapangan.")
        with st.expander("Bagaimana menambah gambar dataset?"):
            st.write("Letakkan gambar .jpg atau .png di data/dataset/ pada subfolder Bacterialblight, Blast, Brownspot, dan Tungro, lalu muat ulang halaman.")
    with t5:
        st.markdown(
            """
**Struktur proyek**
- `app.py` — antarmuka Streamlit
- `knowledge/` — basis pengetahuan (`gejala.py`, `penyakit.py`, `aturan.py`)
- `engine/forward_chaining.py` — mesin inferensi
- `data/dataset/` — citra contoh tiap penyakit
- `tests/` — pengujian mesin inferensi

**Teknologi:** Python dan Streamlit.
"""
        )


def coba_gejala_khas(id_p: str) -> None:
    kode_list = PENYAKIT[id_p]["gejala"]
    for kode in GEJALA:
        st.session_state[f"chk_{kode}"] = kode in kode_list
    st.session_state["pilihan"] = list(kode_list)
    st.session_state.pop("hasil", None)


def halaman_penyakit() -> None:
    judul_halaman("Pengetahuan", "Tentang Penyakit", "Ciri, penyebab, kondisi pemicu, penanganan, dan pencegahan tiap penyakit daun padi.")
    tabs = st.tabs([nama_pendek(d["nama"]) for d in PENYAKIT.values()])
    for tab, (id_p, data) in zip(tabs, PENYAKIT.items()):
        with tab:
            judul_penyakit(id_p)
            kiri, kanan = st.columns([1.1, 1.5], gap="large")
            with kiri:
                st.markdown(galeri_html(data["folder_dataset"], id_p), unsafe_allow_html=True)
                if not gambar_utama(data["folder_dataset"]):
                    st.caption(f"Foto akan tampil dari folder data/dataset/{data['folder_dataset']}/")
            with kanan:
                st.write(data["deskripsi"])
                st.markdown(
                    detail_html(
                        [
                            ("Penyebab", data["jenis_penyebab"]),
                            ("Fase rawan", data.get("fase_rawan")),
                            ("Penularan", data.get("penularan")),
                            ("Dampak", data.get("dampak")),
                            ("Cara membedakan", data.get("pembeda")),
                        ]
                    ),
                    unsafe_allow_html=True,
                )
            sub_judul("Gejala khas", f"{len(data['gejala'])} gejala yang menandai penyakit ini")
            st.markdown(gejala_grid_html(data["gejala"]), unsafe_allow_html=True)
            if data.get("kondisi_pendukung"):
                sub_judul("Kondisi pemicu", "faktor yang membuat penyakit mudah muncul")
                st.markdown(pemicu_html(data["kondisi_pendukung"]), unsafe_allow_html=True)
            sub_judul("Penanganan dan pencegahan")
            st.markdown(
                dua_panel_html("Penanganan", data["penanganan"], TAMPILAN[id_p]["warna"], "Pencegahan", data["pencegahan"], "#2F7A3E"),
                unsafe_allow_html=True,
            )
            st.write("")
            if st.button("Coba diagnosa dengan gejala khas penyakit ini", key=f"coba_{id_p}", on_click=coba_gejala_khas, args=(id_p,)):
                st.switch_page(PAGES["diagnosa"])


def halaman_dataset() -> None:
    judul_halaman("Data dan Evaluasi", "Galeri Dataset", "Citra daun padi untuk setiap penyakit, dibaca dari folder data/dataset/.")
    total = sum(jumlah_gambar(d["folder_dataset"]) for d in PENYAKIT.values())
    if not total:
        st.info(
            "Belum ada gambar. Letakkan dataset di data/dataset/ dengan subfolder "
            "Bacterialblight, Blast, Brownspot, dan Tungro."
        )
    kolom = st.columns(5)
    kolom[0].markdown(stat_kartu("Total gambar", total, "#2F7A3E"), unsafe_allow_html=True)
    for kol, (id_p, data) in zip(kolom[1:], PENYAKIT.items()):
        kol.markdown(stat_kartu(nama_pendek(data["nama"]), jumlah_gambar(data["folder_dataset"]), TAMPILAN[id_p]["warna"]), unsafe_allow_html=True)
    if total:
        seksi("Proporsi dataset")
        for id_p, data in PENYAKIT.items():
            n = jumlah_gambar(data["folder_dataset"])
            st.markdown(bar_html(f"{nama_pendek(data['nama'])} ({n})", n / total, TAMPILAN[id_p]["warna"], id_p), unsafe_allow_html=True)
    st.write("")
    jumlah = st.slider("Jumlah gambar ditampilkan per penyakit", 4, 40, 12, step=4)
    tabs = st.tabs([nama_pendek(d["nama"]) for d in PENYAKIT.values()])
    for tab, (id_p, data) in zip(tabs, PENYAKIT.items()):
        with tab:
            gambar = daftar_gambar(data["folder_dataset"])
            lokasi = folder_penyakit(data["folder_dataset"])
            st.caption(f"{len(gambar)} gambar · folder: {lokasi if lokasi else data['folder_dataset'] + ' (tidak ditemukan)'}")
            if not gambar:
                st.write("Belum ada gambar pada folder ini.")
                continue
            tampil = gambar[:jumlah]
            for baris in range(0, len(tampil), 4):
                for kol, g in zip(st.columns(4), tampil[baris : baris + 4]):
                    kol.image(g, use_container_width=True, caption=Path(g).name)
            if len(gambar) > len(tampil):
                st.caption(f"Menampilkan {len(tampil)} dari {len(gambar)} gambar.")


# ----------------------------------------------------------------------
# Halaman: Basis pengetahuan
# ----------------------------------------------------------------------
def halaman_pengetahuan() -> None:
    judul_halaman("Pengetahuan", "Gejala dan Aturan", "Isi basis pengetahuan: gejala, fakta antara, penyakit, dan aturan JIKA–MAKA.")
    t1, t2, t3, t4 = st.tabs(["Gejala", "Fakta dan penyakit", "Matriks gejala–penyakit", "Aturan produksi"])
    with t1:
        pilih = st.selectbox("Filter kategori", ["Semua"] + KATEGORI)
        baris = [
            {"Kode": k, "Gejala": v["nama"], "Kategori": v["kategori"], "Dipakai oleh": ", ".join(i for i, p in PENYAKIT.items() if k in p["gejala"]) or "-"}
            for k, v in sorted(GEJALA.items())
            if pilih == "Semua" or v["kategori"] == pilih
        ]
        st.dataframe(baris, hide_index=True, use_container_width=True)
    with t2:
        st.markdown("#### Fakta antara")
        st.dataframe([{"Kode": k, "Keterangan": v} for k, v in FAKTA_ANTARA.items()], hide_index=True, use_container_width=True)
        st.markdown("#### Penyakit (kesimpulan akhir)")
        st.dataframe(
            [{"Kode": k, "Penyakit": v["nama"], "Penyebab": v["jenis_penyebab"], "Gejala khas": ", ".join(v["gejala"])} for k, v in PENYAKIT.items()],
            hide_index=True,
            use_container_width=True,
        )
    with t3:
        st.caption("Tanda Ya berarti gejala tersebut adalah gejala khas penyakit.")
        kepala = "".join(f'<th style="color:{TAMPILAN[i]["warna"]}">{nama_pendek(d["nama"])}</th>' for i, d in PENYAKIT.items())
        isi = ""
        for k, v in sorted(GEJALA.items()):
            sel = "".join('<td class="y">Ya</td>' if k in d["gejala"] else "<td></td>" for d in PENYAKIT.values())
            isi += f'<tr><td class="l"><b>{k}</b> {v["nama"]}</td>{sel}</tr>'
        st.markdown(f'<table class="mx"><tr><th>Gejala</th>{kepala}</tr>{isi}</table>', unsafe_allow_html=True)
    with t4:
        callout(
            "Cara membaca",
            "Kode <b>G</b> = gejala, <b>K</b> = fakta antara, <b>P</b> = penyakit. Seluruh premis dihubungkan dengan DAN. "
            "Aturan boleh memakai fakta antara sebagai premis sehingga terjadi inferensi berantai.",
        )
        kolom = st.columns(len(PENYAKIT))
        for kol, (id_p, data) in zip(kolom, PENYAKIT.items()):
            n = sum(1 for a in ATURAN if _aturan_ke_penyakit(a) == id_p)
            kol.markdown(stat_kartu(f"Aturan {nama_pendek(data['nama'])}", n, TAMPILAN[id_p]["warna"]), unsafe_allow_html=True)
        st.write("")
        cari = st.text_input("Cari aturan atau kode", placeholder="mis. G01, K01, R05")
        for id_p, data in PENYAKIT.items():
            daftar = [a for a in ATURAN if _aturan_ke_penyakit(a) == id_p]
            if cari:
                q = cari.strip().upper()
                daftar = [a for a in daftar if q in a["id"] or q in a["maka"] or any(q in k for k in a["jika"])]
                if not daftar:
                    continue
            with st.expander(f"{data['nama']} · {len(daftar)} aturan", expanded=bool(cari)):
                for a in daftar:
                    premis = " DAN ".join(f"<code>{k}</code>" for k in a["jika"])
                    st.markdown(f'<div class="aturan"><b>{a["id"]}</b> · JIKA {premis} MAKA <code>{a["maka"]}</code></div>', unsafe_allow_html=True)
        seksi("Tabel seluruh aturan")
        st.dataframe(
            [{"Aturan": a["id"], "JIKA (DAN)": " ∧ ".join(a["jika"]), "MAKA": a["maka"], "Penyakit": _aturan_ke_penyakit(a) or "-"} for a in ATURAN],
            hide_index=True,
            use_container_width=True,
        )


def dot_aturan(filter_id) -> tuple:
    terpilih = [a for a in ATURAN if filter_id is None or _aturan_ke_penyakit(a) == filter_id]
    baris = [
        "digraph G {",
        "rankdir=LR;",
        'bgcolor="transparent";',
        'node [fontname="Helvetica", fontsize=11, style=filled, color="#2F6B49"];',
        'edge [color="#4E8A68", arrowsize=0.7];',
    ]
    dipakai = []
    for a in terpilih:
        rid = a["id"]
        baris.append(f'{rid} [label="{rid}", shape=circle, fillcolor="#F6C453", fontsize=9, width=0.45, fixedsize=true];')
        for k in a["jika"]:
            baris.append(f"{k} -> {rid};")
            dipakai.append(k)
        baris.append(f'{rid} -> {a["maka"]};')
        dipakai.append(a["maka"])
    for kode in dict.fromkeys(dipakai):
        if kode in PENYAKIT:
            warna = TAMPILAN[kode]["warna"]
            baris.append(f'{kode} [label="{nama_pendek(PENYAKIT[kode]["nama"])}", shape=box, style="rounded,filled", fillcolor="{warna}", fontcolor="white", fontsize=12];')
        elif kode in FAKTA_ANTARA:
            baris.append(f'{kode} [label="{kode}", shape=ellipse, fillcolor="#9ED8EA"];')
        else:
            baris.append(f'{kode} [label="{kode}", shape=box, fillcolor="#C9EBB0"];')
    baris.append("}")
    return "\n".join(baris), list(dict.fromkeys(dipakai))


def halaman_mesin(mesin: ForwardChaining) -> None:
    judul_halaman("Pengetahuan", "Mesin Inferensi", "Cara Forward Chaining (penalaran maju) bekerja: simulasi langkah demi langkah dan graf aturan.")
    st.markdown(
        '<div class="alur"><div class="k">Gejala (fakta awal)</div><div class="p">→</div>'
        '<div class="k">Cocokkan aturan</div><div class="p">→</div>'
        '<div class="k">Fakta baru</div><div class="p">→</div>'
        '<div class="k">Ulangi sampai tidak ada fakta baru</div><div class="p">→</div>'
        '<div class="k">Penyakit</div></div>',
        unsafe_allow_html=True,
    )
    tab_sim, tab_graf = st.tabs(["Simulasi", "Graf aturan"])
    with tab_sim:
        awal = {f"Gejala khas {nama_pendek(d['nama'])}": d["gejala"] for d in PENYAKIT.values()}
        awal["Kosongkan (pilih sendiri)"] = []
        skenario = st.selectbox("Mulai dari skenario", list(awal))
        pilihan = st.multiselect(
            "Gejala (fakta awal)",
            options=sorted(GEJALA),
            default=awal[skenario],
            format_func=lambda k: f"{k} — {GEJALA[k]['nama']}",
            key=f"ms_{skenario}",
        )
        if not pilihan:
            st.info("Pilih minimal satu gejala untuk memulai simulasi.")
        else:
            hasil = mesin.diagnosa(pilihan)
            tampil_jejak(mesin, hasil)
            if hasil.terdiagnosa:
                st.success("Kesimpulan: " + ", ".join(p["nama"] for p in hasil.penyakit))
            elif hasil.dugaan:
                st.warning(f"Belum ada kesimpulan pasti. Prediksi terdekat: {hasil.dugaan[0]['nama']} ({hasil.dugaan[0]['kecocokan']:.0%}).")
            else:
                st.error("Tidak ada penyakit yang cocok dengan gejala ini.")
    with tab_graf:
        st.caption("Gejala (hijau), fakta antara (biru), penyakit (berwarna). Lingkaran kuning adalah aturan (DAN).")
        pilihan_graf = {"Semua penyakit": None, **{nama_pendek(d["nama"]): i for i, d in PENYAKIT.items()}}
        nama = st.selectbox("Tampilkan aturan untuk", list(pilihan_graf))
        dot, kode_dipakai = dot_aturan(pilihan_graf[nama])
        st.graphviz_chart(dot, use_container_width=True)
        with st.expander("Keterangan kode pada graf"):
            for k in kode_dipakai:
                if k not in PENYAKIT:
                    st.markdown(f"- `{k}` {_nama_kode(k)}")


def kartu_penyakit(id_p: str, status: str, keterangan: str, kecocokan: float, gejala_input: list) -> None:
    data = PENYAKIT[id_p]
    kepala_hasil(id_p, status, keterangan)
    kiri, kanan = st.columns([3, 2])
    with kiri:
        st.write(data["deskripsi"])
        tab_a, tab_b, tab_c = st.tabs(["Penanganan", "Pencegahan", "Analisis gejala"])
        with tab_a:
            st.markdown(panel_html("Penanganan", data["penanganan"], TAMPILAN[id_p]["warna"]), unsafe_allow_html=True)
        with tab_b:
            st.markdown(panel_html("Pencegahan", data["pencegahan"], "#2F7A3E"), unsafe_allow_html=True)
        with tab_c:
            cocok = [k for k in data["gejala"] if k in gejala_input]
            belum = [k for k in data["gejala"] if k not in gejala_input]
            if cocok:
                sub_judul("Gejala khas yang cocok", f"{len(cocok)} dari {len(data['gejala'])}")
                st.markdown(gejala_grid_html(cocok), unsafe_allow_html=True)
            if belum:
                sub_judul("Belum dipilih", "periksa pada tanaman untuk memastikan")
                st.markdown(gejala_grid_html(belum, "belum"), unsafe_allow_html=True)
    with kanan:
        with st.container(border=True):
            st.metric("Kecocokan gejala khas", f"{kecocokan:.0%}")
            st.progress(kecocokan)
        gambar = contoh_gambar(data["folder_dataset"])
        if gambar:
            st.image(gambar, width=140)
        else:
            st.caption(f"Belum ada gambar untuk folder {data['folder_dataset']} di data/dataset/")


def tampilkan_hasil(mesin: ForwardChaining, hasil) -> None:
    st.divider()
    seksi("Hasil Diagnosa")
    utama = penyakit_utama(hasil)
    label, warna_k = tingkat_keyakinan(hasil)
    g, r = st.columns([1, 3])
    if utama:
        id_u, kec, status = utama
        t = TAMPILAN[id_u]
        g.markdown(gauge_html(kec, t["warna"]), unsafe_allow_html=True)
        g.caption("Kecocokan gejala khas")
        r.markdown(
            f'<div class="ringkas"><div class="t">{status}</div>'
            f'<div class="n">{PENYAKIT[id_u]["nama"]}</div>'
            f'<span class="badge" style="background:{warna_k}">Keyakinan {label}</span><br><br>'
            f'<span class="t">Gejala dipilih ({len(hasil.gejala_input)})</span><br>'
            + "".join(chip_kode(k) for k in hasil.gejala_input)
            + "</div>",
            unsafe_allow_html=True,
        )
    else:
        r.markdown(
            '<div class="ringkas"><div class="t">Hasil</div><div class="n">Tidak ada penyakit yang cocok</div>'
            + "".join(chip_kode(k) for k in hasil.gejala_input)
            + "</div>",
            unsafe_allow_html=True,
        )

    if hasil.terdiagnosa:
        for p in hasil.penyakit:
            kartu_penyakit(p["id"], "Terdiagnosa", f"aturan terpicu: {', '.join(p['aturan_terpicu'])}", p["kecocokan"], hasil.gejala_input)
    elif hasil.dugaan:
        utama_d = hasil.dugaan[0]
        st.info(
            "Gejala yang dipilih belum memenuhi satu pun aturan secara lengkap, sehingga hasil "
            "di bawah adalah **prediksi** berdasarkan kecocokan gejala. Tambahkan gejala lain untuk hasil yang lebih pasti."
        )
        kartu_penyakit(utama_d["id"], "Prediksi utama", "berdasarkan kecocokan gejala", utama_d["kecocokan"], hasil.gejala_input)
    else:
        st.warning("Gejala yang dipilih tidak cocok dengan penyakit mana pun. Periksa kembali gejala atau konsultasikan dengan penyuluh pertanian.")

    seksi("Perbandingan kecocokan semua penyakit")
    for id_p, nilai in sorted(hasil.kecocokan.items(), key=lambda x: -x[1]):
        st.markdown(bar_html(nama_pendek(PENYAKIT[id_p]["nama"]), nilai, TAMPILAN[id_p]["warna"], id_p), unsafe_allow_html=True)

    with st.expander("Jejak inferensi Forward Chaining"):
        tampil_jejak(mesin, hasil)

    st.download_button(
        "Unduh laporan (.txt)",
        buat_laporan(mesin, hasil),
        file_name="laporan_diagnosa_padi.txt",
        mime="text/plain",
    )


def simpan_riwayat(hasil) -> None:
    utama = penyakit_utama(hasil)
    if hasil.terdiagnosa:
        nama, jenis = ", ".join(p["nama"] for p in hasil.penyakit), "Terdiagnosa"
    elif utama:
        nama, jenis = hasil.dugaan[0]["nama"], "Prediksi"
    else:
        nama, jenis = "-", "Tidak cocok"
    st.session_state.setdefault("riwayat", []).append(
        {
            "Waktu": datetime.now().strftime("%d-%m-%Y %H:%M:%S"),
            "Gejala": ", ".join(hasil.gejala_input),
            "Hasil": nama,
            "Kode": utama[0] if utama else "-",
            "Jenis": jenis,
            "Kecocokan": f"{utama[1]:.0%}" if utama else "-",
            "Keyakinan": tingkat_keyakinan(hasil)[0],
        }
    )


def halaman_diagnosa() -> None:
    mesin = muat_mesin()
    judul_halaman("Diagnosa", "Diagnosa Tanaman", "Centang gejala yang teramati pada tanaman padi Anda, lalu tekan Diagnosa.")

    pilihan_lama = st.session_state.get("pilihan", [])
    for kode in GEJALA:
        if f"chk_{kode}" not in st.session_state:
            st.session_state[f"chk_{kode}"] = kode in pilihan_lama

    tab_manual, tab_contoh = st.tabs(["Pilih gejala", "Contoh kasus"])
    with tab_contoh:
        st.write("Muat contoh gejala untuk mencoba sistem tanpa mengisi manual.")
        st.selectbox("Contoh kasus", list(CONTOH_KASUS), key="contoh_pilih")
        st.button("Muat contoh ke form", on_click=muat_contoh)
        st.caption("Setelah dimuat, buka tab Pilih gejala lalu tekan Diagnosa.")

    terpilih = []
    with tab_manual:
        kiri, kanan = st.columns([2.5, 1])
        cari = kiri.text_input("Cari gejala", key="cari_gejala", placeholder="mis. bercak, wereng, kering")
        q = cari.strip().lower()
        tampil_kode = set()
        for kategori, daftar in gejala_per_kategori().items():
            visible = [k for k in daftar if not q or q in GEJALA[k]["nama"].lower() or q in k.lower()]
            tampil_kode.update(visible)
            if not visible:
                continue
            with kiri.container(border=True):
                warna = WARNA_KATEGORI.get(kategori, "#2F7A3E")
                st.markdown(f'<span class="badge" style="background:{warna}">{kategori}</span>', unsafe_allow_html=True)
                for kode in visible:
                    if st.checkbox(f"{kode} — {GEJALA[kode]['nama']}", key=f"chk_{kode}"):
                        terpilih.append(kode)
        terpilih += [k for k in pilihan_lama if k not in tampil_kode]  # gejala tersaring tetap terpilih
        terpilih = sorted(set(terpilih))
        st.session_state["pilihan"] = terpilih
        if q and not tampil_kode:
            kiri.warning("Tidak ada gejala yang cocok dengan pencarian.")

        with kanan.container(border=True):
            st.markdown("**Ringkasan pilihan**")
            st.metric("Gejala dipilih", f"{len(terpilih)} / {len(GEJALA)}")
            st.progress(len(terpilih) / len(GEJALA))
            st.markdown("".join(chip_kode(k) for k in terpilih) or "_Belum ada gejala dipilih_", unsafe_allow_html=True)
            diklik = st.button("Diagnosa", type="primary", use_container_width=True)
            st.button("Reset", on_click=reset_pilihan, use_container_width=True)

    if diklik:
        if not terpilih:
            st.session_state.pop("hasil", None)
            st.warning("Pilih minimal satu gejala terlebih dahulu.")
        else:
            hasil = mesin.diagnosa(terpilih)
            st.session_state["hasil"] = hasil
            simpan_riwayat(hasil)

    if "hasil" in st.session_state:
        tampilkan_hasil(mesin, st.session_state["hasil"])


def riwayat_csv(riwayat: list) -> bytes:
    buf = io.StringIO()
    penulis = csv.DictWriter(buf, fieldnames=list(riwayat[0]))
    penulis.writeheader()
    penulis.writerows(riwayat)
    return buf.getvalue().encode("utf-8-sig")


def halaman_riwayat() -> None:
    judul_halaman("Diagnosa", "Riwayat Diagnosa", "Daftar diagnosa pada sesi ini (hilang jika halaman dimuat ulang).")
    riwayat = st.session_state.get("riwayat", [])
    if not riwayat:
        st.info("Belum ada diagnosa. Buka halaman Diagnosa untuk memulai.")
        return
    k = st.columns(3)
    k[0].markdown(stat_kartu("Total diagnosa", len(riwayat), "#2F7A3E"), unsafe_allow_html=True)
    k[1].markdown(stat_kartu("Terdiagnosa", sum(r["Jenis"] == "Terdiagnosa" for r in riwayat), "#1B8A94"), unsafe_allow_html=True)
    k[2].markdown(stat_kartu("Prediksi", sum(r["Jenis"] == "Prediksi" for r in riwayat), "#D9731F"), unsafe_allow_html=True)
    seksi("Sebaran hasil")
    for id_p, data in PENYAKIT.items():
        n = sum(r["Kode"] == id_p for r in riwayat)
        st.markdown(bar_html(f"{nama_pendek(data['nama'])} ({n})", n / len(riwayat), TAMPILAN[id_p]["warna"], id_p), unsafe_allow_html=True)
    seksi("Tabel riwayat")
    st.dataframe(list(reversed(riwayat)), hide_index=True, use_container_width=True)
    a, b, _ = st.columns([1.4, 1.2, 4])
    a.download_button("Unduh riwayat (.csv)", riwayat_csv(riwayat), file_name="riwayat_diagnosa_padi.csv", mime="text/csv")
    if b.button("Hapus riwayat"):
        st.session_state["riwayat"] = []
        st.rerun()


def jalankan_pengujian(mesin: ForwardChaining) -> list:
    kasus = []
    for id_p, data in PENYAKIT.items():
        g = data["gejala"]
        variasi = [("Semua gejala khas", g), ("3 gejala pertama", g[:3]), ("3 gejala terakhir", g[-3:])]
        terlihat = []
        for nama, daftar in variasi:
            kunci = tuple(sorted(daftar))
            if kunci in terlihat:
                continue
            terlihat.append(kunci)
            hasil = mesin.diagnosa(daftar)
            utama = penyakit_utama(hasil)
            prediksi = utama[0] if utama else None
            kasus.append(
                {
                    "Skenario": f"{nama_pendek(data['nama'])} — {nama}",
                    "Gejala": ", ".join(sorted(daftar)),
                    "Diharapkan": id_p,
                    "Hasil sistem": prediksi or "-",
                    "Jenis": utama[2] if utama else "-",
                    "Benar": "Benar" if prediksi == id_p else "Salah",
                }
            )
    return kasus


def halaman_uji(mesin: ForwardChaining) -> None:
    judul_halaman("Data dan Evaluasi", "Pengujian Sistem", "Gejala khas tiap penyakit dimasukkan ke mesin inferensi, lalu hasilnya dibandingkan dengan yang diharapkan.")
    kasus = jalankan_pengujian(mesin)
    benar = sum(k["Benar"] == "Benar" for k in kasus)
    akurasi = benar / len(kasus)
    k = st.columns(3)
    k[0].markdown(stat_kartu("Jumlah skenario uji", len(kasus), "#1B8A94"), unsafe_allow_html=True)
    k[1].markdown(stat_kartu("Hasil benar", benar, "#2F7A3E"), unsafe_allow_html=True)
    k[2].markdown(stat_kartu("Akurasi", f"{akurasi:.0%}", "#F0A81C"), unsafe_allow_html=True)
    seksi("Akurasi per penyakit")
    for id_p, data in PENYAKIT.items():
        sub = [x for x in kasus if x["Diharapkan"] == id_p]
        nilai = sum(x["Benar"] == "Benar" for x in sub) / len(sub)
        st.markdown(bar_html(nama_pendek(data["nama"]), nilai, TAMPILAN[id_p]["warna"], id_p), unsafe_allow_html=True)
    seksi("Detail skenario")
    st.dataframe(kasus, hide_index=True, use_container_width=True)
    callout(
        "Catatan",
        "Pengujian ini memeriksa konsistensi basis pengetahuan terhadap gejala khasnya sendiri, "
        "bukan validasi dengan data lapangan. Untuk validasi sebenarnya, bandingkan dengan diagnosa pakar atau penyuluh pertanian.",
    )


# ----------------------------------------------------------------------
# Navigasi
# ----------------------------------------------------------------------
def halaman_aktif(navigasi):
    """Kunci halaman yang sedang dibuka (untuk riwayat tombol kembali)."""
    for kunci, hal in PAGES.items():
        if hal is navigasi:
            return kunci
    path = getattr(navigasi, "url_path", None) or ""
    for kunci, hal in PAGES.items():
        if (getattr(hal, "url_path", None) or "") == path:
            return kunci
    return None


def main() -> None:
    st.markdown(CSS + CSS_BARU, unsafe_allow_html=True)
    gaya_global()
    mesin = muat_mesin()
    logo = BASE_DIR / "assets" / "favicon.png"
    if logo.is_file() and hasattr(st, "logo"):
        try:
            st.logo(str(logo), size="large")
        except TypeError:
            st.logo(str(logo))

    PAGES["beranda"] = st.Page(halaman_beranda, title="Beranda", icon=":material/home:", url_path="beranda", default=True)
    PAGES["panduan"] = st.Page(halaman_panduan, title="Panduan", icon=":material/menu_book:", url_path="panduan")
    PAGES["diagnosa"] = st.Page(halaman_diagnosa, title="Diagnosa", icon=":material/stethoscope:", url_path="diagnosa")
    PAGES["riwayat"] = st.Page(halaman_riwayat, title="Riwayat Diagnosa", icon=":material/history:", url_path="riwayat")
    PAGES["penyakit"] = st.Page(halaman_penyakit, title="Tentang Penyakit", icon=":material/eco:", url_path="penyakit")
    PAGES["gejala"] = st.Page(halaman_pengetahuan, title="Gejala dan Aturan", icon=":material/rule:", url_path="pengetahuan")
    PAGES["mesin"] = st.Page(lambda: halaman_mesin(mesin), title="Mesin Inferensi", icon=":material/account_tree:", url_path="mesin")
    PAGES["dataset"] = st.Page(halaman_dataset, title="Galeri Dataset", icon=":material/photo_library:", url_path="dataset")
    PAGES["uji"] = st.Page(lambda: halaman_uji(mesin), title="Pengujian Sistem", icon=":material/fact_check:", url_path="uji")

    menu = {
        "Mulai": [PAGES["beranda"], PAGES["panduan"]],
        "Diagnosa": [PAGES["diagnosa"], PAGES["riwayat"]],
        "Pengetahuan": [PAGES["penyakit"], PAGES["gejala"], PAGES["mesin"]],
        "Data dan Evaluasi": [PAGES["dataset"], PAGES["uji"]],
    }
    navigasi = st.navigation(menu)  # menu tetap di sidebar
    for kunci, hal in PAGES.items():
        PAGES_JUDUL[kunci] = hal.title if hasattr(hal, "title") else kunci
    sekarang = halaman_aktif(navigasi)
    if sekarang:
        sebelumnya = st.session_state.get("_sekarang")
        if sebelumnya != sekarang:
            if st.session_state.pop("_via_kembali", False):
                pass  # riwayat sudah dikurangi saat tombol kembali ditekan
            elif sebelumnya:
                st.session_state.setdefault("_riwayat_hal", []).append(sebelumnya)
            st.session_state["_sekarang"] = sekarang
    sidebar_info()
    navigasi.run()
    footer_situs()


main()
