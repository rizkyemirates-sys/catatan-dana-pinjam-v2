
"""
Aplikasi Pencatatan Dana Pinjam (Hutang / Piutang Pribadi)
Dibangun menggunakan Python, Streamlit, PostgreSQL / SQLite3, Pandas, dan Plotly.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date, timedelta
from typing import Optional
import io
import urllib.parse
import socket

import database as db

# Inisialisasi Database
db.init_db()

# --- Konfigurasi Halaman Streamlit ---
st.set_page_config(
    page_title="Catatan Dana Pinjam",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Custom Styling CSS ---
st.markdown("""
<style>
    /* Global font & smooth container */
    .main-title {
        font-size: 2.1rem;
        font-weight: 700;
        color: #1E293B;
        margin-bottom: 0.2rem;
    }
    .sub-title {
        font-size: 0.98rem;
        color: #64748B;
        margin-bottom: 1.5rem;
    }
    
    /* KPI Card styling */
    .kpi-card {
        background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
        border-radius: 12px;
        padding: 18px 20px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
        border: 1px solid #e2e8f0;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .kpi-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 18px rgba(0, 0, 0, 0.08);
    }
    .kpi-label {
        font-size: 0.85rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        color: #64748b;
        margin-bottom: 6px;
    }
    .kpi-value {
        font-size: 1.65rem;
        font-weight: 700;
        color: #0f172a;
        margin-bottom: 4px;
    }
    .kpi-caption {
        font-size: 0.78rem;
        color: #94a3b8;
    }
    
    /* Badges */
    .badge {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
    }
    .badge-lunas {
        background-color: #DCFCE7;
        color: #166534;
        border: 1px solid #BBF7D0;
    }
    .badge-cicilan {
        background-color: #FEF3C7;
        color: #92400E;
        border: 1px solid #FDE68A;
    }
    .badge-belum {
        background-color: #FEE2E2;
        color: #991B1B;
        border: 1px solid #FECACA;
    }
    .badge-piutang {
        background-color: #E0E7FF;
        color: #3730A3;
        border: 1px solid #C7D2FE;
    }
    .badge-hutang {
        background-color: #FFEDD5;
        color: #9A3412;
        border: 1px solid #FED7AA;
    }
    
    /* Alert cards */
    .alert-card-danger {
        background-color: #FEF2F2;
        border-left: 5px solid #EF4444;
        padding: 12px 16px;
        border-radius: 8px;
        margin-bottom: 12px;
        color: #991B1B;
    }
    .alert-card-warning {
        background-color: #FFFBEB;
        border-left: 5px solid #F59E0B;
        padding: 12px 16px;
        border-radius: 8px;
        margin-bottom: 12px;
        color: #92400E;
    }
    .alert-card-success {
        background-color: #F0FDF4;
        border-left: 5px solid #10B981;
        padding: 12px 16px;
        border-radius: 8px;
        margin-bottom: 12px;
        color: #166534;
    }

    /* Responsif untuk Smartphone & Layar Kecil */
    @media (max-width: 768px) {
        .main-title { font-size: 1.5rem !important; }
        .sub-title  { font-size: 0.85rem !important; margin-bottom: 1rem !important; }
        .kpi-card   { padding: 12px 14px !important; margin-bottom: 8px !important; }
        .kpi-value  { font-size: 1.3rem !important; }
        .kpi-label  { font-size: 0.75rem !important; }
    }
</style>
""", unsafe_allow_html=True)


# --- Helper Functions ---
def get_local_ip() -> str:
    """Mendeteksi IP lokal laptop pada jaringan Wi-Fi / Hotspot."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def format_rupiah(nominal) -> str:
    """Format angka float menjadi representasi string Rupiah (misal: Rp 1.500.000)."""
    if nominal is None:
        return "Rp 0"
    try:
        if pd.isna(nominal):
            return "Rp 0"
    except (TypeError, ValueError):
        return "Rp 0"
    return f"Rp {int(round(float(nominal))):,}".replace(",", ".")


def to_date(val) -> Optional[date]:
    """Mengonversi nilai tanggal apa pun (str, date, datetime, pd.Timestamp) ke date object secara aman."""
    if val is None:
        return None
    try:
        if pd.isna(val):
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    try:
        return datetime.strptime(str(val)[:10], "%Y-%m-%d").date()
    except Exception:
        try:
            ts = pd.to_datetime(val)
            return ts.date() if hasattr(ts, "date") else None
        except Exception:
            return None


def format_tanggal_indo(tgl_val) -> str:
    """Mengubah format YYYY-MM-DD atau date/datetime/Timestamp menjadi format tanggal Indonesia yang ramah dibaca."""
    if tgl_val is None:
        return "-"
    try:
        if pd.isna(tgl_val):
            return "-"
    except (TypeError, ValueError):
        pass

    dt = to_date(tgl_val)
    if dt is None:
        return str(tgl_val)

    bulan_indo = [
        "", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
        "Jul", "Agu", "Sep", "Okt", "Nov", "Des"
    ]
    return f"{dt.day} {bulan_indo[dt.month]} {dt.year}"


