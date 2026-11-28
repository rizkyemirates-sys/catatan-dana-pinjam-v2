"""
Module Database - Catatan Dana Pinjam (Hutang / Piutang Pribadi)
Mendukung PostgreSQL (Supabase / Streamlit Community Cloud) sebagai database utama
dengan library psycopg2-binary, serta fallback SQLite lokal jika DATABASE_URL belum diatur.
"""

import os
import sqlite3
from datetime import datetime, date, timedelta
from typing import Optional, List, Dict, Any, Tuple
import pandas as pd

# File SQLite lokal (cadangan jika offline / DATABASE_URL belum diisi)
DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pinjaman.db")


def _get_database_url() -> str:
    """
    Mengambil URL koneksi database PostgreSQL:
    1. Prioritas utama: st.secrets["DATABASE_URL"] (Streamlit Community Cloud / secrets.toml)
    2. Cadangan: os.environ.get("DATABASE_URL") (Environment Variables / Railway / Render)
    """
    # 1. Cek Streamlit secrets terlebih dahulu
    try:
        import streamlit as st
        if hasattr(st, "secrets") and "DATABASE_URL" in st.secrets:
            url = st.secrets["DATABASE_URL"]
            if url and str(url).strip():
                return str(url).strip()
    except Exception:
        pass

    # 2. Cadangan dari Environment Variables
    url_env = os.environ.get("DATABASE_URL", "").strip()
    if url_env:
        return url_env

    return ""


def _use_postgres() -> bool:
    """Mengembalikan True jika konfigurasi PostgreSQL (DATABASE_URL) terdeteksi."""
    url = _get_database_url()
    return bool(url) and ("postgres" in url.lower())


def _ph() -> str:
    """Parameter placeholder: '%s' untuk PostgreSQL, '?' untuk SQLite."""
    return "%s" if _use_postgres() else "?"


def get_connection():
    """
    Membuka koneksi database:
    - PostgreSQL via psycopg2-binary jika DATABASE_URL tersedia (Cloud Supabase).
    - SQLite lokal jika DATABASE_URL belum diatur.
    """
    if _use_postgres():
        try:
            import psycopg2
            import psycopg2.extras
        except ImportError:
            raise ImportError(
                "Library psycopg2-binary dibutuhkan untuk koneksi PostgreSQL.\n"
                "Jalankan: pip install psycopg2-binary"
            )
        url = _get_database_url()
        # Kompatibilitas skema URL: ganti 'postgres://' menjadi 'postgresql://'
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql://", 1)

        conn = psycopg2.connect(url, cursor_factory=psycopg2.extras.RealDictCursor)
        return conn
    else:
        conn = sqlite3.connect(DB_FILE, check_same_thread=False, timeout=10.0)
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.row_factory = sqlite3.Row
        return conn


def _row_to_dict(row) -> Optional[Dict]:
    """Konversi satu baris query menjadi dictionary Python."""
    if row is None:
        return None
    return dict(row)


def _rows_to_list(rows) -> List[Dict]:
    """Konversi list baris query menjadi list of dict."""
    if not rows:
        return []
    return [dict(r) for r in rows]


# ─── Inisialisasi Skema Tabel ──────────────────────────────────────────────────

def init_db() -> None:
    """Menginisialisasi tabel-tabel database secara otomatis saat aplikasi dimulai."""
    if _use_postgres():
        _init_postgres()
    else:
        _init_sqlite()


