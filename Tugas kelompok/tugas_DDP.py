import base64
from datetime import datetime
from pathlib import Path
import time
import streamlit as st


# ==========================================
# 1. KONFIGURASI HALAMAN & CSS
# ==========================================
st.set_page_config(page_title="Fokus Belajar", page_icon="⏱️", layout="wide")

BASE_DIR = Path(__file__).parent
PATH_CSS = BASE_DIR / "Style.css"
PATH_AUDIO = BASE_DIR / "nada_dering.mp3"

if PATH_CSS.exists():
    css_teks = PATH_CSS.read_text(encoding="utf-8")
    st.markdown(f"<style>{css_teks}</style>", unsafe_allow_html=True)
else:
    st.warning("File Style.css tidak ditemukan.")


# ==========================================
# 2. INISIALISASI SESSION STATE
# ==========================================
DEFAULT_STATE = {
    "daftar_tugas": [],
    "riwayat_sesi": [],
    "sedang_jalan": False,
    "sisa_detik": 25 * 60,
    "durasi_awal": 25,
    "mode_aktif": "Belajar (25 Menit)",
    "tugas_aktif": "Belajar Umum",
    "menu_aktif": "Dashboard Ringkasan",
    "putar_suara": False,
}

for key, value in DEFAULT_STATE.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==========================================
# 3. FUNGSI BANTUAN (AUDIO, WAKTU, MODE)
# ==========================================
def putar_audio_selesai(path_audio: Path) -> None:
    """Memutar file audio MP3 satu kali lewat tag HTML5 audio."""
    if not path_audio.exists():
        st.caption("File nada_dering.mp3 belum ditemukan di folder proyek.")
        return

    audio_base64 = base64.b64encode(path_audio.read_bytes()).decode("utf-8")
    st.markdown(
        f"""
        <audio autoplay>
            <source src="data:audio/mp3;base64,{audio_base64}" type="audio/mpeg">
        </audio>
        """,
        unsafe_allow_html=True,
    )


def format_waktu(total_detik: int) -> str:
    """Mengubah jumlah detik menjadi format MM:SS."""
    menit, detik = divmod(max(0, total_detik), 60)
    return f"{menit:02d}:{detik:02d}"


def hitung_durasi_mode(mode: str) -> int:
    """Mengembalikan durasi dalam menit sesuai mode timer."""
    durasi_bawaan = {
        "Belajar (25 Menit)": 25,
        "Deep Work (50 Menit)": 50,
        "Istirahat (5 Menit)": 5,
    }
    if mode in durasi_bawaan:
        return durasi_bawaan[mode]

    return int(
        st.number_input("Durasi (menit):", min_value=1, max_value=120, value=15)
    )


# Notifikasi & suara saat sesi baru saja selesai
if st.session_state.putar_suara:
    st.success("Waktu belajar selesai! Sesi telah dicatat ke riwayat.")
    putar_audio_selesai(PATH_AUDIO)
    st.session_state.putar_suara = False


# ==========================================
# 4. SIDEBAR NAVIGASI & STATUS TIMER
# ==========================================
DAFTAR_MENU = [
    "Dashboard Ringkasan",
    "Pemrosesan Timer Fokus",
    "Pemrosesan Daftar Tugas",
    "Pemrosesan Riwayat & Laporan",
]

with st.sidebar:
    st.title("🧭 Navigasi Menu")
    st.write("Pilih Pemrosesan:")

    for item in DAFTAR_MENU:
        is_aktif = st.session_state.menu_aktif == item
        if st.button(
            item,
            key=f"btn_{item}",
            use_container_width=True,
            type="primary" if is_aktif else "secondary",
        ):
            st.session_state.menu_aktif = item
            st.rerun()

    st.divider()

    status_teks = "🟢 Berjalan" if st.session_state.sedang_jalan else "⏸️ Dijeda/Berhenti"
    waktu_teks = format_waktu(st.session_state.sisa_detik)
    st.info(f"**Status Timer:** {status_teks}\n\n**Sisa Waktu:** {waktu_teks}")

menu = st.session_state.menu_aktif
st.title("Fokus Belajar")
st.divider()


# ==========================================
# 5. HALAMAN / MENU UTAMA
# ==========================================
if menu == "Dashboard Ringkasan":
    st.subheader("📊 Ringkasan Aktivitas Belajar")

    total_sesi = len(st.session_state.riwayat_sesi)
    total_menit = sum(r["Durasi (Menit)"] for r in st.session_state.riwayat_sesi)
    tugas_selesai = sum(1 for t in st.session_state.daftar_tugas if t["selesai"])
    total_tugas = len(st.session_state.daftar_tugas)

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Sesi Selesai", f"{total_sesi} Sesi")
    c2.metric("Total Waktu Fokus", f"{total_menit} Menit")
    c3.metric("Tugas Selesai", f"{tugas_selesai} / {total_tugas}")

    st.divider()
    st.write(
        "Gunakan menu di **Sidebar sebelah kiri** untuk mengelola timer, "
        "menambah tugas, atau mengunduh laporan riwayat sesi Anda."
    )