def buat_link_wa(nomor: str, nama: str, kategori: str, sisa: float, jatuh_tempo: str) -> str:
    """Membuat link pesan otomatis WhatsApp untuk pengingat pinjaman yang sopan."""
    nomor_bersih = "".join(filter(str.isdigit, str(nomor)))
    if nomor_bersih.startswith("0"):
        nomor_bersih = "62" + nomor_bersih[1:]
    elif nomor_bersih.startswith("8"):
        nomor_bersih = "62" + nomor_bersih

    pesan = (
        f"Halo {nama}, salam silaturahmi. 🙏\n\n"
        f"Sekadar pengingat informasi catatan dana pinjaman ({kategori}):\n"
        f"• Sisa Tagihan: {format_rupiah(sisa)}\n"
        f"• Tanggal Jatuh Tempo: {format_tanggal_indo(jatuh_tempo)}\n\n"
        f"Terima kasih banyak atas perhatian dan kerjasamanya."
    )
    url_pesan = urllib.parse.quote(pesan)
    return f"https://wa.me/{nomor_bersih}?text={url_pesan}"


# --- Sidebar Menu & Pengaturan ---
with st.sidebar:
    st.markdown("### 💰 Dana Pinjam v1.0")
    st.caption("Pencatatan Piutang & Hutang Pribadi")
    st.divider()
    
    # Ringkasan Cepat
    kpi_side = db.get_ringkasan_kpi()
    mode_badge = kpi_side.get("mode", "SQLite 💾")
    if "PostgreSQL" in mode_badge:
        st.success(f"🌐 **Mode Cloud** — {mode_badge}\nData sinkron di semua perangkat.")
    else:
        st.info(f"💾 **Mode Lokal** — {mode_badge}\nDatabase: `pinjaman.db` (Lokal)")

    # Informasi Akses Multi-Device
    local_ip = get_local_ip()
    with st.expander("📱 Akses dari HP / Laptop Lain", expanded=True):
        st.markdown(f"""
        **💻 Di Laptop ini:**
        ```
        http://localhost:8501
        ```
        **📱 Di HP / Perangkat Lain:**
        ```
        http://{local_ip}:8501
        ```
        <div style='font-size:0.78rem; color:#64748B; margin-top:4px;'>
        📶 <i>Pastikan HP & Laptop tersambung ke Wi-Fi / Hotspot yang sama. Setiap catatan yang diisi di HP akan otomatis muncul di Laptop secara real-time!</i>
        </div>
        """, unsafe_allow_html=True)

    st.divider()
    
    # Alat Pengujian / Data Demo
    with st.expander("🛠️ Alat & Database", expanded=False):
        st.write("Ingin mencoba aplikasi dengan data contoh?")
        if st.button("🧪 Muat Data Contoh (Demo)", use_container_width=True):
            db.seed_demo_data()
            st.success("Data contoh berhasil dimuat!")
            st.rerun()
            
        st.markdown("<br>", unsafe_allow_html=True)
        st.write("Reset database ke kondisi awal:")
        konfirmasi_reset = st.checkbox("Konfirmasi kosongkan database")
        if st.button("🚨 Reset Database", type="secondary", disabled=not konfirmasi_reset, use_container_width=True):
            db.reset_database()
            st.warning("Database berhasil dikosongkan.")
            st.rerun()

    st.divider()
    st.markdown("""
    **💡 Tips Penggunaan:**
    1. Masukkan pinjaman di **Tambah Transaksi**.
    2. Pantau tagihan jatuh tempo di **Dashboard**.
    3. Catat cicilan bertahap di **Bayar Cicilan**.
    4. Unduh rekap Excel/CSV di **Export Laporan**.
    """)

# --- Header Aplikasi ---
col_logo, col_desc = st.columns([1, 8])
with col_logo:
    st.markdown("<h1 style='font-size: 3.2rem; margin: 0;'>💼</h1>", unsafe_allow_html=True)
with col_desc:
    st.markdown("<div class='main-title'>Catatan Dana Pinjam</div>", unsafe_allow_html=True)
    st.markdown("<div class='sub-title'>Kelola Piutang (orang berhutang ke Anda) & Hutang Pribadi secara rapi, akurat, dan transparan.</div>", unsafe_allow_html=True)

# --- Tab Navigasi Utama ---
tab_dashboard, tab_input, tab_bayar, tab_tabel, tab_export = st.tabs([
    "📊 Dashboard Ringkasan",
    "➕ Tambah Transaksi",
    "💳 Bayar Cicilan / Pelunasan",
    "📋 Daftar & Kelola Data",
    "📥 Export Laporan"
])