def _init_postgres() -> None:
    """
    Inisialisasi skema tabel PostgreSQL (Supabase).
    Menggunakan SERIAL PRIMARY KEY untuk auto-increment.
    """
    conn = get_connection()
    try:
        c = conn.cursor()
        
        # Tabel utama transaksi pinjaman
        c.execute("""
            CREATE TABLE IF NOT EXISTS transaksi_pinjaman (
                id                  SERIAL PRIMARY KEY,
                nama_peminjam       TEXT             NOT NULL,
                kontak              TEXT             DEFAULT '',
                kategori            TEXT             NOT NULL,
                jumlah_pokok        DOUBLE PRECISION NOT NULL CHECK(jumlah_pokok > 0),
                jumlah_terbayar     DOUBLE PRECISION DEFAULT 0 CHECK(jumlah_terbayar >= 0),
                tanggal_pinjam      DATE             NOT NULL,
                tanggal_jatuh_tempo DATE             NOT NULL,
                status              TEXT             NOT NULL,
                catatan             TEXT             DEFAULT '',
                created_at          TIMESTAMP        DEFAULT CURRENT_TIMESTAMP,
                updated_at          TIMESTAMP        DEFAULT CURRENT_TIMESTAMP
            );
        """)
        
        # Tabel riwayat pembayaran / cicilan
        c.execute("""
            CREATE TABLE IF NOT EXISTS riwayat_pembayaran (
                id              SERIAL PRIMARY KEY,
                transaksi_id    INTEGER          NOT NULL REFERENCES transaksi_pinjaman(id) ON DELETE CASCADE,
                tanggal_bayar   DATE             NOT NULL,
                nominal         DOUBLE PRECISION NOT NULL CHECK(nominal > 0),
                catatan_bayar   TEXT             DEFAULT '',
                created_at      TIMESTAMP        DEFAULT CURRENT_TIMESTAMP
            );
        """)
        
        # Indeks untuk optimasi query
        c.execute("CREATE INDEX IF NOT EXISTS idx_tp_status   ON transaksi_pinjaman(status);")
        c.execute("CREATE INDEX IF NOT EXISTS idx_tp_kategori ON transaksi_pinjaman(kategori);")
        c.execute("CREATE INDEX IF NOT EXISTS idx_rp_tid      ON riwayat_pembayaran(transaksi_id);")
        
        conn.commit()
    finally:
        conn.close()


def _init_sqlite() -> None:
    """Inisialisasi skema tabel SQLite lokal (cadangan offline)."""
    with get_connection() as conn:
        c = conn.cursor()
        c.execute("""
            CREATE TABLE IF NOT EXISTS transaksi_pinjaman (
                id                  INTEGER PRIMARY KEY AUTOINCREMENT,
                nama_peminjam       TEXT    NOT NULL,
                kontak              TEXT    DEFAULT '',
                kategori            TEXT    NOT NULL,
                jumlah_pokok        REAL    NOT NULL CHECK(jumlah_pokok > 0),
                jumlah_terbayar     REAL    DEFAULT 0 CHECK(jumlah_terbayar >= 0),
                tanggal_pinjam      TEXT    NOT NULL,
                tanggal_jatuh_tempo TEXT    NOT NULL,
                status              TEXT    NOT NULL,
                catatan             TEXT    DEFAULT '',
                created_at          TEXT    DEFAULT (datetime('now','localtime')),
                updated_at          TEXT    DEFAULT (datetime('now','localtime'))
            );
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS riwayat_pembayaran (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                transaksi_id    INTEGER NOT NULL,
                tanggal_bayar   TEXT    NOT NULL,
                nominal         REAL    NOT NULL CHECK(nominal > 0),
                catatan_bayar   TEXT    DEFAULT '',
                created_at      TEXT    DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (transaksi_id) REFERENCES transaksi_pinjaman(id) ON DELETE CASCADE
            );
        """)
        c.execute("CREATE INDEX IF NOT EXISTS idx_tp_status   ON transaksi_pinjaman(status);")
        c.execute("CREATE INDEX IF NOT EXISTS idx_tp_kategori ON transaksi_pinjaman(kategori);")
        c.execute("CREATE INDEX IF NOT EXISTS idx_rp_tid      ON riwayat_pembayaran(transaksi_id);")
        conn.commit()


# ─── Helper Status ─────────────────────────────────────────────────────────────

def hitung_status(jumlah_pokok: float, jumlah_terbayar: float) -> str:
    """Hitung status kelunasan pinjaman secara otomatis."""
    sisa = round(jumlah_pokok - jumlah_terbayar, 2)
    if sisa <= 0:
        return "Lunas"
    elif jumlah_terbayar > 0:
        return "Cicilan"
    return "Belum Lunas"


# ─── Operasi CRUD Transaksi ────────────────────────────────────────────────────

