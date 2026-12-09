"""SATIŞ: müşteri türleri (çok biçimlilik) ve stoktan satış (FIFO)."""
import datetime
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from exceptions import GecersizDegerHatasi, KayitBulunamadiHatasi
from interfaces import Kaydedilebilir
from hasat_depo.hatalar import SatisHatasi
from hasat_depo.kalite import KaliteSinifi


class Musteri(Kaydedilebilir, ABC):
    TUR = "Müşteri"
    _sayac = 0

    def __init__(self, ad, musteri_id=None):
        if musteri_id is None:
            Musteri._sayac += 1
            musteri_id = f"C{Musteri._sayac:02d}"
        else:
            Musteri._sayac = max(Musteri._sayac, int(musteri_id[1:]))
        self._id = musteri_id
        self._ad = ad

    @property
    def id(self):
        return self._id

    @property
    def ad(self):
        return self._ad

    @property
    @abstractmethod
    def izinli_kaliteler(self) -> set:
        """Bu müşterinin satın alacağı kalite sınıfları."""

    @abstractmethod
    def fiyat_carpani(self, urun_ad) -> float:
        ...

    def birim_fiyat(self, urun_fiyati, kalite, urun_ad):
        return urun_fiyati * kalite.fiyat_carpani * self.fiyat_carpani(urun_ad)

    def sozluge_cevir(self):
        return {"tur": self.TUR, "id": self._id, "ad": self._ad}

    def __str__(self):
        kal = ", ".join(k.etiket for k in sorted(self.izinli_kaliteler, key=lambda k: k.sira))
        return f"{self._id} | {self.TUR:<9} | {self._ad:<18} | kabul: {kal}"


class ToptanciMusteri(Musteri):
    TUR = "Toptancı"

    @property
    def izinli_kaliteler(self):
        return {KaliteSinifi.BIRINCI, KaliteSinifi.IKINCI, KaliteSinifi.UCUNCU}

    def fiyat_carpani(self, urun_ad):
        return 0.95


class HalMusteri(Musteri):
    TUR = "Hal"

    @property
    def izinli_kaliteler(self):
        return {KaliteSinifi.BIRINCI, KaliteSinifi.IKINCI}

    def fiyat_carpani(self, urun_ad):
        return 1.08 if urun_ad == "Domates" else 1.0


class FabrikaMusteri(Musteri):
    TUR = "Fabrika"

    @property
    def izinli_kaliteler(self):
        return set(KaliteSinifi)

    def fiyat_carpani(self, urun_ad):
        return 1.0 if urun_ad == "Ayçiçeği" else 0.88


MUSTERI_TURLERI = {c.TUR: c for c in (ToptanciMusteri, HalMusteri, FabrikaMusteri)}


@dataclass
class SatisKaydi:
    satis_id: str
    tarih: datetime.date
    musteri_ad: str
    urun_ad: str
    kg: float
    gelir: float
    maliyet: float
    detay: list = field(default_factory=list)

    @property
    def kar(self):
        return round(self.gelir - self.maliyet, 2)

    def sozluge_cevir(self):
        d = dict(self.__dict__)
        d["tarih"] = self.tarih.isoformat()
        return d

    @classmethod
    def sozlukten_olustur(cls, d):
        d = dict(d)
        d["tarih"] = datetime.date.fromisoformat(d["tarih"])
        return cls(**d)

    def __str__(self):
        return (f"{self.satis_id} | {self.tarih} | {self.musteri_ad:<16} | {self.urun_ad:<9} "
                f"| {self.kg:>9,.0f} kg | gelir {self.gelir:>10,.0f} TL")


class SatisYoneticisi:
    def __init__(self):
        self._musteriler = []
        self._kayitlar = []
        self._sayac = 0

    @property
    def musteriler(self):
        return list(self._musteriler)

    @property
    def kayitlar(self):
        return list(self._kayitlar)

    def musteri_ekle(self, musteri):
        self._musteriler.append(musteri)

    def musteri_bul(self, musteri_id):
        for m in self._musteriler:
            if m.id == musteri_id:
                return m
        raise KayitBulunamadiHatasi("Müşteri", musteri_id)

    def satis_yap(self, musteri, urun_ad, kg, tarih, stok, urun_fiyati):
        if kg <= 0:
            raise GecersizDegerHatasi("Satış miktarı pozitif olmalı.")
        cikanlar = stok.fifo_cikar(urun_ad, kg, musteri.izinli_kaliteler)
        gelir = maliyet = 0.0
        detay = []
        for parti_no, kalite, miktar, birim_maliyet in cikanlar:
            gelir += miktar * musteri.birim_fiyat(urun_fiyati, kalite, urun_ad)
            maliyet += miktar * birim_maliyet
            detay.append([parti_no, round(miktar, 1), kalite.etiket])
        self._sayac += 1
        kayit = SatisKaydi(f"S-{self._sayac:03d}", tarih, musteri.ad, urun_ad, kg,
                           round(gelir, 2), round(maliyet, 2), detay)
        self._kayitlar.append(kayit)
        return kayit

    def toplam_gelir(self):
        return round(sum(k.gelir for k in self._kayitlar), 2)

    def toplam_kar(self):
        return round(sum(k.kar for k in self._kayitlar), 2)

    def sozluge_cevir(self):
        return {"musteriler": [m.sozluge_cevir() for m in self._musteriler],
                "kayitlar": [k.sozluge_cevir() for k in self._kayitlar], "sayac": self._sayac}

    def yukle(self, d):
        self._musteriler = [MUSTERI_TURLERI[x["tur"]](x["ad"], x["id"]) for x in d.get("musteriler", [])]
        self._kayitlar = [SatisKaydi.sozlukten_olustur(x) for x in d.get("kayitlar", [])]
        self._sayac = d.get("sayac", 0)