# ==============================================================================
# TAB 1: DASHBOARD RINGKASAN
# ==============================================================================
with tab_dashboard:
    kpi = db.get_ringkasan_kpi()
    
    # Baris KPI Cards
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
        <div class='kpi-card' style='border-top: 4px solid #3B82F6;'>
            <div class='kpi-label'>📈 Piutang Aktif (Uang di Luar)</div>
            <div class='kpi-value' style='color: #2563EB;'>{format_rupiah(kpi['piutang']['sisa_aktif'])}</div>
            <div class='kpi-caption'>Total Pokok: {format_rupiah(kpi['piutang']['total_pokok'])}</div>
        </div>
        """, unsafe_allow_html=True)
        
    with col2:
        st.markdown(f"""
        <div class='kpi-card' style='border-top: 4px solid #EF4444;'>
            <div class='kpi-label'>📉 Hutang Aktif (Kewajiban Saya)</div>
            <div class='kpi-value' style='color: #DC2626;'>{format_rupiah(kpi['hutang']['sisa_aktif'])}</div>
            <div class='kpi-caption'>Total Pokok: {format_rupiah(kpi['hutang']['total_pokok'])}</div>
        </div>
        """, unsafe_allow_html=True)
        
    with col3:
        st.markdown(f"""
        <div class='kpi-card' style='border-top: 4px solid #10B981;'>
            <div class='kpi-label'>💵 Piutang Kembali</div>
            <div class='kpi-value' style='color: #059669;'>{format_rupiah(kpi['piutang']['total_terbayar'])}</div>
            <div class='kpi-caption'>Dana yang telah berhasil diterima</div>
        </div>
        """, unsafe_allow_html=True)
        
    with col4:
        st.markdown(f"""
        <div class='kpi-card' style='border-top: 4px solid #8B5CF6;'>
            <div class='kpi-label'>🤝 Hutang Terbayar</div>
            <div class='kpi-value' style='color: #7C3AED;'>{format_rupiah(kpi['hutang']['total_terbayar'])}</div>
            <div class='kpi-caption'>Kewajiban yang telah diselesaikan</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # --- Peringatan / Notifikasi Jatuh Tempo ---
    lewat_tempo = kpi['notifikasi']['lewat_tempo']
    mendekati_tempo = kpi['notifikasi']['mendekati_tempo']

    if lewat_tempo or mendekati_tempo:
        st.subheader("🔔 Peringatan Jatuh Tempo")
        
        # Peringatan Overdue
        if lewat_tempo:
            st.markdown(f"""
            <div class='alert-card-danger'>
                <strong>⚠️ PERHATIAN:</strong> Ada <b>{len(lewat_tempo)} transaksi</b> yang telah <b>MELEWATI TANGGAL JATUH TEMPO</b>!
            </div>
            """, unsafe_allow_html=True)
            
            for item in lewat_tempo:
                col_info, col_act = st.columns([4, 1])
                with col_info:
                    kontak_str = f" | Kontak: {item['kontak']}" if item['kontak'] else ""
                    st.write(
                        f"🔴 **{item['nama_peminjam']}** ({item['kategori']}) "
                        f"— Sisa: **{format_rupiah(item['sisa_tagihan'])}** "
                        f"— Jatuh tempo: **{format_tanggal_indo(item['tanggal_jatuh_tempo'])}**{kontak_str}"
                    )
                with col_act:
                    if item['kontak']:
                        wa_url = buat_link_wa(item['kontak'], item['nama_peminjam'], item['kategori'], item['sisa_tagihan'], item['tanggal_jatuh_tempo'])
                        st.markdown(f"[📲 Kirim WA]({wa_url})", unsafe_allow_html=True)
            st.divider()

        # Peringatan Mendekati Jatuh Tempo (Next 7 Hari)
        if mendekati_tempo:
            st.markdown(f"""
            <div class='alert-card-warning'>
                <strong>⏰ PENGINGAT:</strong> Ada <b>{len(mendekati_tempo)} transaksi</b> yang jatuh tempo dalam <b>7 hari ke depan</b>.
            </div>
            """, unsafe_allow_html=True)
            
            for item in mendekati_tempo:
                col_info, col_act = st.columns([4, 1])
                with col_info:
                    hari = item['sisa_hari']
                    hari_teks = "Hari ini!" if hari == 0 else f"Tersisa {hari} hari lagi"
                    kontak_str = f" | Kontak: {item['kontak']}" if item['kontak'] else ""
                    st.write(
                        f"🟡 **{item['nama_peminjam']}** ({item['kategori']}) "
                        f"— Sisa: **{format_rupiah(item['sisa_tagihan'])}** "
                        f"— Tempo: **{format_tanggal_indo(item['tanggal_jatuh_tempo'])}** (*{hari_teks}*){kontak_str}"
                    )
                with col_act:
                    if item['kontak']:
                        wa_url = buat_link_wa(item['kontak'], item['nama_peminjam'], item['kategori'], item['sisa_tagihan'], item['tanggal_jatuh_tempo'])
                        st.markdown(f"[📲 Kirim WA]({wa_url})", unsafe_allow_html=True)
            st.divider()
    else:
        st.markdown("""
        <div class='alert-card-success'>
            <strong>✅ Status Aman:</strong> Tidak ada transaksi pinjaman yang melewati atau mendekati jatuh tempo saat ini.
        </div>
        """, unsafe_allow_html=True)

    # --- Visualisasi Grafik Ringkasan ---
    st.subheader("📈 Analisis & Visualisasi Data")
    df_all = db.get_semua_transaksi_df()
    
    if not df_all.empty:
        col_chart1, col_chart2 = st.columns([1, 1])
        
        with col_chart1:
            st.markdown("##### Komparasi Dana (Pokok vs Terbayar vs Sisa)")
            # Data komparasi
            kategori_data = [
                {
                    "Kategori": "Piutang (Pinjamkan)",
                    "Pokok": kpi['piutang']['total_pokok'],
                    "Terbayar": kpi['piutang']['total_terbayar'],
                    "Sisa": kpi['piutang']['sisa_aktif']
                },
                {
                    "Kategori": "Hutang (Pinjam)",
                    "Pokok": kpi['hutang']['total_pokok'],
                    "Terbayar": kpi['hutang']['total_terbayar'],
                    "Sisa": kpi['hutang']['sisa_aktif']
                }
            ]
            df_chart_bar = pd.DataFrame(kategori_data)
            df_melted = pd.melt(df_chart_bar, id_vars=["Kategori"], value_vars=["Pokok", "Terbayar", "Sisa"], 
                                var_name="Tipe Nominal", value_name="Nominal")
            
            fig_bar = px.bar(
                df_melted,
                x="Kategori",
                y="Nominal",
                color="Tipe Nominal",
                barmode="group",
                color_discrete_map={"Pokok": "#3B82F6", "Terbayar": "#10B981", "Sisa": "#EF4444"},
                text_auto='.2s'
            )
            fig_bar.update_layout(
                yaxis_title="Nominal (Rp)",
                legend_title="Komponen",
                margin=dict(l=20, r=20, t=30, b=20),
                height=340
            )
            st.plotly_chart(fig_bar, use_container_width=True)

        with col_chart2:
            st.markdown("##### Distribusi Status Pinjaman")
            status_counts = kpi["status_counts"]
            df_donut = pd.DataFrame({
                "Status": ["Belum Lunas", "Cicilan", "Lunas"],
                "Jumlah": [
                    status_counts["belum_lunas"],
                    status_counts["cicilan"],
                    status_counts["lunas"]
                ]
            })
            # Buat Donut Chart
            fig_donut = px.pie(
                df_donut,
                names="Status",
                values="Jumlah",
                hole=0.55,
                color="Status",
                color_discrete_map={
                    "Lunas": "#10B981",
                    "Cicilan": "#F59E0B",
                    "Belum Lunas": "#EF4444"
                }
            )
            fig_donut.update_traces(textposition='inside', textinfo='percent+label')
            fig_donut.update_layout(
                margin=dict(l=20, r=20, t=30, b=20),
                height=340,
                showlegend=True
            )
            st.plotly_chart(fig_donut, use_container_width=True)
            
        # Top 5 Sisa Tagihan Terbesar
        df_aktif = df_all[df_all["status"].isin(["Belum Lunas", "Cicilan"])].copy()
        if not df_aktif.empty:
            st.markdown("##### Top 5 Transaksi Aktif dengan Sisa Tagihan Terbesar")
            df_top5 = df_aktif.nlargest(5, "sisa_tagihan")
            fig_top5 = px.bar(
                df_top5,
                x="sisa_tagihan",
                y="nama_peminjam",
                orientation='h',
                color="kategori",
                color_discrete_map={
                    "Piutang / Orang Pinjam ke Saya": "#3B82F6",
                    "Hutang / Saya Pinjam ke Orang": "#F97316"
                },
                labels={"sisa_tagihan": "Sisa Tagihan (Rp)", "nama_peminjam": "Peminjam / Kreditur"},
                text="sisa_tagihan"
            )
            fig_top5.update_traces(texttemplate='Rp %{text:,.0f}', textposition='outside')
            fig_top5.update_layout(
                yaxis={'categoryorder':'total ascending'},
                height=280,
                margin=dict(l=20, r=40, t=20, b=20)
            )
            st.plotly_chart(fig_top5, use_container_width=True)
    else:
        st.info("💡 Belum ada data transaksi tersimpan. Silakan masukkan data pertama Anda melalui tab **'Tambah Transaksi'**.")