def tambah_transaksi(
    nama_peminjam: str,
    kontak: Optional[str],
    kategori: str,
    jumlah_pokok: float,
    tanggal_pinjam: str,
    tanggal_jatuh_tempo: str,
    catatan: Optional[str] = "",
    jumlah_terbayar: float = 0.0,
) -> int:
    """Menyimpan data transaksi pinjaman baru ke database."""
    nama_peminjam = nama_peminjam.strip()
    if not nama_peminjam:
        raise ValueError("Nama peminjam wajib diisi.")
    if jumlah_pokok <= 0:
        raise ValueError("Jumlah pokok pinjaman harus lebih besar dari 0.")
    if jumlah_terbayar < 0:
        raise ValueError("Jumlah terbayar tidak boleh negatif.")
    if jumlah_terbayar > jumlah_pokok:
        raise ValueError("Jumlah terbayar awal tidak boleh melebihi jumlah pokok.")

    status = hitung_status(jumlah_pokok, jumlah_terbayar)
    p = _ph()

    if _use_postgres():
        conn = get_connection()
        try:
            c = conn.cursor()
            c.execute(f"""
                INSERT INTO transaksi_pinjaman
                    (nama_peminjam, kontak, kategori, jumlah_pokok, jumlah_terbayar,
                     tanggal_pinjam, tanggal_jatuh_tempo, status, catatan, updated_at)
                VALUES ({p},{p},{p},{p},{p},{p},{p},{p},{p}, CURRENT_TIMESTAMP)
                RETURNING id;
            """, (
                nama_peminjam, kontak or "", kategori, jumlah_pokok, jumlah_terbayar,
                tanggal_pinjam, tanggal_jatuh_tempo, status, catatan or ""
            ))
            transaksi_id = c.fetchone()["id"]

            if jumlah_terbayar > 0:
                c.execute(f"""
                    INSERT INTO riwayat_pembayaran (transaksi_id, tanggal_bayar, nominal, catatan_bayar)
                    VALUES ({p},{p},{p},{p});
                """, (transaksi_id, tanggal_pinjam, jumlah_terbayar, "Pembayaran awal / DP"))

            conn.commit()
            return transaksi_id
        finally:
            conn.close()
    else:
        with get_connection() as conn:
            c = conn.cursor()
            c.execute(f"""
                INSERT INTO transaksi_pinjaman
                    (nama_peminjam, kontak, kategori, jumlah_pokok, jumlah_terbayar,
                     tanggal_pinjam, tanggal_jatuh_tempo, status, catatan, updated_at)
                VALUES ({p},{p},{p},{p},{p},{p},{p},{p},{p}, datetime('now','localtime'));
            """, (
                nama_peminjam, kontak or "", kategori, jumlah_pokok, jumlah_terbayar,
                tanggal_pinjam, tanggal_jatuh_tempo, status, catatan or ""
            ))
            transaksi_id = c.lastrowid

            if jumlah_terbayar > 0:
                c.execute(f"""
                    INSERT INTO riwayat_pembayaran (transaksi_id, tanggal_bayar, nominal, catatan_bayar)
                    VALUES ({p},{p},{p},{p});
                """, (transaksi_id, tanggal_pinjam, jumlah_terbayar, "Pembayaran awal / DP"))

            conn.commit()
            return transaksi_id


def catat_pembayaran(
    transaksi_id: int,
    nominal: float,
    tanggal_bayar: str,
    catatan_bayar: str = "",
) -> Tuple[bool, str, float]:
    """
    Mencatat pembayaran cicilan atau pelunasan pinjaman.
    Mengembalikan tuple: (sukses, pesan, sisa_tagihan_baru).
    """
    if nominal <= 0:
        return False, "Nominal pembayaran harus lebih besar dari 0.", 0.0

    p = _ph()

    if _use_postgres():
        conn = get_connection()
        try:
            c = conn.cursor()
            c.execute(f"SELECT * FROM transaksi_pinjaman WHERE id = {p};", (transaksi_id,))
            row = _row_to_dict(c.fetchone())
            if not row:
                return False, "Transaksi tidak ditemukan.", 0.0

            pokok = float(row["jumlah_pokok"])
            terbayar_lama = float(row["jumlah_terbayar"])
            sisa_lama = round(pokok - terbayar_lama, 2)

            if sisa_lama <= 0:
                return False, "Pinjaman ini sudah lunas sebelumnya.", 0.0
            if nominal > sisa_lama:
                return False, f"Nominal (Rp {nominal:,.0f}) melebihi sisa tagihan (Rp {sisa_lama:,.0f}).", sisa_lama

            terbayar_baru = terbayar_lama + nominal
            status_baru = hitung_status(pokok, terbayar_baru)
            sisa_baru = max(0.0, round(pokok - terbayar_baru, 2))

            c.execute(f"""
                UPDATE transaksi_pinjaman
                SET jumlah_terbayar = {p}, status = {p}, updated_at = CURRENT_TIMESTAMP
                WHERE id = {p};
            """, (terbayar_baru, status_baru, transaksi_id))

            c.execute(f"""
                INSERT INTO riwayat_pembayaran (transaksi_id, tanggal_bayar, nominal, catatan_bayar)
                VALUES ({p},{p},{p},{p});
            """, (transaksi_id, tanggal_bayar, nominal, catatan_bayar.strip()))

            conn.commit()
            return True, f"Pembayaran berhasil dicatat. Status: {status_baru}.", sisa_baru
        finally:
            conn.close()
    else:
        with get_connection() as conn:
            c = conn.cursor()
            c.execute(f"SELECT * FROM transaksi_pinjaman WHERE id = {p};", (transaksi_id,))
            row = _row_to_dict(c.fetchone())
            if not row:
                return False, "Transaksi tidak ditemukan.", 0.0

            pokok = float(row["jumlah_pokok"])
            terbayar_lama = float(row["jumlah_terbayar"])
            sisa_lama = round(pokok - terbayar_lama, 2)

            if sisa_lama <= 0:
                return False, "Pinjaman ini sudah lunas sebelumnya.", 0.0
            if nominal > sisa_lama:
                return False, f"Nominal (Rp {nominal:,.0f}) melebihi sisa tagihan (Rp {sisa_lama:,.0f}).", sisa_lama

            terbayar_baru = terbayar_lama + nominal
            status_baru = hitung_status(pokok, terbayar_baru)
            sisa_baru = max(0.0, round(pokok - terbayar_baru, 2))

            c.execute(f"""
                UPDATE transaksi_pinjaman
                SET jumlah_terbayar = {p}, status = {p}, updated_at = datetime('now','localtime')
                WHERE id = {p};
            """, (terbayar_baru, status_baru, transaksi_id))

            c.execute(f"""
                INSERT INTO riwayat_pembayaran (transaksi_id, tanggal_bayar, nominal, catatan_bayar)
                VALUES ({p},{p},{p},{p});
            """, (transaksi_id, tanggal_bayar, nominal, catatan_bayar.strip()))

            conn.commit()
            return True, f"Pembayaran berhasil dicatat. Status: {status_baru}.", sisa_baru


