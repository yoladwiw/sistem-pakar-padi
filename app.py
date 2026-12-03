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
</style>
"""

# Letakkan foto sawah (lanskap) di assets/ dengan salah satu nama ini untuk latar hero.
HERO_KANDIDAT = ["hero.jpg", "hero.jpeg", "hero.png", "hero.webp"]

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
    for nama in HERO_KANDIDAT:
        path = BASE_DIR / "assets" / nama
        if path.is_file():
            uri = gambar_data_uri(str(path), 1800, 1000)
            if uri:
                return f"{lapisan}, url('{uri}')"
    return (
        f"{lapisan}, radial-gradient(ellipse at 70% 20%, rgba(255,255,255,.18), transparent 55%), "
        "linear-gradient(180deg, #32424F 0%, #4A6461 28%, #2E6B36 52%, #4C9A2D 78%, #3B7E24 100%)"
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
    css = f".st-key-hero {{background-image: {latar_hero()};}}"
    if st.session_state.get("_nav_atas"):
        css += """
        .st-key-hero {width: 100vw !important; max-width: 100vw !important; margin-left: calc(50% - 50vw);
            margin-top: -4.5rem; border-radius: 0 0 36px 36px; min-height: 100vh;
            padding: 8.5rem max(2.5rem, calc(50vw - 640px)) 3rem !important;}
        header[data-testid="stHeader"] {background: rgba(12,20,16,.30); border-bottom: 1px solid rgba(255,255,255,.12);}
        header[data-testid="stHeader"] a, header[data-testid="stHeader"] a *,
        header[data-testid="stHeader"] button, header[data-testid="stHeader"] button * {color: #fff !important;}
        @media (max-width: 900px) {.st-key-hero {padding: 6rem 1.2rem 2rem !important; min-height: 0;}}
        """
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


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
    try:  # menu di atas seperti contoh (Streamlit >= 1.46)
        navigasi = st.navigation(menu, position="top")
        st.session_state["_nav_atas"] = True
    except TypeError:  # versi lama: tetap di sidebar
        navigasi = st.navigation(menu)
        st.session_state["_nav_atas"] = False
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
    if not st.session_state["_nav_atas"]:
        sidebar_info()
    navigasi.run()
    footer_situs()


main()
