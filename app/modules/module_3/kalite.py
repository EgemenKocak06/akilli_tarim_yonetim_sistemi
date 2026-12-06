"""KALİTE: hasat edilen ürünün kalite sınıfı ve değerlendirmesi."""
from dataclasses import dataclass, field
from enum import Enum

from exceptions import GecersizDegerHatasi
from utils import sinirla


class KaliteSinifi(Enum):
    """Her sınıfın fiyat ve raf ömrü çarpanı farklıdır."""
    BIRINCI = ("1. Sınıf", 1.00, 1.00)
    IKINCI = ("2. Sınıf", 0.80, 0.85)
    UCUNCU = ("3. Sınıf", 0.55, 0.65)
    RED = ("Standart Dışı", 0.25, 0.40)

    def __init__(self, etiket, fiyat_carpani, raf_carpani):
        self.etiket = etiket
        self.fiyat_carpani = fiyat_carpani
        self.raf_carpani = raf_carpani

    @property
    def sira(self):
        return list(KaliteSinifi).index(self) + 1

    @classmethod
    def bul(cls, ad):
        for k in cls:
            if ad in (k.name, k.etiket):
                return k
        raise GecersizDegerHatasi(f"Bilinmeyen kalite sınıfı: {ad}")


@dataclass
class KaliteRaporu:
    puan: float
    sinif: KaliteSinifi
    notlar: list = field(default_factory=list)

    def __str__(self):
        not_metni = "; ".join(self.notlar) if self.notlar else "sorun yok"
        return f"{self.sinif.etiket} (puan {self.puan:.1f}) - {not_metni}"


class KaliteDegerlendirici:
    """Tarla sağlığı, hasat gecikmesi, makine hasarı ve hava koşullarından puan üretir."""
    ESIKLER = [(80, KaliteSinifi.BIRINCI), (60, KaliteSinifi.IKINCI), (40, KaliteSinifi.UCUNCU)]

    def puan_hesapla(self, saglik, gecikme_gun, hasar_orani, erken=False, yagisli=False):
        puan = saglik - gecikme_gun * 1.2 - hasar_orani * 150
        if erken:
            puan -= 25
        if yagisli:
            puan -= 5
        return round(sinirla(puan, 0, 100), 1)

    def sinif_bul(self, puan):
        for esik, sinif in self.ESIKLER:
            if puan >= esik:
                return sinif
        return KaliteSinifi.RED

    def degerlendir(self, saglik, gecikme_gun, hasar_orani, erken=False, yagisli=False):
        puan = self.puan_hesapla(saglik, gecikme_gun, hasar_orani, erken, yagisli)
        notlar = []
        if saglik < 60:
            notlar.append("bitki sağlığı düşük")
        if gecikme_gun > 7:
            notlar.append(f"{gecikme_gun} gün geç hasat")
        if erken:
            notlar.append("erken hasat")
        if hasar_orani > 0.05:
            notlar.append("yüksek makine hasarı")
        if yagisli:
            notlar.append("yağışlı havada hasat")
        return KaliteRaporu(puan, self.sinif_bul(puan), notlar)