def update_transaksi(
    transaksi_id: int,
    nama_peminjam: str,
    kontak: Optional[str],
    kategori: str,
    jumlah_pokok: float,
    tanggal_pinjam: str,
    tanggal_jatuh_tempo: str,
    catatan: Optional[str],
) -> Tuple[bool, str]:
    """Mengubah detail informasi data pinjaman."""
    nama_peminjam = nama_peminjam.strip()
    if not nama_peminjam:
        return False, "Nama peminjam wajib diisi."
    if jumlah_pokok <= 0:
        return False, "Jumlah pokok harus lebih dari 0."

    p = _ph()

    if _use_postgres():
        conn = get_connection()
        try:
            c = conn.cursor()
            c.execute(f"SELECT jumlah_terbayar FROM transaksi_pinjaman WHERE id = {p};", (transaksi_id,))
            row = _row_to_dict(c.fetchone())
            if not row:
                return False, "Transaksi tidak ditemukan."
            terbayar = float(row["jumlah_terbayar"])
            if jumlah_pokok < terbayar:
                return False, f"Pokok baru tidak boleh < jumlah terbayar (Rp {terbayar:,.0f})."

            status_baru = hitung_status(jumlah_pokok, terbayar)
            c.execute(f"""
                UPDATE transaksi_pinjaman
                SET nama_peminjam={p}, kontak={p}, kategori={p}, jumlah_pokok={p},
                    tanggal_pinjam={p}, tanggal_jatuh_tempo={p}, status={p},
                    catatan={p}, updated_at=CURRENT_TIMESTAMP
                WHERE id={p};
            """, (nama_peminjam, kontak or "", kategori, jumlah_pokok,
                  tanggal_pinjam, tanggal_jatuh_tempo, status_baru, catatan or "", transaksi_id))
            conn.commit()
            return True, "Data transaksi berhasil diperbarui."
        finally:
            conn.close()
    else:
        with get_connection() as conn:
            c = conn.cursor()
            c.execute(f"SELECT jumlah_terbayar FROM transaksi_pinjaman WHERE id = {p};", (transaksi_id,))
            row = _row_to_dict(c.fetchone())
            if not row:
                return False, "Transaksi tidak ditemukan."
            terbayar = float(row["jumlah_terbayar"])
            if jumlah_pokok < terbayar:
                return False, f"Pokok baru tidak boleh < jumlah terbayar (Rp {terbayar:,.0f})."

            status_baru = hitung_status(jumlah_pokok, terbayar)
            c.execute(f"""
                UPDATE transaksi_pinjaman
                SET nama_peminjam={p}, kontak={p}, kategori={p}, jumlah_pokok={p},
                    tanggal_pinjam={p}, tanggal_jatuh_tempo={p}, status={p},
                    catatan={p}, updated_at=datetime('now','localtime')
                WHERE id={p};
            """, (nama_peminjam, kontak or "", kategori, jumlah_pokok,
                  tanggal_pinjam, tanggal_jatuh_tempo, status_baru, catatan or "", transaksi_id))
            conn.commit()
            return True, "Data transaksi berhasil diperbarui."


