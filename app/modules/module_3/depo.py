"""DEPO: soyut Depo sınıfı ve 4 farklı depo türü (kalıtım, soyutlama, çok biçimlilik)."""
from abc import ABC, abstractmethod

from exceptions import GecersizDegerHatasi, KayitBulunamadiHatasi
from interfaces import Kaydedilebilir, Raporlanabilir
from utils import cubuk
from hasat_depo.hatalar import KapasiteAsimiHatasi, UygunsuzDepoHatasi
from hasat_depo.parti import StokPartisi


class Depo(Kaydedilebilir, Raporlanabilir, ABC):
    TUR = "Depo"
    KABUL = ()                      # saklanabilen ürünler
    ISLETME_MALIYETI = 0.0          # TL / kg / gün
    _sayac = 0

    def __init__(self, ad, kapasite_kg, depo_id=None):
        if kapasite_kg <= 0:
            raise GecersizDegerHatasi("Depo kapasitesi pozitif olmalı.")
        if depo_id is None:
            Depo._sayac += 1
            depo_id = f"D{Depo._sayac:02d}"
        else:
            Depo._sayac = max(Depo._sayac, int(depo_id[1:]))
        self._id = depo_id
        self._ad = ad
        self._kapasite = float(kapasite_kg)
        self._partiler = []

    # --- kapsülleme ---
    @property
    def id(self):
        return self._id

    @property
    def ad(self):
        return self._ad

    @property
    def kapasite_kg(self):
        return self._kapasite

    @property
    def partiler(self):
        return list(self._partiler)

    @property
    def doluluk_kg(self):
        return round(sum(p.kg for p in self._partiler), 2)

    @property
    def bos_kg(self):
        return round(self._kapasite - self.doluluk_kg, 2)

    @property
    def doluluk_orani(self):
        return self.doluluk_kg / self._kapasite

    # --- her depo türü kendi kuralını yazar ---
    @abstractmethod
    def bozulma_carpani(self, parti, dis_sicaklik, yagis_mm) -> float:
        """1.0 = normal bozulma hızı; küçük değer = daha iyi koruma."""

    @abstractmethod
    def ozellik_ozeti(self) -> str:
        ...

    def _ekstra(self):
        return {}

    # --- ortak davranış ---
    def kabul_eder_mi(self, urun_ad):
        return urun_ad in self.KABUL

    def kabul_et(self, parti):
        if not self.kabul_eder_mi(parti.urun_ad):
            raise UygunsuzDepoHatasi(f"{self.TUR} '{parti.urun_ad}' saklayamaz.")
        if parti.kg > self.bos_kg + 1e-9:
            raise KapasiteAsimiHatasi(f"{self._ad}: boş yer {self.bos_kg:,.0f} kg, gelen {parti.kg:,.0f} kg.")
        self._partiler.append(parti)

    def parti_bul(self, parti_no):
        for p in self._partiler:
            if p.no == parti_no:
                return p
        raise KayitBulunamadiHatasi("Parti", parti_no)

    def temizle(self):
        self._partiler = [p for p in self._partiler if not p.bos_mu]

    def gun_ilerlet(self, dis_sicaklik, yagis_mm):
        """Günlük bozulma ve işletme maliyeti -> (kaybedilen_kg, maliyet, {ürün: kayıp})."""
        kayip_toplam, kayip_urun = 0.0, {}
        maliyet = self.doluluk_kg * self.ISLETME_MALIYETI
        for p in self._partiler:
            oran = (1.0 / p.raf_omru_gun) * self.bozulma_carpani(p, dis_sicaklik, yagis_mm)
            kayip = p.bozul(p.kg * oran)
            kayip_toplam += kayip
            kayip_urun[p.urun_ad] = kayip_urun.get(p.urun_ad, 0.0) + kayip
        self.temizle()
        return kayip_toplam, maliyet, kayip_urun

    def rapor_uret(self):
        s = [f"{self.TUR}: {self._ad} [{self._id}]",
             f"  Kapasite: {self._kapasite:,.0f} kg | Dolu: {self.doluluk_kg:,.0f} kg | Boş: {self.bos_kg:,.0f} kg",
             f"  Doluluk: {cubuk(self.doluluk_orani, 1)} %{self.doluluk_orani * 100:.1f}",
             f"  Özellik: {self.ozellik_ozeti()}",
             f"  Kabul edilen ürünler: {', '.join(self.KABUL)}"]
        if self._partiler:
            s.append("  Partiler:")
            s.extend(f"    {p}" for p in self._partiler)
        return "\n".join(s)

    def sozluge_cevir(self):
        d = {"tur": self.TUR, "id": self._id, "ad": self._ad, "kapasite": self._kapasite,
             "partiler": [p.sozluge_cevir() for p in self._partiler]}
        d.update(self._ekstra())
        return d

    def __str__(self):
        return (f"{self._id} | {self.TUR:<16} | {self._ad:<16} | {self.doluluk_kg:>10,.0f}/{self._kapasite:>10,.0f} kg "
                f"(%{self.doluluk_orani * 100:4.1f})")


