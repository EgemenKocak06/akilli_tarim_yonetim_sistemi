"""PARTİ: depoya giren her hasat partisi ayrı izlenir (raf ömrü, bozulma, kalite)."""
import datetime

from exceptions import GecersizDegerHatasi
from interfaces import Kaydedilebilir
from hasat_depo.kalite import KaliteSinifi

RAF_OMRU_GUN = {"Buğday": 365, "Mısır": 240, "Domates": 14, "Pamuk": 300, "Ayçiçeği": 270}


class StokPartisi(Kaydedilebilir):
    _sayac = 0

    def __init__(self, urun_ad, kg, kalite, giris_tarihi, tarla_id, birim_maliyet=0.0,
                 parti_no=None, bozulan_kg=0.0):
        if kg <= 0:
            raise GecersizDegerHatasi("Parti miktarı pozitif olmalı.")
        if parti_no is None:
            StokPartisi._sayac += 1
            parti_no = f"P-{StokPartisi._sayac:04d}"
        else:
            StokPartisi._sayac = max(StokPartisi._sayac, int(parti_no.split("-")[1]))
        self._no = parti_no
        self._urun = urun_ad
        self._kg = float(kg)
        self._kalite = kalite
        self._giris = giris_tarihi
        self._tarla_id = tarla_id
        self._birim_maliyet = birim_maliyet
        self._bozulan = bozulan_kg

    @property
    def no(self):
        return self._no

    @property
    def urun_ad(self):
        return self._urun

    @property
    def kg(self):
        return round(self._kg, 2)

    @property
    def kalite(self):
        return self._kalite

    @property
    def giris_tarihi(self):
        return self._giris

    @property
    def tarla_id(self):
        return self._tarla_id

    @property
    def birim_maliyet(self):
        return self._birim_maliyet

    @property
    def bozulan_kg(self):
        return round(self._bozulan, 2)

    @property
    def bos_mu(self):
        return self._kg <= 0.01

    @property
    def raf_omru_gun(self):
        return RAF_OMRU_GUN.get(self._urun, 180) * self._kalite.raf_carpani

    def yas(self, tarih):
        return (tarih - self._giris).days

    def kalan_gun(self, tarih):
        return round(self.raf_omru_gun - self.yas(tarih))

    def bozul(self, kg):
        gercek = min(kg, self._kg)
        self._kg -= gercek
        self._bozulan += gercek
        return gercek

    def cikar(self, kg):
        if kg > self._kg + 1e-9:
            raise GecersizDegerHatasi("Partide bu kadar ürün yok.")
        self._kg -= kg

    def bol(self, kg):
        """Partiden kg kadarını ayırıp yeni parti döndürür (farklı depolara dağıtmak için)."""
        if not 0 < kg < self._kg:
            raise GecersizDegerHatasi("Bölme miktarı geçersiz.")
        self._kg -= kg
        return StokPartisi(self._urun, kg, self._kalite, self._giris, self._tarla_id, self._birim_maliyet)

    def sozluge_cevir(self):
        return {"no": self._no, "urun": self._urun, "kg": self._kg, "kalite": self._kalite.name,
                "giris": self._giris.isoformat(), "tarla_id": self._tarla_id,
                "maliyet": self._birim_maliyet, "bozulan": self._bozulan}

    @classmethod
    def sozlukten_olustur(cls, d):
        return cls(d["urun"], d["kg"], KaliteSinifi[d["kalite"]], datetime.date.fromisoformat(d["giris"]),
                   d["tarla_id"], d["maliyet"], d["no"], d["bozulan"])

    def __str__(self):
        return f"{self._no} | {self._urun:<9} | {self.kg:>10,.0f} kg | {self._kalite.etiket:<13} | giriş {self._giris}"