def hapus_transaksi(transaksi_id: int) -> Tuple[bool, str]:
    """Menghapus transaksi pinjaman dan seluruh riwayat pembayaran terkait."""
    p = _ph()

    if _use_postgres():
        conn = get_connection()
        try:
            c = conn.cursor()
            c.execute(f"SELECT id FROM transaksi_pinjaman WHERE id = {p};", (transaksi_id,))
            if not c.fetchone():
                return False, "Transaksi tidak ditemukan."
            c.execute(f"DELETE FROM riwayat_pembayaran WHERE transaksi_id = {p};", (transaksi_id,))
            c.execute(f"DELETE FROM transaksi_pinjaman WHERE id = {p};", (transaksi_id,))
            conn.commit()
            return True, "Transaksi berhasil dihapus."
        finally:
            conn.close()
    else:
        with get_connection() as conn:
            c = conn.cursor()
            c.execute(f"SELECT id FROM transaksi_pinjaman WHERE id = {p};", (transaksi_id,))
            if not c.fetchone():
                return False, "Transaksi tidak ditemukan."
            c.execute(f"DELETE FROM riwayat_pembayaran WHERE transaksi_id = {p};", (transaksi_id,))
            c.execute(f"DELETE FROM transaksi_pinjaman WHERE id = {p};", (transaksi_id,))
            conn.commit()
            return True, "Transaksi berhasil dihapus."


def reset_database() -> None:
    """Mengosongkan seluruh tabel database dan me-reset urutan ID."""
    if _use_postgres():
        conn = get_connection()
        try:
            c = conn.cursor()
            c.execute("TRUNCATE TABLE riwayat_pembayaran, transaksi_pinjaman RESTART IDENTITY CASCADE;")
            conn.commit()
        except Exception:
            conn.rollback()
            c = conn.cursor()
            c.execute("DELETE FROM riwayat_pembayaran;")
            c.execute("DELETE FROM transaksi_pinjaman;")
            c.execute("ALTER SEQUENCE IF EXISTS transaksi_pinjaman_id_seq RESTART WITH 1;")
            c.execute("ALTER SEQUENCE IF EXISTS riwayat_pembayaran_id_seq RESTART WITH 1;")
            conn.commit()
        finally:
            conn.close()
    else:
        with get_connection() as conn:
            c = conn.cursor()
            c.execute("DELETE FROM riwayat_pembayaran;")
            c.execute("DELETE FROM transaksi_pinjaman;")
            c.execute("DELETE FROM sqlite_sequence WHERE name IN ('transaksi_pinjaman', 'riwayat_pembayaran');")
            conn.commit()


