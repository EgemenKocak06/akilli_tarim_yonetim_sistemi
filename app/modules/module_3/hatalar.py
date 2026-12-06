"""Hasat ve depo modülüne özgü hata sınıfları (Exception hiyerarşisi)."""
from exceptions import TarimHatasi


class HasatHatasi(TarimHatasi):
    """Hasat planlama/uygulama hataları."""


class DepoHatasi(TarimHatasi):
    """Depo işlemleri için ortak hata."""


class KapasiteAsimiHatasi(DepoHatasi):
    """Depoda yeterli boş yer yok."""


class UygunsuzDepoHatasi(DepoHatasi):
    """Ürün bu depo türünde saklanamaz."""


class StokYetersizHatasi(DepoHatasi):
    """İstenen miktarda stok yok."""


class SatisHatasi(TarimHatasi):
    """Satış işlemi yapılamadı."""
