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

# Tema gelap bawaan Streamlit diatur langsung dari sini (tidak perlu .streamlit/config.toml),
# supaya tabel, kotak isian, checkbox, dan slider ikut serasi dengan latar foto sawah.
for _kunci, _nilai in {
    "theme.base": "dark",
    "theme.primaryColor": "#A6E07C",
    "theme.backgroundColor": "#0B1610",
    "theme.secondaryBackgroundColor": "#1A2A20",
    "theme.textColor": "#F5F8F1",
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
    initial_sidebar_state="expanded",
)

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

/* =====================================================================
   TEMA: foto sawah + kartu kaca (glass) + teks putih, seperti contoh
   ===================================================================== */
:root {
    --navy: #15152B;
    --kaca: rgba(14,28,20,.62);        /* latar kartu */
    --kaca2: rgba(22,42,30,.78);       /* kartu menonjol / hover */
    --garis: rgba(255,255,255,.13);     /* garis tepi kartu */
    --garis2: rgba(255,255,255,.08);    /* garis pemisah di dalam kartu */
    --teks: #F5F8F1;
    --muted: rgba(236,243,229,.70);
    --hijau: #A6E07C;                   /* aksen hijau muda */
    --hijau2: #6BBF45;
    --lembut: rgba(166,224,124,.16);
    --kuning: #F5CD6A;
    --blur: blur(14px);
    --bayang: 0 8px 24px rgba(0,0,0,.22);
}
html, body, .stApp, .stApp button, .stApp input, .stApp textarea, .stApp select {font-family: 'Plus Jakarta Sans', sans-serif;}
.stApp {color: var(--teks); background-color: #0B1610; background-size: cover; background-position: center;
    background-attachment: fixed; overflow-x: hidden;}
.block-container {padding: 2.6rem 2.5rem 2rem; max-width: 1280px;}
@media (max-width: 900px) {.block-container {padding: 3.4rem 1rem 1.5rem;}}
h1, h2, h3, h4, h5, h6 {color: var(--teks) !important; letter-spacing: -0.015em;}
a {color: var(--hijau);}
.stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp td, .stApp th,
.stApp input, .stApp textarea, .stApp button p, [data-testid="stMarkdownContainer"] div,
[data-testid="stMarkdownContainer"] span:not([class*="material"]) {font-family: 'Plus Jakarta Sans', sans-serif;}

