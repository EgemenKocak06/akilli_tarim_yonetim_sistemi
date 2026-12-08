"""SİSTEM (Facade): hasat, depo, stok ve satış parçalarını tek bir noktadan yönetir."""
from crops import urun_adlari, urun_olustur
from exceptions import DurumHatasi, GecersizDegerHatasi, KayitBulunamadiHatasi
from interfaces import Kaydedilebilir
from hasat_depo.depo import AcikHangar, KuruAmbar, SiloDeposu, SogukHavaDeposu
from hasat_depo.ekip import EkipYoneticisi, HasatEkibi, Isci
from hasat_depo.hasat import HasatYoneticisi
from hasat_depo.hatalar import KapasiteAsimiHatasi
from hasat_depo.makine import BicerDover, DomatesHasatMakinesi, MakineParki, PamukToplamaMakinesi
from hasat_depo.parti import StokPartisi
from hasat_depo.satis import FabrikaMusteri, HalMusteri, SatisYoneticisi, ToptanciMusteri
from hasat_depo.stok import StokYoneticisi


class HasatDepoSistemi(Kaydedilebilir):
    def __init__(self, ortam, bakiye=150000.0):
        self._ortam = ortam
        self._makine_parki = MakineParki()
        self._ekipler = EkipYoneticisi()
        self._hasat = HasatYoneticisi(self._makine_parki, self._ekipler)
        self._stok = StokYoneticisi()
        self._satis = SatisYoneticisi()
        self._bakiye = float(bakiye)
        self._depo_gideri = 0.0
        self._bozulan_kg = 0.0
        self._fiyatlar = {ad: urun_olustur(ad).fiyat_kg for ad in urun_adlari()}

    # --- erişim (kapsülleme) ---
    @property
    def ortam(self):
        return self._ortam

    @property
    def hasat(self):
        return self._hasat

    @property
    def stok(self):
        return self._stok

    @property
    def satis(self):
        return self._satis

    @property
    def makine_parki(self):
        return self._makine_parki

    @property
    def ekipler(self):
        return self._ekipler

    @property
    def bakiye(self):
        return round(self._bakiye, 2)

    @property
    def depo_gideri(self):
        return round(self._depo_gideri, 2)

    @property
    def bozulan_toplam_kg(self):
        return round(self._bozulan_kg, 1)

    @property
    def fiyatlar(self):
        return dict(self._fiyatlar)

    def fiyat_guncelle(self, urun_ad, fiyat):
        if urun_ad not in self._fiyatlar:
            raise KayitBulunamadiHatasi("Ürün", urun_ad)
        if fiyat <= 0:
            raise GecersizDegerHatasi("Fiyat pozitif olmalı.")
        self._fiyatlar[urun_ad] = float(fiyat)

    def tarla_bul(self, tarla_id):
        try:
            return self._ortam.tarlalar[tarla_id]
        except KeyError:
            raise KayitBulunamadiHatasi("Tarla", tarla_id)

    # --- varsayılan donanım ---
    def varsayilan_kurulum(self):
        self._makine_parki.ekle(BicerDover("Claas Biçerdöver"))
        self._makine_parki.ekle(DomatesHasatMakinesi("Domates Hasat 1"))
        self._makine_parki.ekle(PamukToplamaMakinesi("Pamuk Toplama 1"))
        ekip = HasatEkibi("Mevsimlik Ekip")
        for i, (ad, yil) in enumerate([("Ali", 6), ("Veli", 3), ("Ayşe", 8), ("Fatma", 1),
                                       ("Hasan", 4), ("Zeynep", 2), ("Mehmet", 5), ("Elif", 0)]):
            ekip.isci_ekle(Isci(ad, 900 + 20 * yil, yil))
        self._ekipler.ekle(ekip)
        self._stok.depo_ekle(SogukHavaDeposu("Soğuk Hava 1", 800_000, 10.0))
        self._stok.depo_ekle(SiloDeposu("Hububat Silosu", 600_000))
        self._stok.depo_ekle(AcikHangar("Hangar A", 300_000))
        self._stok.depo_ekle(KuruAmbar("Kuru Ambar", 150_000))
        self._satis.musteri_ekle(ToptanciMusteri("Kayseri Toptan"))
        self._satis.musteri_ekle(HalMusteri("Yozgat Hali"))
        self._satis.musteri_ekle(FabrikaMusteri("Anadolu Yağ Fabrikası"))

    # --- iş akışları ---
    def hasat_plani_olustur(self, tarla_id, tarih=None):
        return self._hasat.plan_olustur(self.tarla_bul(tarla_id), self._ortam.hava, self._ortam.tarih, tarih)

    def hasat_et(self, tarla_id, zorla=False):
        """Hasat -> maliyet düş -> parti oluştur -> uygun depoya yerleştir."""
        tarla = self.tarla_bul(tarla_id)
        if tarla.bos_mu:
            raise DurumHatasi("Tarlada ekili ürün yok.")
        urun_ad = tarla.urun.ad
        tahmin = tarla.urun.verim_tahmini(tarla.alan, tarla.saglik)
        if self._stok.bos_kapasite(urun_ad) < tahmin:
            raise KapasiteAsimiHatasi(
                f"{urun_ad} için depo kapasitesi yetersiz (boş {self._stok.bos_kapasite(urun_ad):,.0f} kg, "
                f"beklenen ~{tahmin:,.0f} kg). Depo ekleyin veya stok satın.")
        tarih = self._ortam.tarih
        kayit = self._hasat.hasat_yap(tarla, tarih, self._ortam.hava.gun_verisi(tarih), zorla)
        self._bakiye -= kayit.maliyet
        parti = StokPartisi(kayit.urun_ad, kayit.net_kg, kayit.kalite, tarih, tarla.id,
                            kayit.maliyet / kayit.net_kg if kayit.net_kg else 0.0)
        return kayit, self._stok.yerlestir(parti)

    def satis_yap(self, musteri_id, urun_ad, kg):
        musteri = self._satis.musteri_bul(musteri_id)
        kayit = self._satis.satis_yap(musteri, urun_ad, kg, self._ortam.tarih, self._stok,
                                      self._fiyatlar.get(urun_ad, 0.0))
        self._bakiye += kayit.gelir
        return kayit

    def gun_ilerlet(self, gun=1):
        olaylar = []
        for _ in range(gun):
            hava = self._ortam.gun_ilerlet()
            kayip, maliyet, _ = self._stok.gun_ilerlet(hava.sicaklik, hava.yagis_mm)
            self._depo_gideri += maliyet
            self._bakiye -= maliyet
            self._bozulan_kg += kayip
            for p in self._hasat.bugunku_planlar(self._ortam.tarih):
                olaylar.append(f"{self._ortam.tarih}: hasat planı zamanı geldi -> {p.plan_id} ({p.tarla_id})")
        return olaylar

    def uyarilar(self):
        tarih = self._ortam.tarih
        liste = self._stok.raf_omru_uyarilari(tarih)
        for t in self._ortam.tarlalar.values():
            if not t.bos_mu and t.urun.hasat_hazir_mi(t.bitki_yasi(tarih)):
                liste.append(f"BİLGİ: {t.ad} ({t.urun.ad}) hasada hazır.")
        for m in self._makine_parki.bakim_bekleyenler():
            liste.append(f"UYARI: {m.ad} bakım bekliyor ({m.calisma_gunu} gün çalıştı).")
        return liste

    # --- kayıt ---
    def sozluge_cevir(self):
        return {"bakiye": self._bakiye, "depo_gideri": self._depo_gideri, "bozulan": self._bozulan_kg,
                "fiyatlar": self._fiyatlar, "makineler": self._makine_parki.sozluge_cevir(),
                "ekipler": self._ekipler.sozluge_cevir(), "hasat": self._hasat.sozluge_cevir(),
                "stok": self._stok.sozluge_cevir(), "satis": self._satis.sozluge_cevir()}

    def yukle(self, d):
        self._bakiye = d["bakiye"]
        self._depo_gideri = d["depo_gideri"]
        self._bozulan_kg = d["bozulan"]
        self._fiyatlar = d["fiyatlar"]
        self._makine_parki = MakineParki.sozlukten_olustur(d["makineler"])
        self._ekipler = EkipYoneticisi.sozlukten_olustur(d["ekipler"])
        self._hasat = HasatYoneticisi(self._makine_parki, self._ekipler)
        self._hasat.yukle(d["hasat"])
        self._stok.yukle(d["stok"])
        self._satis.yukle(d["satis"])
