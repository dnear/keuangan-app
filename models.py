from datetime import datetime
from typing import Optional, List, Dict, Any

class User:
    def __init__(self, id: int, username: str, password_hash: str, nama_lengkap: str, 
                 created_at: str, is_active: bool = True):
        self.id = id
        self.username = username
        self.password_hash = password_hash
        self.nama_lengkap = nama_lengkap
        self.created_at = created_at
        self.is_active = is_active

class Kategori:
    def __init__(self, id: int, nama: str, tipe: str, icon: str = '💰', 
                 warna: str = '#4CAF50', user_id: Optional[int] = None):
        self.id = id
        self.nama = nama
        self.tipe = tipe
        self.icon = icon
        self.warna = warna
        self.user_id = user_id

class Dompet:
    def __init__(self, id: int, nama: str, tipe: str, saldo: float = 0, 
                 icon: str = '💵', warna: str = '#2196F3', user_id: Optional[int] = None):
        self.id = id
        self.nama = nama
        self.tipe = tipe
        self.saldo = saldo
        self.icon = icon
        self.warna = warna
        self.user_id = user_id

class Transaksi:
    def __init__(self, id: int, user_id: int, tipe: str, jumlah: float, 
                 kategori_id: int, dompet_id: int, deskripsi: str, 
                 tanggal: str, created_at: str):
        self.id = id
        self.user_id = user_id
        self.tipe = tipe
        self.jumlah = jumlah
        self.kategori_id = kategori_id
        self.dompet_id = dompet_id
        self.deskripsi = deskripsi
        self.tanggal = tanggal
        self.created_at = created_at
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'user_id': self.user_id,
            'tipe': self.tipe,
            'jumlah': self.jumlah,
            'kategori_id': self.kategori_id,
            'dompet_id': self.dompet_id,
            'deskripsi': self.deskripsi,
            'tanggal': self.tanggal,
            'created_at': self.created_at
        }

class Budget:
    def __init__(self, id: int, user_id: int, kategori_id: int, bulan: int, 
                 tahun: int, jumlah: float, terpakai: float = 0):
        self.id = id
        self.user_id = user_id
        self.kategori_id = kategori_id
        self.bulan = bulan
        self.tahun = tahun
        self.jumlah = jumlah
        self.terpakai = terpakai
    
    @property
    def sisa(self) -> float:
        return self.jumlah - self.terpakai
    
    @property
    def persentase(self) -> float:
        if self.jumlah == 0:
            return 0
        return (self.terpakai / self.jumlah) * 100
