"""HASAT: plan oluşturma, hasat uygulama, kayıt tutma ve verim analizi."""
import datetime
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from exceptions import DurumHatasi, KayitBulunamadiHatasi
from hasat_depo.hatalar import HasatHatasi
from hasat_depo.kalite import KaliteDegerlendirici, KaliteSinifi


class HasatDurumu(Enum):
    PLANLI = "Planlı"
    TAMAM = "Tamamlandı"
    IPTAL = "İptal"


@dataclass
class HasatPlani:
    plan_id: str
    tarla_id: str
    tarih: datetime.date
    yontem: str
    sure_gun: int
    tahmini_maliyet: float
    aciklama: str
    durum: HasatDurumu = HasatDurumu.PLANLI

    def sozluge_cevir(self):
        return {"plan_id": self.plan_id, "tarla_id": self.tarla_id, "tarih": self.tarih.isoformat(),
                "yontem": self.yontem, "sure": self.sure_gun, "maliyet": self.tahmini_maliyet,
                "aciklama": self.aciklama, "durum": self.durum.name}

    @classmethod
    def sozlukten_olustur(cls, d):
        return cls(d["plan_id"], d["tarla_id"], datetime.date.fromisoformat(d["tarih"]), d["yontem"],
                   d["sure"], d["maliyet"], d["aciklama"], HasatDurumu[d["durum"]])

    def __str__(self):
        return (f"{self.plan_id} | {self.tarla_id} | {self.tarih} | {self.yontem} | {self.sure_gun} gün "
                f"| ~{self.tahmini_maliyet:,.0f} TL | {self.durum.value}")


@dataclass
class HasatKaydi:
    kayit_id: str
    tarla_id: str
    tarla_ad: str
    urun_ad: str
    tarih: datetime.date
    alan: float
    brut_kg: float
    fire_kg: float
    net_kg: float
    kalite: KaliteSinifi
    kalite_puani: float
    yontem: str
    sure_gun: int
    maliyet: float
    gecikme_gun: int

    @property
    def verim_dekar(self):
        return round(self.net_kg / self.alan, 1)

    @property
    def fire_orani(self):
        return self.fire_kg / self.brut_kg if self.brut_kg else 0.0

    def sozluge_cevir(self):
        d = dict(self.__dict__)
        d["tarih"] = self.tarih.isoformat()
        d["kalite"] = self.kalite.name
        return d

    @classmethod
    def sozlukten_olustur(cls, d):
        d = dict(d)
        d["tarih"] = datetime.date.fromisoformat(d["tarih"])
        d["kalite"] = KaliteSinifi[d["kalite"]]
        return cls(**d)

    def __str__(self):
        return (f"{self.kayit_id} | {self.tarih} | {self.tarla_ad:<14} | {self.urun_ad:<9} | net {self.net_kg:>9,.0f} kg "
                f"| fire %{self.fire_orani * 100:4.1f} | {self.kalite.etiket} | {self.maliyet:>9,.0f} TL")


