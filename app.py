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

# Tema terang bawaan Streamlit diatur langsung dari sini (tidak perlu .streamlit/config.toml),
# supaya tabel, kotak isian, checkbox, dan slider ikut serasi dengan latar foto sawah.
for _kunci, _nilai in {
    "theme.base": "light",
    "theme.primaryColor": "#2F7A3E",
    "theme.backgroundColor": "#F4F8EF",
    "theme.secondaryBackgroundColor": "#E9F1E1",
    "theme.textColor": "#1B2A1F",
}.items():
    try:
        st._config.set_option(_kunci, _nilai)
    except Exception:  # noqa: BLE001 - versi Streamlit lain: abaikan, CSS tetap berlaku
        pass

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
    initial_sidebar_state="auto",  # terbuka di laptop, tertutup otomatis di HP,
)

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

/* =====================================================================
   TEMA TERANG: foto sawah cerah + kartu putih kaca + teks gelap
   ===================================================================== */
:root {
    --navy: #15152B;
    --teks: #1B2A1F;
    --muted: #5A6B5D;
    --kaca: rgba(255,255,255,.82);      /* latar kartu */
    --kaca2: rgba(255,255,255,.95);     /* kartu saat disorot */
    --garis: rgba(31,70,40,.13);        /* garis tepi kartu */
    --garis2: rgba(31,70,40,.09);       /* garis pemisah di dalam kartu */
    --hijau: #2F7A3E;
    --hijau2: #23602F;
    --lembut: #E3F1D6;
    --kuning: #A87405;
    --blur: blur(12px);
    --bayang: 0 6px 20px rgba(31,70,40,.09);
}
html, body, .stApp, .stApp button, .stApp input, .stApp textarea, .stApp select {font-family: 'Plus Jakarta Sans', sans-serif;}
.stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp td, .stApp th,
.stApp input, .stApp textarea, .stApp button p, [data-testid="stMarkdownContainer"] div,
[data-testid="stMarkdownContainer"] span:not([class*="material"]) {font-family: 'Plus Jakarta Sans', sans-serif;}
.stApp {color: var(--teks); background-color: #F4F8EF; background-size: cover; background-position: center top;
    background-attachment: fixed; overflow-x: hidden;}
.block-container {padding: 2.6rem 2.5rem 2rem; max-width: 1280px;}
h1, h2, h3, h4, h5, h6 {color: var(--teks) !important; letter-spacing: -0.015em;}
a {color: var(--hijau);}

/* ---------- Teks bawaan Streamlit ---------- */
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li,
[data-testid="stWidgetLabel"] p, [data-testid="stCheckbox"] label p,
[data-testid="stMetricLabel"] p, [data-testid="stMetricValue"], [data-testid="stExpander"] summary p {color: var(--teks);}
[data-testid="stCaptionContainer"] {color: var(--muted) !important;}
.stApp code {background: var(--lembut); color: var(--hijau2); border-radius: 6px; padding: .05rem .35rem;}
hr, [data-testid="stDivider"] {border-color: var(--garis) !important;}

/* ---------- Header atas Streamlit: transparan ---------- */
header[data-testid="stHeader"] {background: transparent;}