/* ---------- Teks bawaan Streamlit ---------- */
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li,
[data-testid="stWidgetLabel"] p, [data-testid="stWidgetLabel"] label,
[data-testid="stCheckbox"] label p, [data-testid="stCaptionContainer"],
[data-testid="stMetricLabel"] p, [data-testid="stMetricValue"], [data-testid="stMetricDelta"],
[data-testid="stText"], [data-testid="stExpander"] summary p, [data-testid="stExpander"] summary span,
[data-testid="stSliderTickBarMin"], [data-testid="stSliderTickBarMax"], [data-testid="stThumbValue"] {color: var(--teks);}
[data-testid="stCaptionContainer"] {color: var(--muted) !important;}
.stApp code {background: rgba(255,255,255,.12); color: #DDF3CB; border-radius: 6px; padding: .05rem .35rem;}
hr, [data-testid="stDivider"] {border-color: var(--garis) !important;}

/* ---------- Header atas Streamlit: transparan ---------- */
header[data-testid="stHeader"] {background: transparent;}
header[data-testid="stHeader"] button, header[data-testid="stHeader"] a,
header[data-testid="stHeader"] span, header[data-testid="stHeader"] svg {color: #fff !important; fill: #fff;}

/* ---------- Tombol: pill ---------- */
div.stButton button, div.stDownloadButton button, div.stLinkButton > a {
    border-radius: 999px; font-weight: 700; padding: .55rem 1.4rem; transition: all .2s ease;
    background: var(--kaca); color: var(--teks); border: 1px solid var(--garis); backdrop-filter: var(--blur);}
div.stButton button p, div.stDownloadButton button p {color: inherit;}
div.stButton button:hover, div.stDownloadButton button:hover {background: var(--kaca2); border-color: rgba(255,255,255,.5);
    color: #fff; transform: translateY(-1px);}
div.stButton button[kind="primary"], [data-testid="stBaseButton-primary"] {
    background: #fff; color: var(--navy); border: 1px solid #fff;}
div.stButton button[kind="primary"]:hover, [data-testid="stBaseButton-primary"]:hover {
    background: #E9F6DF; color: var(--navy); border-color: #E9F6DF; box-shadow: 0 10px 26px rgba(0,0,0,.3);}
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primary"]:focus,
[data-testid="stBaseButton-primary"]:active, [data-testid="stBaseButton-primary"] p {color: var(--navy) !important;}
.st-key-hero [data-testid="stBaseButton-primary"], .st-key-hero [data-testid="stBaseButton-primary"]:focus,
.st-key-hero [data-testid="stBaseButton-primary"] p {color: #fff !important;}
[data-testid="stBaseButton-secondary"]:focus, [data-testid="stBaseButton-secondary"] p {color: var(--teks);}

/* ---------- Input, pilihan, slider, tab, expander, pesan ---------- */
[data-baseweb="select"] > div, [data-baseweb="input"] > div, [data-baseweb="base-input"],
.stTextInput input, .stTextArea textarea {background: rgba(255,255,255,.08) !important; border-color: var(--garis) !important;
    color: var(--teks) !important; border-radius: 14px !important;}
[data-baseweb="select"] div, [data-baseweb="select"] input, [data-baseweb="select"] svg {color: var(--teks); fill: var(--teks);}
[data-baseweb="tag"] {background: rgba(166,224,124,.22) !important; border: 1px solid rgba(166,224,124,.45); border-radius: 999px !important;}
[data-baseweb="tag"] span, [data-baseweb="tag"] svg {color: #E3F7D4 !important; fill: #E3F7D4 !important;}
[data-testid="stCheckbox"] [role="checkbox"], .stCheckbox span[aria-checked] {border-color: rgba(255,255,255,.55);}
.stSlider [role="slider"] {background: var(--hijau) !important; box-shadow: 0 0 0 4px rgba(166,224,124,.25);}
[data-testid="stProgress"] [role="progressbar"] > div > div > div {background: var(--hijau2) !important;}
[data-testid="stProgress"] [role="progressbar"] > div > div {background: rgba(255,255,255,.14) !important;}
[data-baseweb="tab-list"] {gap: .4rem; border-bottom: 1px solid var(--garis);}
button[data-baseweb="tab"] {background: transparent; padding: .5rem .9rem;}
button[data-baseweb="tab"] p {color: var(--muted); font-weight: 600;}
button[data-baseweb="tab"][aria-selected="true"] p {color: #fff; font-weight: 800;}
[data-baseweb="tab-highlight"] {background: var(--hijau) !important;}
[data-baseweb="tab-border"] {background: transparent !important;}
[data-testid="stExpander"] details {background: var(--kaca); border: 1px solid var(--garis); border-radius: 18px;
    backdrop-filter: var(--blur); -webkit-backdrop-filter: var(--blur);}
[data-testid="stExpander"] summary:hover p, [data-testid="stExpander"] summary:hover svg {color: var(--hijau); fill: var(--hijau);}
[data-testid="stExpander"] summary svg {fill: var(--teks); color: var(--teks);}
[data-testid="stAlert"], [data-testid="stAlertContainer"] {background: rgba(255,255,255,.10) !important; border: 1px solid var(--garis);
    border-radius: 16px !important; backdrop-filter: var(--blur);}
[data-testid="stAlert"] p, [data-testid="stAlertContainer"] p {color: var(--teks) !important;}
[data-testid="stMetric"] {background: var(--kaca); border: 1px solid var(--garis); border-radius: 18px; padding: .9rem 1.1rem;
    backdrop-filter: var(--blur);}
[data-testid="stDataFrame"], [data-testid="stTable"] {border-radius: 16px; overflow: hidden; border: 1px solid var(--garis);}
[data-testid="stGraphVizChart"] {background: var(--kaca); border: 1px solid var(--garis); border-radius: 20px; padding: 1rem;
    backdrop-filter: var(--blur);}
[data-testid="stGraphVizChart"] svg text {fill: #0F1A12;}
[data-testid="stImage"] img {border-radius: 16px;}

/* ---------- Sidebar: kaca gelap ---------- */
[data-testid="stSidebar"] {background: rgba(6,14,10,.62) !important; border-right: 1px solid var(--garis2);
    backdrop-filter: blur(18px); -webkit-backdrop-filter: blur(18px);}
section[data-testid="stSidebar"][aria-expanded="true"] {width: 17rem !important; min-width: 17rem !important;}
[data-testid="stSidebarHeader"] {padding: .6rem 1rem .2rem; height: auto; min-height: 0;}
[data-testid="stSidebarNav"] {padding-bottom: 0; margin-bottom: 0;}
[data-testid="stSidebarNav"]::before {content: "Sistem Pakar Padi"; display: block; font-weight: 800; font-size: 1.15rem;
    color: #fff; padding: .9rem 1rem .5rem;}
[data-testid="stSidebarNav"] ul {padding-bottom: .2rem;}
[data-testid="stSidebarNav"] span, [data-testid="stSidebarNav"] p, [data-testid="stSidebarNav"] header,
[data-testid="stSidebarNav"] div {color: rgba(255,255,255,.82);}
[data-testid="stSidebarNav"] a {border-radius: 999px; margin: 2px .4rem; padding-left: .9rem;}
[data-testid="stSidebarNav"] a:hover {background: rgba(255,255,255,.10);}
[data-testid="stSidebarNav"] a[aria-current="page"] {background: rgba(255,255,255,.16); border: 1px solid rgba(255,255,255,.26);}
[data-testid="stSidebarNav"] a[aria-current="page"] span {color: #fff; font-weight: 700;}
[data-testid="stSidebar"] [data-testid="stSidebarNavSeparator"] {border-color: var(--garis2);}
[data-testid="stSidebar"] button svg, [data-testid="stSidebarHeader"] svg {color: #fff; fill: #fff;}
[data-testid="stSidebarUserContent"] {padding-top: .4rem; padding-bottom: 1rem;}
[data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"] {gap: .5rem;}
.side-card {background: var(--kaca); border: 1px solid var(--garis); border-radius: 18px; padding: .8rem 1rem;}
.side-card .t {font-size: .72rem; letter-spacing: .1em; text-transform: uppercase; color: var(--muted); font-weight: 700;}
.side-card .n {font-size: 1.6rem; font-weight: 800; line-height: 1.25; color: #fff;}
.side-card .n span {font-size: .85rem; font-weight: 600; color: var(--muted);}
.side-card .bar {height: 6px; background: rgba(255,255,255,.18); border-radius: 99px; margin-top: .45rem; overflow: hidden;}
.side-card .bar i {display: block; height: 100%; background: var(--hijau); border-radius: 99px;}
.side-info {font-size: .82rem; color: var(--muted); line-height: 1.5;}

/* ---------- Kartu kaca: satu gaya untuk semua kotak ---------- */
.kartu, .pintas, .langkah, .hasil, .ringkas, .putaran, .aturan, .jejak, .fotokartu, .infogrid div, .risiko, .panel,
.gj, .detail, .daftar, .dua, .stat, .callout, .ringkasan, .alur .k {
    background: var(--kaca); border: 1px solid var(--garis); color: var(--teks);
    backdrop-filter: var(--blur); -webkit-backdrop-filter: var(--blur); box-shadow: var(--bayang);}

/* ---------- Beranda: hero ---------- */
.st-key-hero {position: relative; border-radius: 30px; overflow: hidden; padding: 3.6rem 2.5rem 2.4rem; min-height: 0;
    justify-content: flex-start; background-size: cover; background-position: center 65%; border: 1px solid var(--garis);
    box-shadow: 0 30px 70px rgba(0,0,0,.4);}
.hero2 {text-align: center; max-width: 920px; margin: 0 auto;}
.hero2 .tag2 {display: inline-block; padding: .4rem 1.1rem; border-radius: 999px; font-size: .82rem; font-weight: 600; color: #fff;
    background: rgba(255,255,255,.16); border: 1px solid rgba(255,255,255,.35); backdrop-filter: blur(8px); margin-bottom: 1.2rem;}
.hero2 h1 {color: #fff !important; font-size: 3.3rem; line-height: 1.12; font-weight: 800; margin: 0 0 1rem; padding: 0;
    letter-spacing: -0.025em; text-shadow: 0 2px 22px rgba(0,0,0,.35);}
.hero2 p {color: rgba(255,255,255,.9); font-size: 1.12rem; line-height: 1.65; margin: 0 auto 1.6rem; max-width: 640px;}
.st-key-hero div.stButton button {height: 3.4rem; font-size: 1rem;}
.st-key-hero div.stButton button[kind="primary"], .st-key-hero [data-testid="stBaseButton-primary"] {
    background: var(--navy); color: #fff; border-color: var(--navy);}
.st-key-hero div.stButton button[kind="primary"]:hover {background: #26264A; color: #fff; border-color: #26264A;}
.kaca-grid {display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1rem; margin-top: 2.6rem;}
.kaca {display: flex; align-items: center; gap: 1rem; padding: 1.3rem 1.3rem; border-radius: 22px; min-height: 104px;
    background: rgba(255,255,255,.14); border: 1px solid rgba(255,255,255,.34);
    backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px);}
.kaca b {font-size: 2.8rem; font-weight: 800; color: #fff; line-height: 1; letter-spacing: -0.03em;}
.kaca span {font-size: .9rem; color: rgba(255,255,255,.9); line-height: 1.45;}
@media (max-width: 900px) {
    .st-key-hero {padding: 2.6rem 1.2rem 1.4rem;}
    .hero2 h1 {font-size: 2.2rem;}
    .kaca-grid {grid-template-columns: repeat(2, minmax(0, 1fr)); margin-top: 2rem;}
    .kaca {flex-direction: column; align-items: flex-start; gap: .4rem;}
    .kaca b {font-size: 2.1rem;}
}
/* sisa gaya beranda lama (bila masih dipakai) */
.tag {display: inline-block; background: var(--lembut); color: var(--hijau); border-radius: 999px; padding: .28rem .9rem;
    font-size: .8rem; font-weight: 700; margin-bottom: 1rem;}
.hero-h {font-size: 2.7rem; line-height: 1.15; font-weight: 800; margin: 0 0 .9rem; color: #fff;}
.hero-h span {color: var(--hijau);}
.hero-p {font-size: 1.08rem; line-height: 1.7; color: var(--muted); margin: 0 0 1.3rem; max-width: 560px;}
.ringkasan {border-radius: 22px; padding: 1.1rem 1.5rem;}
.ringkasan .t {font-size: .74rem; letter-spacing: .14em; font-weight: 800; color: var(--muted); margin-bottom: .3rem;}
.ringkasan .r {display: flex; justify-content: space-between; align-items: center; padding: .75rem 0; border-top: 1px solid var(--garis2); font-size: .95rem;}
.ringkasan .r:first-of-type {border-top: none;}
.ringkasan .r b {font-size: 1.5rem; color: var(--hijau);}

/* ---------- Judul halaman & bagian ---------- */
.ph {margin: .2rem 0 1.5rem; padding: 1.6rem 2rem 1.5rem; border-radius: 24px; background: var(--kaca);
    border: 1px solid var(--garis); backdrop-filter: var(--blur); -webkit-backdrop-filter: var(--blur); box-shadow: var(--bayang);}
.ph .k {display: inline-block; font-size: .74rem; letter-spacing: .12em; text-transform: uppercase; font-weight: 700; color: #fff;
    background: rgba(255,255,255,.14); border: 1px solid var(--garis); border-radius: 999px; padding: .3rem .9rem;}
.ph h1 {margin: .6rem 0 .3rem; font-size: 2.2rem; font-weight: 800; padding: 0; color: #fff !important;}
.ph p {margin: 0; color: var(--muted); font-size: 1.02rem; max-width: 760px;}
.sek {margin: 2.6rem 0 1rem;}
.sek h2 {margin: 0 !important; font-size: 1.65rem !important; font-weight: 800 !important; padding: 0 !important; line-height: 1.25;}
.sek span {color: var(--muted); font-size: .98rem;}
.sek h2 span, .sek h2 a {font-size: inherit !important; color: #fff !important;}
.sub {font-weight: 800; font-size: 1.2rem; margin: 1.8rem 0 .8rem; color: #fff;}
.sub span {font-weight: 500; font-size: .88rem; color: var(--muted); margin-left: .5rem;}
@media (max-width: 700px) {.ph {padding: 1.5rem 1.2rem;} .ph h1 {font-size: 1.7rem;} .hero-h {font-size: 1.9rem;} .barrow .bl {width: 130px;}}

/* ---------- Komponen kecil ---------- */
.lb {display: inline-flex; align-items: center; justify-content: center; min-width: 2.5rem; height: 1.6rem; padding: 0 .55rem;
    border-radius: 999px; color: #fff; font-size: .72rem; font-weight: 800; letter-spacing: .04em;}
.badge {display: inline-block; padding: .18rem .8rem; border-radius: 999px; font-size: .76rem; font-weight: 700; color: #fff;}
.stat {border-left: 5px solid var(--hijau); border-radius: 20px; padding: 1rem 1.25rem;}
.stat .label {font-size: .85rem; color: var(--muted);}
.stat .angka {font-size: 2.3rem; font-weight: 800; line-height: 1.2; color: #fff;}
.callout {border-left: 5px solid var(--hijau); border-radius: 18px; padding: 1rem 1.3rem; margin: 1rem 0;}
.callout .t {font-size: .72rem; letter-spacing: .14em; font-weight: 800; color: var(--hijau); margin-bottom: .25rem;}
.callout p {margin: 0; line-height: 1.65; color: var(--teks);}
.kartu {border-radius: 22px; padding: 1.2rem 1.3rem; height: 100%;}
.kartu h4 {margin: .7rem 0 .1rem; font-size: 1.05rem;}
.kartu .latin {font-style: italic; font-size: .8rem; color: var(--muted); margin-bottom: .4rem;}
.kartu p {font-size: .88rem; color: var(--muted); margin: .5rem 0 0; line-height: 1.55;}
.pintas {border-radius: 22px; padding: 1.2rem 1.3rem .7rem;}
.pintas b {display: block; font-size: 1.05rem; margin-bottom: .2rem; color: #fff;}
.pintas span {font-size: .88rem; color: var(--muted); line-height: 1.5; display: block; margin-bottom: .6rem;}
.chip {display: inline-block; background: var(--lembut); color: #D4F2BD; border: 1px solid rgba(166,224,124,.35); border-radius: 999px;
    padding: .14rem .65rem; font-size: .8rem; font-weight: 700; margin: .15rem .2rem .15rem 0;}
.chip.k {background: rgba(245,205,106,.16); color: #F9DD95; border-color: rgba(245,205,106,.4);}
.chip.p {background: #fff; color: var(--navy); border-color: #fff;}
.langkah {border-radius: 22px; padding: 1.2rem 1.3rem; height: 100%;}
.langkah .no {display: inline-flex; width: 2.2rem; height: 2.2rem; border-radius: 50%; background: #fff; color: var(--navy);
    align-items: center; justify-content: center; font-weight: 800; margin-bottom: .6rem;}
.langkah b {display: block; margin-bottom: .15rem; color: #fff;}
.langkah span {font-size: .88rem; color: var(--muted); line-height: 1.55;}
.alur {display: flex; flex-wrap: wrap; align-items: center; gap: .5rem; margin: .3rem 0 1.2rem;}
.alur .k {border-radius: 999px; padding: .5rem 1rem; font-weight: 600; font-size: .88rem; box-shadow: none;}
.alur .p {color: var(--hijau); font-weight: 800;}

/* ---------- Hasil diagnosa ---------- */
.hasil {border-left: 6px solid var(--hijau); border-radius: 20px; padding: 1.1rem 1.5rem; margin: .6rem 0 1rem;}
.hasil .s {font-size: .74rem; letter-spacing: .12em; text-transform: uppercase; font-weight: 800; color: var(--muted);}
.hasil h3 {margin: .1rem 0 .15rem; font-size: 1.7rem; font-weight: 800;}
.hasil .l {font-size: .88rem; color: var(--muted);}
.gauge {--p: 0; --c: #A6E07C; width: 132px; height: 132px; border-radius: 50%; position: relative; margin: .2rem auto;
    background: conic-gradient(var(--c) calc(var(--p) * 1%), rgba(255,255,255,.14) 0); display: flex; align-items: center; justify-content: center;}
.gauge:before {content: ""; position: absolute; inset: 12px; border-radius: 50%; background: #13221A;}
.gauge span {position: relative; font-size: 1.7rem; font-weight: 800; color: #fff;}
.ringkas {border-radius: 20px; padding: 1.1rem 1.4rem; height: 100%;}
.ringkas .t {color: var(--muted); font-size: .76rem; text-transform: uppercase; letter-spacing: .1em;}
.ringkas .n {font-size: 1.6rem; font-weight: 800; margin: .1rem 0 .4rem; color: #fff;}
.barrow {display: flex; align-items: center; gap: .8rem; margin: .55rem 0;}
.barrow .bl {width: 270px; font-size: .9rem; display: flex; align-items: center; gap: .5rem; color: var(--teks);}
.barrow .track {flex: 1; height: 12px; background: rgba(255,255,255,.14); border-radius: 99px; overflow: hidden;}
.barrow .fill {height: 100%; border-radius: 99px;}
.barrow .bv {width: 48px; text-align: right; font-weight: 700; font-size: .9rem; color: #fff;}
.jejak {border-left: 4px solid var(--hijau); padding: .55rem 1rem; margin: .45rem 0; border-radius: 0 14px 14px 0; font-size: .88rem; box-shadow: none;}
.jejak code, .aturan code {background: var(--lembut); color: #D4F2BD; border-radius: 6px; padding: .05rem .35rem;}
.aturan {border-radius: 14px; padding: .65rem 1rem; margin: .4rem 0; font-size: .9rem; box-shadow: none;}
.aturan b {color: var(--kuning);}
.putaran {border-radius: 18px; padding: .9rem 1.2rem; margin: .7rem 0;}
.putaran .h {font-weight: 800; color: var(--hijau); margin-bottom: .3rem;}
.cocok {color: var(--hijau);} .belum {color: var(--kuning);}
table.mx {width: 100%; border-collapse: separate; border-spacing: 0; font-size: .84rem; background: var(--kaca); color: var(--teks);
    border: 1px solid var(--garis); border-radius: 16px; overflow: hidden; backdrop-filter: var(--blur);}
table.mx th, table.mx td {border-right: 1px solid var(--garis2); border-bottom: 1px solid var(--garis2); padding: .5rem .6rem; text-align: center;}
table.mx th {background: rgba(255,255,255,.10); color: #fff;}
table.mx td.l {text-align: left;}
table.mx td.y {background: rgba(166,224,124,.22); font-weight: 800; color: #E3F7D4;}

/* ---------- Foto & kartu penyakit ---------- */
.fotokartu {border-radius: 24px; overflow: hidden; height: 100%; display: flex; flex-direction: column;
    transition: transform .2s ease, box-shadow .2s ease, background .2s ease;}
.fotokartu:hover {transform: translateY(-4px); background: var(--kaca2); box-shadow: 0 22px 46px rgba(0,0,0,.38);}
.fotokartu .foto {display: block; width: 100%; aspect-ratio: 4 / 3; object-fit: cover;}
.fotokartu .isi {padding: 1rem 1.15rem 1.1rem; display: flex; flex-direction: column; flex: 1;}
.fotokartu h4 {margin: .6rem 0 .1rem; font-size: 1.12rem;}
.fotokartu .latin {font-style: italic; font-size: .8rem; color: var(--muted); margin-bottom: .45rem;}
.fotokartu p {font-size: .87rem; color: var(--muted); margin: 0 0 .6rem; line-height: 1.55; flex-grow: 1;}
.fotokartu .meta {font-size: .78rem; color: var(--muted); border-top: 1px solid var(--garis2); padding-top: .55rem; margin-top: auto;}
.foto.kosong {display: flex; flex-direction: column; align-items: center; justify-content: center; aspect-ratio: 4 / 3; color: #fff;
    border-radius: 16px;}
.foto.kosong span {font-size: 1.9rem; font-weight: 800; letter-spacing: .06em;}
.foto.kosong small {opacity: .85; font-size: .75rem;}
.galeri {display: grid; grid-template-columns: 1fr 1fr; gap: .5rem;}
.galeri img {width: 100%; aspect-ratio: 4 / 3; object-fit: cover; border-radius: 16px; border: 1px solid var(--garis);}
.galeri img:only-child {grid-column: 1 / -1;}
.infogrid {display: grid; grid-template-columns: 1fr 1fr; gap: .6rem;}
.infogrid div {border-radius: 16px; padding: .75rem .95rem; box-shadow: none;}
.infogrid small {display: block; color: var(--muted); font-size: .72rem; letter-spacing: .08em; text-transform: uppercase; font-weight: 700;}
.infogrid span {font-size: .88rem; line-height: 1.5; color: var(--teks);}
.risiko {border-top: 4px solid var(--hijau); border-radius: 20px; padding: 1rem 1.2rem; height: 100%;}
.risiko b {display: block; margin-bottom: .35rem; color: #fff;}
.risiko ul {margin: 0; padding-left: 1.1rem; font-size: .86rem; color: var(--muted); line-height: 1.6;}

/* ---------- Grid kartu sama tinggi ---------- */
.grid {display: grid; gap: 1.1rem; align-items: stretch;}
.g2 {grid-template-columns: repeat(2, minmax(0, 1fr));}
.g3 {grid-template-columns: repeat(3, minmax(0, 1fr));}
.g4 {grid-template-columns: repeat(4, minmax(0, 1fr));}
@media (max-width: 900px) {.g4 {grid-template-columns: repeat(2, minmax(0, 1fr));} .g3, .g2 {grid-template-columns: 1fr;}}
.grid > div {height: 100%; box-sizing: border-box;}

/* ---------- Panel daftar & gejala ---------- */
.panel {border-radius: 22px; overflow: hidden;}
.panel .hd {padding: .85rem 1.25rem; font-weight: 800; font-size: 1rem; color: #fff;}
.panel ol {list-style: none; margin: 0; padding: .5rem 1.25rem 1rem; counter-reset: n;}
.panel li {position: relative; padding: .7rem 0 .7rem 2.5rem; border-top: 1px dashed var(--garis2); font-size: .93rem; line-height: 1.6;
    counter-increment: n; color: var(--teks);}
.panel li:first-child {border-top: none;}
.panel li:before {content: counter(n); position: absolute; left: 0; top: .72rem; width: 1.7rem; height: 1.7rem; border-radius: 50%;
    background: #fff; color: var(--navy); font-weight: 800; font-size: .8rem; display: flex; align-items: center; justify-content: center;}
.gejala-grid {display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .6rem;}
@media (max-width: 900px) {.gejala-grid {grid-template-columns: 1fr;}}
.gj {display: flex; gap: .75rem; align-items: flex-start; border-left: 4px solid var(--hijau); border-radius: 16px;
    padding: .75rem .95rem; font-size: .9rem; line-height: 1.5; box-shadow: none;}
.gj b {flex: none; background: var(--lembut); color: #D4F2BD; border-radius: 999px; padding: .12rem .6rem; font-size: .78rem; font-weight: 800;}
.gj.belum {border-left-color: var(--kuning); background: rgba(245,205,106,.08);}
.gj.belum b {background: rgba(245,205,106,.18); color: #F9DD95;}
.pemicu {display: flex; flex-wrap: wrap; gap: .5rem;}
.pemicu span {background: rgba(245,205,106,.14); border: 1px solid rgba(245,205,106,.4); color: #F9DD95; border-radius: 999px;
    padding: .4rem .95rem; font-size: .87rem; font-weight: 600;}

/* ---------- Tata letak ringkas (satu kartu, banyak baris) ---------- */
.jp {margin: .2rem 0 1rem;}
.jp h3 {margin: .55rem 0 .15rem; font-size: 2rem; font-weight: 800;}
.jp .l {color: var(--muted); font-size: .92rem;}
.detail, .daftar {border-radius: 20px; padding: .25rem 1.3rem;}
.dr {display: grid; grid-template-columns: 8rem 1fr; gap: .8rem; padding: .8rem 0; border-top: 1px dashed var(--garis2); font-size: .92rem; line-height: 1.6;}
.dr:first-child {border-top: none;}
.dr b {font-size: .72rem; text-transform: uppercase; letter-spacing: .08em; color: var(--muted); padding-top: .2rem;}
.dg {display: flex; gap: .9rem; padding: .65rem 0; border-top: 1px dashed var(--garis2); font-size: .92rem; line-height: 1.55; align-items: baseline;}
.dg:first-child {border-top: none;}
.dg b {flex: none; min-width: 2.7rem; color: var(--hijau); font-weight: 800; font-size: .82rem;}
.daftar.belum .dg b {color: var(--kuning);}
.dua {display: grid; grid-template-columns: 1fr 1fr; border-radius: 20px; overflow: hidden;}
.dua > div {padding: 1rem 1.35rem 1.1rem;}
.dua > div + div {border-left: 1px solid var(--garis2);}
.dua h5 {margin: 0 0 .2rem; font-size: 1.05rem; font-weight: 800; filter: brightness(1.6) saturate(.9);}
.dua ol {list-style: none; margin: 0; padding: 0; counter-reset: n;}
.dua li {position: relative; padding: .65rem 0 .65rem 2.2rem; border-top: 1px dashed var(--garis2); counter-increment: n; font-size: .92rem; line-height: 1.6;}
.dua li:first-child {border-top: none;}
.dua li:before {content: counter(n); position: absolute; left: 0; top: .7rem; width: 1.6rem; height: 1.6rem; border-radius: 50%;
    background: #fff; color: var(--navy); font-weight: 800; font-size: .78rem; display: flex; align-items: center; justify-content: center;}
@media (max-width: 800px) {.dr {grid-template-columns: 1fr; gap: .1rem;} .dua {grid-template-columns: 1fr;}
    .dua > div + div {border-left: none; border-top: 1px solid var(--garis2);}}

/* ---------- Footer ---------- */
.foot {text-align: center; color: var(--muted); font-size: .82rem; margin-top: 2.6rem; padding: 1.4rem 1rem; border-radius: 22px;
    background: rgba(6,14,10,.55); border: 1px solid var(--garis2); backdrop-filter: var(--blur);}
/* ---------- Penyesuaian kerapian ---------- */
.st-key-tombol_kembali {margin-bottom: -.4rem;}
.st-key-tombol_kembali button {padding: .3rem 1rem !important; min-height: 0; font-size: .85rem;}
.st-key-tombol_kembali button p {font-size: .85rem;}
.st-key-hero div.stButton button {height: 3.1rem;}
.langkah .no {width: 2rem; height: 2rem; font-size: .9rem;}
.kartu, .pintas, .langkah, .risiko, .fotokartu {height: 100%;}
.fotokartu .foto {aspect-ratio: 16 / 10;}
.pintas {border-bottom-left-radius: 22px; border-bottom-right-radius: 22px; margin-bottom: .5rem;}
.stat {box-shadow: none;}
[data-testid="stVerticalBlock"] > [data-testid="stElementContainer"]:has(.sek) {margin-top: .2rem;}
[data-testid="stTabs"] {margin-top: .2rem;}
[class*="st-key-kotak_"] {background: var(--kaca); border: 1px solid var(--garis) !important; border-radius: 22px !important;
    padding: 1.1rem 1.2rem !important; backdrop-filter: var(--blur); -webkit-backdrop-filter: var(--blur); box-shadow: var(--bayang);}
[class*="st-key-kotak_"] [class*="st-key-kotak_"] {box-shadow: none;}
</style>
"""


# Letakkan foto sawah (lanskap) di assets/ dengan salah satu nama ini untuk latar hero.
HERO_KANDIDAT = ["hero.jpg", "hero.jpeg", "hero.png", "hero.webp"]

# Foto sawah (JPEG, base64) tertanam langsung di file ini: latar seluruh halaman & hero Beranda.
FOTO_SAWAH = (
    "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"
    "WSNDMGJWObVJqyWkOWCVgTSEnNlkBajQSM60iYpYbb9HD169GK86y43RZGpRokIuTRGmbCaI0YJslcUiXNWO8dZZemRTmUg3KVK8"
    "2AszNHGY5q0kXUmanUWaTzzqdscF2d08zl6FjJqsVqbnLdbTyVZ1ZygKZjn2c2k03ZJpUrmjNbiTeUSk6kQylgcWVFulWemaqbib"
    "zpYnVWTlvFaXzEu9Z1m2XEqZUmbopTpS5hqZRs0zWylgu5cmhHUTWpGMdBmrLIdPPWCZ0dmc1dmauaBoHnFmxgHRkwNcaJ1lwIao"
    "ztFK20561lIrQlxttJnWFmlFjclKmxovNVLOKUGpdZwaqIreXJGNz0mV30rn0S+Wm84krOr1INc4uLUWKpZaaK05ZoByI0WVGkZF"
    "mxlkdV8qOqOM1OuvO0runmiOmOfPc79/L2zejPNm2FuovTmOjKiNTNZsTvpqc715K65xuN1zydV+f0S7ZjjOtFWZuRz1pNY06sw0"
    "qK0nXPNpwy1Elo5tOq+Rxqs6rSsOrFwmttBy8WkXLltnmm8XMsXmtTVVznS8NJdCJl6HjplbyUutczrdZQm8Rhp0VElOHZIOtIhw"
    "mTqR14WqMNpI1WVbOXm565uy4liErKagdYmprLmHlkdJsuLsqnzXGuvIjsOd5dS5FL1GDqiasdZ1m24zTorOM2zI0dwVSmKy1eW5"
    "Szunb68Xz/QqeddTjlsZgqcVrOVma1x1LfJtZoc7N4zdXOdWaKcTRY9GqzfPDKetHFpO+5kXiHRm40qVlVSozjperjh2Fcuuc6nV"
    "EaYarK82xTGmHQGZ0ZwSUpz61qKLDPDtzqdXnlVcuenccDTt153jTz6IrGOmdTJ6kcpemxrhrlea0zcJ3qnpy65N3nmlVtLzmtGM"
    "bIl0zK9lmolrDaqznqtZzRWfPvvOygylxehNspRrmhzlmq561NKx1leV6Jz9EUtZa5BUOzPfDYJUQ2q1Flbp5a5jndE466pzXGoR"
    "vmriNzj2dakSxZ3Uxlh01tk8+hIussnoiKNMM3SKxsJq9oLCI25dXfo8v2s3m3z252bisJz2jWTHTLRxOtmkqssNOY6OlXGEGT1N"
    "bw0ilGi2SZHPobkI0rohTzrVYadKTyiNTTExe5tvw9eV5aZZFVNazbxY4e7LcuNMVjTnvc6L5dcXRY7yazKzbJ1MLh6lNmKstFte"
    "OuUVFxVPfGMNIW2u2U4bzBHVODg0i6nLqFzXQZca7sdMZ7LlwbJanKE6XxFndlOMd3PPLXdhGmgoutMUHVjWedbRjtUWySyXLnQW"
    "RF1qVlVtY3WkmDvOtefoyBZ1Z0Y7cUauddFtD52NM9zk6clZHVjNF56mWs3DiBNsKFekKJpzqTrOYZ3z7bXMwtTCr0jWIauhw8ok"
    "WmmenLq9OFtEslb05znrS6se2MvQwXnmy53mbVjdTKmzQjRYy1x1NsNZrbBdBnOkxhZWpFaYS3n0yGHRmkHObu0xervpy3yz0RGu"
    "VShbx0mzHk6Me2q34e23oeS4Y356qtYz0yWuLNFmxT0Y6uFZd27x1zdlbHK+edt+WTszy6MsryddL53ivPqzqMeidXbOCTn6s1po"
    "c24ta6MMZektK8s3e+d4t1zTqdT4c67c+fLU7pysylvo59MjU6FDy6eXXJd9s5wvbmFL0cLm6vOq71z1Kx6IWt1HNOrytFchMTua"
    "51imqy0pa57xydmesucqrB47RfMlWkyaRtUJrBnLTJsIpWLaEu3NcQ6wNNpxVbGWytzrDCsSNNOeKm5sc4lul8zpR28utNzsl8vQ"
    "Zcuk+hvXl71oWmccPPSKeL31YvNZjNAHzbw1npbOuNyLo5dIyvn7tOLbLazMyDpMyNc3kc83ffdVjtloKeeNlG2U1ATj0Z6Vn0YW"
    "4R0YdK+nk3V9fn9HPGtGeDWe9LLocKhZuG862cuPXju8NdFdd5axtnKeG2cuE7o00nMu7x5reXTmmK66x5unOl1Lnmtzj1Y25ow2"
    "7Ixyra/P7t3K6syedJeFtbjTLM6OfSpTC1tBfNXdF1lVVlyaZbRdXmOZ0WYGmbNcXjXXgch0Xh0WONBpcXdNaY6LLSJcZ3WVhbjT"
    "I0mqnqWHNevNpHSYJtfILpnGmpevO5dljoZac2+kvXONebW7Vwd9Vlee2WG9ZZzOeT3NteK1vSoKxFrTx9Pkk00V4c2uvNbu6z5w"
    "pRZV4uujl0SxvG0cfocnVHD1JWa8dO1GS1NHryLqbzk+fbztO3Lo4601M5Mq1nV6+D0Ofnm+Pu49XKfQ5d6YZWbPHbMnox0yKKhF"
    "45muc1V8fdy70c9x02+jmJnprM54jTDs1Xtg+cpt5WsoOvGXEGsb1lHZ5/S1qhl64b4dGOmPNvzWaK4SdPHeFvXPK616+aDLty2u"
    "sMOzFHHfyLy9WPXq5JKTj3qtQbrDPSeiOHXTFNo05StNOe3TTTmjYyWZreO8c9c3btntGebbw0qEluuezlO2Nc+JRWem3N1cdlyL"
    "TqhmWvB38h1475Lnvj2Zjw35cFrzb7i5eqLead8OjbHXmp9GegbmWQ89yuXpWS1UkTTse+Weapl7izp6uQ3XTwd/C10zok2zN8TD"
    "bDszHnmsneO9ZRT1Z6YMudaxt2c4uc0M6ky3z3t5ppbY7bTa8ujmjeMeiTLqwiGtuXehBc7Thcm75OjLRc+iXzvr1rzytt65fV8v"
    "uxnLeFlWHTnXX53XnGuE+jLxTgutzy6Oft03wqpnTXHu48sVRF56YS756QFGpw64dWg1GYZ78+9UWW649PHzz0zkq0fPoaZXLMXj"
    "0b3lVcmtd8aac5Uc15b1KznXNxExvj0tu4yiqmytc6lyo57OlZ2sY5d+9dHm9vFidmdxnOOeuXW9GmSxOf0vL9nV5M6mNYdKY6dc"
    "mHP0Ymu3NWZHTi7Yby1Zo11cOzh7sw4uvik7k+XN63OMzvjfHu6d+Gcm065Zsc51dFYaVHF0Zelq4c2m2c8zIrXLDazs5NuPN7Jm"
    "K6+RQdMaZrz75vpW+boKxvrzQisZ68Lz5RFc/QYo23W3EuvZhWJF68ddc49suG3JvJXLtkXOVWPbk6hdHn9UuG+d2STVXzdBLvxF"
    "V5/pcHb01y1pmi1vbE4+zjuttI15znnbLdz6sc5Nbych1Tyta6575ZaY51yvfk76dFa1GerOisr5c8beNbPLrywvHppvWeTirpXR"
    "PP0RG/n+jwa1pukY5axczrF3WNxsXvzdvPHBqaXU5bZaEPO3eVhJ2TCzKbjV2JrKenDTMbrGV7RnRyd3Lqru4u3M4uznN61x6M8Z"
    "uNIkM7rV4tdJ3eX2PN9DDz6259Tu5eh4uWmXNZqlWksm3qw20zrKLvOI14+wyrbzzr4+vmt6edXY8gqs8t93t5q5+WevAnVprbMv"
    "n0nLqrk0ianTVxw15+ibj0bTz9qjGubuswDKq1y6Rac+01ydt6RxdGe2YlGmI89Oa51y2nWufXk9auaTVFheJ6fn9XLmdu2U4vJZ"
    "zdW9Ty61uaZ5xuKcp78M7W4VGuUwunm6iKnKSyC3GtMduuuKsxzrjbtJUlTntFZPO3TKqrd8t4T2+Z11WHViGG3PuxWS6b16OdZz"
    "p0ZGc9fm+hGbl2cvTlz9XN1Jz7cnoZmcc2ul9eeGNLVGlcPd5mtWTrvM9OGuUCgvXj2mZ6eabdN+XoOSlvvd+d6OKtl5zlpzd11z"
    "b86zzvo5XJ1ziTS1yvRyVLptnXOed6nn9m0TeK9OfRy4m9Rlbj08nX0cXo8foS8W/le7M4c50NcV46dJe01i6eZ6fCejzxLV66YY"
    "58+0Vppwb46XXLVPfHU5uvDruuLt5d5OWVW22ZpmaPExnVYlu5y72nV53TFYasOieNbjq5NWrx2SJ6Oe61nblknuneMtPP6s5Oqc"
    "8KTZitZuZ5tefpvp9G+XhOesF1zl2Z82r17c1Zi5tsd66+JtPQ8j1+Oa7OPpxitebrmc9eXPVJy1sNect7M8bzOo5uvM8vo1w6a6"
    "4vDDG9lvShbTMUcy7ysU7iN8Z8/o5uzpuL59s5nTl6VcESGDnrqbU6305ztmbxnGMb9nD04nB24vV1251ix1cfZc8fXx9duuGO8m"
    "zxqW+Tu4LrLfm7OjmvKENefes9MGbJI11nPMv0uUxefYWqo0ki+forPCFudGjMTDXDttx6ODsyy6+LoHoc2Jtu+fLn9TxfZ1ZmTL"
    "nOffqfVi8uT1uZteb6vl9mue2O/n41v0YldHm9nLb3c86TPf5HapqsNOaZ3vm6dTly7OTpuHWlvL03tJBntjPPKW2PTtgr6uHuzO"
    "fLp8/TquMpdc9uW11lpps8vS55x5K1JjPfe8+h93OT53ZzRpzdGtk3w92Zmo6ScNcZnq59+Reh1zUR03VHJeWWcLq3xqbdDn65Md"
    "Md9bzW9Zzrjhvg+ffDTt5Orijr49cd6zfRVbcHTpmTx9HUVJniacnTFm2GO2t6aIxMXoJ2eD63OscHZw9tdnTz7c8cvVM61lO2Vl"
    "G/HJqZrWnBlqtVV06z2znaYvOWqqLw2MZcWLxet5HqHJnrW9RPU8y+Zmc9Gk9OLw5acPbXRwd73rzuisdOzj6s8oefVMq1tjGzWX"
    "G56OujHnu91YZ1q5vWbehxtGBFVNZ7JrnOOb3ZwY59vJ0cMp6vkdej0xMuTr4/R6brn25sTszTXDowVw7gS0Zr0c+iXoB85pyx1b"
    "Y8fXx7vR08PpYnLWXbdc3N2+Tu69pz5nQm8cubpx03155hbd9zPLK5unPQ5t73uuP0/KhdK69WN9cOGVvy9snlrsx666wXLGeUmm"
    "2sXmYb8u5xep5no0s5u7x5+/z7n14jn5wOfo6NObfmKvLXfTk6MelnDbLSZ28/eb07JS5c+brwnpa6s9cOKnpu8sR2a1r1cvZwxx"
    "b8Pdu+X6Swqunl1znXHfLLn9Pi7Y5414da7r5t8zbzdqrm20y3dJ6+LGd88dbeH1Mct6w0w30xW+urzcgt6DoxXV10c8c3Zy92Mc"
    "6l1fRw74msbRLy9XP01mt+PW+vQ5+fNb5aW7vk2xJ5+7Lr10w5euuDnnfte3HfDljn9LnUnZx782ZrGvLZ26c14cXXj09enFbmo6"
    "caHth2xzYbiczFvWvN1YzOka5Zzty6ZXXRVZJtMb5TpydbV46Y4xhrjfXbgTO+TJN+e+uXm6ua5BqlJ7OJejg09C3zvR4/RzMHzb"
    "5nJgdPWybcyGvNecEXnvpUWV0c3X5kexwdmHPGVnH137Pmex5PKdN6dLeXLcTC7cak4e5c9aW5i8JjSzXIvKpTLtwovUwyOWPS66"
    "zWZjOPfzdMvm6LfpcnG0mXV5/TUrfXM5sNd9axIqSp73Nc9ef6CcHVntUO2PKubOKFvrTWO+cznmta6ZLznXTl0wz25N96zUqzdY"
    "s9Dlnoyy0zSFQrTDZ6sNamWGsb1lFzvfTxdrjl1m5J7effHPk1KtnPeI64yWM0+atX0ODYa0eWmc4Vza7dz59ubHfPGrfRxXfD6e"
    "Z0YOOtZ56nONc9Irr4enkXfq4enOZ7PO7mvPp1pUJSV18fZLzud2cebs5Na6MdZk34ezguqrbTV1yrHE3XT5aLtxop41nEwRva0m"
    "NXbOomdunmvEHUr0Z3GM9GfL1a3z9vNdtXK54g5enprK05mb5OzWuHRRZqTqu+kdHLPNz7c/Tp1ZdGWOZw+nx611LJZ59q6fPxuG"
    "r3G50L5NiTXj0wtXRhvp1cG3LD6Oe63y6OXOXeZbO/Ler2ZCy6+bTmzOzz+7zN7206eW51w6OVfWiVyeb05X1kd94YuvFSso6fOX"
    "rqZmc5lam3Jvz3XTqZZhnhvveOvP1auue2PPFb8XfHPnry6vdxdatT058SdJes9uWhyvDeG/W5XHTJXPMVF53vSmoujq4vRhQjGF"
    "snJgaZ12cPVDSnXKZiA6bff53djPL08mtc/dnovJ3cyOmddObDlt9NWsdc504u/zdj1+D0c3hvHTV4rutM7mJNNMnJ3cvZzcxi3t"
    "p18XZzzxbYdu9Y46RJO3L0Vk49O6564vRzni00LrHo4vUk4Muzi1pmZcXjrF10c3Zg0GhM4vr407cKjGdLzsVTS5bVgbKM852wqN"
    "7q89azTw1r1PI9TjzMvQAz6sq54i+Xe3lrTXU6fN1xwXSu46vE9HgxemINQrl6NMe3l1l5NNuHpb159pl1F5r5tubU78+bpzOVaY"
    "dNdOTzk6qwcvQRlnHRPN2XWO2PSvNBnu/Q+P6/n+bOT236Xi0xVu3P6XnzHd5e/PrXf5+t26cWt2b5Z9DS6fP6cY8v1Obs3vyPQ5"
    "9bNuTr48L6cd0z4/S5Lrvxz7MOJHVc8959JBnNcvVdIuTLTVho1pqAzpm9nXybYxPo8Ppc88Ly9CZz5NOfe+vXkuSHUJka5dOl0s"
    "c52cepHnxlrq6rfHE6Jz6szndPW5w3lK5rNWtzjk6+O89WOjDsmc+Lqy1ty7mfS8z0uHjzyqenr0z35OrEj0+TbE8nTPfqnS8pdX"
    "zejjPkex5vfq83ZydGXI631Tyuk1eXp5PQ04+vk9DLmvm6ae2mHOc/P0vrqL5+jOdMerFbjLpzgwWYrmd63xINe/JTWOek6uu3N0"
    "45nJ0cd13bXz88Z85XTXo4dPHzc3d5vqay3iYm8LmlvaMN28+jz9O68erM4uieTeo7uTrTIM40z0zsz6MFddXL3c0Vi97eeXNm6e"
    "ecx38XXEtStpEe15Xfx8Zhvz12tmPSZbZ9ERy93CLv5tTy+vJddrty358+bTHYnq48renHck6PG93zZdrw6KzpTGu+3DznPtl0db"
    "kS5miNpJzS3vKOnl6bHtyiuZtV9nAtFZp1ehweh5+Xk+t5PpdNZcPVhT6eToXE6Mwy3JmMt+hrZ4ThxVHq9LjrydXPHN18fSvL1c"
    "z0OjGs55tVfXo5x0ziM9+nfXNZzjnPZiLy7LDT0+Pt5eWcfU8z1Tx/S8z19ajbOOWODsvn77y1z0znLv4e3LG6UzGfXwtdGdrVVE"
    "pxej53dvWHqef6nLPgehxde5tgpms+iXWOmN267xMnH6PLacnVxdutcwXWnL24L1cmjjfIqTHXNyLLr4dX0cqx58r183o307eesc"
    "Tojs823qx15pnfOKpxUW6RGer1dfB1888d8vZ13hvx7ydPL6/mYbZ7Szydma1rF0W7bc2mJwdK69uLLejSdXhhn25s5pTrfeYace"
    "PD6nkev03xZ9/IvXjzetLz87wmN8unj1rp83o7N6jmjukyzrNm82LOmN2+heM8OfN7Pie1dec7Vnfw9HnZvZOvBc9HNpjps7xt0w"
    "eeta6c/RrXCqetYamVunZw9EmK3yNPW4a445uvNWHJ2Z710eZ7HkS+ry9XNmdfkdudmPqeX6kuOG3OnWs9YnOsNNsOviOnmrVnDb"
    "mrW+2FOZJc1eOHfdYoUz14VnJ1YLol5+zzPazPN7ODtt4PV8/pl6Obrw585x5fR7b4erl6pMN+bW30fK7uHE7Dm9HM8vr4u/prCb"
    "gNsdJitd+HCNObo665phavVnty5zPVntre/P1XzzyQVq4LXl3ejKpk6cq5Gt2CG6iSdlMyZONa2vGsY5vS870tdPM7eH1KnnkzOn"
    "F5IOeu3GXgmldcS83RGieZ18enXotNok9Dl1w440d5snLpvq5StVW2PTJyelw+vi+Zflen0t8vZhlpm1M87iuu9c9IxzrWZu9sGp"
    "K7ctsOPHn9TpqONDGkrm1rrW3NJpLBQK3TbTLM6+Dp48471nWUbc6s6+F9F1XJb1qUprTJzVxea66aKMuPretc/Ty7JWc4610x6X"
    "HzzRy7V08vW8Yvzp6d76/O6NeeVhjpu8XpcPp61x63zZm+mNZxyer5no63wdD47aZ1M4IgemZbpjtzpop57p9fHtb2578/LFWtEy"
    "1WMkevyLMy11570ihTn6vk+l5OFVE99114GcRveDW8ZCT2eZ6C8/VhUzpmNc9J2OjzNuaujIWtYMN3rie3EnTOeeMu3j1OTfHXpv"
    "CJ6NI0yqL4+7ht64NM5fJ0cm9epi8+XN5Nb3pWs5nD6fnekvHvGdDm7kiNmt+Tbnuujny7JOrh7OTnjH1PJ7N3g7ubbe98Ohc8p4"
    "bTF4a9keV6GbuuDfE0rR8+t9PbPNx54dMLevR5enLlnnnC+ka1nWy5eMR1+Z7F6eN3+Z6lzG/F25nmehnOrx90c+tGXVjWyU5zef"
    "Rz2vo54LWOtuqeGc69vDvnL5ida00xK6CYiJS3rRvXMw0w6Lerm25eeef1Od70uD0S3nmY1r089OLlyNdbtgM43c6SYZ5VqVzdFb"
    "69WHRwZnp8HVhzzPZjnu5erx64nld/L29Nc3o+X35efvl0XPFpn1705zvOeC9q3vmXdzyen5vVPPDK5jqw0ac++Lru53POt5PWe/"
    "z+/hy4+3g6u3TPt5yTfK455i8NOlenNtC25O6SNOXqXKspmVpvya1z7Y3vfRltEh6uXDzz6Pleh5Mno5VjWmN4b1n6fD2W8w9DN5"
    "byY9PLpJfH38mtbXJjGLnXe+zKcszP0+bbM18rbLd1VzJj6fHvdc98ZXV0eb34meTdmV64a108+jk5/X8f1I87u8/uWe3g7eWODq"
    "8/r665NIusOqtpevgvPnnPTc0dvhh49WGq/R5urE4c89NsfU49ZeL0s4rm7OHsScqC8Ua1tz5dpx3LrSGzl01w1ovPUvDbDOehBM"
    "wqnW2RZtkXJhrk7durC8ZiJ0qoy6jPC41r0d/M9fhjw107dumvmd3BnPq8/Z52Zr3czxnO8Orcfn6GtrXjOm/R59ejjjmcbMZKOy"
    "6y05e3DzuvPTe6gwmTp4u2683t4PT2vzvQ8/OXj3cO9PTo5TXo5+rGXw7uTm6uTbVTrnOzO4zJW2dvZxb45nH1B13vw93BmdRncz"
    "m5etZ9HN1Vn0c14ybc9rKc16HlehxKdXH3pzdmVQTAlcPVhb15CR8/Qrqt+LRexXxYzn08fTtWdRGlzrLzqixb47Rxbznq7b5mMZ"
    "ZKOvXs25enlzOXp5tayc761zeh5/sZz5Xfzbs5647y56Z5Bs0hvXNlG/O7M+3g9K7xxXPpreW534RPLHP2YRt38PdwzXQ3xnr8nT"
    "yYnF24nXWm01zzfFty07ye1bHPEO3rarblk15+jms6JnqayvrnljGtOa3n59Mu2ujSJzFma605zEW+QuuXXlM3fPriZmuOldF88s"
    "Z7qtzTkxnsjblyULXbp4l0S6c+uszz9GKk4Orm6e3Xm68OuXbbDLliG41nn7MtLa6eD0ebzN406b2x1yzk5+7zbV63DrXPzdGO71"
    "YV14zy5a4dN9WOuMz03nXPHF383fvfnLDsqmjEjfn3Miday0jYnBaWxaExtVdCzurq8MZx6INatJTOunP1Ri7AMpt6ebojOVlle9"
    "m2G0yYbc113Z1OZ0Zp5xx9fJr06Lq5OuZ0vOuc5bMtDu4e1eCNefeuvo4enGOSzXp0y2598405+rjzY6MN96O3m35YymsrMevj6d"
    "aMGWdGuKzKMtJMVhv03n6fmenhyRfNprtMGlYOTfl0Z1c1ZR2Tl35nLhBu7Eb5nJ3eX6Fc4uy6xFvM8u3D360c2nKdq383M623Fb"
    "cuEztfP1W9cY8/PPFpG/p7GNZpcBa66+KKJ3HthtjHJemGtd3n9mOc+v5XpedjNnRjbjHVy7vqeX6nl88vWb3eX2vH9jDi25OiHy"
    "68uptXd5t6V0cHpVjkqZ7+ffDnc/S5sqy7fN62be3PhGXZx6vd4vs+bq7W8WEjbfTi9Hj0mVw+p5lvbz7c9dklYzl3eZ2XXDteGr"
    "0YaZybpmczzbY733vHXnz4erK+m+bfm6FTvnCp0t1IvGebfm13pFRJp1cnVjGHPot73eW2c8W+T3pMLVvz9GM9HFPZbFvkznbROT"
    "jrTLp0vp5u3njnvHSuzzfa8TDbbCtI5tzV3n0vGyt6Z7uHb5/oSbeZ6vk5dIG7vSnlnnJOlHCF1NJtzRBrtjMiN+Te36fl+lznGQ"
    "bRcF1eufqZnm3lSKZLdPS4OvGfP3hapcMy6segT5OiS8mTOXRnWtcvRn2N3lksc9JhVpjZR25Y5ka8fq61wc/ThvV5dLOXWkoq1k"
    "w7ubpzHy+p5UnRzbhnm9NOzh2nGdDbnK4971rbmZnHJ0ZXvendw9XKYuNrnLl00307fL6eWU9LzO9nBrKvQ5d65ks9U8/t4Ovbu4"
    "t+bnO/m0mObE6+3SubSJzrk7Obe/Q52c87eb0xrT5enm3eocZj0jokz5erK0zrG3smoxhAa0uzj6JOfQm3m1Wmqspaz6nnd0clPF"
    "JO3iut8o62ZcPOaxtW10cfSvG7etSRome+O2Zlvh3yY46FtXzb4xr5/ZjrrHXzdE5Yel5fpzevj+t5MzYttXDHTLevY5rXLnz+h5"
    "fqa343XzbadmUb88QnS5ubJ5Onk6arrziTTDXrt4Kiilnqj59Ztn0/M9HnOPK+nd5Y1etd3m64Sb3fNjEOH06dmWvPjG/N14q5Wd"
    "nTnUSa5uLq7yuZHnZrMuJM7qOiIiqclmeR1dGay4NQ666OIMZ7uIKjuBSwzOzygxX1BrOHQFuUBnOHUG7noEvPqFhIRp3BL53QEz"
    "xdwVz4B06X2Bic8AaemHPHk9AbvNsFkbgTQTXH1hqPmDMrnDp0n0gxnm3COTEOu+lhmT1BnniBd55BvW1hz54dQVx7BddPmgdeQF"
    "c4b3vqHPOW4TOXMHTc7gOgzlYBbr1Ac2Qa1GoJHYGXF6QTPPAXRoEzj2A1jIZ59CDM3gLucgZy5w69PUyDhjh9AOuscQH0hnPVzB"
    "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"
    "1fpatX/Pr03Vetf7GlXruRmgf4dq/wBEetq0fS/w3+Gv5tq/9lSpV+hSpUqVKlSpUqVKlSr8NKlXrSpUq9aVKlSxWKxWKxWKxWKx"
    "WKxWKr0pUq/kWh/DpV/4mlSpV+jX4q9KVKlSpUqVKlSxCxCoKgqVKlSpUsViqVKlSpV+OlSpUtsrHoN15/Fav9G/0R6n/wAJX8q/"
    "5VKvSlQVKlSr8WKc+nZuCEie+nh/NzhYIKzcs3LqOEbH4h8gcBI8EuzkY/BzH26bk7qOKEjnSk7/AK9q/wDbUrCyCzWazKzKzWay"
    "CyC2/hbKwsgsvx5q/S0N/wAV/p/bNB62PpsgQsjYdapV63+C0XUhIEHLqvBdI4q6ZYVq1atFzga3IxNt9D62rKyKva/U7rJX6M4u"
    "E2RfLi/JWpXPCbK0rrMsBRSl7vw0q/2uQWQWR/WyKyKyWQWx/Qr0sKx+OyjY9A22bKwqCbg8o4rNhRcsqHV4mS0JKWwW1lWr9Mgs"
    "lur/AAZK1atZLJWsqWaD7WdOyKbInPo2iUCnILymLJi4LJqzReT6X+rfqPAO5JW5UbgAXNAyDoUBknyZNacS12f4bX39bVq/17Vq"
    "wrCsK/4trIq1f8iyuouoV1Atj6Wrv9Cj63fpZWCouWO1WCxy6aq1Sw2qgrQcUMgP4FV6X+DZX+C1av0aUSFfpSoq1fpf6N/jtZK/"
    "QuXlCwrJTjSHstX6l9G80x2SccU92P8AJv8AFatX+G1asKwr/kktC2/QyVj0sKlY/Dfpt6fawTQX3yBN2r32Vkn7gb2A5pd1LJdQ"
    "T/f6+fTZFE0LVfh2Vq/TZN9bRP6GSyWVi1ZVlNWSyWSJVq1ay/R2VBUqWK4qgr2HIlHw3lH6+QfGI9WtCNVayVq/9natX6WrVq1f"
    "qck21YWR9LV+trf08etOWDliViUG0qC3cumgx1YFYOWCxN4rErDbFYqlRLq3DdsSum5YFYb9Sl21cS4Fcr3CwVMXSXTXRchC5dIL"
    "o7dHZ8Za1rXTo6aZfTTr6adfTTr6adfSalfSalfS6hfSahfS6pfS6lfTTNDYJHMGllK+llX0k6+klTtO+JrG5u+mmX00q+nnRhcv"
    "p5V9NMukb6Eq6EtfTzLoTLoTLoTLoTLoTLoTLoShCGZdKZdKZYPDQSu6E1shAa8IxbuD3JtAtla49ZtmQUJQUXx1bFbFbECEKKxV"
    "etq1e2BpUqKoqiqVFUVSpUVSpUsfQOxJN+tKlSpYrH04rZcVstvw2Qs3/o16AtRw/DS3WRTrX9VX4qTGhx2v2+ruq5d1q7y7ywmK"
    "6My6c6xnXTnXTnXS1C6WoXR1K6OoXS1CDJl0p76U94SJzZHKpFTig1XS6YXTCxasGLoxLoxLpRLpRLoxLowprYWjpQrpwrCFBsAP"
    "ViRdC5FsBVQrtK4gcoVnCs4l1I66oQmKzC6xXWN9RpXArtBcCqYqiVRKol2lcVdpHortK4l2Vca4K2K2oYolqsLguCvjayWaEhXU"
    "K6shQExWOoXTnXT1K6eoXRnXTnXRlXRlX0719M9fSuX0rl9PS+nC6IXSXTcum5YuWLliViVgsCsVisFifw0qVFUVSpUqXJclyXJb"
    "rf12Wy2W3pY9Yn9b12Wy2/Hut1gFj+HdbrdPaSsVRWJC6zwXahwTJMxut1ut1yvlkeosSF9VKvqZV9TKvqZV9TKvqZV9TKvqZV9R"
    "KjqJV9RKvqJUJSUHWnEhW16LaG9WfS/S7/FRVFYlYldNy6b10pF05F0ZV0Jl0Jl9PMvppl9PMuhMvp5l9NInQODcIUIYUOivytVp"
    "F09MulEulFfThRjjXSjK6TQgIVjEsIlhEqhrJq7a4K2LtodIrCFU1cVsqWL1g9YPWD103rB6wd6bLZbeu/6G6sqysigLWQWZWblm"
    "5ZOWTlut1gFgF0mLpMQjYECwLtrtrguCpipixasWqmqmrFYrFYrFYrFYrFYrFYqlSxCoLELELFqwasWrFqxasWrFqxaqYqYu2u2u"
    "C4LFqpqoKgqVLFYrEpzSjGumsCqKpyorErEqiqKpypyxcqcujIulIvp5V9PKvppl9NMvpZl9LMvpZl9LMvpZV9JIhpZF0XpsZaRC"
    "AgGj06TUGxLFioLj6WrKtytyt6t6ycsnK3K3K3q3rJyycrcrcrKty3VlZeuy4LgqYqYqYqYsY1ixYRLCJYxrGNYxqo12121bVk1Z"
    "NWTVYWytWslkslkslkrKsrIrIrIrIrJZLJZBZtWbVkFkFmFmFks1k5W5dwJzJHLpyLpSLB6wkQikXQK6C6C+mYvpmL6Vi+lYvpGr"
    "6Rq+jC+jC+jX0a+jcvo3L6R6+kevpXr6WVfTSr6eVdKRdORVKqlVzLvrLULLULqaldTUrraldfUL6mdfUTr6mZfVSr6uRfWSL6x6"
    "+tcvrivrl9cF9cF9a1fWtX1oX1oX1YX1bV9UxfUxL6iNfURrrxITxLrQrrRLrRLqxLqMWbFmFmFayVq1ZVlbrdbqysnrJ6t6t65X"
    "yVuVuVuVuW6ordb+l2vtsqRG3SC6blUwHUeD1wuu1dZq6zVmFmFav0tWFYVhWFatWrVlWVkVut/w7KgqCoKgqVetfixCxCxWKxWK"
    "pUqVKlSxWKpV+G2q2LKNZRrNizYuo1dRqzCzCyWRVlWrW6yKsrdb+tfi3W/rav1tbrdWsla4risI1hEulGulEuhGuhGvp2L6dq6A"
    "X05X0zl0JF0Jl0Jl0JV0Z10576UywkrGS8TWJsBOHp/Xhfbvto9NdqwI0Gs6gDV0xh0m5MizaIXPXRffSfQhlIEchXTkvB5GEqwl"
    "WMmOMi5rn+nSpV+HZbelokLJZFZLiuNU38F7ZWr9fuvuPTkt1v6HZUfSlusd2hUq2oKgqCoLa9vT7ev2r0tWPwbfrU1dNi6bF0GL"
    "6Zq+lX0+30710n10pF05FjIEXPCzfl1SuqhKs1msrXn9G6W3pe3rva3/AA1+latWrVq1urVlW5ZFZFZLJWstuC4rGNYRrpQroxL6"
    "eFfTQr6WFfSwr6ONfQsX0TV9EF9EV9G5fSyL6SVdCddHULp6kjHUg1qKrUVatWrVlX6X+GlSr0pUqVLFEbYkrx6bKt6X3+yoVQWN"
    "qlW6pVsfP9ha+y8H7b/jr0pUqX3/ABfa/Swr/BX8EfgtXvfpav1tWtlkFmslatWt7BVlElWVve5O6ooCWrlVyrqSX9QV1yvqCuuV"
    "9QvqAuuxdVi6rF1WLNqyarCsLZbfr0vtSpY/ob+lj8O6tWVd+l/g+/2sKwvsfKtAohNQuvTfCivt9vufRytXt6ByJ2J3QJVoFAq0"
    "EPX7o+CrV73tatZIOCFK+J9Pt91RulSpV60qWIWIVKkfFeh8euyv0+y2Wy+2SyWW+QrJZq9vCz3u1aL0XUbWW6tAUD5Kq/Xyr9Pt"
    "6nyfS+N7LwsRWIuh6YtVNJLWFOY0owtI6DV9OF0RfSa1Frbw3wXK7ejkuWHcQdIWh776zr6xQ1BX1LV12rrMK6zCuq1CRqzGWQVq"
    "/T7elobL+oXn08u+9rJZrJWFaJVL3Navv9qFUK2WyPhbBDze4O6vfwsle17Wvv6fakF4VC0fTYKqR8n3IKiqc0gbAb05UfTELHbF"
    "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"
    "3czed3VVmfVsislUrGP2Ghqv8xp/Ap8nf+Wyv7Gl2ZRfcXy0K8H/AO7l/kPP+Dpfr/DqVMrq4PsdJQrT7lTM6SprSJlkZlVfpdpd"
    "l/Az/kVXX5K/zWRqV0NBV1Xy6ETT/I2f8KnyaXaGhqaGaMnUozl30KaFDM97qfJldqcmcDgzZlMyRSSK40dd2xsbGcjqM2ZUPBFV"
    "R0qnudK/J0r8nSvydK/J0r8nSvyfpr8nQvyfpr8n6a/JWUUl7mKNGjy/k2/J5fyV8P5MU5Khhi8zy/k6V+TSP5M6fk2/JovyZSWL"
    "dGVPyVwr8nSvydK/J0r8mi/JovydK/J0r8lcKp7nSvydK/J0r8nQZxOk6SrgaGau6ToOk6TUXiOo6jqodaMmrtTW/UxbGv8AD1v1"
    "urqVv1Nb9btTNmp1HV8+v8PNVPDH5sruP4XingMKnUo9b+k0ZoaM0Ok6TpOk6TQ0NDQ0KH/9P/6VaKNGd2czKZ/zB/zB+ufrH65+"
    "uf8AMH/MH65+uU/4g/5hn/MM/wCZZX47Os/VaP1mfrM/XZ+uz9WR+qzqZlaM/VZ+qfqs/UZ+oz9R0MrRmUpfk/UZ+o/yfqS/JnNm"
    "UjOT/JnKR1S/Jqzf8nU/yZNnU/ydT/J1M6mdT/Jqzf8AJqzVlG3Q1ZqzqZlM8UzrOs6zrOtHUjqR1I1RqjY2/Jqvyar8mf8Auf8A"
    "9NP73aGhqanUdZ1HUdZ1n6h1HWdZ1nWdR1GpqdZ1nUdR1HUampoaGhpfoaGl3SdI1ho0dPy6fwOs6jqOo6jqOo6jqOs6jqOofhF+"
    "7K4KGhoaGhoa/cpU0NTU1NTqOo1NTU1NTqM5mpXCcGrNzc3Nzc3NzRmjOlnSzpZ0s6TpOk6T9M/TP0z9M/TP0zoP0zoOg6btzqOg"
    "WTNz9Q/UP1DOR1GVqfqX6mt36ZodB+mdB03aHQfpGVmdJ0HSdJTCdB+mfon6RnZH6Rozc3PMeY8xubm5qzVnmPMaMzTOl3dR1HWd"
    "Z1HUfqn6p+ufrn65+qdZ1nWdZ1nWdR1GqNUao1Rt8uhoaGhoaGh0mhoaHSdJoaGhoaGhoaGho/k6jqOo6jqOs6zU1+VZfwdDpOk6"
    "TpOk6TS7pNPk0GPwnSfplWzQyijpR0HSjRGiNEaI2NjY2v1NTrOs6jU1v1v0RodJ0o6ToR0nSdJoaGh0mhoaHSdJoZq7Y0RojQ0N"
    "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"
    "upsPS3E//9k="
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
    lapisan = "linear-gradient(180deg, rgba(8,16,12,.30) 0%, rgba(8,16,12,.22) 40%, rgba(8,16,12,.70) 100%)"
    return f"{lapisan}, url('{foto_latar()}')"


def gaya_global() -> None:
    """Seluruh aplikasi memakai foto sawah sebagai latar (tetap saat digulir) dengan lapisan gelap."""
    lapisan = "linear-gradient(180deg, rgba(5,14,9,.74) 0%, rgba(5,14,9,.86) 40%, rgba(5,14,9,.93) 100%)"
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
        'node [fontname="Helvetica", fontsize=11, style=filled, color="#FFFFFF"];',
        'edge [color="#CFE9BD", arrowsize=0.7];',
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
