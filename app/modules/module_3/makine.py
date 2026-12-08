"""MAKİNE: soyut HasatMakinesi ve ürüne özel alt sınıfları (kalıtım + çok biçimlilik)."""
import math
from abc import ABC, abstractmethod

from exceptions import GecersizDegerHatasi, KayitBulunamadiHatasi
from interfaces import Kaydedilebilir
from hasat_depo.hatalar import HasatHatasi


class HasatMakinesi(Kaydedilebilir, ABC):
    TUR = "Makine"
    UYGUN_URUNLER = ()
    BAKIM_ARALIGI_GUN = 30
    YAKIT_FIYATI = 40.0  # TL/litre
    _sayac = 0

    def __init__(self, ad, gunluk_kapasite_dekar, gunluk_maliyet, yakit_lt_dekar,
                 hasar_orani, makine_id=None, calisma_gunu=0):
        if gunluk_kapasite_dekar <= 0 or gunluk_maliyet < 0 or not 0 <= hasar_orani < 1:
            raise GecersizDegerHatasi("Makine parametreleri geçersiz.")
        if makine_id is None:
            HasatMakinesi._sayac += 1
            makine_id = f"M{HasatMakinesi._sayac:02d}"
        else:
            HasatMakinesi._sayac = max(HasatMakinesi._sayac, int(makine_id[1:]))
        self._id = makine_id
        self._ad = ad
        self._kapasite = gunluk_kapasite_dekar
        self._gunluk_maliyet = gunluk_maliyet
        self._yakit = yakit_lt_dekar
        self._hasar = hasar_orani
        self._calisma_gunu = calisma_gunu

    @property
    def id(self):
        return self._id

    @property
    def ad(self):
        return self._ad

    @property
    def hasar_orani(self):
        return self._hasar

    @property
    def gunluk_kapasite(self):
        return self._kapasite

    @property
    def calisma_gunu(self):
        return self._calisma_gunu

    @property
    def bakim_gerekli(self):
        return self._calisma_gunu >= self.BAKIM_ARALIGI_GUN

    def uygun_mu(self, urun_ad):
        return urun_ad in self.UYGUN_URUNLER

    @abstractmethod
    def verimlilik_carpani(self, urun_ad, yagisli) -> float:
        """Ürüne ve havaya göre kapasite çarpanı (her makine farklı hesaplar)."""

    def efektif_kapasite(self, urun_ad, yagisli=False):
        return self._kapasite * self.verimlilik_carpani(urun_ad, yagisli)

    def hasat_suresi_gun(self, alan, urun_ad, yagisli=False):
        return max(1, math.ceil(alan / self.efektif_kapasite(urun_ad, yagisli)))

    def maliyet_hesapla(self, alan, gun):
        return round(gun * self._gunluk_maliyet + alan * self._yakit * self.YAKIT_FIYATI, 2)

    def calistir(self, gun):
        self._calisma_gunu += gun

    def bakim_yap(self):
        self._calisma_gunu = 0

    def sozluge_cevir(self):
        return {"tur": self.TUR, "id": self._id, "ad": self._ad, "calisma_gunu": self._calisma_gunu}

    def __str__(self):
        bakim = " [BAKIM GEREKLİ]" if self.bakim_gerekli else ""
        return (f"{self._id} | {self.TUR:<16} | {self._ad:<18} | {self._kapasite:>5.0f} da/gün "
                f"| hasar %{self._hasar * 100:.0f} | {self._calisma_gunu} gün çalıştı{bakim}")


class BicerDover(HasatMakinesi):
    TUR = "Biçerdöver"
    UYGUN_URUNLER = ("Buğday", "Mısır", "Ayçiçeği")
    _CARPAN = {"Buğday": 1.0, "Mısır": 0.9, "Ayçiçeği": 0.85}

    def __init__(self, ad="Biçerdöver", **kw):
        super().__init__(ad, 120, 4500, 1.4, 0.02, **kw)

    def verimlilik_carpani(self, urun_ad, yagisli):
        c = self._CARPAN.get(urun_ad, 0.0)
        return c * 0.5 if yagisli else c


class DomatesHasatMakinesi(HasatMakinesi):
    TUR = "Domates Makinesi"
    UYGUN_URUNLER = ("Domates",)

    def __init__(self, ad="Domates Hasat", **kw):
        super().__init__(ad, 20, 6000, 2.0, 0.06, **kw)

    def verimlilik_carpani(self, urun_ad, yagisli):
        return 0.6 if yagisli else 1.0


class PamukToplamaMakinesi(HasatMakinesi):
    TUR = "Pamuk Makinesi"
    UYGUN_URUNLER = ("Pamuk",)

    def __init__(self, ad="Pamuk Toplama", **kw):
        super().__init__(ad, 45, 5200, 1.6, 0.04, **kw)

    def verimlilik_carpani(self, urun_ad, yagisli):
        return 0.2 if yagisli else 1.0  # ıslak pamuk toplanamaz


MAKINE_TURLERI = {c.TUR: c for c in (BicerDover, DomatesHasatMakinesi, PamukToplamaMakinesi)}


def makine_olustur(d):
    sinif = MAKINE_TURLERI[d["tur"]]
    return sinif(d["ad"], makine_id=d["id"], calisma_gunu=d["calisma_gunu"])


class MakineParki(Kaydedilebilir):
    def __init__(self):
        self._makineler = []

    @property
    def makineler(self):
        return list(self._makineler)

    def ekle(self, makine):
        self._makineler.append(makine)

    def sil(self, makine_id):
        self._makineler.remove(self.bul(makine_id))

    def bul(self, makine_id):
        for m in self._makineler:
            if m.id == makine_id:
                return m
        raise KayitBulunamadiHatasi("Makine", makine_id)

    def uygun_makineler(self, urun_ad):
        return [m for m in self._makineler if m.uygun_mu(urun_ad) and not m.bakim_gerekli]

    def en_iyi(self, urun_ad):
        aday = self.uygun_makineler(urun_ad)
        return max(aday, key=lambda m: m.efektif_kapasite(urun_ad), default=None)

    def bakim_bekleyenler(self):
        return [m for m in self._makineler if m.bakim_gerekli]

    def sozluge_cevir(self):
        return {"makineler": [m.sozluge_cevir() for m in self._makineler]}

    @classmethod
    def sozlukten_olustur(cls, d):
        p = cls()
        p._makineler = [makine_olustur(x) for x in d.get("makineler", [])]
        return p