# ==============================================================================
# TAB 2: FORM INPUT TRANSAKSI BARU
# ==============================================================================
with tab_input:
    st.subheader("➕ Catat Transaksi Pinjaman Baru")
    st.write("Gunakan formulir di bawah ini untuk mencatat dana yang Anda pinjamkan (Piutang) atau dana yang Anda pinjam (Hutang).")
    
    with st.form("form_tambah_transaksi", clear_on_submit=True):
        col_kategori, col_nama = st.columns(2)
        
        with col_kategori:
            kategori = st.selectbox(
                "Kategori Pinjaman *",
                options=[
                    "Piutang / Orang Pinjam ke Saya",
                    "Hutang / Saya Pinjam ke Orang"
                ],
                help="Pilih apakah uang keluar dari Anda (piutang) atau Anda menerima pinjaman dari orang (hutang)."
            )
            
        with col_nama:
            nama_peminjam = st.text_input(
                "Nama Peminjam / Kreditur *",
                placeholder="Contoh: Budi Santoso / Pak Ahmad",
                help="Nama pihak yang bersangkutan."
            )
            
        col_kontak, col_nominal = st.columns(2)
        with col_kontak:
            kontak = st.text_input(
                "Nomor Kontak / WhatsApp (Opsional)",
                placeholder="Contoh: 081234567890",
                help="Digunakan untuk pengingat otomatis via WhatsApp."
            )
            
        with col_nominal:
            jumlah_pokok = st.number_input(
                "Jumlah Pokok Pinjaman (Rp) *",
                min_value=0.0,
                step=50000.0,
                format="%.0f",
                help="Nominal pokok pinjaman yang disepakati."
            )
            if jumlah_pokok > 0:
                st.caption(f"Terbaca: **{format_rupiah(jumlah_pokok)}**")
                
        col_tgl_pinjam, col_tgl_tempo = st.columns(2)
        with col_tgl_pinjam:
            tgl_pinjam = st.date_input(
                "Tanggal Pinjam *",
                value=date.today(),
                help="Tanggal saat dana diserahkan/diterima."
            )
            
        with col_tgl_tempo:
            tgl_jatuh_tempo = st.date_input(
                "Tanggal Jatuh Tempo *",
                value=date.today() + timedelta(days=30),
                help="Batas waktu pelunasan yang disepakati."
            )
            
        col_dp, col_dummy = st.columns(2)
        with col_dp:
            jumlah_awal_bayar = st.number_input(
                "Pembayaran Awal / DP (Jika ada)",
                min_value=0.0,
                max_value=float(jumlah_pokok) if jumlah_pokok > 0 else 0.0,
                step=50000.0,
                format="%.0f",
                value=0.0,
                help="Masukkan jika sudah ada cicilan/uang muka yang langsung dibayarkan."
            )
            
        catatan = st.text_area(
            "Catatan Tambahan (Opsional)",
            placeholder="Contoh: Pinjaman modal dagang pulsa, janji transfer akhir bulan.",
            height=100
        )
        
        submitted = st.form_submit_button("💾 Simpan Transaksi", use_container_width=True, type="primary")
        
        if submitted:
            # Validasi Input
            if not nama_peminjam.strip():
                st.error("⚠️ Gagal: Nama peminjam / pihak terkait wajib diisi!")
            elif jumlah_pokok <= 0:
                st.error("⚠️ Gagal: Jumlah pokok pinjaman harus lebih besar dari Rp 0!")
            elif tgl_jatuh_tempo < tgl_pinjam:
                st.warning("⚠️ Perhatian: Tanggal jatuh tempo tidak boleh lebih awal dari tanggal pinjam!")
            elif jumlah_awal_bayar > jumlah_pokok:
                st.error("⚠️ Gagal: Pembayaran awal tidak boleh melebihi jumlah pokok pinjaman!")
            else:
                try:
                    transaksi_id = db.tambah_transaksi(
                        nama_peminjam=nama_peminjam,
                        kontak=kontak,
                        kategori=kategori,
                        jumlah_pokok=jumlah_pokok,
                        tanggal_pinjam=tgl_pinjam.isoformat(),
                        tanggal_jatuh_tempo=tgl_jatuh_tempo.isoformat(),
                        catatan=catatan,
                        jumlah_terbayar=jumlah_awal_bayar
                    )
                    st.success(f"🎉 Sukses! Transaksi pinjaman untuk **{nama_peminjam}** senilai **{format_rupiah(jumlah_pokok)}** berhasil disimpan (ID: {transaksi_id}).")
                    st.rerun()
                except Exception as e:
                    st.error(f"Terjadi kesalahan saat menyimpan transaksi: {str(e)}")


