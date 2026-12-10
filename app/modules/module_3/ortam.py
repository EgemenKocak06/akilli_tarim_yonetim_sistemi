"""ORTAM: modülün dış dünyaya bağlandığı arayüz (tarlalar, hava, tarih).

Arkadaşlarının yazdığı ana sistem TarimOrtami'nı uygularsa modül ona doğrudan takılır.
DemoOrtam ise bağımsız çalışma/test içindir.
"""
import datetime
from abc import ABC, abstractmethod

from crops import urun_olustur
from field import Tarla, ToprakTuru
from sensors import sensor_olustur
from weather import HavaDurumu


class TarimOrtami(ABC):
    @property
    @abstractmethod
    def tarih(self) -> datetime.date:
        ...

    @property
    @abstractmethod
    def hava(self) -> HavaDurumu:
        ...

    @property
    @abstractmethod
    def tarlalar(self) -> dict:
        ...

    @abstractmethod
    def gun_ilerlet(self):
        """Bir gün ilerletir ve o günün HavaKaydi'nı döndürür."""


class DemoOrtam(TarimOrtami):
    def __init__(self, baslangic=datetime.date(2026, 9, 1), tohum=42):
        self._tarih = baslangic
        self._hava = HavaDurumu(tohum)
        self._tarlalar = {}

    @property
    def tarih(self):
        return self._tarih

    @property
    def hava(self):
        return self._hava

    @property
    def tarlalar(self):
        return self._tarlalar

    def tarla_ekle(self, ad, alan, toprak, urun_ad=None, ekim_oncesi_gun=0):
        t = Tarla(ad, alan, toprak)
        for tur in ("nem", "sicaklik", "ph", "azot"):
            t.sensor_ekle(sensor_olustur(tur, ad))
        if urun_ad:
            t.urun_ek(urun_olustur(urun_ad), self._tarih - datetime.timedelta(days=ekim_oncesi_gun))
        t.sensor_oku(self._tarih)
        self._tarlalar[t.id] = t
        return t

    def gun_ilerlet(self):
        self._tarih += datetime.timedelta(days=1)
        hava = self._hava.gun_verisi(self._tarih)
        for t in self._tarlalar.values():
            t.gun_ilerlet(hava, self._tarih)
            t.sensor_oku(self._tarih)
        return hava

    def ornek_veri(self):
        self.tarla_ekle("Kuzey Tarla", 400, ToprakTuru.TINLI, "Buğday", 185)
        self.tarla_ekle("Çay Yanı", 120, ToprakTuru.KILLI, "Domates", 108)
        self.tarla_ekle("Güney Ova", 250, ToprakTuru.BALCIK, "Mısır", 125)
        self.tarla_ekle("Değirmen", 180, ToprakTuru.KUMLU, "Pamuk", 150)
        self.tarla_ekle("Yeni Tarla", 90, ToprakTuru.TINLI)