/* ---------- Tombol: pill ---------- */
div.stButton button, div.stDownloadButton button {
    border-radius: 999px; font-weight: 700; padding: .55rem 1.4rem; transition: all .2s ease;
    background: #fff; color: var(--teks); border: 1px solid var(--garis);}
div.stButton button:hover, div.stDownloadButton button:hover {border-color: var(--hijau); color: var(--hijau2);
    transform: translateY(-1px); box-shadow: 0 6px 16px rgba(31,70,40,.12);}
[data-testid="stBaseButton-secondary"] p {color: inherit;}
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primary"]:focus, [data-testid="stBaseButton-primary"]:active {
    background: var(--navy) !important; border: 1px solid var(--navy) !important; color: #fff !important;}
[data-testid="stBaseButton-primary"] p {color: #fff !important;}
[data-testid="stBaseButton-primary"]:hover {background: #26264A !important; border-color: #26264A !important;
    box-shadow: 0 10px 24px rgba(21,21,43,.25);}

/* ---------- Input, pilihan, tab, expander, pesan ---------- */
[data-baseweb="select"] > div, [data-baseweb="input"] > div, .stTextInput input {background: #fff !important;
    border-color: var(--garis) !important; border-radius: 14px !important;}
[data-baseweb="tag"] {background: var(--lembut) !important; border: 1px solid #C5E0AE; border-radius: 999px !important;}
[data-baseweb="tag"] span, [data-baseweb="tag"] svg {color: var(--hijau2) !important; fill: var(--hijau2) !important;}
[data-baseweb="tab-list"] {gap: .3rem; border-bottom: 1px solid var(--garis);}
button[data-baseweb="tab"] {background: transparent; padding: .5rem .9rem;}
button[data-baseweb="tab"] p {color: var(--muted); font-weight: 600;}
button[data-baseweb="tab"][aria-selected="true"] p {color: var(--hijau2); font-weight: 800;}
[data-baseweb="tab-highlight"] {background: var(--hijau) !important;}
[data-baseweb="tab-border"] {background: transparent !important;}
[data-testid="stExpander"] details {background: var(--kaca); border: 1px solid var(--garis); border-radius: 18px;
    backdrop-filter: var(--blur); -webkit-backdrop-filter: var(--blur);}
[data-testid="stAlert"], [data-testid="stAlertContainer"] {border-radius: 16px !important;}
[data-testid="stMetric"] {background: #fff; border: 1px solid var(--garis); border-radius: 18px; padding: .9rem 1.1rem;}
[data-testid="stDataFrame"], [data-testid="stTable"] {border-radius: 16px; overflow: hidden; border: 1px solid var(--garis);}
[data-testid="stGraphVizChart"] {background: #fff; border: 1px solid var(--garis); border-radius: 20px; padding: 1rem;}
[data-testid="stImage"] img {border-radius: 16px;}

/* ---------- Sidebar: kaca putih ---------- */
[data-testid="stSidebar"] {background: rgba(255,255,255,.80) !important; border-right: 1px solid var(--garis);
    backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);}
section[data-testid="stSidebar"][aria-expanded="true"] {width: 17rem !important; min-width: 17rem !important;}
[data-testid="stSidebarHeader"] {padding: .6rem 1rem .2rem; height: auto; min-height: 0;}
[data-testid="stSidebarNav"] {padding-bottom: 0; margin-bottom: 0;}
[data-testid="stSidebarNav"]::before {content: "Sistem Pakar Padi"; display: block; font-weight: 800; font-size: 1.15rem;
    color: var(--hijau2); padding: .9rem 1rem .5rem;}
[data-testid="stSidebarNav"] ul {padding-bottom: .2rem;}
[data-testid="stSidebarNav"] a {border-radius: 999px; margin: 2px .4rem; padding-left: .9rem;}
[data-testid="stSidebarNav"] a:hover {background: rgba(47,122,62,.08);}
[data-testid="stSidebarNav"] a[aria-current="page"] {background: var(--lembut); border: 1px solid #C5E0AE;}
[data-testid="stSidebarNav"] a[aria-current="page"] span {color: var(--hijau2); font-weight: 700;}
[data-testid="stSidebarUserContent"] {padding-top: .4rem; padding-bottom: 1rem;}
[data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"] {gap: .5rem;}
.side-card {background: #fff; border: 1px solid var(--garis); border-radius: 18px; padding: .8rem 1rem; box-shadow: var(--bayang);}
.side-card .t {font-size: .72rem; letter-spacing: .1em; text-transform: uppercase; color: var(--muted); font-weight: 700;}
.side-card .n {font-size: 1.6rem; font-weight: 800; line-height: 1.25; color: var(--teks);}
.side-card .n span {font-size: .85rem; font-weight: 600; color: var(--muted);}
.side-card .bar {height: 6px; background: #E4EBDD; border-radius: 99px; margin-top: .45rem; overflow: hidden;}
.side-card .bar i {display: block; height: 100%; background: var(--hijau); border-radius: 99px;}
.side-info {font-size: .82rem; color: var(--muted); line-height: 1.5;}

/* ---------- Kartu: satu gaya untuk semua kotak ---------- */
.kartu, .pintas, .langkah, .hasil, .ringkas, .putaran, .aturan, .jejak, .fotokartu, .infogrid div, .risiko, .panel,
.gj, .detail, .daftar, .dua, .stat, .callout, .ringkasan, .alur .k, .ph, .foot, [class*="st-key-kotak_"] {
    background: var(--kaca); border: 1px solid var(--garis); color: var(--teks);
    backdrop-filter: var(--blur); -webkit-backdrop-filter: var(--blur); box-shadow: var(--bayang);}
[class*="st-key-kotak_"] {border-radius: 22px !important; padding: 1.1rem 1.2rem !important;}
[class*="st-key-kotak_"] [class*="st-key-kotak_"] {box-shadow: none;}

/* ---------- Beranda: hero foto ---------- */
.st-key-hero {position: relative; border-radius: 30px; overflow: hidden; padding: 3.6rem 2.5rem 2.4rem;
    justify-content: flex-start; background-size: cover; background-position: center 60%;
    box-shadow: 0 24px 54px rgba(31,70,40,.22);}
.hero2 {text-align: center; max-width: 920px; margin: 0 auto;}
.hero2 .tag2 {display: inline-block; padding: .4rem 1.1rem; border-radius: 999px; font-size: .82rem; font-weight: 600; color: #fff;
    background: rgba(255,255,255,.20); border: 1px solid rgba(255,255,255,.45); backdrop-filter: blur(8px); margin-bottom: 1.1rem;}
.hero2 h1 {color: #fff !important; font-size: 3.3rem; line-height: 1.12; font-weight: 800; margin: 0 0 1rem; padding: 0;
    letter-spacing: -0.025em; text-shadow: 0 2px 18px rgba(0,30,10,.45);}
.hero2 p {color: #fff; font-size: 1.1rem; line-height: 1.65; margin: 0 auto 1.5rem; max-width: 640px; text-shadow: 0 1px 10px rgba(0,30,10,.5);}
.st-key-hero div.stButton button {height: 3.1rem; font-size: 1rem;}
.st-key-hero [data-testid="stBaseButton-secondary"] {background: rgba(255,255,255,.92); color: var(--navy); border-color: #fff;}
.kaca-grid {display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1rem; margin-top: 2.6rem;}
.kaca {display: flex; align-items: center; gap: 1rem; padding: 1.3rem; border-radius: 22px; min-height: 104px;
    background: rgba(255,255,255,.20); border: 1px solid rgba(255,255,255,.45);
    backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px);}
.kaca b {font-size: 2.8rem; font-weight: 800; color: #fff; line-height: 1; letter-spacing: -0.03em; text-shadow: 0 2px 10px rgba(0,30,10,.35);}
.kaca span {font-size: .9rem; color: #fff; line-height: 1.45; text-shadow: 0 1px 8px rgba(0,30,10,.45);}
/* sisa gaya beranda lama (bila masih dipakai) */
.tag {display: inline-block; background: var(--lembut); color: var(--hijau2); border-radius: 999px; padding: .28rem .9rem;
    font-size: .8rem; font-weight: 700; margin-bottom: 1rem;}
.hero-h {font-size: 2.7rem; line-height: 1.15; font-weight: 800; margin: 0 0 .9rem;}
.hero-h span {color: var(--hijau);}
.hero-p {font-size: 1.08rem; line-height: 1.7; color: var(--muted); margin: 0 0 1.3rem; max-width: 560px;}
.ringkasan {border-radius: 22px; padding: 1.1rem 1.5rem;}
.ringkasan .t {font-size: .74rem; letter-spacing: .14em; font-weight: 800; color: var(--muted); margin-bottom: .3rem;}
.ringkasan .r {display: flex; justify-content: space-between; align-items: center; padding: .75rem 0; border-top: 1px solid var(--garis2); font-size: .95rem;}
.ringkasan .r:first-of-type {border-top: none;}
.ringkasan .r b {font-size: 1.5rem; color: var(--hijau2);}

/* ---------- Judul halaman & bagian ---------- */
.st-key-tombol_kembali {margin-bottom: -.4rem;}
.st-key-tombol_kembali button {padding: .3rem 1rem !important; min-height: 0;}
.st-key-tombol_kembali button p {font-size: .85rem;}
.ph {margin: .2rem 0 1.5rem; padding: 1.6rem 2rem 1.5rem; border-radius: 24px; border-left: 6px solid var(--hijau);}
.ph .k {display: inline-block; font-size: .72rem; letter-spacing: .12em; text-transform: uppercase; font-weight: 800;
    color: var(--hijau2); background: var(--lembut); border-radius: 999px; padding: .3rem .9rem;}
.ph h1 {margin: .6rem 0 .3rem; font-size: 2.2rem; font-weight: 800; padding: 0;}
.ph p {margin: 0; color: var(--muted); font-size: 1rem; max-width: 760px;}
.sek {margin: 2.6rem 0 1rem;}
.sek h2 {margin: 0 !important; font-size: 1.65rem !important; font-weight: 800 !important; padding: 0 !important; line-height: 1.25;}
.sek h2 span, .sek h2 a {font-size: inherit !important; color: var(--teks) !important;}
.sek > span, .sek span:not(h2 span) {color: var(--muted); font-size: .98rem;}
.sub {font-weight: 800; font-size: 1.2rem; margin: 1.8rem 0 .8rem;}
.sub span {font-weight: 500; font-size: .88rem; color: var(--muted); margin-left: .5rem;}

/* ---------- Komponen kecil ---------- */
.lb {display: inline-flex; align-items: center; justify-content: center; min-width: 2.5rem; height: 1.6rem; padding: 0 .55rem;
    border-radius: 999px; color: #fff; font-size: .72rem; font-weight: 800; letter-spacing: .04em;}
.badge {display: inline-block; padding: .18rem .8rem; border-radius: 999px; font-size: .76rem; font-weight: 700; color: #fff;}
.stat {border-left: 5px solid var(--hijau); border-radius: 20px; padding: 1rem 1.25rem;}
.stat .label {font-size: .85rem; color: var(--muted);}
.stat .angka {font-size: 2.2rem; font-weight: 800; line-height: 1.2;}
.callout {border-left: 5px solid var(--hijau); border-radius: 18px; padding: 1rem 1.3rem; margin: 1rem 0;}
.callout .t {font-size: .72rem; letter-spacing: .14em; font-weight: 800; color: var(--hijau); margin-bottom: .25rem;}
.callout p {margin: 0; line-height: 1.65;}
.kartu {border-radius: 22px; padding: 1.2rem 1.3rem; height: 100%;}
.kartu h4 {margin: .7rem 0 .1rem; font-size: 1.05rem;}
.kartu .latin {font-style: italic; font-size: .8rem; color: var(--muted); margin-bottom: .4rem;}
.kartu p {font-size: .88rem; color: var(--muted); margin: .5rem 0 0; line-height: 1.55;}
.pintas {border-radius: 22px; padding: 1.2rem 1.3rem .7rem; margin-bottom: .5rem; height: 100%;}
.pintas b {display: block; font-size: 1.05rem; margin-bottom: .2rem;}
.pintas span {font-size: .88rem; color: var(--muted); line-height: 1.5; display: block; margin-bottom: .6rem;}
.chip {display: inline-block; background: var(--lembut); color: var(--hijau2); border: 1px solid #C5E0AE; border-radius: 999px;
    padding: .14rem .65rem; font-size: .8rem; font-weight: 700; margin: .15rem .2rem .15rem 0;}
.chip.k {background: #FBEFC6; color: #7A5600; border-color: #E8CF83;}
.chip.p {background: var(--navy); color: #fff; border-color: var(--navy);}
.langkah {border-radius: 22px; padding: 1.2rem 1.3rem; height: 100%;}
.langkah .no {display: inline-flex; width: 2rem; height: 2rem; border-radius: 50%; background: var(--navy); color: #fff;
    align-items: center; justify-content: center; font-weight: 800; font-size: .9rem; margin-bottom: .6rem;}
.langkah b {display: block; margin-bottom: .15rem;}
.langkah span {font-size: .88rem; color: var(--muted); line-height: 1.55;}
.alur {display: flex; flex-wrap: wrap; align-items: center; gap: .5rem; margin: .3rem 0 1.2rem;}
.alur .k {border-radius: 999px; padding: .5rem 1rem; font-weight: 600; font-size: .88rem; box-shadow: none;}
.alur .p {color: var(--hijau); font-weight: 800;}

/* ---------- Hasil diagnosa ---------- */
.hasil {border-left: 6px solid var(--hijau); border-radius: 20px; padding: 1.1rem 1.5rem; margin: .6rem 0 1rem;}
.hasil .s {font-size: .74rem; letter-spacing: .12em; text-transform: uppercase; font-weight: 800; color: var(--muted);}
.hasil h3 {margin: .1rem 0 .15rem; font-size: 1.6rem; font-weight: 800;}
.hasil .l {font-size: .88rem; color: var(--muted);}
.gauge {--p: 0; --c: #2F7A3E; width: 132px; height: 132px; border-radius: 50%; position: relative; margin: .2rem auto;
    background: conic-gradient(var(--c) calc(var(--p) * 1%), #E4EBDD 0); display: flex; align-items: center; justify-content: center;}
.gauge:before {content: ""; position: absolute; inset: 12px; border-radius: 50%; background: #fff;}
.gauge span {position: relative; font-size: 1.7rem; font-weight: 800; color: var(--teks);}
.ringkas {border-radius: 20px; padding: 1.1rem 1.4rem; height: 100%;}
.ringkas .t {color: var(--muted); font-size: .76rem; text-transform: uppercase; letter-spacing: .1em;}
.ringkas .n {font-size: 1.6rem; font-weight: 800; margin: .1rem 0 .4rem;}
.barrow {display: flex; align-items: center; gap: .8rem; margin: .55rem 0;}
.barrow .bl {width: 270px; font-size: .9rem; display: flex; align-items: center; gap: .5rem;}
.barrow .track {flex: 1; height: 12px; background: #E4EBDD; border-radius: 99px; overflow: hidden;}
.barrow .fill {height: 100%; border-radius: 99px;}
.barrow .bv {width: 48px; text-align: right; font-weight: 700; font-size: .9rem;}
.jejak {border-left: 4px solid var(--hijau); padding: .55rem 1rem; margin: .45rem 0; border-radius: 0 14px 14px 0; font-size: .88rem; box-shadow: none;}
.jejak code, .aturan code {background: var(--lembut); color: var(--hijau2); border-radius: 6px; padding: .05rem .35rem;}
.aturan {border-radius: 14px; padding: .65rem 1rem; margin: .4rem 0; font-size: .9rem; box-shadow: none;}
.aturan b {color: var(--kuning);}
.putaran {border-radius: 18px; padding: .9rem 1.2rem; margin: .7rem 0;}
.putaran .h {font-weight: 800; color: var(--hijau); margin-bottom: .3rem;}
.cocok {color: #15803D;} .belum {color: var(--kuning);}
table.mx {width: 100%; border-collapse: separate; border-spacing: 0; font-size: .84rem; background: #fff;
    border: 1px solid var(--garis); border-radius: 16px; overflow: hidden;}
table.mx th, table.mx td {border-right: 1px solid var(--garis2); border-bottom: 1px solid var(--garis2); padding: .5rem .6rem; text-align: center;}
table.mx th {background: #F1F6EB;}
table.mx td.l {text-align: left;}
table.mx td.y {background: var(--lembut); font-weight: 800; color: var(--hijau2);}
[data-testid="stMarkdownContainer"]:has(table.mx) {overflow-x: auto;}

/* ---------- Foto & kartu penyakit ---------- */
.fotokartu {border-radius: 24px; overflow: hidden; height: 100%; display: flex; flex-direction: column;
    transition: transform .2s ease, box-shadow .2s ease, background .2s ease;}
.fotokartu:hover {transform: translateY(-4px); background: var(--kaca2); box-shadow: 0 18px 38px rgba(31,70,40,.16);}
.fotokartu .foto {display: block; width: 100%; aspect-ratio: 16 / 10; object-fit: cover;}
.fotokartu .isi {padding: 1rem 1.15rem 1.1rem; display: flex; flex-direction: column; flex: 1;}
.fotokartu h4 {margin: .6rem 0 .1rem; font-size: 1.1rem;}
.fotokartu .latin {font-style: italic; font-size: .8rem; color: var(--muted); margin-bottom: .45rem;}
.fotokartu p {font-size: .87rem; color: var(--muted); margin: 0 0 .6rem; line-height: 1.55; flex-grow: 1;}
.fotokartu .meta {font-size: .78rem; color: var(--muted); border-top: 1px solid var(--garis2); padding-top: .55rem; margin-top: auto;}
.foto.kosong {display: flex; flex-direction: column; align-items: center; justify-content: center; aspect-ratio: 16 / 10; color: #fff;
    border-radius: 16px;}
.foto.kosong span {font-size: 1.9rem; font-weight: 800; letter-spacing: .06em;}
.foto.kosong small {opacity: .9; font-size: .75rem;}
.galeri {display: grid; grid-template-columns: 1fr 1fr; gap: .5rem;}
.galeri img {width: 100%; aspect-ratio: 4 / 3; object-fit: cover; border-radius: 16px; border: 1px solid var(--garis);}
.galeri img:only-child {grid-column: 1 / -1;}
.infogrid {display: grid; grid-template-columns: 1fr 1fr; gap: .6rem;}
.infogrid div {border-radius: 16px; padding: .75rem .95rem; box-shadow: none;}
.infogrid small {display: block; color: var(--muted); font-size: .72rem; letter-spacing: .08em; text-transform: uppercase; font-weight: 700;}
.infogrid span {font-size: .88rem; line-height: 1.5;}
.risiko {border-top: 4px solid var(--hijau); border-radius: 20px; padding: 1rem 1.2rem; height: 100%;}
.risiko b {display: block; margin-bottom: .35rem;}
.risiko ul {margin: 0; padding-left: 1.1rem; font-size: .86rem; color: var(--muted); line-height: 1.6;}

/* ---------- Grid kartu sama tinggi ---------- */
.grid {display: grid; gap: 1.1rem; align-items: stretch;}
.g2 {grid-template-columns: repeat(2, minmax(0, 1fr));}
.g3 {grid-template-columns: repeat(3, minmax(0, 1fr));}
.g4 {grid-template-columns: repeat(4, minmax(0, 1fr));}
.grid > div {height: 100%; box-sizing: border-box;}

/* ---------- Panel daftar & gejala ---------- */
.panel {border-radius: 22px; overflow: hidden;}
.panel .hd {padding: .85rem 1.25rem; font-weight: 800; font-size: 1rem; color: #fff;}
.panel ol {list-style: none; margin: 0; padding: .5rem 1.25rem 1rem; counter-reset: n;}
.panel li {position: relative; padding: .7rem 0 .7rem 2.5rem; border-top: 1px dashed var(--garis); font-size: .93rem; line-height: 1.6; counter-increment: n;}
.panel li:first-child {border-top: none;}
.panel li:before {content: counter(n); position: absolute; left: 0; top: .72rem; width: 1.7rem; height: 1.7rem; border-radius: 50%;
    background: var(--lembut); color: var(--hijau2); font-weight: 800; font-size: .8rem; display: flex; align-items: center; justify-content: center;}
.gejala-grid {display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .6rem;}
.gj {display: flex; gap: .75rem; align-items: flex-start; border-left: 4px solid var(--hijau); border-radius: 16px;
    padding: .75rem .95rem; font-size: .9rem; line-height: 1.5; box-shadow: none;}
.gj b {flex: none; background: var(--lembut); color: var(--hijau2); border-radius: 999px; padding: .12rem .6rem; font-size: .78rem; font-weight: 800;}
.gj.belum {border-left-color: #D4A017; background: #FFFBEE;}
.gj.belum b {background: #FBEFC6; color: #7A5600;}
.pemicu {display: flex; flex-wrap: wrap; gap: .5rem;}
.pemicu span {background: #FFF6DC; border: 1px solid #E8CF83; color: #7A5600; border-radius: 999px; padding: .4rem .95rem; font-size: .87rem; font-weight: 600;}

/* ---------- Tata letak ringkas (satu kartu, banyak baris) ---------- */
.jp {margin: .2rem 0 1rem;}
.jp h3 {margin: .55rem 0 .15rem; font-size: 1.9rem; font-weight: 800;}
.jp .l {color: var(--muted); font-size: .92rem;}
.detail, .daftar {border-radius: 20px; padding: .25rem 1.3rem;}
.dr {display: grid; grid-template-columns: 8rem 1fr; gap: .8rem; padding: .8rem 0; border-top: 1px dashed var(--garis); font-size: .92rem; line-height: 1.6;}
.dr:first-child {border-top: none;}
.dr b {font-size: .72rem; text-transform: uppercase; letter-spacing: .08em; color: var(--muted); padding-top: .2rem;}
.dg {display: flex; gap: .9rem; padding: .65rem 0; border-top: 1px dashed var(--garis); font-size: .92rem; line-height: 1.55; align-items: baseline;}
.dg:first-child {border-top: none;}
.dg b {flex: none; min-width: 2.7rem; color: var(--hijau2); font-weight: 800; font-size: .82rem;}
.daftar.belum .dg b {color: var(--kuning);}
.dua {display: grid; grid-template-columns: 1fr 1fr; border-radius: 20px; overflow: hidden;}
.dua > div {padding: 1rem 1.35rem 1.1rem;}
.dua > div + div {border-left: 1px solid var(--garis);}
.dua h5 {margin: 0 0 .2rem; font-size: 1.05rem; font-weight: 800;}
.dua ol {list-style: none; margin: 0; padding: 0; counter-reset: n;}
.dua li {position: relative; padding: .65rem 0 .65rem 2.2rem; border-top: 1px dashed var(--garis); counter-increment: n; font-size: .92rem; line-height: 1.6;}
.dua li:first-child {border-top: none;}
.dua li:before {content: counter(n); position: absolute; left: 0; top: .7rem; width: 1.6rem; height: 1.6rem; border-radius: 50%;
    background: var(--lembut); color: var(--hijau2); font-weight: 800; font-size: .78rem; display: flex; align-items: center; justify-content: center;}

/* ---------- Footer ---------- */
.foot {text-align: center; color: var(--muted); font-size: .82rem; margin-top: 2.6rem; padding: 1.3rem 1rem; border-radius: 22px;}

/* =====================================================================
   HP & TABLET: susunan tetap sama seperti di laptop, hanya diperkecil
   ===================================================================== */
@media (max-width: 900px) {
    .g4 {grid-template-columns: repeat(2, minmax(0, 1fr));}
    .kaca-grid {grid-template-columns: repeat(2, minmax(0, 1fr));}
}
@media (max-width: 640px) {
    .stApp {background-attachment: scroll;}          /* foto latar tidak membesar/patah di HP (iOS) */
    :root {--blur: blur(8px);}
    .block-container {padding: 3.2rem .8rem 1.5rem;}
    /* hero: judul & tombol tetap satu baris berdampingan */
    .st-key-hero {padding: 2rem 1rem 1.2rem; border-radius: 22px;}
    .hero2 .tag2 {font-size: .7rem; padding: .3rem .8rem; margin-bottom: .8rem;}
    .hero2 h1 {font-size: 1.75rem;}
    .hero2 p {font-size: .9rem; margin-bottom: 1.1rem;}
    .st-key-hero [data-testid="stHorizontalBlock"] {flex-wrap: nowrap !important; gap: .5rem !important;}
    .st-key-hero [data-testid="stColumn"] {min-width: 0 !important; width: auto !important; flex: 1 1 0 !important;}
    .st-key-hero [data-testid="stColumn"]:first-child, .st-key-hero [data-testid="stColumn"]:last-child {display: none;}
    .st-key-hero div.stButton button {height: 2.7rem; padding: 0 .6rem; font-size: .85rem;}
    .st-key-hero div.stButton button p {font-size: .85rem;}
    .kaca-grid {gap: .6rem; margin-top: 1.4rem;}
    .kaca {flex-direction: column; align-items: flex-start; gap: .3rem; padding: .9rem; min-height: 0; border-radius: 16px;}
    .kaca b {font-size: 1.8rem;}
    .kaca span {font-size: .76rem;}
    /* kartu tetap 2 kolom (tidak menumpuk satu kolom panjang) */
    .g3, .g4 {grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .6rem;}
    .g2, .gejala-grid {grid-template-columns: 1fr;}
    .g3 > div:last-child:nth-child(odd) {grid-column: 1 / -1;}   /* kartu sisa melebar penuh */
    .fotokartu {border-radius: 18px;}
    .fotokartu .isi {padding: .7rem .8rem .8rem;}
    .fotokartu h4 {font-size: .95rem;}
    .fotokartu p, .kartu p, .langkah span, .risiko ul {font-size: .78rem;}
    .fotokartu .latin {font-size: .72rem;}
    .langkah, .kartu, .risiko, .pintas {padding: .85rem .9rem; border-radius: 18px;}
    .langkah .no {width: 1.7rem; height: 1.7rem; font-size: .8rem;}
    .lb, .badge {font-size: .66rem;}
    /* judul */
    .ph {padding: 1.1rem 1.1rem 1rem; border-radius: 18px; border-left-width: 4px;}
    .ph h1 {font-size: 1.55rem;}
    .ph p {font-size: .88rem;}
    .sek {margin: 1.8rem 0 .7rem;}
    .sek h2 {font-size: 1.3rem !important;}
    .jp h3 {font-size: 1.45rem;}
    .hasil h3 {font-size: 1.3rem;}
    .stat .angka {font-size: 1.7rem;}
    .dr {grid-template-columns: 6rem 1fr; gap: .5rem; font-size: .85rem;}
    .dua > div {padding: .8rem .9rem;}
    .dua li, .panel li, .dg {font-size: .84rem;}
    .barrow .bl {width: 110px; font-size: .78rem;}
    .barrow .bv {width: 38px; font-size: .8rem;}
    .alur .k {font-size: .76rem; padding: .4rem .7rem;}
    .infogrid {grid-template-columns: 1fr 1fr;}
    [class*="st-key-kotak_"] {padding: .8rem .85rem !important; border-radius: 18px !important;}
}
</style>
"""


# Letakkan foto sawah (lanskap) di assets/ dengan salah satu nama ini untuk latar hero.
HERO_KANDIDAT = ["hero.jpg", "hero.jpeg", "hero.png", "hero.webp"]

# Foto sawah (JPEG, base64) tertanam langsung di file ini: latar seluruh halaman & hero Beranda.
FOTO_SAWAH = (
    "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"
    "q5V1yvoOaOzEKfOdXM5NI2zWZRqVIjpvkeXZngo6881GtGYujn783Hn68Seri78yOPp4ba6YuomiOhLkl7+a6jioz6mexPTPlHqZ"
    "V553s4DtVcT6+ZIYkaHRvnoYFSmuW2SpggCShFUkxgxXJHSsKl6dOPTN6FgjXMomNKswOgs5Z6lXM+oTlOlHOumVxXQzmewZV02c"
    "K6MrFU2RapZ0wZ09HnWeicak7Lia0lo5KtD2zCt+XoXnoSbY04y1z0NL5MZeuOeTuxzB7881tkaj156jqmc83tjnuXq58rrh61vZ"
    "xvTGNOYwt7ObTGO/kOmOGlUdt8kHRtzZWdZoSysOnneTfKpRRlXWuLKvT5+diza6StVlL0dGGuWGS2rbmrbNxy1yp5XWzOnDKZqj"
    "KNI0UaTYmmAdMYz31h5z9esXix9DOPPfo6HM9eeMl0YabOKFtz75uKrQnDXj0pSbe2k+0KhjzMSlkjbHe4wN5SMa3OethMJ30rCf"
    "R2l8k9TlOd7oyOiEyns6jzJreXnjrVc2umqYUqlU6VERp5/N36eZ7ycJnqOufSNjm2LAgKUufNvnTrXza9Xq+cy29ycPPy9q/FjL"
    "3NfC2y9dYcUen5y3rqPM9AUGB0Pi7bBmZphtw1r2c15XnWsZZbTpxX176cPP6TPK6N8zedssMqmtXIq65+ve64dJmriiLlTzRphz"
    "nblxaadi4w9CfP5l9SPLNPUXm6GnRybG6DKu9b83DHdxZY35+Pd7GmNnOuqdWU6tiOlGd55J3Z5vLGtdzs58xrn1qzn6PN23OyYz"
    "ueLn2cuT9Hvy8DL6io+Yv6jxSb7r4zi5fYMuCewjkfWac+fWrfNz9NnEdtp59+g83zl6KjgPR548/h9jHq8s9BbejOZhzdSNOju8"
    "lL2VwhvpyB1HKRusSuvPBHT0+aJ3LgeXZPMjpnKo2fNcmryca1gL05So1rndW8yTXn1pc41R5/ZWlkk9BydsaQrm4MN5M8OutPAz"
    "+mer4vn/AFar5VfRb14L+gMTwI+jceD2emsuCfQjDz31uuM7VXDn6xXnvuUcj6EZazBsSxouJKcQ6CCwznVnOdKOddC05zoDiw9R"
    "Lx111GRrMkUvNr05y6cs56ajy36hb5keuR5J66ryT1nXk16hHlnqOPL37CPN5vbdfPae6V5c+sR5VemW+ffak5Ob1FHmr0yuS+gj"
    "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"
    "BDhOxawyG8yypqNsNzNNE6YdBVxWbBDq7zcRUXQ05FeegZVjV3k62SnKS50q8doxuNCnM5TmHVs3GFTeNRpw+nopLwU3JOepQAJw"
    "waVZ7RQ6KyyROmwOMpa0dzmb0TljqVWWmVRd56xlBntpleppFZ5TGpVOHDy15a6sdEVWWkRlrOnP1YbUlrzmryo259azW04i82Vn"
    "cJCa20SuFU1LnU0RoppNOo356sVZI0VSby1heGnPp2Y6Rl0Z688s2VZNky6C0yzgeoVJWHRy9onnWbWemNaSJKUXTuZzTOnptlc5"
    "hpMrtFYxaCxzGtPLfOW8dc0o5+jR2PF4t8d9yWnDho0VQT0cvZGGbnTLr5OmykpxajXKtGTDFNO0Ge/J0FYb8pVE1qkGuOucO8dj"
    "Hp5N60yvCMNMtujqx05+bq5Onkqevh6tt6zfJNZ1Q5Y89eetct8K1yvnTsgiXTXDeMVm9L1w0jDapqMdVpvWNc2kb8pUa4aaac+s"
    "Z5FdGm/N0YGVZRrchUXjF5bc+ldGFmG/N0UBgVrOZ0Z78+UtR0ddRXKyQrNBJagmxkvSOnOsjK+et3nrBmlWjlEk6aYzZZuneKKb"
    "hcvTz7b6Za4bcnRnmu40Iw6MK6KIylJamuemFLo5twFMbY9ESvPfCkFWXnrnm5dXNvVxpjgjPboqLzyudMUXRz0dE3GLKvPaF08G"
    "p3pXzvNeWm42VlmOdKvHWMerm6s3mz3w6S1pA6zvK8tsS0M15OzmJ1599M9YuHhrmVC0orPcy25ezKC4jj7PP9HY59py5qw6+rTl"
    "6efLow0yFdzZpSOdjSN9M0RDrLSoinU5W9THsyIvpiOdxx6Ofq6U3hrzdHPLc9PHqO41NubWcnOsDw6+OneuVZ9fB3GfPvzV0a5X"
    "hedyTnRpUac5tDK04+/iLzqNO/m35sKNYrcl4vO0bmtTWWOuOlRGmVdBN5Z8+/PtttnMSRppc6LKsdsqLeuWG8VHN18fbWGG2FdG"
    "mWkFZ3m02ZQm9FBFhvydlZxpjBpFVVqsqhzLvhvjCvPQeW+VRQqus3lF0qrLXONcN8LHTQ9sts3GaKvl3ZOmNnH149GoxGU5aLRa"
    "ZaQtclGd59HQ0tebmqiq5ujKrc6ZaYawcnVyde5zdnHquW3N11zdGHRGW2OkY9nJ0FZXOblsLcGGXLdVppjdRx6zvtFl800nGjl5"
    "vLo30YlZWax0Rly6VXQS9MLjTHJcPZyd3aTvyGVVKuffLUz6seg5d+fcdxti583TlqW5uOLqVVlx9eXR0Zb8uXdnrHO82kadIpsj"
    "m6+fttz4evls0nWdLjfPmZo5cnOlc9LWwTg5ujHfTNRqVSnKbjao5Ns9Cy6q415s1rkXU1LpncRhtnjudGO+Bpty61TzvDWufXNK"
    "ytIz1w2dxlXfjvlhlrh0Vc1nlrleddGdZ5TZOm05uUcvUdk5K5qVRrz1tDmy1ntF1M5sXF6TeNRaUWT04sLnRc89uPU6KUxYBjRO"
    "nRed80zcLnWO+5l18XVkEqObr5uvTmzI6TXqx1xcbnQnSajMYLfDWMNcXWrJyaCsunHoMS4V0nEgVdReGaI0vLeKqW4eG8WNzpKs"
    "dsarj7uLc26+bfKEnK87mxaxRm3FbXnri54bYamwEaY6qXErTacNBOiUYvPtlrsZ7ZxemWmXI9c+kRLN1osVhMZxrw9Z165aZtef"
    "6Pn1veXQnBc69G2O8806RpHDrlr1YdvJ0mk3nyszU6j05dDpnO8suZ6dmudxFc+/JqdpWXNrpgpdb5dy+bqxMjI6T1MyONx7OboB"
    "RcTjlrt04kR183TxQdPB3biU5y92UaYaLOTXmV6VEaVpWO2RXL2HPWGtXEyaCyOzHfDJ3y3p1+Z2cldqV5I59isrir6OPogWdROh"
    "lU65haydPq5kZZ68vWeheGeHoSzlrXk157OnOsy6mTHo5+mrknF0zcVeuVxneV1VxUTN51q5nKSNNS5JHph0yyZUTtnNXzdPLZ0Y"
    "XdDz3li5cTNTTc1ZLFD3w2jKLKm8d1agids2nPtkbdFZXi5Xap5b85tF88j15OzTLn6ctOt8+/OwZul53pcXXPaTlm9HF1c9bdPL"
    "2YvLPRx6dF47ZY6Za2c0b8vQdnF0mmQsrfD27mERjt6evOuTDo5TrezHr5OZ4c3R2nVOVc2uVcOnZ1Y687rgZxiLHtPTvHXjY3xr"
    "LHTDDrK6+H0DF8rOueW6rv8AN9HDmvi66rXNYZ7cuuirjW3T18O+GjvDJdfldWkpYadmW3Id2F45enzdPBztGZ1m+eG8ba8hlz9/"
    "lentci5XTKooePTpfOEPKcdz0MbrC+eorPbnrbVdfDl37c+nG4Z3HSaZqa7MCM3p0gyqNeSFpzPq6duXXDTLXDLW8s668NuaOjJ5"
    "lXmU1jWpp1+d6WLx1jptWeeppym1a2p5st+XrqLh5QzHa20aE65c+nH17aTrnzY74b6Y1mVbIiFMbdlxOG1VPO4qdNq4tnuQso27"
    "8o35sunl6Ay1xrOuT0dMo1yyYtNo68NOVvzu3HcW3nd2k3leE8+y2ijPTebzy4duZeibTGddkwsmYdmnTC5cXj3zx7vR7vO6+Exw"
    "1y069uPs5pyqRc4ujo3wnDoMVDxmejfp4N405njXTpn6OXN2cb5uTs5ujbozvDmz2zz6IxvHo6uvzevD0/O6ceTk34OrueWvOnbv"
    "5/ucteU+fTc9LheXMteLTrOjbl0yd8vTGXbxdUqM4jpWOddHb5+2HJ1cG3RJWWneY483fnHRlyTjHd6F+d6vM9uD0eN4Xz79J0c+"
    "3Pmu+XazsIOdvj04uk6c+jlrfbluNyIzd+Xbi3PVwIw356w07sjPLDfLHs7PQ83r86MNcdq0ydY+hwdJvhrlzsdfJrSrlLO3E0lz"
    "rF6mmvOoN+bpl3xvmy00h0sb59OzKuaQzeXZ33jvxvRhrjivHSdzXz9+PpDXDTo315duTbXkvF7Obp4Y5u3g6O7s5+nj4ujn6Ofb"
    "sjMw05tMts9OffbfO+fDfV5ZcVZ4+l6Up8XmZw/ZNlOZus+jLrz5sl7uXTmLzc6a75uNJ5NzdThidhx9UZJTu9nL080mr4uuuWtO"
    "fTXXnuNc5Db3PP5MPS5O3yObW+Pt6O/HHLkl559m/LqtJ6eXSO7LHTm49Znq6HjEbfQ+D6fC+ZPRydp1zNYYGOvRvlU5R08t1u+X"
    "c35teTLoyM66TDWI1x0qnyepGXJrjW3p+H1RGPVz6dK9TgNr4+jzsurnWml81Rvm6LyyyOjLKtt+vztcM99vPrrUaxjmVpXRyVE9"
    "HJenRePNh18/TemHd5vZlm+btiYUE9PDtp23z6cWO3N17cMxHV1ep4/fycnRllpu8cjXu8n0IahZt6cXYLLOq6ecVj59+TT0NOY5"
    "u+by5WXmdHLL5e8fTx9ej6eXXmOrDbm6vJ9Dz1cmPaenhtx8r0Xy3o75tJNufdLhtx9m1THTzdHIZGWa17NUlzePUntX2ct5aZYa"
    "EK89NamYNZzNJzoOnl7DLOs4d41XXzaZZndzAuN41p2XxEbR28EL0PP0rp5fT8zD1vO78czh3w6Oiois3G873I0zpa057Slmo2iW"
    "W85N/S8b0cXiUXudOmE4c3Zx6dCO3hjac9SOnj6yJyuN8HIb8e1W+vkMujAVbYJL6Oeju05yXLNqturj6uM0x34yqwWj9Ly+3J8n"
    "TxVthUbdMdHHHoPyvYy5r5KiqjOunFZ0aYGnqcud4Z+n5XTXRzrPLTXHQnp8/rMnktO2cp5te3z+qM8N50nSJjeYxHMPoPT8+TsD"
    "Pkrbj0pPKdN+fTKvS4dpyFg69aVz8S35X0Y5Vn1bTfLXscvRjwX2+L7EYZwtVHoUR5dFmi35NDp49I6tOXsxebc5K01yzKzh7mrz"
    "FuonM89ZX671c94xWmDNN8FbZAkJxWmmV5ZdvF1ChdEcqrLTdLTJYa4VohVrEh2W+nLyq7eKurK4y9HDlzy1UPSwgfdy5irv8wvf"
    "nzqGKp359xzURppz7GOjirisczV4a6t7VjljtiVPTy9KYaZhrFREa5Gqd/m9URayGmq29Li5o2M9CdXz127cPZxm3n9PDl0Z7Ttj"
    "phWr2YVzZm75qrfPHW2/W38KBGddDw1zOfo560FpjWrmJb6uPpi1k8zSPU8aGZro7+bTPLaJqL0isNufXg07s1idHJ08dbwo02yR"
    "b6G/l+/xni6Y3s5fNW5KrXt4r53mby6z1MX1cL5+vI+sUaY6d/LU29enH1cnn+54PtnP0c2+W/n7+do9+TvsS59I1yWy4en4/s5V"
    "5PZ5enQ8OnSGaGWnKzpgiPN1xr0XUipFpnNrUXUb8/rnFXdxxztSVthUh08usZ50tXXTEzOjk7MKgi6JcLpQiqyqS9+WsuiTm01U"
    "zGl5hvz1Fa9PNeWL2yrJxVR0c+gx+icB9Lzy/Pm3NZ0Y64wtsLrp5axNNMKNqmIgRpsZ7YYiWk6ZPV6M7zxBw62gUVthR08vtzXk"
    "9FXh0+X1+nl5GXTxWGmWmrWOmcTeOuk+n5vsZPxQrpmJL0ycVneFdOTZvy9fFlr04Osu7zvSy7PG7eHKsdc+rs5y8ko6TWcXl1Yd"
    "vnFZbY6nXyahkRdsiuj1PI9bm886OvTz8tecNcXp3ZmnFzY3l1d/f5nXzeXpm+isqwrqy05636+HbCfZ8T2cOH0PO1Tg0iutN8s8"
    "td+aDP2PP3jn9ryvR5Ofi3x6h89benx9HAay8o2JWXDQd62ECCooFz9EDr8sI0wBGwQsIzQVcgdWQRz6BSgK1QSqgkKAqAHIRSAm"
    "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"
    "1DpyhVj0o0Fn/wBnpZpNJpZpZYlWowVX+oWJ+orVCyXHbhbi0W/htxvw1DlwbRuy3BJcWr8ckZSgUv6hOKj/AFGhIVeizpZZmksy"
    "zLMsyz+FxFT1NOmT/qKZL1ddv3dc9z6g59e3uK461U1zlwu2WEki9+Dlbg2ajUOW1zUQhZStqstNNM1MUXI0pGm5ofw0mk07RVlp"
    "d7KziWLD24J2LtkVccUiNyWXK4tRe4rIkxbi2HcvY3LEOZRbVRzh6z1MIy/qPqmUP6q0R/qlCU8q/wD1eRyhBe4oFX18ID9VWZzq"
    "7FVroXqa6H6uux1a0y3Dd/HyLhcvxueOHgVy3HJp4MtZfHPBZtwwxpM0WP3EKv6hHuPUHuK57z1B72ue+rHvqxH+oTRH+oC9dAl6"
    "6nap6mrUb42Luw8WUuCLX4+NLkWbI6kWbbgy0jqSUHN6FTVujfVw0RRcur3aNbISTHFNJaC+o2SSbctSNbMKLJWYiUWaXaG7uRuS"
    "W+p8FE1cLHaZNzUx2E2XS4YWqxc7i0ben9XW9K6X9Q9NVOdQLFn8rf8AQWZKdKBX9cNymaUIvw34W+C4X43/AIbG3BoSsJMaZbi0"
    "JbjLlvlvazLCTNNh8N/huWfw3NxWMmCTE9myU2a7l2hWtqSFNEm2LZZbdi45ptysayCkka7u9jmbylUZFq1WYos1mtDtJ3sai4pN"
    "NttJ2IyHK5HZOaE0zpNI47R1DkakbIci7vqYkPVfY8uRrF0mpjkxWsaVdtFkOJcbFe95GhHKi3TrVqRT/qNWmfqNDl0PWUK5enfS"
    "SqxiSqzbVaSPcxH6hi9QRnCRb+OyNi38drKp6yECp62rVHubfyNi3MGfjb4rhYvYcjWajWX4ahXZgvc3vZLha5jhYwXNXHJJ7cwU"
    "rl97mrg5JGokyN4t7pJRTcR1BdTc7F3I7S7b0pCV20KCHaJKdinJl7NRbbNKi7b7tybOq9tB1SNMUSuKWlws26nVwwXM8Fly4XEX"
    "d2zUKKZ1Gpo5tl0ssk5RbMGTUXkWdlaI+ku2XLl01dsfSK7FG5siTsamK4khFy1+CY5O6USP7cudPUvXSZGvTcvjsRqzgRrnNgOt"
    "AfqBeokQqxkW4SnGBOvJl2XkapC9RIjWgzJb4WG4xPUeuuSqVJfK5fgvi2Z4XFwsW43L8LFuLLlzzgsy2wrDfC3C1+FmWHsW4WNj"
    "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"
    "tke2R7ZHtke1ie1ie1ie1ie1ie1ie1ie2ie2ie3ie3ie3RyEciJyInIie3ge3gcmByYHJpnJpnJpHKpHKpnKpmikaKZopmimaKZo"
    "pmimaIGmBpgaaZppmmBpgaYFoFonSdJaJaJpiWiWiWiWiaIGiB7OgezoHtaCPbUBUKCOVQFSoo0UTRSP2j9ovTL0zVTNUDXA5kDm"
    "QOdA50Dn0zn0x+opnuaZ7mme6pnuqZ7uke7pHvKR7yke8onvKJ7yie8onvKJ72ie9onvqR72ie+oo99RPe0D39E9/SP1CifqFE/U"
    "KJ+oUj9Rpi/qNI/UKVv1GmfqFI/UIH6hTPfU2vexPexPexPdxF6iBz4mo1R4bFkaUWtwsjlwOUOlJFqiOZOJ7hirnPiKpFl1/wBV"
    "YsWLFixYsWLFixYsWLFixYsWLFixYsWLfzXLly6NSNSNSNRqNZrRrRrRrRrNZ7Sse0rHtap7aoe1qHtZntZntJHtJHs5ns5nsqh7"
    "KoexqHsKh7Coewmewmfp7P0+R+nn6ej9PR+nxP0+J7CJ7CJ7CmewpnsKZ7Cmewpn6fSPYUj2FE9hRPYUD2FA9jQPY0D2NA9jQPZU"
    "D2fpz2fpz2fpz2dA9n6Y9n6YXpPTHtfTi9P6dPlenOT6YcfSl/Sodb0ifuPSkvVemPd0T3UWc41zKfOb0oXz2LFuFrjjEcEzlo0F"
    "mXmjmzQq7OeKujnRFWic6JzonMTLly6Loui8S8TVE1RNUTVE1RNUTVE1xNcTmROZE5kTmo5qOajmo5pzTmnNOac05pzTms5sjmyO"
    "azms5jOZI5kjmSNcjWzXI1M1M1M1M1M1GouX/tdjY2NjYsjY2NjpOktEtEtE2NuF/wC3tx1RObE59M9xTPcUz3NM9zTPcUz3NM91"
    "TPdUz3VM93TPd0z3dM95SPe0j3tI97TPe0yX9Qgm/wCoj9fVke49Uz/66h7b1LPYeoZ+mi/p0CPo6Kj7WgRoUIHLpGmPDV/Y2RY0"
    "liWySTNETlHJZyhUbEoJRhJySkyNSLNcS8TpLRLRNKNCNETQjRE0RNETTE0RNMTRE0xNMTTEtE0xLIsjY2NjY2NjY2NuNy5cuX/6"
    "O3C3CxYsWLFuNv7O/DYdSKJeogiXqkP1cmc2sy3qmezqHsJM9gewQvQxR7OB7OB7OB7OB7OmezpnsoHsoHsqZ7Gmexpn6fTPYUz9"
    "Ogfp0CP9PpIj6ajEUKUTYu7Gp/39kaUaEaRwkWY9RYqw1EKUYLls0suy7NTNbOcKrc5jY6rOY7KbtqNRcv8A9Zcv8b8Ll+Fy5cuX"
    "Lly5cuXLly5cv/PdDqJL3CPcI50jVVOVUke1bIelgjk00KEFwu/9CsctDgaNtFjQcs0xicmKJU3ZUpXqcxTnKd5TkcxjrHMOYKoc"
    "xiqnOOYazmI1o1o1cLmpl2XZdl2XZdmpmpmtmtmpmpmqRqkamapGpmpmpmqRqkapGqRqkapGqRqmapmuZzJGuZrmapmqZqkKUjVM"
    "1zNczVM1TE5F5F5GqRqkapGqRrma5mqZqmapGqRqka5mufyuXLo1o5sR10e4ObJn7khU5s9uciKOXAsv9VsWRpRyYsl6WLftkP0r"
    "OVKA41LymU5Jy+17CmarF3aLsuZY1nNuc1M1I1RLmrhsbG3w2Nv4Njb47GxZfKxt8tvhtfYsWLFkWRsWRZFka0a0c1DrI5xzWy8y"
    "0zkzYvTCoxOXASiv9e88b8LQvyoX0RHQhJy9NGRP0rke3moqE0nGRuPL2Vy45Go1ms1ms1Go1f3K/tUps5Mhen2jQ2jRURQSLJf7"
    "nZHLV5UkzkHJOVLVoaEnYbPCZc1CmxTNe+s1GouXE+Pj+fz/AGOPiv8AQvHx8/8AVM8/LSjQjlIlT2VLbls0siYFgvu5Ce2sUzUa"
    "jVtcuX/l8/yX4L+Xx/dLgv7l/BDH81/Kh/NC/vGeEX+HjSOnFnKVpUmKnY03EuiKFmWwsXulI1GsUjUajUatrly5fg2X4XFwvxuX"
    "L/F8Ll/kvi/5PH9hjgxcX/N5+L4r+xf9kuLF8FxXDz8lwXwWPn44WRYUBUydO5y+mEGk0VO1dsMLF93iNzVvqFIk7Clc1EpWEy5q"
    "HI1ms1Go1ikORrNZqHLdzNZq24eP5X8vH8SH/OuCz54Li/gxfwJ8H8vBn5P5v4Z4XH8WePihcFngv5WLhfhn5IXDxpVpQTOVty9o"
    "wsONm2zEblRbUtyZEgyd3NMct4yu5CkXI5q7EXc1E9kXL2JYky+yldfJD/hY/j4Hj+Rj4v4v4I+3n+DzL5+eHn7S4eOPlC4LPB/D"
    "x8EPOP4HhcfH9ixcH8VuMYuK4r4+LGk0JGg5VydO8aULDpnLstNoqUm6cLxaZTdnKTaUWOH7elpON0qbvUiSg3GFPp0jhclF6dF1"
    "yyNP5eP438fH8j4M8fJD+Hl9z+L+CH8nw8/by8+fj5/jXxyP5LjH5L5rgzx8HxefC44FwYvivkuD4YFxYzQjSabLk2ly3r0WeFLa"
    "MTYl2rF9hcEeIiPPHwvmv4ln5rh588GfVHliPL24efkjwsI8i4L444PIjz5+DwhZ+DyeeDzxfBkTyI+vBnhjwvkhjHjwPjLIhfJ/"
    "PyxCEM8L4L4MQ/4bbyRpGhxuKNhrbJ4Rc833vs5DkI8+Tz4Qv4ln+NCzwfBcGfVfweeL4J/BluC+Xj4+eK4o88IjyeXw8vuXBjwI"
    "8njxwZ4HhDEPPBD4PHC4sIeTx4+L+TPDPEcfNcFhj4Mlj6/BniIzwLLza4kSRpNJp3t1PuZHd/xR4I88F8GeBjw9jxw8eHjweB8H"
    "wR5IizxXDwfVCz5eTy+K4efC4I88LjPGRZWWeCQhDPPlZeS/DwPgxY+Ofgi/DwuCEYYjwuHiObjPqXHw8vhI8eeLGLh5PL4eeD4X"
    "Fw8v+Ri+CHwa6bEY2l8Pr4fBDwscXxefk8zx4GeOHjxw88Y8FhHngzw8LAt+Cz5Lj+C4M8LissXwieVln1RlefsPghn0xwfGJkWD"
    "yeWIZ9hYFxeSJ54PER48IWZC7V8Fl8JHjzx8sWELh5eTzwfFHlnmWeLF8mLi8IZ44eGPP1HwfFn1XCJLL4M8R4Lhh/Y8+X3cPD7R"
    "/BcI8F2rHBcfrTHmIh7NZPI8rj5eF28bbyPHgePGOEseIix9nngxY4ZPMsjEL4MWHxfcIlsI8+X3PERcfERoliOOCHhY8v4MXauC"
    "4vHgWf4Yi7vPl54LLzxfB5l8EPBnixEjy8D+CGeFxY8Pj5keZcGItx8+SQvgvlHB44MXB5iIkRHlnh5R4IZkR7eCPI+Fie3CWWeO"
    "Ms/BcGI+8zw8RH8HhYPCGjB9pcFl932kRFnzwWZHhY45j4Yx8fC7fCxwlsvHgWeOXxWWY4LIsxws/by8sRLixHkvw8LghiEPK3+K"
    "Flni48kiXHz5e8n+SecR8QPt5Wyhu/ss5l9vjHcbEeccLi4Pgx5Wx48rMi2x5HwhmXCWXw833eVhFrl7nmeO2Pl/Dyj7eTzLhng3"
    "tD4eb7vaP1Hwe7eWPCPP2lu8Cz54LukRwxcY4a4Pit+GPgiXFbtbtiPKyLHF7j4rchjz9jzwefC4IeciyxHgjwwLhHh4Wftwfa8R"
    "y8+SQ/ghbyYyWwuCJdtPY8kOCEIZ4iMgPuZciJ7sZ4JZZ4WeMT7PLELukLD4M8jz4XBZMj3EM8cPJ9nljzI8cYo88EfZ8WMRY8i4"
    "LLy+Hk8jIYFhniPDw8cI/C/UyI8+SJEuP4o8eDweEIefJ5fF9scfBEhHhDEPKFwXDz5FxQ8LAzJ44Ihj6omeHhbcEMZhR3Sz8EuE"
    "dh90hmEsyPCPM+6XBi7UPgsyz4gR7mPHiAzyLIsLiu0+seGSXDwMkZJHh4hwWx58REfYfcx5kLLF3eeESRI8RHweBcWeEIlseHj6"
    "rjI8iJZ8X3R48ZT4visI8LHgfDyPue/H6xwhi4LdZEeIjyeUIbInnhPgt2s4I4jwmRy+H1PH0hmWWN7ywj7eSWKeI9/liPKzw8yZ"
    "DdyEhiPJUe74M8IeRZPEOMu3xHg8x7Y588PETx4RHh5mX4I8+KY8+COXw8+IngR5PMyBMiPPgWWPC3XjJPZfUWSWFgXbTxPHh7ow"
    "faWZEeF95ZntEbsS2EIZ5kM8s8IT4LtPqh58PMTzYRAwfVYYu1CPCGMjnyN9S2ieY5l3ETzHdeFwmR4R4efC7IZeZcJHliHmRHEO"
    "/h4Yvgylmb3jhiHmRNEntEY8eXwWfJHg+EBZlsrESL6/Pw+qz92IeXiIyJ58QHlYns0Pgy+0B9qInl9sd4zzEmRHl8F3SH2QJkcT"
    "Z4Yu5j7Y48/WGHjh5vc8+WyIz7fapvwtcljwMQxkmeHiJDuefqxn18+PKHn6w4SPrwjg8jwi5DHhFR9ax48LtL2lYZTx4ykVD6xE"
    "LP2b38QETys33v8AuPJ959328rtiMkeFv8KWZ5geD6+PDELMzy8LM8/V54T7YC/J9p58X2h3t7QezEfYjnzIbMxlhCIbCysUl01M"
    "+HvM+r7W+mJHM8LPmR9aY+5ZIZT6mTxEmPthmYhvqJCJcGMYxPZcPESXb9eDfUsvPgwpYJEiJ4kVB9se2Pb9p91Tt+nkmrC7fuu5"
    "mIQ7R4iMvvEXcRZJ7RFilnymTjfhT3PFtkPKGU8eImCW/FHl58kMeZ9x93x81Mk3v4R5Y8Rw+E8USpmAu0/xrtRHeWHHM82NW776"
    "gu18ETZ5t1MZHDNNhYgRyPuuLhfpI4k92RELEBbKe7fbhQ7Ydr7XiGYreWEPull4poqPe4sLP2yS3IDy8R4Nluov1Eh4PL3JYjjz"
    "cb6YvbxwZ5E9r7RJj4SfV/kR4kTH2QHtH6ok9r9KJ4e4scJfkqET7MXaeYiEQJMi9kyn3IiRXQU9j7fZIXbhfWGPMfyVcfTwjzYl"
    "iA+6As5nPuGfX6+Xvwnme0VhZeZfDBBEneUdmLPhbD2hRGLGR9pkqEcMpvUoveWVnhcj2eG7qHdHP24ZE+nEF21ClhrqIi7pbCVk"
    "8eZYyTelk8GDCIG7q1PyT7o7Ra1cFhje0CxDNup5jlZnnDeyjEiPMiI8k8om+p7CIDyh4l2Jje0XvU2eHITuNje9TP0+jxLdLeL2"
    "KnZHsJPrZAkJ7x2lLaLx9mR2k++SI4vvfqWDxSzNn0XZTezI5ifdbDzAePpa4t14IIluYUsIa2WMi2PMREcvceT6/TyPuJbn1ifa"
    "QxYtvLcWH3eWIYifbHaLx9USJKxDEh7J9tHYh3zyu3x9mLCPKyi274Qw8PskrRe5DZRz5ihdzHiT2WW98FRXkZI/kZ9frAX5Z9zz"
    "PtjiHdEmTxEWY/kXdf8Ac8+Z90+7Jezxwb3Wxkm9/CxDqlIh2xPsuFXtpkmRfVU73n60yWZ5sIlip2T2hDE++t2w7PE+5dUYEzSZ"
    "Ul8PvLgsVSnh4nsPaNImv3Mk1aENh90tmmeXnJT7pYqdMG90S2j4R5ZIQyOxEueYvfB5WX3Hi9ox7pbHi2yzLYRLao9yL3weUPaL"
    "XTAqOx9fEcMkh4WMCzUV3DHmpsX6YqxhzP8AHHC7prcltHMS/BsxGCsTESV2eIYeXsRF3SJOwlY8+CItiH5G9/r9Y4it2zxLdSxp"
    "IPeS3nuLD73+SK3v+68+ZZluRJd0sLZW38Ie7+mKfp0faJjhHZyzU3WIzI98sruIdzXVNXk+1dsipsn+KGyqL9yW8Yux4qdlD8cN"
    "1a7niL4fbzwl236b9M4kNxoqLqauUlYkuuMLT9Q+nMHmtmHbT3k+8js/NVHlE8fRbPy8+Fngu2OTHFcFlk8QW8iO8XiJIWZ58QXV"
    "wj3zH2RJ5+uVHBJkd4k8j7lnzUy8eEZJYjso9z3fmfYuxdp5a3eUS7jy+C2M8PIyeI7p96FlDId/+V93iPatoiHiXBEd0u55kPK7"
    "bdcs/eoLtJ7H1eyjtKeIu8Wf47dCxPbj4L3GW1OZ9rbpWae03pJ5Z9I7RJ4+niR4W0pE/wAcNqVHH2ePLEefER7C4wW7Lb/e1pS7"
    "kT3jGP7fmtnEYGZePCKnCJMfb5Yzxx8LvKmFjwhi4VMLDKWxLEB8JLpW55WFhqze4+xcPEOCyQQx8PP2ZPLx9XtCJLeMNxbCz5lv"
    "Bdl7RXDwsIZ5XdLJLF7Ly8nmZEau4ZiRJZj3/wCd5l2R7WZcVuxGWU9o01acu+2qXl9qVx90d5zziNiW5PZVMfV4XSp9i/H4RF6m"
    "Ml2/WPb5XdszSJbQ3GumotSYxYbuPtJ4XbLeP1ffMzB4jsR3SGv3fEO1HiJke0ZYe0VweEeXvJu0fB9pq7FhCd4RI90833WzefrE"
    "+wsyIjyh98iXanuh9r7ViQ91fpI5fbEnn6r8dPEseFiQifbHHCOfETzHMuD7mePDJZlifZDH1WH2xGR7Y4ZEZLtj2xwjzfcfFPeX"
    "D7PveXs72ksxzMiy/ULfg3upWmuCxHZjwT747cIsjl5pq0pd/D7TJdv1v1TzW/HDtIve1n9SZLtjjzT7vsLtjsjxkkLsjkWZsWI4"
    "ePs8R2VTvIdsSwuC7VhC7qhHeDYhd0uHiOJbqJIYtzzc8U8YIvqm91kW78ePMtm9pVMwPK7n3zPr96ZIePqyOPHimPCxPP1j2xWz"
    "wR7WRKnbHtGQ7nim+mJHMj636nhYvwfc+6rjCePFXaEB4jiL4Xs5kmM8RHhESRERgb6Y8Ps8vdreaI5mU2PuIZPKV5Re6yzzU2PB"
    "UyIiRI9yy88FmWLniPf9634qeJ7CHueIk31ye7GUe6WfCxU2X1+kR5PLzbaXf4hiQs8KpHtpu/C59mI8eGSFhj2US92RzLpRHOXP"
    "F9l3X6kQHgkUn1U3uu95+z2dTcj1EhYljx4liHb9kypskTJPeG0p7Eto0e3gnu1tS7JdsOzyPMcz3ay1fhbeeI7Kn3IluePKwIeX"
    "k/x+Hipseo7PT5e8mePC3JE+6fcxYzF7FIeIYRW/H/hWSeZ/mqIXdMWJEtpePpcb2L2mu5d9Q8VyluL8jJbtEcp9MRve1iLPFJlR"
    "8L72J7QXVQoqxIWPqRJfkzUm7lXFJWJ4jiOZ7yYsLtnsR7Y5WZuztefil2ye8dx5XbLdSdqXp1w+qGePr9PFXC2FlnjHCOL3b3eB"
    "sTvTeI5XdDdRGIeKRR3F3PP+SeWU9nU2l4nhYjmRHC7vM+ogyrhraBV7frS44lHcwT7b2jPCxkR5ju4O6PNUeIIpvfh5iMWIni9o"
    "rAu2sVMUFvDetPL7ViHDy+5l+h7UpLVCOMrChipvGf4qfZ5td6bze59mRzUdox66Xh9nmpiO709ad5rvmVemNRXjBWX2myOI90th"
    "fjhu/U3UpbpIlsqeykI+xW7KSao33v1Iixd9LaWJRViPdKJEvciU836r3IktlV7Y9qRTJO7jiDJdMJbEGSf7n0p7yqLqXSS7foSP"
    "r9Xh9ktxi7Dw9zwTdhYhufaGJbLB9qWUiO/B4p7Qo7Q+zdiK6n3zHsVdxYmeIn1wQ75kcR2lU3EWtFdVL608C7lmAypiQ1eEO1Hh"
    "lIp9PBd08Q3gsUHeozwn1LM8/WJ9pZQxdu0h7lPYgv3X1VBYp7Pz9ix9c04vdLeOWrifTlPdfWb6sCMKPeQJK8I5lun2Q3qN9Zkt"
    "1R7qmfUrp8Sdpr8k8fSBPE7xhQxUjrUNzBVfTLaj9Vj7rNTd4IxtW/yR3Isa6lnumYnHqIoiQF0tYjiiPeVYl0047xl0wyX6sTqE"
    "95R2UFeV+ml3zzHqlN7oltOY9ortvtU7MwjuJ7TwnsR7ZPe15LuskLNrFRjWyW9Pvn2wfSSx9FtFk+2OLdc+6qZVN6ioyOEulDxH"
    "YXdib72LLI4Yi2y7kRHmfVFI8LA8TwumPh93mW8aStThsQhorPLxLuWZ5hvHDntLK8PtiztrVFpm7Ee5fkWfrHh9nmIsU+1d+Wn+"
    "4s/WngXbU7iWyniNOzQu94pK7k93vGOw/wA1T8UcNEczzleX3/44rUX67WUu31G0KS001007WbJdv+KErkT7Fup7kH+4vyFN3ku9"
    "dyXVIkuqOxlWIYkTEun0/f5qbuv20fxy3jTQt/UNdUs/5q3SUsFrSq/joq1N48FrymfSG5U3hB2TVhYe5U2GtsReae5S3lPOFkqY"
    "XVCJHaTxawu2WLWox6qK3hPdHmfc92U9ipuqRexFESWwhq8qplfd90tnljx5wR3Mj7Y7xPr5lmWWrxh2yI4iR4MZfpzGOPFFlXZz"
    "Vylup7RW9OTsqubkxdscob6Yq5fqtvPEOwp9qIZf5MNq0aQ07xGruDuVnaLjrVX8dFbf5JEFpQmPdtfukUSIZk91unjw109pJdf1"
    "yTWrhU7bXPD7YvXRpxsvqs+W7H1pd8e760O6L6/tglnNQiSjYiIpR2XbQVqnCfW/rHHbCjHq8t9cv+TXjcWJLpSHuPYjuS7F2Q4S"
    "7Kassq5DdPaEe2S1HjVdW3a0xox2kuuruR2b3VLtWbcKncmSKn46X44drwXJiFl7E8QL7rNNE8rBW3Pr/klmRHuv1M85IFPu80xD"
    "PtLuyxbcH2vHBse548/VFNFYm7TjtOeF+PMZbwv05hH8cMeGYPuSP8aytoz2d7VH+SqPso/km7VFGylmG0vVC7JMp4Xe82Lb/dq0"
    "rfufb7SxAl3QJH2b6p988/U8v8tuoeCkv263RFdkDzPt+lMWF20sx7zxl4nIR4hnzBbLenDjHveIdsiKtwl3/aT63sVfw0/xksQH"
    "I+kcPYqvrYsS2d7Sr4p9keGCJU3I7UhmYvZUssgS2JbqMiXa+pQL2n5lwluRIPer21Nox7T/ABww939YlQ+sd5Mi7kMydi5h3sU3"
    "cXc9qlmprP2T/dqd9Pd/Z7RWGy+oWEX3Rh2tKTMCxPdPeXk+lMgPugLt+iw+6pgQ81GeVunvOr3x3b3KmKfe4/u1GVF0wKm7WGQZ"
    "Hu+8+4+88efP3kR2cu6BPB5qmRnlbSkrzYjw8Uu2vuQ7Y8JbxfbTx/jp9lIiut2u+yG5U7/CJETzHF7RghDx4h2+BcGuolvO5JdE"
    "domUti/X9I4zGauzxVW80TWqFNdC7vM+7EUS2JbR8UX0z7YuwyGK3bRd41VaT3gmSG7tF+qWyi7qD3hs/UdkuolKzkf444XfLGCe"
    "U9o7NMWzjsqgnYnjImXKw3eMTUR7nuUtp/ar205D3I7C2TwYlPdvH2edR9JbSWI5myDsobcIO9SRN2jgirznukX3k93uLMtorZVH"
    "ecGKRLtp8GPspl+tkpWccLP2YhZySfWzxI81HvAuXGVCJM8r8vl5iTKrtGh21iJIZ4uPYqdtL8dIT6/Mvx0ieYs8+In2Q84PPh9m"
    "KZLujmWXLexLhfbwyJPZq+uWPFLFbYXb4qK5LKIbRWZ9lrlZ9MSeaj4QVp1eC3KT3q7wh0qsrw1Wpy6VDpk/zLdR3dUpyL9TxPqp"
    "xzL8lyPYR7mTw+1vaOW7Tm9/rN9VTZy/FT3T7ou0qxA7XPY+sZE9iOzr/jpCL9UN1F7y2TIveX44l+pLbxlrZRJvqXb9f8fpn1t9"
    "U3vJkO1PaJ5kxMgutyu32o9O9p7VHiOxVdlc+tLusRep1I7rtL7Rd0s+Vmp3y7Y4HmfdEewz61HtF7VCOI/lb3niD3kTzS6VUjdN"
    "9VTaKwzxHqlUzSxDK7/t9YkjDl2weyYs3FlvqllFul9nh90Nm31SIvpll98O4W84u7l1KIyT3puw+qpLvEt5d1Mlsoj/ABrsrYgU"
    "typ+R98JWcthvaEut7TntBS1EJdVVD73UcZy3cd4raVUhNRdTacuyO8L2TZe0kePtU7Z7PV0X6PT7py63vFy2e7q9+aNB3ifarLp"
    "pyJSV5Pe94U9k94vM3+3T2jfpYplXYqzFuqXfV7ZbIiy5Fdc9hO8b6pvelDFTZ0c1O5yu5O1SbvCPZfpls+5bxID3KxFa1R2lU/J"
    "LEu2bGX6U91ijtOrs76lg8Udn95d8NyRfr+xLKd6sMyH2RfRUy+xbx+sH+799V2aivtVw32v8lfsjiph/jpku6HdT7o71L2rP8n2"
    "8/aWKQxYWEfbJEjsIb6p5n2PHbDV0QY11q3NmLsp90HaTVpMqZqOzpIo5MOX5NWk+ke4eK3ZD8NLE95R72+qXUpO0ntOo7xqS/bl"
    "bTSfVWFvVlV/ejtJS3ntL1DJ7EuqCd6dOXQuols3305dKfTDcm7wvcTJYo7U099RJ7ye9fuj/wAf0rL2aVyptGlumX3nPdSL7W0p"
    "YhLqctr8PyUZLeL6ltVnuqz3btGi7je62je6i7Jd8X+1fau949BV2JbElqIu7iSZfduya1RvoiipmT0TktRWyu1vonay3GT2jF2j"
    "5mtSW0cxct0/3JPfxSzM+yzF7yxAp8HhPpchbwpsfZHZwd3HvZB/uV46pTzJ7LMuztX1fZe0UR2cGQMVZ9zx585KXdV2I/jlhCfX"
    "DPl4vsJlR3e1NNkdyDsou6lH9yZ9aRf92e5JEs1l1VeiFM8ze8VYj1TqOyjmTueVT1zlK8oPqkU8rEZbVRWmRkOQth9NWrPVU1Cz"
    "Ge6ipSdmVm25bxpS/apX5fik3rr9xHanTe2rSatrmDJGemCUXTvZPsqfiqLpv/8AP6YqFP8AH30t4U/p5ckpWaNS0x3jVlatLuUr"
    "wFLq9HI9REbesjO6marqh3T75Ppi7qe1Oj2Uey+1WV3Vl0tqUavbH8VKT136qm02TtoT2fUmrOo486e9b09VxqeoiUnclsXtJdMp"
    "R0jwNlPsktQ3Ye8vs836aRWk0Sva/Tfqk7wbtFdNNSs5bpvao9BB9KG9p9JS7pZfbN6SL1Qnmq9JBbeJsjI8sf4b9MCMujvb3f1v"
    "aWJfZdJUdyPZNjdi/wC4s5Prff6xEt6ktTcrC2E+lbRgNku1bQVuZCWpMi7zff6lu8doN7z3PUTZexN9U9o4S3G9Ch+Ry0O5T2cH"
    "YUictr2LjKkJaaa5lBdtZNFnpe8n+OU9FB3cKnbT2UZ7Mi9Tq97vb/DQZLuqS0DlcuRZKa5dPEneVOato/Yq7Rcv2oR0GV6XeFHZ"
    "zlqUH+3fS5R6oz3gipLTTqpSV9/TTUW31VY2dJ6a043VGWqWq5B2U+yPbB6R9Tq/jvpjF6qccQeqLdxMm0432k7xjK0IveEuqoiM"
    "rqe1K/RQleLJR1Sg3J1HpqRmqkIvTWq4qY7o3d/URLktim+jVphHck+un1FTuTsX0qW4pancxUjIj1SqsXU4S0lRWKq5lGMjEnvL"
    "1L3i7L6w3i1qjQ2pzPULppvb7t7wlvRlcii94R7fN/2qTsRe9963eupU3eU3ebfUnaE3dPeDI4pdiZDd1H+3RWqNeoYMz8lTan6d"
    "3X3q/jv+3DNDaRD8tXNRXnq3li9yRDv8y3UXcoxH1Sh3x3qLeRtIjsPG1r3jfaEZTi5xqwV406spueqw1cjPQ7SqMgTUicnEhIxK"
    "rFuVV9Mv+PB2Iy6pSLlyLJbxp4bu6NJ1XT0xPUqyb6act6t4v00ruT0uEtTqvq8y6ZxzCW0v3ITezdiWxe7UtUrWNX7Sp6En0U3e"
    "LV4prQiTG7tvai9oJ1KlGbjXq7SvZLBq6Uxd/wBuYadMZfhvc12HJToS1aKeqnOpilKQ2pEpXU8enkoxc3OVS8lNXhU7afZUd3J2"
    "k95KTi2lJTuz6t9NA1fuTW8WQfWpXq09nhwlYa5U6601J99Pd+pf7hU3jSxfTKm7uo+qtvGnlb1PtB9VF2MqDtKMrN7Te0TI5dVb"
    "chMT0yi9n1uVtK3jDtZhUn1NFN9GST0HdKWw5dPdCO7memdnTV6lfanF9DVoUHabkR2lORfphu9W6z6i49ooXbFbzemEulVemMVa"
    "EST0mkvdX/bhqssq16taWtJX16ivOWvaQ9iEbE6pRvqqJsp67VGaumMrx1Wctyf4aS1RUiM9MXTJS3L9NLFN2nTapUaHSq/7tK+2"
    "ZJ616eWl+sltS7Kkuu+9R3UE9Me2L6b3TFK6w57yfWov9mMlyYvoiS/HHdZJPSoOyKTFqi4S1jZLNzA9lfaxce067/a1/tQdipig"
    "7Ule0r1qmmn6Wn7q8r3MxlDU5bvXqjqajCptOPQrqneym9o2cb2cJ8uVWOop98u+O1R/mn3LeTdpSdpLuk95NlGeqNTrp7tUXvV/"
    "J9Kcrp6olVNlJvTVdo31U6felapUupowqMunTapq/cqPrlLbV0eneqkPeN7N9SwdkUQlao1oku6oUn+7Udh7U8D3NRN7z/H6bqpY"
    "qVNqlKxR76srqnhvaEutLplKzm7k2U3v94d9RClcjC1KUtEKKJvVUvepPeo9iD2n3znqn4i+l1/27qpG5LLL6Yxdk5Xa6SUtXCnm"
    "T6Y3g6h3JS3Myl+PVphiUsUp8uOmnXVpRaxF6SjoqHqSN9VRS0T2HsPpF3eqIuxVW/2W5Unpcn0fWL3Y1u31S7qD0zm7Cdhrpj2R"
    "tyltLvUczuortw2ygiMt5ZkXs5Mn2zVhSKm5KXQielxqbwRuy/sYRjOs27T+ye+u0akoxhTVowe199TcL7Qd1LsptWjaSqXkvT1N"
    "tGmrUtenLqm9NSUumlaBfU3K7jPTKtYzHXYW5WktPpnYfU9ZKaiSd6cpOKpz1KfVClLp+0ntN64w6lPEHpi7yVla95TJfg9Krel8"
    "qQ7WlK1O+9Z6nKRKR+SjDepKRTfVX3p1PxTl0X/a+r3M0vTy0RaTl6lvmU2QzcpZ0Nx9LRbdWSJXkU+sqMg9m+mn311+16eF36up"
    "ab6pai7jKLIZvqqQ76vfg8R08mDUaMdy9jUhRu7pi3LqJdsWWQWkm7wi7qXbA+1xkt4ycZRQ3u9hys4yVaEulQWpRi41KlmtXVGT"
    "VKpQfKyauY94VK63/wAjcdfaWcI9y5i0y6U8QnYezkSJ7NzTV+q5foT/AGzU0aVUp1tlHaDxbehtGOwxvbjTqR9RVnCVOpk8RyT7"
    "FLS7KhKv6qVlOem6m57ygt4JSqV7cz6/TMaE7xS2hsSxZaXFToR3jew+qlX2EyrubtX24Lcbuo9lNFF2ItRIvS0RWonvKlJSpQO1"
    "Re0emXmk/wBuluRemr9spv8Ab1Whbep3PaFOUlJ9RFEs6iruU5XLpuWx6Se1rOWEOd1VkVOyDvGpsJ9K/Au2ltCvua+t4Ut6k7Eb"
    "Mk+iUunxTWmLMcKDvWrdvod41XetLpJPdy5rfRF7EO9fklm8qsu0lGK9PfovvrZzIEaaNCg9SHkRYm7i3p/jKnb9ZPh5FvIl3SHs"
    "47EnCbm1GUbs9NPfbmUHaNOu9c4cqSvB6tZOWzXSvTQq0bPVKV5eZRhSp+PohPZ4n2uP7cO19yH2rDEUpOEtcao7xcd1J9UNoPg+"
    "14In23lTb4Qz/kalKTnD0y1aqk53HL9r06hEqThVlDqK20WLqU30w7Kb3pSuXHuWtD08tEYdJ6enqqyeheody5N7K6JPTKGnSQ3f"
    "lOxElHpVpRXUR7aMmPuvonPcvwhPVLtcZdNNpLUudX2mu2HYJk31Te17lGdyqtMcidoXvGGwtp1WenVpyQtxMpbkouVWq7kpaVUf"
    "THtj+Cn2+jlcnhStVwVY9UoK8VqlWr86ct36ePNnWnapUe88YlQdvUVSl+3Sj+SbvUkRe0UyTIj70Rdn4f4Xjxexp1mtRHNTJRii"
    "S1C7YvaQ8/429Uaai5OzlLJ3Rwo8GSxmNOFGUV6ehElVpxcqjvBxs56pQlpdruR9aNrVM0qTqqnPlOdq0dLZGXBn1fFY+qxKNp36"
    "3hcML0zcCu1r1ayGzqZj+OPdffgyAiMr8GX3Xdr0RgR3qQjqqRp6p1qWh030wl+3bpnqv/jTXLpn3WxPGrouX3knMo0lQo1avuKt"
    "bcg9p4UiXc2Mj0tHmT/bb0+m9PPeS0Spr/5aHasUty928QZeLlPZQadOmuldM5vqqbELk+69juPDPxzkr0qZTldYLdV7Et40NxyG"
    "eaXb6fte81uS7YMpF+ZUVS1eef8AM+7Vy6sOiXq6nLpw6YZdLphUW/inLrmtJB29RfpbtSk+t7yUhWpjp1JQJ7l9qe/CI3sMVopy"
    "uI+0YSnKeqMowvGOZZZB9JBaorZsTKUrOplFxksRJRII1WlqueXOOn09PmS9RphVYmRlpkylUlRiu2F7RknGzhKXDx9V2kXu7aIR"
    "qWfUMfahmi8IVio71PBU3jTf7cd2hDGQFlOzGMWaghZg9FTnW9RLXOpqaLrlU0p0NcmLsTuqfdU2qSZMlgxL0q6vWVdnsr9FC1sy"
    "7SO5Pun0khroeZ9lRf8AzUe6puoS/wDmjtDxiRK91lq873UcU23Rpw5tK+qVR9cN3NNT8LYguupEnvTjJujTZTjKpKS0t9IyLPTd"
    "rW3cXFtRpK3oKfbAb1KGb2eqz7VfUP8AMu59VSFtO9WpLCK8hPa6kTvGd+bTS/cPVvSWsnJJX29DTTJVpVa095XEU9kRGJl9onk8"
    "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"
    "v1FvST5IjzxutSCWWZNIpnbNfkllqTSx8lztzSEfIhjJrakssXWztJ1Hzun0F6yy21Fy9L77lvHcnVgtsv6CyLv1ltlvRTvvvmly"
    "xkuYrFI2QSfNLlqSSi5G2UXOnZcsJesuXIREUvsvtv5oJ0+G3hv6q/gvv+fFffLLEJbf4pnZgzvuWpen3PsZJLUhlixLISp0+1LE"
    "kEFiX6J+WKzvl1v6DuO0v+kTqPjdYvWa3pNLb7F9k1uQi2yCNtz4Lb53XxW1OogsKES8li+SdZ2mS2yPQvzwq22x6S9LF3Sf0G27"
    "5L7rbLEUuWI3RS1i5ggl+xbJ3YO0sS6XLUvSZpcik0vvtW5iskbJZcufJ8ncySyJ9yGjt9C/RW9FbyXLeovtmt6RS1Z2X8F9k0ks"
    "fNJ1U+KSJIl5IeCxLp1HaWrBC2Q6233J233yz4JROqkI+SdXo3VeiuW9ZZ/9eT706qQRMETs+S5Cpkil6wXILGKWwWLlj5rZnwfY"
    "jVW+65JCVqdKz96zI7F63IOk7aL5LZL1uQqxTM+LFPsiJL0srlyFguQnB96fJkllq3ZyOZbWcy2o5I5I5I5LbbZgXoZLb+RyMmTJ"
    "kyZrJmkzYtqLmNmDGyH451Yp8lmfJcsWO2lqTXurYuTSEWOmtkdWnJLZBYwRBJECmkPB2l6WpHsWJOp0jTS6MWpguqWIZYmJLpk6"
    "jJBLZLrZkFy27uM0iKdMmadsUvTpR3EliXklvdyORkyZMmTNO5l0YLKllTBgSSMVllrHeZLETTkcjkW1UmtyYrY5nKkbcUwRBJg+"
    "KfcxTFLI4mCek6XpMGKSWe65E06pO1XPsySxc7WWuXLshl64LmD4IO9li2ksrnyfJ962L1mawWydx1sjS5LHciDuLEHajuRxOJxJ"
    "aJSI6YLMyZpKOqOlHfqsTp7jv/08fI9X42ro0ojT3aUYMDp3GCxCycS9LYpYvk7mZLs+KWJbLFkYlmC9LouW2dXUZpMlzJmmSx3U"
    "gsWJLIxtZGk/MZmkz3HV1kvNLsszJkiaXMH2pbJ0lqXILFi9bma4p060TpFpr8UnTguK10QqR7l8HxS2T8wwcWYrg4mC6MGDiYLU"
    "wSztQ5RwO9QdKaJWuxfWd1yyIsfydaIVJZkszJkyZMmTkdzO1kfiM7C23gcSXoOJxJgjpZ3HaT1GS5Y7tMnRoTSJvJKRHQLMEaJg"
    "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"
    "Yn4VKiZlR8IVKIkqVKlSvAZlSvxPBKlealf/AMV/OpX/ADHw6/N/hfzd+Hw6/N8OvLHy+HX5vh1KleXfh/Fj4fCRPxd/gdRjKleS"
    "VAz5qVKlQJUrzUqVKlSpUqVKlSpUqVKlSvwuEqVKlfhUZcv+CpUqVKlSpUfNSpUqVKlSpUqVKlSpUqVKlSpUqVKlSokqVKlSpUSV"
    "KlSpUqVKiSpUqV5qVElRMSpUqVKlRJUSV4qfKJKiSonkqVHfhJUTzUqVcSJKiSpUSJ4YeExKlSvGUqJKjEiealQ8G/zPNSv+DUr+"
    "KpX/ADn/AJb/AAsqJ5qV5fDr83yx8u/D+aZlR8OvLGGox8OvLGVE8uvLHw+ElRInk15qBnzUqVKleD+KpUqVKlSpUDzTKf4KlRJT"
    "KlSpUqVKlSpUqV5qV+LKlealRPzqVK/GpUqVK/GpUqVElSpUr83UqV5d+GVExKlfi+aiPl3KifjUry+HUqVGU+EiMqJiVKjKfDEl"
    "RMSpUY+GfMZUYkqVKlQJUqVKlSpUqVKlSpUqV/w6lQP4X/lsqVKlfi/wv8L/AAv5pmV5dfimZUqV+FSo+H83fh/N34fDr8Xfh8Ov"
    "NRJUqJKlRJUqVKlepXmpXmpUqVK81Kj/AMOv4n+SpX89fwP8L/C/wv8ABUfDr8XcqJKjr8Xfh/N34fzd+Hw6/F34fDryxlSo+GMf"
    "FiO/U+JRKrRO1ZhbbAmmVKlSoEqG/NSv+c/m/wDNf4X+F8Ovxd+H83fh8OpUry+Hw6/F3Kj4dfzHfh8Ovxd+Hw6/F34Y+GMv2RGi"
    "PKbjzYjmLFWIpeHmV2VMtSpUqVKlSvNSpUqP/LfzqVH/AJb/AAv8L4dfi78P5u/wTEqV+L4dfi/gdfzHfh8Ovxd+Hw6/F35SVElS"
    "rbKNlywwVGmTESq1FlRGBYh84pwkquJV6lS7qVLalVuYYQCOWJUq4kDOdRDqPxKlSlRhPxqV/JUqVKlSpXlJUqUSiVKlSpUqVKlf"
    "xVK8vmpX41KlSpX5sqVKlRMyokqJ+KSvLrzUqVKiSomJUr8WVExKlfikqJj8UlRJUTEqVKlRMyokqJiVKlSomZUfFR8JEckVHuBY"
    "DSblvCQBZc6JkxAdcQC1Uo8VTUTpFGOZ7zLUPFo7ZnC+Ie6PS2nEehjZqIcQHEBqNwJUqVK/47/y38alSpUf+A78Ph1+b4dfm+HX"
    "5vh1+b4dfm+HX4u/D4dfi78Pl8dx4QyuIeI3RqpYbiW8kbPBCjJKPaIxcSnBcKLEOAigpy7idxj4hxMIiBS5ZSjJ3G6ikbE4glnU"
    "EXjVCsrHUfh+CV4qV5PlPlPlKlSpUqVKlSpUqVK/CpUqVKlSpUqVKlSpUqV4VKlSpUqVKlSpUqVK/Co+alT5T5RJUqVKlSvKSonh"
    "JUqVKlSokqJiVKlSokqJKiYlSpUqJ4SVExKlSpUqVElRMSpUqVHfjcqJiVK8pKiSomJUqVKiZ8OZUSV4XLhrxbSJUU1AnigcSFmK"
    "rQv3KlglRWEB1OQYi+CAeITxLZqLq9I3eYBqOEbsQ5hWEsJcU7JRqokoiEolSpUqJKiYlSv/AOA/8JlSvxd+H+FlRMfm/m78Ph1+"
    "Lvw+HXmpUfD4dfi7/B15qVHfh8OvxqJ5dfiJUsi3qBKStbhnNwgQVi8ChwkCOYoieLR44U6Q4IY1eeoImSFcLtKxZMyzuek9ol2H"
    "EVrULbIy4eC5UqO/D4ZUqUymUymUyvyqVKlSv5KleXzUqVKlSv5HUqV5SVElRPxqV5dSpUplMrwypXmpUTMqJ4dfikqJ4dSpUqVE"
    "zKYnh1Klfi+GVKlSomZUSVEx+SRGVExK/I/EYMpISyKWMwUF3ENpxJfvcIMMsMMIWxqP4Bj+BcPxHfh/hf5qlSpUqVKlSvxf4X+F"
    "/GpXl8OpUr8Xw6/F34fDr8Xfh8OpUry+H+ZUqO/D+bvw+HUqVKlfkY/ifiMGDBlwhwhBAjbHpDnSImVULXISllCo+K+59xJUTzUr"
    "8X+F81K/gqVKlSpUfNSvxf4X+F/N34fNSvxfDr8Xfh8Ovxd+H83fh/jP47eH83fh81K8u/wMY/yGvAy4sxThZg9yQFrGBCBARj1G"
    "nYQLIfUtiRdzCYU5RCliNsP3LAvJK9zLKmIW5ijn8WVKlSpUqVKiSpX41KlSpUqV5TwrwmJUqOMVG2fL+dSvyqV+Lr83w6lSvLvw"
    "/wAL4fxf4QzKj4dfm+HX4u/D4dfi78sfxd+Hw6/mNeAlQw3AWIwCd5i7IVVsQA25mRLrYy2plEqNI+2UMrSFtc8wmSUlUuamFNrH"
    "YCUeZZ3+AXK8leSpUSVEx5qVKlSpUqVK/KpUqVKOYjcTPipUqVKlSpUqP5v4Ovzfzd+H+F/hfDr8Xf4HX5vmpXl34fDr8Xflj+Lv"
    "w+HXkTqjNEAUC9zbLJRUrUBY4NZiNtQQYXA8mYZiVM1WgmnE7GbSjuQEP4heqh6jRNxjA2VkVKcMdu5RxLSjMDpS4ZZZQO7Mx1hA"
    "WoaLDMydlzVhAdfSC4WIWQnWot0lCURK1EeJa1U5OJfROlIQrBHsUvMjMkUJsW4rkxKdeFSokqARDxmZ81K/O4kqJKlSpXl34S5R"
    "ElSvKSiJKlSiUSpUd+KlSvNSpRKIn41KjvxUqJj8alR8OpUry78qiSpXl34qVE81KiZlRJUTEqV5TMrxUQqUSjzUqJKlEoiQjEsW"
    "M96VFGDG1W4ZgTPZUBsoTElzUMxaRXxEzVgTR/UuYEl+JhrCmAaEtXAJkhqJlqZhfsTCKgTRbC5Zsy7ZnARWLAKNRAzLRgmCMBHs"
    "EZtrD5xKceKc+JluZOkcklgrcCWoINFsJUwIKxFuDYCJKmZmV4Z6ipclSpUry/wv51Kj/C/m7/4SpUfDr83w6/F8JKlSpUqVEz4f"
    "Dr8Xfh81KlSonh8OvNSo+HyxjXEQUFQcpwqzTC1TVxtttAlKQWimWGYQ6Kiqwy+1wRxMEqqhZ7m8mvUCtMAMPgbcRbl4sbxUMR+h"
    "EfUYCjbmC6Kg6inmMc3LXqX6jY1NoReQxVygRpKZaAm4F1MuH7lwlG25VpiCpjLz2z4updypWUiZlTMehFqqJcRFj0RlDm4kC3OJ"
    "Waj7SpXmpUSVKlSpUrykqV5qVKlRJUqVKlSomZUqVKlSpUqJKiSokqVKlSpUEqJKleUzKiSomJUqVK8pKiY/F34EqVKlSpUTMqJK"
    "/CpUd+VRMSpXlJUSVHHiobxEskQcBK9wxLlkUJeXlViMxcXxFy5aWhk8VKYpxGLeSKvFQ1KlSpUAMG/EUbTMF1E3vqFtO4aIqK8G"
    "Lly5cWDBlxYZ8FTugn2iOItio7UtQyDmHCXB5RK3v83+F/hfzd+H83fh8Ovzfzd+Hw6/F34fDKleXfhlR81KiSokqJj8UlQSomJU"
    "qVKj4ZUTEqVCOFTlINthMNkQxpLjGziEC2vFbjAqVKswg8jmUjTwVlVjx8S2LOYp+BkmZbLYLcuZlGCcBibIDBJULc8QLrj7j7TL"
    "LjcyEuDLnEuDNxGDiZlwuC1eYg5zF5hXcValiXylDeI0wal2ZTKfxf4X83+FJUfzSVE8OpUqUymV4SVKlSpUqI3KYkqOvxTMqP5u"
    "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"
    "oz+iz/PNXzP6E//Z"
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
def foto_latar() -> str:
    """URL foto sawah: assets/hero.* bila ada (opsional), selain itu foto bawaan yang tertanam di file ini."""
    for nama in HERO_KANDIDAT:
        path = BASE_DIR / "assets" / nama
        if path.is_file():
            uri = gambar_data_uri(str(path), 1920, 1080)
            if uri:
                return uri
    return "data:image/jpeg;base64," + FOTO_SAWAH


def latar_hero() -> str:
    """Latar hero Beranda: foto sawah dengan lapisan gelap tipis supaya teks putih terbaca."""
    lapisan = "linear-gradient(180deg, rgba(10,40,20,.38) 0%, rgba(10,40,20,.22) 45%, rgba(10,40,20,.55) 100%)"
    return f"{lapisan}, url('{foto_latar()}')"


def gaya_global() -> None:
    """Seluruh aplikasi memakai foto sawah sebagai latar dengan lapisan terang agar teks mudah dibaca."""
    lapisan = "linear-gradient(180deg, rgba(244,248,239,.72) 0%, rgba(244,248,239,.88) 35%, rgba(244,248,239,.95) 100%)"
    st.markdown(f"<style>.stApp {{background-image: {lapisan}, url('{foto_latar()}');}}</style>", unsafe_allow_html=True)


def judul_halaman(bagian: str, judul: str, sub: str) -> None:
    tombol_kembali()
    st.markdown(
        f'<div class="ph"><div class="k">{bagian}</div><h1>{judul}</h1><p>{sub}</p></div>',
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
        kartu_langkah = []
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
            kartu_langkah.append(f'<div class="langkah"><div class="no">{no}</div><b>{judul}</b><span>{isi}</span></div>')
        st.markdown('<div class="grid g3">' + "".join(kartu_langkah) + "</div>", unsafe_allow_html=True)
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
        with st.container(border=True, key=f"kotak_hasil_{id_p}_{''.join(c for c in status if c.isalnum())}"):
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
            with kiri.container(border=True, key=f"kotak_kat{len(tampil_kode)}"):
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

        with kanan.container(border=True, key="kotak_ringkasan"):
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
    st.markdown(CSS, unsafe_allow_html=True)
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