# ==============================================================================
# TAB 3: FITUR PEMBAYARAN / CICILAN
# ==============================================================================
with tab_bayar:
    st.subheader("💳 Catat Pembayaran Cicilan / Pelunasan")
    st.write("Pilih pinjaman yang belum lunas untuk mencatat cicilan atau menyelesaikan pelunasan.")
    
    transaksi_aktif = db.get_transaksi_aktif()
    
    if not transaksi_aktif:
        st.info("🎉 Hebat! Tidak ada pinjaman aktif yang belum lunas saat ini.")
    else:
        # Pilihan dropdown transaksi aktif
        opsi_transaksi = {
            f"ID #{t['id']} | {t['nama_peminjam']} ({t['kategori'].split('/')[0].strip()}) — Sisa: {format_rupiah(t['sisa_tagihan'])}": t['id']
            for t in transaksi_aktif
        }
        
        pilihan_label = st.selectbox(
            "Pilih Transaksi Pinjaman yang Akan Dibayar *",
            options=list(opsi_transaksi.keys())
        )
        selected_id = opsi_transaksi[pilihan_label]
        detail_t = db.get_transaksi_by_id(selected_id)
        
        if detail_t:
            # Tampilkan Kartu Informasi Transaksi Terpilih
            sisa_sekarang = detail_t['sisa_tagihan']
            pokok = detail_t['jumlah_pokok']
            terbayar = detail_t['jumlah_terbayar']
            persen_terbayar = (terbayar / pokok) * 100 if pokok > 0 else 0

            badge_class = "badge-piutang" if "Piutang" in detail_t["kategori"] else "badge-hutang"
            st.markdown(f"""
            <div class='kpi-card' style='margin-bottom: 20px;'>
                <div style='display: flex; justify-content: space-between; align-items: center;'>
                    <span style='font-size: 1.25rem; font-weight: 700; color: #1E293B;'>{detail_t['nama_peminjam']}</span>
                    <span class='badge {badge_class}'>{detail_t['kategori']}</span>
                </div>
                <div style='margin-top: 8px; color: #64748B; font-size: 0.9rem;'>
                    Kontak: <b>{detail_t['kontak'] or '-'}</b> | 
                    Jatuh Tempo: <b>{format_tanggal_indo(detail_t['tanggal_jatuh_tempo'])}</b> | 
                    Status: <b>{detail_t['status']}</b>
                </div>
                <div style='display: grid; grid-template-columns: repeat(3, 1fr); gap: 15px; margin-top: 15px;'>
                    <div>
                        <div class='kpi-caption'>Jumlah Pokok</div>
                        <div style='font-size: 1.15rem; font-weight: 600;'>{format_rupiah(pokok)}</div>
                    </div>
                    <div>
                        <div class='kpi-caption'>Sudah Terbayar</div>
                        <div style='font-size: 1.15rem; font-weight: 600; color: #10B981;'>{format_rupiah(terbayar)}</div>
                    </div>
                    <div>
                        <div class='kpi-caption'>Sisa Tagihan</div>
                        <div style='font-size: 1.15rem; font-weight: 700; color: #EF4444;'>{format_rupiah(sisa_sekarang)}</div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            st.progress(min(persen_terbayar / 100.0, 1.0), text=f"Kemajuan Pembayaran: {persen_terbayar:.1f}% Terbayar")

            st.write("---")
            
            # Form Input Pembayaran
            st.markdown("##### 📝 Masukkan Rincian Pembayaran")
            with st.form("form_bayar_cicilan"):
                col_tgl_b, col_nom_b = st.columns(2)
                
                with col_tgl_b:
                    tgl_bayar = st.date_input("Tanggal Pembayaran *", value=date.today())
                    
                with col_nom_b:
                    sisa_max = float(sisa_sekarang) if float(sisa_sekarang) > 0 else 0.01
                    nominal_bayar = st.number_input(
                        "Nominal Pembayaran (Rp) *",
                        min_value=0.0,
                        max_value=sisa_max,
                        step=50000.0,
                        value=float(sisa_sekarang),
                        format="%.0f",
                        help=f"Maksimal pembayaran adalah sisa tagihan: {format_rupiah(sisa_sekarang)}"
                    )
                    if nominal_bayar > 0:
                        st.caption(f"Nominal pembayaran: **{format_rupiah(nominal_bayar)}**")
                        sisa_setelah = max(0.0, sisa_sekarang - nominal_bayar)
                        st.caption(f"Sisa tagihan setelah pembayaran: **{format_rupiah(sisa_setelah)}** " + ("(Lunas! 🎉)" if sisa_setelah == 0 else ""))
                        
                catatan_bayar = st.text_input(
                    "Catatan Pembayaran (Opsional)",
                    placeholder="Contoh: Transfer via BCA / Tunai di rumah / Cicilan ke-2"
                )
                
                submit_bayar = st.form_submit_button("✅ Proses & Simpan Pembayaran", use_container_width=True, type="primary")
                
                if submit_bayar:
                    if nominal_bayar <= 0:
                        st.error("⚠️ Nominal pembayaran harus lebih dari Rp 0!")
                    elif nominal_bayar > sisa_sekarang:
                        st.error(f"⚠️ Nominal pembayaran melebihi sisa tagihan ({format_rupiah(sisa_sekarang)})!")
                    else:
                        sukses, pesan, sisa_baru = db.catat_pembayaran(
                            transaksi_id=selected_id,
                            nominal=nominal_bayar,
                            tanggal_bayar=tgl_bayar.isoformat(),
                            catatan_bayar=catatan_bayar
                        )
                        if sukses:
                            if sisa_baru == 0:
                                st.balloons()
                                st.success(f"🎉 ALHAMDULILLAH! Pinjaman **{detail_t['nama_peminjam']}** telah **LUNAS SEPENUHNYA**!")
                            else:
                                st.success(f"✅ {pesan} Sisa tagihan sekarang: **{format_rupiah(sisa_baru)}**.")
                            st.rerun()
                        else:
                            st.error(f"Gagal mencatat pembayaran: {pesan}")

            # Riwayat Pembayaran Sebelumnya untuk Transaksi Ini
            st.markdown("##### 📜 Riwayat Pembayaran Transaksi Ini")
            df_riwayat_single = db.get_riwayat_pembayaran_df(transaksi_id=selected_id)
            if not df_riwayat_single.empty:
                df_riwayat_display = df_riwayat_single[["tanggal_bayar", "nominal", "catatan_bayar", "created_at"]].copy()
                df_riwayat_display.columns = ["Tanggal Bayar", "Nominal", "Catatan", "Waktu Input"]
                df_riwayat_display["Tanggal Bayar"] = df_riwayat_display["Tanggal Bayar"].apply(format_tanggal_indo)
                df_riwayat_display["Nominal"] = df_riwayat_display["Nominal"].apply(format_rupiah)
                st.dataframe(df_riwayat_display, use_container_width=True, hide_index=True)
            else:
                st.info("Belum ada riwayat cicilan sebelumnya untuk transaksi ini.")


# ==============================================================================
# TAB 4: TABEL DATA & FILTER
# ==============================================================================
with tab_tabel:
    st.subheader("📋 Seluruh Data Transaksi Pinjaman")
    st.write("Gunakan fitur filter dan pencarian di bawah untuk menemukan transaksi spesifik, mengedit kesalahan, atau menghapus data.")
    
    df_raw = db.get_semua_transaksi_df()
    
    if df_raw.empty:
        st.info("💡 Belum ada data transaksi tersimpan.")
    else:
        # Baris Filter
        col_f1, col_f2, col_f3 = st.columns([2, 1, 1])
        with col_f1:
            search_query = st.text_input("🔍 Cari berdasarkan Nama atau Catatan", placeholder="Ketik nama peminjam...")
        with col_f2:
            filter_kategori = st.selectbox(
                "Filter Kategori",
                options=["Semua Kategori", "Piutang / Orang Pinjam ke Saya", "Hutang / Saya Pinjam ke Orang"]
            )
        with col_f3:
            filter_status = st.selectbox(
                "Filter Status",
                options=["Semua Status", "Belum Lunas", "Cicilan", "Lunas"]
            )
            
        # Terapkan Filter
        df_filtered = df_raw.copy()
        if search_query.strip():
            query_clean = search_query.strip().lower()
            df_filtered = df_filtered[
                df_filtered["nama_peminjam"].str.lower().str.contains(query_clean, na=False) |
                df_filtered["catatan"].str.lower().str.contains(query_clean, na=False)
            ]
            
        if filter_kategori != "Semua Kategori":
            df_filtered = df_filtered[df_filtered["kategori"] == filter_kategori]
            
        if filter_status != "Semua Status":
            df_filtered = df_filtered[df_filtered["status"] == filter_status]

        st.caption(f"Menampilkan **{len(df_filtered)}** dari total **{len(df_raw)}** transaksi.")

        # Tampilan Tabel Interaktif
        df_tampil = df_filtered.copy()
        
        # Kolom display yang sudah diformat rapi
        df_display = pd.DataFrame()
        df_display["ID"] = df_tampil["id"]
        df_display["Kategori"] = df_tampil["kategori"].apply(lambda k: "Piutang (Pinjamkan)" if "Piutang" in k else "Hutang (Pinjam)")
        df_display["Nama Peminjam"] = df_tampil["nama_peminjam"]
        df_display["Kontak"] = df_tampil["kontak"].fillna("-")
        df_display["Pokok (Rp)"] = df_tampil["jumlah_pokok"].apply(format_rupiah)
        df_display["Terbayar (Rp)"] = df_tampil["jumlah_terbayar"].apply(format_rupiah)
        df_display["Sisa (Rp)"] = df_tampil["sisa_tagihan"].apply(format_rupiah)
        df_display["Tgl Pinjam"] = df_tampil["tanggal_pinjam"].apply(format_tanggal_indo)
        df_display["Jatuh Tempo"] = df_tampil["tanggal_jatuh_tempo"].apply(format_tanggal_indo)
        df_display["Status"] = df_tampil["status"]
        df_display["Catatan"] = df_tampil["catatan"].fillna("")

        st.dataframe(
            df_display,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Status": st.column_config.TextColumn(
                    "Status",
                    help="Status kelunasan transaksi"
                )
            }
        )

        st.markdown("<br>", unsafe_allow_html=True)

        # Bagian Edit & Hapus Data
        col_edit, col_hapus = st.columns(2)
        
        # --- SUB-FITUR: EDIT DATA ---
        with col_edit:
            with st.expander("✏️ Edit Transaksi", expanded=False):
                list_id = df_raw["id"].tolist()
                id_to_edit = st.selectbox(
                    "Pilih ID Transaksi yang Ingin Diedit:",
                    options=list_id,
                    format_func=lambda x: f"ID #{x} - {df_raw.loc[df_raw['id'] == x, 'nama_peminjam'].values[0]}"
                )
                
                edit_row = db.get_transaksi_by_id(id_to_edit)
                if edit_row:
                    with st.form(f"form_edit_{id_to_edit}"):
                        e_nama = st.text_input("Nama Peminjam *", value=edit_row["nama_peminjam"])
                        e_kontak = st.text_input("Kontak / WhatsApp", value=edit_row["kontak"] or "")
                        e_kategori = st.selectbox(
                            "Kategori",
                            options=["Piutang / Orang Pinjam ke Saya", "Hutang / Saya Pinjam ke Orang"],
                            index=0 if "Piutang" in edit_row["kategori"] else 1
                        )
                        e_pokok = st.number_input(
                            "Jumlah Pokok (Rp) *",
                            min_value=float(edit_row["jumlah_terbayar"] or 0.0),
                            value=float(edit_row["jumlah_pokok"] or 0.0),
                            step=50000.0,
                            format="%.0f",
                            help="Pokok baru tidak boleh lebih kecil dari dana yang sudah terbayar."
                        )
                        val_pinjam = to_date(edit_row.get("tanggal_pinjam")) or date.today()
                        val_tempo = to_date(edit_row.get("tanggal_jatuh_tempo")) or date.today()
                        e_pinjam = st.date_input("Tanggal Pinjam", value=val_pinjam)
                        e_tempo = st.date_input("Tanggal Jatuh Tempo", value=val_tempo)
                        e_catatan = st.text_area("Catatan", value=edit_row["catatan"] or "")
                        
                        btn_update = st.form_submit_button("💾 Perbarui Transaksi", type="primary")
                        if btn_update:
                            sukses, msg = db.update_transaksi(
                                transaksi_id=id_to_edit,
                                nama_peminjam=e_nama,
                                kontak=e_kontak,
                                kategori=e_kategori,
                                jumlah_pokok=e_pokok,
                                tanggal_pinjam=e_pinjam.isoformat(),
                                tanggal_jatuh_tempo=e_tempo.isoformat(),
                                catatan=e_catatan
                            )
                            if sukses:
                                st.success("✅ Transaksi berhasil diperbarui!")
                                st.rerun()
                            else:
                                st.error(f"Gagal memperbarui: {msg}")

        # --- SUB-FITUR: HAPUS DATA ---
        with col_hapus:
            with st.expander("🗑️ Hapus Transaksi", expanded=False):
                list_id_del = df_raw["id"].tolist()
                id_to_delete = st.selectbox(
                    "Pilih ID Transaksi yang Ingin Dihapus:",
                    options=list_id_del,
                    format_func=lambda x: f"ID #{x} - {df_raw.loc[df_raw['id'] == x, 'nama_peminjam'].values[0]} ({format_rupiah(df_raw.loc[df_raw['id'] == x, 'jumlah_pokok'].values[0])})"
                )
                
                del_row = db.get_transaksi_by_id(id_to_delete)
                if del_row:
                    st.warning(f"Apakah Anda yakin ingin menghapus data **{del_row['nama_peminjam']}** ({format_rupiah(del_row['jumlah_pokok'])})?")
                    st.caption("⚠️ Seluruh riwayat pembayaran transaksi ini juga akan ikut terhapus secara permanen.")
                    
                    konfirmasi = st.checkbox("Saya mengonfirmasi untuk menghapus transaksi ini.", key=f"del_chk_{id_to_delete}")
                    
                    if st.button("🚨 Hapus Transaksi Sekarang", type="primary", disabled=not konfirmasi):
                        sukses, msg = db.hapus_transaksi(id_to_delete)
                        if sukses:
                            st.success("✅ Transaksi berhasil dihapus!")
                            st.rerun()
                        else:
                            st.error(f"Gagal menghapus: {msg}")


# ==============================================================================
# TAB 5: EXPORT LAPORAN
# ==============================================================================
with tab_export:
    st.subheader("📥 Export & Unduh Laporan Pinjaman")
    st.write("Unduh data rekap transaksi dalam format Microsoft Excel (.xlsx) atau Comma-Separated Values (.csv).")
    
    df_export_source = db.get_semua_transaksi_df()
    
    if df_export_source.empty:
        st.info("Belum ada data untuk diexport.")
    else:
        # Pilihan lingkup data
        lingkup = st.radio(
            "Pilih Data yang Akan Diekspor:",
            options=["Semua Transaksi", "Hanya Piutang Aktif", "Hanya Hutang Aktif", "Hanya Transaksi Lunas"],
            horizontal=True
        )
        
        if lingkup == "Hanya Piutang Aktif":
            df_export = df_export_source[(df_export_source["kategori"].str.contains("Piutang")) & (df_export_source["status"] != "Lunas")].copy()
        elif lingkup == "Hanya Hutang Aktif":
            df_export = df_export_source[(df_export_source["kategori"].str.contains("Hutang")) & (df_export_source["status"] != "Lunas")].copy()
        elif lingkup == "Hanya Transaksi Lunas":
            df_export = df_export_source[df_export_source["status"] == "Lunas"].copy()
        else:
            df_export = df_export_source.copy()

        st.write(f"Total baris data yang akan diekspor: **{len(df_export)} transaksi**.")

        # Pratinjau data
        with st.expander("👁️ Pratinjau Data yang Akan Diunduh", expanded=True):
            st.dataframe(df_export, use_container_width=True)

        col_btn_excel, col_btn_csv = st.columns(2)
        
        # 1. Export Excel (.xlsx)
        with col_btn_excel:
            buffer_excel = io.BytesIO()
            with pd.ExcelWriter(buffer_excel, engine="openpyxl") as writer:
                # Sheet 1: Transaksi
                df_export.to_excel(writer, sheet_name="Transaksi Pinjaman", index=False)
                
                # Sheet 2: Riwayat Pembayaran Lengkap
                df_riwayat_all = db.get_riwayat_pembayaran_df()
                if not df_riwayat_all.empty:
                    df_riwayat_all.to_excel(writer, sheet_name="Riwayat Pembayaran", index=False)
                    
            buffer_excel.seek(0)
            
            st.download_button(
                label="📊 Unduh Format Excel (.xlsx)",
                data=buffer_excel,
                file_name=f"Laporan_Pinjaman_{date.today().strftime('%Y%m%d')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )
            
        # 2. Export CSV (.csv UTF-8 with BOM)
        with col_btn_csv:
            csv_data = df_export.to_csv(index=False).encode('utf-8-sig')
            st.download_button(
                label="📄 Unduh Format CSV (.csv)",
                data=csv_data,
                file_name=f"Laporan_Pinjaman_{date.today().strftime('%Y%m%d')}.csv",
                mime="text/csv",
                use_container_width=True
            )

# --- Footer ---
st.markdown("<br><hr>", unsafe_allow_html=True)
st.markdown(
    "<div style='text-align: center; color: #94A3B8; font-size: 0.85rem;'>"
    "Aplikasi Pencatatan Dana Pinjam Pribadi • Database SQLite Lokal (pinjaman.db) • Streamlit & Python"
    "</div>",
    unsafe_allow_html=True
)
