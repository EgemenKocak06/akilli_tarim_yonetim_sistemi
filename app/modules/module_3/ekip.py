"""EKİP: işçi ve hasat ekibi (makine yoksa elle hasat)."""
import math

from exceptions import GecersizDegerHatasi, KayitBulunamadiHatasi
from interfaces import Kaydedilebilir


class Isci(Kaydedilebilir):
    def __init__(self, ad, gunluk_ucret=900.0, tecrube_yil=0):
        if gunluk_ucret <= 0 or tecrube_yil < 0:
            raise GecersizDegerHatasi("İşçi bilgileri geçersiz.")
        self._ad = ad
        self._ucret = gunluk_ucret
        self._tecrube = tecrube_yil

    @property
    def ad(self):
        return self._ad

    @property
    def gunluk_ucret(self):
        return self._ucret

    @property
    def verim(self):
        return 0.7 + min(0.3, 0.03 * self._tecrube)

    def sozluge_cevir(self):
        return {"ad": self._ad, "ucret": self._ucret, "tecrube": self._tecrube}

    @classmethod
    def sozlukten_olustur(cls, d):
        return cls(d["ad"], d["ucret"], d["tecrube"])


class HasatEkibi(Kaydedilebilir):
    DEKAR_ISCI_GUN = 0.8
    HASAR_ORANI = 0.10  # elle hasatta fire daha yüksek

    def __init__(self, ad):
        self._ad = ad
        self._isciler = []

    @property
    def ad(self):
        return self._ad

    @property
    def isciler(self):
        return list(self._isciler)

    @property
    def hasar_orani(self):
        return self.HASAR_ORANI

    def isci_ekle(self, isci):
        self._isciler.append(isci)

    def isci_cikar(self, ad):
        for i in self._isciler:
            if i.ad == ad:
                self._isciler.remove(i)
                return
        raise KayitBulunamadiHatasi("İşçi", ad)

    @property
    def gunluk_kapasite(self):
        return sum(self.DEKAR_ISCI_GUN * i.verim for i in self._isciler)

    @property
    def gunluk_maliyet(self):
        return sum(i.gunluk_ucret for i in self._isciler)

    def hasat_suresi_gun(self, alan):
        if self.gunluk_kapasite <= 0:
            raise GecersizDegerHatasi("Ekipte işçi yok.")
        return max(1, math.ceil(alan / self.gunluk_kapasite))

    def maliyet_hesapla(self, alan):
        return round(self.hasat_suresi_gun(alan) * self.gunluk_maliyet, 2)

    def sozluge_cevir(self):
        return {"ad": self._ad, "isciler": [i.sozluge_cevir() for i in self._isciler]}

    @classmethod
    def sozlukten_olustur(cls, d):
        e = cls(d["ad"])
        e._isciler = [Isci.sozlukten_olustur(x) for x in d["isciler"]]
        return e

    def __str__(self):
        return f"{self._ad}: {len(self._isciler)} işçi, {self.gunluk_kapasite:.1f} da/gün, {self.gunluk_maliyet:,.0f} TL/gün"


class EkipYoneticisi(Kaydedilebilir):
    def __init__(self):
        self._ekipler = []

    @property
    def ekipler(self):
        return list(self._ekipler)

    def ekle(self, ekip):
        self._ekipler.append(ekip)

    def bul(self, ad):
        for e in self._ekipler:
            if e.ad == ad:
                return e
        raise KayitBulunamadiHatasi("Ekip", ad)

    def en_iyi(self):
        return max((e for e in self._ekipler if e.isciler), key=lambda e: e.gunluk_kapasite, default=None)

    def sozluge_cevir(self):
        return {"ekipler": [e.sozluge_cevir() for e in self._ekipler]}

    @classmethod
    def sozlukten_olustur(cls, d):
        y = cls()
        y._ekipler = [HasatEkibi.sozlukten_olustur(x) for x in d.get("ekipler", [])]
        return y