def seed_demo_data() -> None:
    """Mengisi database dengan data contoh untuk uji coba."""
    today = date.today()

    # 1. Piutang Aktif - Mendekati Jatuh Tempo
    tambah_transaksi(
        nama_peminjam="Budi Santoso",
        kontak="081234567890",
        kategori="Piutang / Orang Pinjam ke Saya",
        jumlah_pokok=3500000.0,
        tanggal_pinjam=(today - timedelta(days=25)).isoformat(),
        tanggal_jatuh_tempo=(today + timedelta(days=3)).isoformat(),
        catatan="Pinjaman modal tambahan warung kelontong",
        jumlah_terbayar=1000000.0,
    )
    # 2. Piutang - Sudah Lewat Jatuh Tempo (Overdue)
    tambah_transaksi(
        nama_peminjam="Doni Pratama",
        kontak="085712345678",
        kategori="Piutang / Orang Pinjam ke Saya",
        jumlah_pokok=1200000.0,
        tanggal_pinjam=(today - timedelta(days=40)).isoformat(),
        tanggal_jatuh_tempo=(today - timedelta(days=5)).isoformat(),
        catatan="Pinjam untuk perbaikan motor darurat",
        jumlah_terbayar=0.0,
    )
    # 3. Piutang - Sudah Lunas
    tambah_transaksi(
        nama_peminjam="Siti Rahmawati",
        kontak="081398765432",
        kategori="Piutang / Orang Pinjam ke Saya",
        jumlah_pokok=2000000.0,
        tanggal_pinjam=(today - timedelta(days=60)).isoformat(),
        tanggal_jatuh_tempo=(today - timedelta(days=15)).isoformat(),
        catatan="Pinjam untuk biaya pendaftaran kuliah anak",
        jumlah_terbayar=2000000.0,
    )
    # 4. Hutang - Masih Aktif
    tambah_transaksi(
        nama_peminjam="Pak Hendra (Kolega)",
        kontak="081122334455",
        kategori="Hutang / Saya Pinjam ke Orang",
        jumlah_pokok=5000000.0,
        tanggal_pinjam=(today - timedelta(days=10)).isoformat(),
        tanggal_jatuh_tempo=(today + timedelta(days=20)).isoformat(),
        catatan="Pinjaman dana renovasi atap dapur rumah",
        jumlah_terbayar=2000000.0,
    )
    # 5. Hutang - Sudah Lunas
    tambah_transaksi(
        nama_peminjam="Andi Wijaya",
        kontak="081987654321",
        kategori="Hutang / Saya Pinjam ke Orang",
        jumlah_pokok=1500000.0,
        tanggal_pinjam=(today - timedelta(days=90)).isoformat(),
        tanggal_jatuh_tempo=(today - timedelta(days=30)).isoformat(),
        catatan="Pinjam untuk bayar tagihan servis laptop kantor",
        jumlah_terbayar=1500000.0,
    )


# ─── Query Data untuk UI ───────────────────────────────────────────────────────

def get_semua_transaksi_df() -> pd.DataFrame:
    """Mengambil seluruh data transaksi sebagai DataFrame Pandas."""
    query = """
        SELECT
            id,
            nama_peminjam,
            kontak,
            kategori,
            jumlah_pokok,
            jumlah_terbayar,
            (jumlah_pokok - jumlah_terbayar) AS sisa_tagihan,
            tanggal_pinjam,
            tanggal_jatuh_tempo,
            status,
            catatan,
            created_at,
            updated_at
        FROM transaksi_pinjaman
        ORDER BY id DESC;
    """
    if _use_postgres():
        conn = get_connection()
        try:
            return pd.read_sql_query(query, conn)
        finally:
            conn.close()
    else:
        with get_connection() as conn:
            return pd.read_sql_query(query, conn)


def get_transaksi_by_id(transaksi_id: int) -> Optional[Dict[str, Any]]:
    """Mengambil satu transaksi berdasarkan ID."""
    p = _ph()
    query = f"""
        SELECT
            id, nama_peminjam, kontak, kategori,
            jumlah_pokok, jumlah_terbayar,
            (jumlah_pokok - jumlah_terbayar) AS sisa_tagihan,
            tanggal_pinjam, tanggal_jatuh_tempo, status, catatan,
            created_at, updated_at
        FROM transaksi_pinjaman
        WHERE id = {p};
    """
    if _use_postgres():
        conn = get_connection()
        try:
            c = conn.cursor()
            c.execute(query, (transaksi_id,))
            return _row_to_dict(c.fetchone())
        finally:
            conn.close()
    else:
        with get_connection() as conn:
            c = conn.cursor()
            c.execute(query, (transaksi_id,))
            return _row_to_dict(c.fetchone())


def get_transaksi_aktif() -> List[Dict[str, Any]]:
    """Mengambil transaksi yang berstatus 'Belum Lunas' atau 'Cicilan'."""
    query = """
        SELECT
            id, nama_peminjam, kontak, kategori,
            jumlah_pokok, jumlah_terbayar,
            (jumlah_pokok - jumlah_terbayar) AS sisa_tagihan,
            tanggal_pinjam, tanggal_jatuh_tempo, status, catatan
        FROM transaksi_pinjaman
        WHERE status IN ('Belum Lunas', 'Cicilan')
        ORDER BY tanggal_jatuh_tempo ASC;
    """
    if _use_postgres():
        conn = get_connection()
        try:
            c = conn.cursor()
            c.execute(query)
            return _rows_to_list(c.fetchall())
        finally:
            conn.close()
    else:
        with get_connection() as conn:
            c = conn.cursor()
            c.execute(query)
            return _rows_to_list(c.fetchall())