elif menu == "Pemrosesan Timer Fokus":
    st.subheader("⏱️ Timer Sesi Fokus")

    opsi_mode = [
        "Belajar (25 Menit)",
        "Deep Work (50 Menit)",
        "Istirahat (5 Menit)",
        "Kustom",
    ]
    col1, col2 = st.columns(2)

    with col1:
        mode = st.selectbox(
            "Pilih Mode:",
            opsi_mode,
            index=opsi_mode.index(st.session_state.mode_aktif),
        )
        st.session_state.mode_aktif = mode

        menit = hitung_durasi_mode(mode)

        # Reset otomatis jika durasi berubah saat timer tidak berjalan
        if not st.session_state.sedang_jalan and st.session_state.durasi_awal != menit:
            st.session_state.durasi_awal = menit
            st.session_state.sisa_detik = menit * 60

    with col2:
        tugas_belum_selesai = [
            t["nama"] for t in st.session_state.daftar_tugas if not t["selesai"]
        ]
        opsi_tugas = ["Belajar Umum"] + tugas_belum_selesai
        idx_tugas = (
            opsi_tugas.index(st.session_state.tugas_aktif)
            if st.session_state.tugas_aktif in opsi_tugas
            else 0
        )
        st.session_state.tugas_aktif = st.selectbox(
            "Target Tugas:", opsi_tugas, index=idx_tugas
        )

    label_metric = (
        f"Mode: {st.session_state.mode_aktif} | Target: {st.session_state.tugas_aktif}"
    )
    st.metric(label=label_metric, value=format_waktu(st.session_state.sisa_detik))

    total_detik = max(1, st.session_state.durasi_awal * 60)
    progress_val = min(
        1.0, max(0.0, (total_detik - st.session_state.sisa_detik) / total_detik)
    )
    st.progress(progress_val)

    b1, b2, b3 = st.columns(3)
    if b1.button("▶️ Mulai", use_container_width=True):
        st.session_state.sedang_jalan = True
        st.rerun()
    if b2.button("⏸️ Jeda", use_container_width=True):
        st.session_state.sedang_jalan = False
        st.rerun()
    if b3.button("🔄 Reset", use_container_width=True):
        st.session_state.sedang_jalan = False
        st.session_state.sisa_detik = st.session_state.durasi_awal * 60
        st.rerun()

elif menu == "Pemrosesan Daftar Tugas":
    st.subheader("📝 Daftar Tugas Harian")

    with st.form("form_tugas", clear_on_submit=True):
        tugas_baru = st.text_input(
            "Nama Tugas:", placeholder="Contoh: Mengerjakan tugas Matkom"
        )
        if st.form_submit_button("➕ Tambah Tugas") and tugas_baru.strip():
            st.session_state.daftar_tugas.append(
                {"nama": tugas_baru.strip(), "selesai": False}
            )
            st.rerun()

    if not st.session_state.daftar_tugas:
        st.info("Belum ada tugas yang ditambahkan.")
    else:
        for i, tugas in enumerate(st.session_state.daftar_tugas):
            c1, c2 = st.columns([0.9, 0.1])
            status = c1.checkbox(tugas["nama"], value=tugas["selesai"], key=f"t_{i}")
            if status != tugas["selesai"]:
                st.session_state.daftar_tugas[i]["selesai"] = status
                st.rerun()
            if c2.button("🗑️", key=f"hapus_{i}"):
                st.session_state.daftar_tugas.pop(i)
                st.rerun()

elif menu == "Pemrosesan Riwayat & Laporan":
    st.subheader("📑 Riwayat Sesi Selesai & Ekspor Data")

    if st.session_state.riwayat_sesi:
        st.table(st.session_state.riwayat_sesi)

        baris_csv = ["Waktu,Mode,Tugas,Durasi (Menit)"]
        for r in st.session_state.riwayat_sesi:
            baris_csv.append(
                f"{r['Waktu']},{r['Mode']},{r['Tugas']},{r['Durasi (Menit)']}"
            )
        teks_csv = "\n".join(baris_csv)

        col_dl, col_clr = st.columns([0.3, 0.7])
        col_dl.download_button(
            "📥 Unduh CSV",
            data=teks_csv,
            file_name="riwayat_fokus.csv",
            mime="text/csv",
        )
        if col_clr.button("🗑️ Hapus Semua Riwayat"):
            st.session_state.riwayat_sesi = []
            st.rerun()
    else:
        st.info("Belum ada sesi yang selesai.")


# ==========================================
# 6. LOGIKA HITUNG MUNDUR TIMER
# ==========================================
if st.session_state.sedang_jalan and st.session_state.sisa_detik > 0:
    time.sleep(1)
    st.session_state.sisa_detik -= 1
    st.rerun()

elif st.session_state.sedang_jalan and st.session_state.sisa_detik == 0:
    st.session_state.sedang_jalan = False
    st.session_state.putar_suara = True
    st.session_state.riwayat_sesi.append(
        {
            "Waktu": datetime.now().strftime("%H:%M:%S"),
            "Mode": st.session_state.mode_aktif,
            "Tugas": st.session_state.tugas_aktif,
            "Durasi (Menit)": st.session_state.durasi_awal,
        }
    )
    st.session_state.sisa_detik = st.session_state.durasi_awal * 60
    st.balloons()
    st.rerun()