class HasatYoneticisi:
    """Makine parkı + ekipler + kalite değerlendiriciyi bir araya getirir (kompozisyon)."""
    YAGIS_ESIK = 0.4

    def __init__(self, makine_parki, ekipler, degerlendirici=None):
        self._parki = makine_parki
        self._ekipler = ekipler
        self._deg = degerlendirici or KaliteDegerlendirici()
        self._planlar = []
        self._kayitlar = []
        self._plan_sayac = 0
        self._kayit_sayac = 0

    @property
    def planlar(self):
        return list(self._planlar)

    @property
    def kayitlar(self):
        return list(self._kayitlar)

    # --- yöntem seçimi: önce makine, yoksa ekip ---
    def _yontem_sec(self, urun_ad):
        makine = self._parki.en_iyi(urun_ad)
        if makine:
            return makine, None
        ekip = self._ekipler.en_iyi()
        if ekip:
            return None, ekip
        raise HasatHatasi(f"{urun_ad} için uygun makine veya hasat ekibi bulunamadı.")

    def _sure_maliyet(self, makine, ekip, tarla, yagisli):
        if makine:
            sure = makine.hasat_suresi_gun(tarla.alan, tarla.urun.ad, yagisli)
            return sure, makine.maliyet_hesapla(tarla.alan, sure), makine.hasar_orani, f"Makine: {makine.ad}"
        sure = ekip.hasat_suresi_gun(tarla.alan)
        return sure, ekip.maliyet_hesapla(tarla.alan), ekip.hasar_orani, f"Ekip: {ekip.ad}"

    # --- planlama ---
    def en_uygun_tarih(self, tarla, hava, bugun):
        if tarla.bos_mu:
            raise DurumHatasi("Tarlada ekili ürün yok.")
        kalan = max(0, tarla.urun.buyume_gun - tarla.bitki_yasi(bugun))
        baslangic = bugun + datetime.timedelta(days=kalan)
        if kalan == 0 and hava.gun_verisi(bugun).yagis_mm == 0:
            return bugun, "Ürün hazır ve bugün yağış yok"
        for t in hava.tahmin(bugun, 7):
            if t.tarih >= baslangic and t.yagis_olasiligi < self.YAGIS_ESIK:
                return t.tarih, f"Yağış olasılığı düşük (%{t.yagis_olasiligi * 100:.0f})"
        return baslangic, "Olgunluk tarihine göre (uygun kuru gün bulunamadı)"

    def plan_olustur(self, tarla, hava, bugun, tarih=None):
        if tarla.bos_mu:
            raise DurumHatasi("Boş tarla için hasat planı yapılamaz.")
        if tarih is None:
            tarih, aciklama = self.en_uygun_tarih(tarla, hava, bugun)
        else:
            aciklama = "Kullanıcı seçimi"
        makine, ekip = self._yontem_sec(tarla.urun.ad)
        sure, maliyet, _, yontem = self._sure_maliyet(makine, ekip, tarla, False)
        self._plan_sayac += 1
        plan = HasatPlani(f"HP-{self._plan_sayac:03d}", tarla.id, tarih, yontem, sure, maliyet, aciklama)
        self._planlar.append(plan)
        return plan

    def plan_iptal(self, plan_id):
        for p in self._planlar:
            if p.plan_id == plan_id and p.durum == HasatDurumu.PLANLI:
                p.durum = HasatDurumu.IPTAL
                return
        raise KayitBulunamadiHatasi("Planlı hasat", plan_id)

    def bugunku_planlar(self, tarih):
        return [p for p in self._planlar if p.durum == HasatDurumu.PLANLI and p.tarih <= tarih]

    # --- hasat ---
    def hasat_yap(self, tarla, tarih, hava_kaydi=None, zorla=False):
        if tarla.bos_mu:
            raise DurumHatasi("Tarlada hasat edilecek ürün yok.")
        urun = tarla.urun
        yas = tarla.bitki_yasi(tarih)
        gecikme = max(0, yas - urun.buyume_gun)
        erken = yas < urun.buyume_gun
        yagisli = hava_kaydi is not None and hava_kaydi.yagis_mm > 0
        makine, ekip = self._yontem_sec(urun.ad)
        sure, maliyet, hasar, yontem = self._sure_maliyet(makine, ekip, tarla, yagisli)
        saglik, alan, tarla_ad = tarla.saglik, tarla.alan, tarla.ad
        sonuc = tarla.hasat_et(tarih, zorla=zorla)  # hazır değilse DurumHatasi fırlatır
        fire_orani = min(0.45, hasar + 0.004 * gecikme + (0.03 if yagisli else 0.0))
        fire = round(sonuc.kg * fire_orani, 1)
        rapor = self._deg.degerlendir(saglik, gecikme, hasar, erken, yagisli)
        if makine:
            makine.calistir(sure)
        self._kayit_sayac += 1
        kayit = HasatKaydi(f"H-{self._kayit_sayac:03d}", tarla.id, tarla_ad, sonuc.urun_ad, tarih, alan,
                           sonuc.kg, fire, round(sonuc.kg - fire, 1), rapor.sinif, rapor.puan,
                           yontem, sure, maliyet, gecikme)
        self._kayitlar.append(kayit)
        for p in self._planlar:
            if p.tarla_id == tarla.id and p.durum == HasatDurumu.PLANLI:
                p.durum = HasatDurumu.TAMAM
        return kayit

    # --- analiz ---
    def verim_analizi(self):
        analiz = {}
        for k in self._kayitlar:
            a = analiz.setdefault(k.urun_ad, {"net": 0.0, "brut": 0.0, "fire": 0.0, "alan": 0.0, "maliyet": 0.0, "adet": 0})
            a["net"] += k.net_kg
            a["brut"] += k.brut_kg
            a["fire"] += k.fire_kg
            a["alan"] += k.alan
            a["maliyet"] += k.maliyet
            a["adet"] += 1
        for a in analiz.values():
            a["verim"] = a["net"] / a["alan"] if a["alan"] else 0.0
            a["fire_orani"] = a["fire"] / a["brut"] if a["brut"] else 0.0
        return analiz

    def toplam_maliyet(self):
        return round(sum(k.maliyet for k in self._kayitlar), 2)

    def sozluge_cevir(self):
        return {"planlar": [p.sozluge_cevir() for p in self._planlar],
                "kayitlar": [k.sozluge_cevir() for k in self._kayitlar],
                "plan_sayac": self._plan_sayac, "kayit_sayac": self._kayit_sayac}

    def yukle(self, d):
        self._planlar = [HasatPlani.sozlukten_olustur(x) for x in d.get("planlar", [])]
        self._kayitlar = [HasatKaydi.sozlukten_olustur(x) for x in d.get("kayitlar", [])]
        self._plan_sayac = d.get("plan_sayac", 0)
        self._kayit_sayac = d.get("kayit_sayac", 0)