def get_riwayat_pembayaran_df(transaksi_id: Optional[int] = None) -> pd.DataFrame:
    """Mengambil data riwayat pembayaran/cicilan sebagai DataFrame."""
    p = _ph()
    if transaksi_id is not None:
        query = f"""
            SELECT r.id, r.transaksi_id, t.nama_peminjam, t.kategori,
                   r.tanggal_bayar, r.nominal, r.catatan_bayar, r.created_at
            FROM riwayat_pembayaran r
            JOIN transaksi_pinjaman t ON r.transaksi_id = t.id
            WHERE r.transaksi_id = {p}
            ORDER BY r.tanggal_bayar DESC, r.id DESC;
        """
        params = (transaksi_id,)
    else:
        query = """
            SELECT r.id, r.transaksi_id, t.nama_peminjam, t.kategori,
                   r.tanggal_bayar, r.nominal, r.catatan_bayar, r.created_at
            FROM riwayat_pembayaran r
            JOIN transaksi_pinjaman t ON r.transaksi_id = t.id
            ORDER BY r.tanggal_bayar DESC, r.id DESC;
        """
        params = None

    if _use_postgres():
        conn = get_connection()
        try:
            if params:
                return pd.read_sql_query(query, conn, params=params)
            return pd.read_sql_query(query, conn)
        finally:
            conn.close()
    else:
        with get_connection() as conn:
            if params:
                return pd.read_sql_query(query, conn, params=params)
            return pd.read_sql_query(query, conn)


