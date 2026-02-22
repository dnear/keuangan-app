import sqlite3
import os
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash

class Database:
    def __init__(self, db_path='keuangan.db'):
        self.db_path = db_path
        self.init_database()
    
    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_database(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Tabel Users
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                nama_lengkap TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT 1
            )
        """)
        
        # Tabel Kategori
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS kategori (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nama TEXT NOT NULL,
                tipe TEXT NOT NULL,
                icon TEXT DEFAULT '💰',
                warna TEXT DEFAULT '#4CAF50',
                user_id INTEGER,
                is_default BOOLEAN DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)
        
        # Tabel Dompet
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS dompet (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nama TEXT NOT NULL,
                tipe TEXT NOT NULL,
                saldo REAL DEFAULT 0,
                icon TEXT DEFAULT '💵',
                warna TEXT DEFAULT '#2196F3',
                user_id INTEGER,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)
        
        # Tabel Transaksi
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS transaksi (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                tipe TEXT NOT NULL,
                jumlah REAL NOT NULL,
                kategori_id INTEGER NOT NULL,
                dompet_id INTEGER NOT NULL,
                deskripsi TEXT,
                tanggal DATE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                FOREIGN KEY (kategori_id) REFERENCES kategori (id),
                FOREIGN KEY (dompet_id) REFERENCES dompet (id)
            )
        """)
        
        # Tabel Budget
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS budget (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                kategori_id INTEGER NOT NULL,
                bulan INTEGER NOT NULL,
                tahun INTEGER NOT NULL,
                jumlah REAL NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id),
                FOREIGN KEY (kategori_id) REFERENCES kategori (id),
                UNIQUE(user_id, kategori_id, bulan, tahun)
            )
        """)
        
        conn.commit()
        self.insert_default_data(cursor)
        conn.commit()
        conn.close()
    
    def insert_default_data(self, cursor):
        cursor.execute("SELECT COUNT(*) FROM kategori WHERE is_default = 1")
        if cursor.fetchone()[0] == 0:
            kategori_pemasukan = [
                ('Gaji', 'pemasukan', '💼', '#4CAF50'),
                ('Bonus', 'pemasukan', '🎁', '#8BC34A'),
                ('Investasi', 'pemasukan', '📈', '#009688'),
                ('Lainnya', 'pemasukan', '💰', '#00BCD4'),
            ]
            kategori_pengeluaran = [
                ('Makanan', 'pengeluaran', '🍔', '#FF5722'),
                ('Transportasi', 'pengeluaran', '🚗', '#FF9800'),
                ('Belanja', 'pengeluaran', '🛍️', '#9C27B0'),
                ('Hiburan', 'pengeluaran', '🎮', '#E91E63'),
                ('Kesehatan', 'pengeluaran', '⚕️', '#F44336'),
                ('Pendidikan', 'pengeluaran', '📚', '#3F51B5'),
                ('Tagihan', 'pengeluaran', '📄', '#607D8B'),
                ('Lainnya', 'pengeluaran', '📝', '#795548'),
            ]
            for nama, tipe, icon, warna in kategori_pemasukan + kategori_pengeluaran:
                cursor.execute("""
                    INSERT INTO kategori (nama, tipe, icon, warna, is_default)
                    VALUES (?, ?, ?, ?, 1)
                """, (nama, tipe, icon, warna))
    
    def create_user(self, username, password, nama_lengkap):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            password_hash = generate_password_hash(password)
            cursor.execute("""
                INSERT INTO users (username, password_hash, nama_lengkap)
                VALUES (?, ?, ?)
            """, (username, password_hash, nama_lengkap))
            user_id = cursor.lastrowid
            self.create_default_wallets(cursor, user_id)
            conn.commit()
            return user_id
        except sqlite3.IntegrityError:
            return None
        finally:
            conn.close()
    
    def create_default_wallets(self, cursor, user_id):
        dompet_default = [
            ('Cash', 'cash', '💵', '#4CAF50'),
            ('GoPay', 'digital', '💳', '#00AA13'),
            ('OVO', 'digital', '💳', '#4D2C7E'),
            ('DANA', 'digital', '💳', '#008CEB'),
        ]
        for nama, tipe, icon, warna in dompet_default:
            cursor.execute("""
                INSERT INTO dompet (nama, tipe, saldo, icon, warna, user_id)
                VALUES (?, ?, 0, ?, ?, ?)
            """, (nama, tipe, icon, warna, user_id))
    
    def verify_user(self, username, password):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        user = cursor.fetchone()
        conn.close()
        if user and check_password_hash(user['password_hash'], password):
            return dict(user)
        return None
    
    def get_user_by_id(self, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
        user = cursor.fetchone()
        conn.close()
        return dict(user) if user else None
    
    def get_kategori(self, user_id=None, tipe=None):
        conn = self.get_connection()
        cursor = conn.cursor()
        query = 'SELECT * FROM kategori WHERE (user_id = ? OR is_default = 1)'
        params = [user_id]
        if tipe:
            query += ' AND tipe = ?'
            params.append(tipe)
        cursor.execute(query, params)
        kategori = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return kategori
    
    def add_kategori(self, nama, tipe, icon, warna, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO kategori (nama, tipe, icon, warna, user_id)
            VALUES (?, ?, ?, ?, ?)
        """, (nama, tipe, icon, warna, user_id))
        conn.commit()
        kategori_id = cursor.lastrowid
        conn.close()
        return kategori_id
    
    def get_dompet(self, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM dompet WHERE user_id = ?', (user_id,))
        dompet = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return dompet
    
    def get_dompet_by_id(self, dompet_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM dompet WHERE id = ?', (dompet_id,))
        dompet = cursor.fetchone()
        conn.close()
        return dict(dompet) if dompet else None
    
    def add_dompet(self, nama, tipe, icon, warna, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO dompet (nama, tipe, saldo, icon, warna, user_id)
            VALUES (?, ?, 0, ?, ?, ?)
        """, (nama, tipe, icon, warna, user_id))
        conn.commit()
        dompet_id = cursor.lastrowid
        conn.close()
        return dompet_id
    
    def update_saldo_dompet(self, dompet_id, jumlah, tipe_transaksi):
        conn = self.get_connection()
        cursor = conn.cursor()
        if tipe_transaksi == 'pemasukan':
            cursor.execute('UPDATE dompet SET saldo = saldo + ? WHERE id = ?', (jumlah, dompet_id))
        else:
            cursor.execute('UPDATE dompet SET saldo = saldo - ? WHERE id = ?', (jumlah, dompet_id))
        conn.commit()
        conn.close()
    
    def add_transaksi(self, user_id, tipe, jumlah, kategori_id, dompet_id, deskripsi, tanggal):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO transaksi (user_id, tipe, jumlah, kategori_id, dompet_id, deskripsi, tanggal)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (user_id, tipe, jumlah, kategori_id, dompet_id, deskripsi, tanggal))
            transaksi_id = cursor.lastrowid
            self.update_saldo_dompet(dompet_id, jumlah, tipe)
            conn.commit()
            return transaksi_id
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def get_transaksi(self, user_id, limit=None, tanggal_mulai=None, tanggal_selesai=None, 
                      kategori_id=None, dompet_id=None, tipe=None):
        conn = self.get_connection()
        cursor = conn.cursor()
        query = """
            SELECT t.*, k.nama as kategori_nama, k.icon as kategori_icon, k.warna as kategori_warna,
                   d.nama as dompet_nama, d.icon as dompet_icon
            FROM transaksi t
            JOIN kategori k ON t.kategori_id = k.id
            JOIN dompet d ON t.dompet_id = d.id
            WHERE t.user_id = ?
        """
        params = [user_id]
        
        if tanggal_mulai:
            query += ' AND t.tanggal >= ?'
            params.append(tanggal_mulai)
        if tanggal_selesai:
            query += ' AND t.tanggal <= ?'
            params.append(tanggal_selesai)
        if kategori_id:
            query += ' AND t.kategori_id = ?'
            params.append(kategori_id)
        if dompet_id:
            query += ' AND t.dompet_id = ?'
            params.append(dompet_id)
        if tipe:
            query += ' AND t.tipe = ?'
            params.append(tipe)
        
        query += ' ORDER BY t.tanggal DESC, t.created_at DESC'
        if limit:
            query += f' LIMIT {limit}'
        
        cursor.execute(query, params)
        transaksi = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return transaksi
    
    def delete_transaksi(self, transaksi_id, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM transaksi WHERE id = ? AND user_id = ?', (transaksi_id, user_id))
        transaksi = cursor.fetchone()
        if transaksi:
            if transaksi['tipe'] == 'pemasukan':
                cursor.execute('UPDATE dompet SET saldo = saldo - ? WHERE id = ?', 
                             (transaksi['jumlah'], transaksi['dompet_id']))
            else:
                cursor.execute('UPDATE dompet SET saldo = saldo + ? WHERE id = ?', 
                             (transaksi['jumlah'], transaksi['dompet_id']))
            cursor.execute('DELETE FROM transaksi WHERE id = ?', (transaksi_id,))
            conn.commit()
            conn.close()
            return True
        conn.close()
        return False
    
    def set_budget(self, user_id, kategori_id, bulan, tahun, jumlah):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO budget (user_id, kategori_id, bulan, tahun, jumlah)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, kategori_id, bulan, tahun, jumlah))
        conn.commit()
        conn.close()
    
    def get_budget(self, user_id, bulan, tahun):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT b.*, k.nama as kategori_nama, k.icon as kategori_icon, k.warna as kategori_warna
            FROM budget b
            JOIN kategori k ON b.kategori_id = k.id
            WHERE b.user_id = ? AND b.bulan = ? AND b.tahun = ?
        """, (user_id, bulan, tahun))
        budgets = []
        for row in cursor.fetchall():
            budget = dict(row)
            cursor.execute("""
                SELECT COALESCE(SUM(jumlah), 0) as terpakai
                FROM transaksi
                WHERE user_id = ? AND kategori_id = ? 
                AND tipe = 'pengeluaran'
                AND strftime('%m', tanggal) = ? AND strftime('%Y', tanggal) = ?
            """, (user_id, budget['kategori_id'], f'{bulan:02d}', str(tahun)))
            terpakai = cursor.fetchone()['terpakai']
            budget['terpakai'] = terpakai
            budget['sisa'] = budget['jumlah'] - terpakai
            budget['persentase'] = (terpakai / budget['jumlah'] * 100) if budget['jumlah'] > 0 else 0
            budgets.append(budget)
        conn.close()
        return budgets
    
    def get_ringkasan_bulanan(self, user_id, bulan, tahun):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT COALESCE(SUM(jumlah), 0) as total
            FROM transaksi
            WHERE user_id = ? AND tipe = 'pemasukan'
            AND strftime('%m', tanggal) = ? AND strftime('%Y', tanggal) = ?
        """, (user_id, f'{bulan:02d}', str(tahun)))
        pemasukan = cursor.fetchone()['total']
        
        cursor.execute("""
            SELECT COALESCE(SUM(jumlah), 0) as total
            FROM transaksi
            WHERE user_id = ? AND tipe = 'pengeluaran'
            AND strftime('%m', tanggal) = ? AND strftime('%Y', tanggal) = ?
        """, (user_id, f'{bulan:02d}', str(tahun)))
        pengeluaran = cursor.fetchone()['total']
        
        cursor.execute("""
            SELECT k.nama, k.icon, k.warna, SUM(t.jumlah) as total
            FROM transaksi t
            JOIN kategori k ON t.kategori_id = k.id
            WHERE t.user_id = ? AND t.tipe = 'pengeluaran'
            AND strftime('%m', t.tanggal) = ? AND strftime('%Y', t.tanggal) = ?
            GROUP BY t.kategori_id
            ORDER BY total DESC
        """, (user_id, f'{bulan:02d}', str(tahun)))
        pengeluaran_kategori = [dict(row) for row in cursor.fetchall()]
        
        cursor.execute("""
            SELECT tanggal, 
                   SUM(CASE WHEN tipe = 'pemasukan' THEN jumlah ELSE 0 END) as pemasukan,
                   SUM(CASE WHEN tipe = 'pengeluaran' THEN jumlah ELSE 0 END) as pengeluaran
            FROM transaksi
            WHERE user_id = ?
            AND strftime('%m', tanggal) = ? AND strftime('%Y', tanggal) = ?
            GROUP BY tanggal
            ORDER BY tanggal
        """, (user_id, f'{bulan:02d}', str(tahun)))
        trend_harian = [dict(row) for row in cursor.fetchall()]
        
        conn.close()
        
        return {
            'pemasukan': pemasukan,
            'pengeluaran': pengeluaran,
            'saldo': pemasukan - pengeluaran,
            'pengeluaran_kategori': pengeluaran_kategori,
            'trend_harian': trend_harian
        }
    
    def get_statistik_tahunan(self, user_id, tahun):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                strftime('%m', tanggal) as bulan,
                SUM(CASE WHEN tipe = 'pemasukan' THEN jumlah ELSE 0 END) as pemasukan,
                SUM(CASE WHEN tipe = 'pengeluaran' THEN jumlah ELSE 0 END) as pengeluaran
            FROM transaksi
            WHERE user_id = ? AND strftime('%Y', tanggal) = ?
            GROUP BY bulan
            ORDER BY bulan
        """, (user_id, str(tahun)))
        statistik = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return statistik

db = Database()