class SogukHavaDeposu(Depo):
    TUR = "Soğuk Hava Deposu"
    KABUL = ("Domates", "Buğday", "Mısır", "Pamuk", "Ayçiçeği")
    ISLETME_MALIYETI = 0.012

    def __init__(self, ad, kapasite_kg, hedef_sicaklik=4.0, **kw):
        super().__init__(ad, kapasite_kg, **kw)
        self.hedef_sicaklik = hedef_sicaklik

    @property
    def hedef_sicaklik(self):
        return self._sicaklik

    @hedef_sicaklik.setter
    def hedef_sicaklik(self, deger):
        if not -2 <= deger <= 15:
            raise GecersizDegerHatasi("Soğuk hava deposu sıcaklığı -2 ile 15°C arasında olmalı.")
        self._sicaklik = float(deger)

    def bozulma_carpani(self, parti, dis_sicaklik, yagis_mm):
        sapma = abs(self._sicaklik - (10.0 if parti.urun_ad == "Domates" else 4.0))
        return 0.30 + 0.04 * sapma

    def ozellik_ozeti(self):
        return f"hedef sıcaklık {self._sicaklik:.1f}°C, dış hava etkisi yok, enerji maliyeti yüksek"

    def _ekstra(self):
        return {"sicaklik": self._sicaklik}


class SiloDeposu(Depo):
    TUR = "Silo"
    KABUL = ("Buğday", "Mısır", "Ayçiçeği")
    ISLETME_MALIYETI = 0.004

    def __init__(self, ad, kapasite_kg, nem_kontrol=True, **kw):
        super().__init__(ad, kapasite_kg, **kw)
        self._nem_kontrol = nem_kontrol

    @property
    def nem_kontrol(self):
        return self._nem_kontrol

    def bozulma_carpani(self, parti, dis_sicaklik, yagis_mm):
        return 0.6 if self._nem_kontrol else 1.2

    def ozellik_ozeti(self):
        return "nem kontrolü " + ("açık (düşük bozulma)" if self._nem_kontrol else "KAPALI (yüksek bozulma)")

    def _ekstra(self):
        return {"nem_kontrol": self._nem_kontrol}


class AcikHangar(Depo):
    TUR = "Açık Hangar"
    KABUL = ("Buğday", "Mısır", "Pamuk")
    ISLETME_MALIYETI = 0.001

    def bozulma_carpani(self, parti, dis_sicaklik, yagis_mm):
        c = 1.4
        if dis_sicaklik > 25:
            c += 0.4
        c += 0.02 * yagis_mm  # yağış hangarı etkiler
        return c

    def ozellik_ozeti(self):
        return "ucuz; dış sıcaklık ve yağıştan etkilenir"


class KuruAmbar(Depo):
    TUR = "Kuru Ambar"
    KABUL = ("Pamuk", "Ayçiçeği", "Buğday")
    ISLETME_MALIYETI = 0.003

    def bozulma_carpani(self, parti, dis_sicaklik, yagis_mm):
        return 0.9 + (0.2 if dis_sicaklik > 30 else 0.0)

    def ozellik_ozeti(self):
        return "kapalı, kuru; çok sıcak havada hafif etkilenir"


DEPO_TURLERI = {c.TUR: c for c in (SogukHavaDeposu, SiloDeposu, AcikHangar, KuruAmbar)}


def depo_olustur(d):
    sinif = DEPO_TURLERI[d["tur"]]
    kw = {"depo_id": d["id"]}
    if sinif is SogukHavaDeposu:
        depo = sinif(d["ad"], d["kapasite"], d.get("sicaklik", 4.0), **kw)
    elif sinif is SiloDeposu:
        depo = sinif(d["ad"], d["kapasite"], d.get("nem_kontrol", True), **kw)
    else:
        depo = sinif(d["ad"], d["kapasite"], **kw)
    depo._partiler = [StokPartisi.sozlukten_olustur(p) for p in d.get("partiler", [])]
    return depo