def get_ringkasan_kpi() -> Dict[str, Any]:
    """Menghitung metrik-metrik ringkasan untuk dashboard."""
    today_str = date.today().isoformat()
    today_obj = date.today()
    p = _ph()

    if _use_postgres():
        conn = get_connection()
        try:
            c = conn.cursor()

            # Ringkasan Piutang
            c.execute("""
                SELECT
                    COALESCE(SUM(jumlah_pokok), 0)                 AS total_pokok,
                    COALESCE(SUM(jumlah_terbayar), 0)              AS total_terbayar,
                    COALESCE(SUM(jumlah_pokok - jumlah_terbayar), 0) AS total_sisa
                FROM transaksi_pinjaman WHERE kategori LIKE '%Piutang%';
            """)
            piutang = _row_to_dict(c.fetchone())

            # Ringkasan Hutang
            c.execute("""
                SELECT
                    COALESCE(SUM(jumlah_pokok), 0)                 AS total_pokok,
                    COALESCE(SUM(jumlah_terbayar), 0)              AS total_terbayar,
                    COALESCE(SUM(jumlah_pokok - jumlah_terbayar), 0) AS total_sisa
                FROM transaksi_pinjaman WHERE kategori LIKE '%Hutang%';
            """)
            hutang = _row_to_dict(c.fetchone())

            # Jumlah transaksi per status
            c.execute("SELECT COUNT(*) AS n FROM transaksi_pinjaman WHERE status = 'Belum Lunas';")
            cnt_bl = c.fetchone()["n"]
            c.execute("SELECT COUNT(*) AS n FROM transaksi_pinjaman WHERE status = 'Cicilan';")
            cnt_cc = c.fetchone()["n"]
            c.execute("SELECT COUNT(*) AS n FROM transaksi_pinjaman WHERE status = 'Lunas';")
            cnt_ln = c.fetchone()["n"]

            # Overdue (Lewat jatuh tempo)
            c.execute("""
                SELECT id, nama_peminjam, kontak, kategori,
                       jumlah_pokok, jumlah_terbayar,
                       (jumlah_pokok - jumlah_terbayar) AS sisa_tagihan,
                       tanggal_jatuh_tempo, status
                FROM transaksi_pinjaman
                WHERE status IN ('Belum Lunas', 'Cicilan')
                  AND tanggal_jatuh_tempo < CURRENT_DATE
                ORDER BY tanggal_jatuh_tempo ASC;
            """)
            lewat = _rows_to_list(c.fetchall())

            # Mendekati jatuh tempo (7 hari ke depan)
            c.execute("""
                SELECT id, nama_peminjam, kontak, kategori,
                       jumlah_pokok, jumlah_terbayar,
                       (jumlah_pokok - jumlah_terbayar) AS sisa_tagihan,
                       tanggal_jatuh_tempo, status
                FROM transaksi_pinjaman
                WHERE status IN ('Belum Lunas', 'Cicilan')
                  AND tanggal_jatuh_tempo >= CURRENT_DATE
                  AND tanggal_jatuh_tempo <= CURRENT_DATE + INTERVAL '7 days'
                ORDER BY tanggal_jatuh_tempo ASC;
            """)
            mendekati_raw = _rows_to_list(c.fetchall())

        finally:
            conn.close()
    else:
        with get_connection() as conn:
            c = conn.cursor()

            c.execute("""
                SELECT
                    COALESCE(SUM(jumlah_pokok), 0)                 AS total_pokok,
                    COALESCE(SUM(jumlah_terbayar), 0)              AS total_terbayar,
                    COALESCE(SUM(jumlah_pokok - jumlah_terbayar), 0) AS total_sisa
                FROM transaksi_pinjaman WHERE kategori LIKE '%Piutang%';
            """)
            piutang = _row_to_dict(c.fetchone())

            c.execute("""
                SELECT
                    COALESCE(SUM(jumlah_pokok), 0)                 AS total_pokok,
                    COALESCE(SUM(jumlah_terbayar), 0)              AS total_terbayar,
                    COALESCE(SUM(jumlah_pokok - jumlah_terbayar), 0) AS total_sisa
                FROM transaksi_pinjaman WHERE kategori LIKE '%Hutang%';
            """)
            hutang = _row_to_dict(c.fetchone())

            c.execute("SELECT COUNT(*) AS n FROM transaksi_pinjaman WHERE status = 'Belum Lunas';")
            cnt_bl = c.fetchone()["n"]
            c.execute("SELECT COUNT(*) AS n FROM transaksi_pinjaman WHERE status = 'Cicilan';")
            cnt_cc = c.fetchone()["n"]
            c.execute("SELECT COUNT(*) AS n FROM transaksi_pinjaman WHERE status = 'Lunas';")
            cnt_ln = c.fetchone()["n"]

            c.execute(f"""
                SELECT id, nama_peminjam, kontak, kategori,
                       jumlah_pokok, jumlah_terbayar,
                       (jumlah_pokok - jumlah_terbayar) AS sisa_tagihan,
                       tanggal_jatuh_tempo, status
                FROM transaksi_pinjaman
                WHERE status IN ('Belum Lunas', 'Cicilan')
                  AND tanggal_jatuh_tempo < ?
                ORDER BY tanggal_jatuh_tempo ASC;
            """, (today_str,))
            lewat = _rows_to_list(c.fetchall())

            tgl_7_hari = (today_obj + timedelta(days=7)).isoformat()
            c.execute(f"""
                SELECT id, nama_peminjam, kontak, kategori,
                       jumlah_pokok, jumlah_terbayar,
                       (jumlah_pokok - jumlah_terbayar) AS sisa_tagihan,
                       tanggal_jatuh_tempo, status
                FROM transaksi_pinjaman
                WHERE status IN ('Belum Lunas', 'Cicilan')
                  AND tanggal_jatuh_tempo >= ?
                  AND tanggal_jatuh_tempo <= ?
                ORDER BY tanggal_jatuh_tempo ASC;
            """, (today_str, tgl_7_hari))
            mendekati_raw = _rows_to_list(c.fetchall())

    # Hitung hitungan mundur hari untuk transaksi yang mendekati tempo
    mendekati = []
    for item in mendekati_raw:
        try:
            val = item.get("tanggal_jatuh_tempo")
            if isinstance(val, datetime):
                tgl = val.date()
            elif isinstance(val, date):
                tgl = val
            elif val:
                tgl = datetime.strptime(str(val)[:10], "%Y-%m-%d").date()
            else:
                tgl = today_obj
            item["sisa_hari"] = (tgl - today_obj).days
        except Exception:
            item["sisa_hari"] = 0
        mendekati.append(item)

    return {
        "piutang": {
            "total_pokok":    float(piutang["total_pokok"]),
            "total_terbayar": float(piutang["total_terbayar"]),
            "sisa_aktif":     float(piutang["total_sisa"]),
        },
        "hutang": {
            "total_pokok":    float(hutang["total_pokok"]),
            "total_terbayar": float(hutang["total_terbayar"]),
            "sisa_aktif":     float(hutang["total_sisa"]),
        },
        "status_counts": {
            "belum_lunas": int(cnt_bl),
            "cicilan":     int(cnt_cc),
            "lunas":       int(cnt_ln),
            "total":       int(cnt_bl) + int(cnt_cc) + int(cnt_ln),
        },
        "notifikasi": {
            "lewat_tempo":    lewat,
            "mendekati_tempo": mendekati,
        },
        "mode": "PostgreSQL ☁️ (Supabase)" if _use_postgres() else "SQLite 💾 (Lokal)",
        "is_postgres": _use_postgres(),
    }
