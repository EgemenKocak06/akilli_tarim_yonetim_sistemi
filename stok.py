"""STOK: depolar arası yerleştirme, FIFO çıkış, bozulma takibi ve raf ömrü uyarıları."""
from exceptions import KayitBulunamadiHatasi
from hasat_depo.depo import depo_olustur
from hasat_depo.hatalar import DepoHatasi, KapasiteAsimiHatasi, StokYetersizHatasi


class StokYoneticisi:
    def __init__(self):
        self._depolar = []

    @property
    def depolar(self):
        return list(self._depolar)

    def depo_ekle(self, depo):
        self._depolar.append(depo)

    def depo_bul(self, depo_id):
        for d in self._depolar:
            if d.id == depo_id:
                return d
        raise KayitBulunamadiHatasi("Depo", depo_id)

    def depo_sil(self, depo_id):
        depo = self.depo_bul(depo_id)
        if depo.doluluk_kg > 0:
            raise DepoHatasi("İçinde ürün olan depo silinemez.")
        self._depolar.remove(depo)

    # --- yerleştirme ---
    def bos_kapasite(self, urun_ad):
        return round(sum(d.bos_kg for d in self._depolar if d.kabul_eder_mi(urun_ad)), 2)

    def aday_depolar(self, parti):
        """Ürünü kabul eden ve yeri olan depolar. Sıralama: önce ÖZELLEŞMİŞ depo (az ürün kabul eden),
        eşitlikte daha iyi koruyan depo. Böylece çok amaçlı soğuk hava deposu domates için boş kalır."""
        adaylar = [d for d in self._depolar if d.kabul_eder_mi(parti.urun_ad) and d.bos_kg > 0]
        return sorted(adaylar, key=lambda d: (len(d.KABUL), d.bozulma_carpani(parti, 15.0, 0.0), -d.bos_kg))

    def yerlestir(self, parti):
        """Gerekirse partiyi bölüp birden fazla depoya dağıtır -> [(depo_id, kg), ...]"""
        if self.bos_kapasite(parti.urun_ad) < parti.kg:
            raise KapasiteAsimiHatasi(
                f"{parti.urun_ad} için toplam boş kapasite {self.bos_kapasite(parti.urun_ad):,.0f} kg, "
                f"gelen {parti.kg:,.0f} kg.")
        yerlesim, kalan = [], parti
        for depo in self.aday_depolar(parti):
            if depo.bos_kg >= kalan.kg:
                yerlesim.append((depo.id, kalan.kg))
                depo.kabul_et(kalan)
                break
            pay = int(depo.bos_kg)
            if pay <= 0:
                continue
            depo.kabul_et(kalan.bol(pay))
            yerlesim.append((depo.id, pay))
        return yerlesim

    # --- sorgular ---
    def tum_partiler(self):
        return [p for d in self._depolar for p in d.partiler]

    def toplam_stok(self, urun_ad=None):
        return round(sum(p.kg for p in self.tum_partiler() if urun_ad is None or p.urun_ad == urun_ad), 2)

    def stok_ozeti(self):
        ozet = {}
        for p in self.tum_partiler():
            ozet[p.urun_ad] = ozet.get(p.urun_ad, 0.0) + p.kg
        return {k: round(v, 2) for k, v in ozet.items()}

    def stok_degeri(self, fiyatlar):
        return round(sum(p.kg * fiyatlar.get(p.urun_ad, 0) * p.kalite.fiyat_carpani for p in self.tum_partiler()), 2)

    # --- FIFO çıkış ---
    def fifo_cikar(self, urun_ad, kg, izinli_kaliteler=None):
        """En eski partiden başlayarak çıkarır -> [(parti, çıkan_kg), ...]"""
        uygun = [p for d in self._depolar for p in d.partiler
                 if p.urun_ad == urun_ad and (izinli_kaliteler is None or p.kalite in izinli_kaliteler)]
        uygun.sort(key=lambda p: p.giris_tarihi)
        if sum(p.kg for p in uygun) < kg:
            raise StokYetersizHatasi(f"Uygun {urun_ad} stoku {sum(p.kg for p in uygun):,.0f} kg, istenen {kg:,.0f} kg.")
        cikanlar, kalan = [], kg
        for p in uygun:
            if kalan <= 0:
                break
            al = min(p.kg, kalan)
            cikanlar.append((p.no, p.kalite, al, p.birim_maliyet))
            p.cikar(al)
            kalan -= al
        for d in self._depolar:
            d.temizle()
        return cikanlar

    # --- günlük işlemler ---
    def gun_ilerlet(self, dis_sicaklik, yagis_mm):
        kayip, maliyet, urunler = 0.0, 0.0, {}
        for d in self._depolar:
            k, m, u = d.gun_ilerlet(dis_sicaklik, yagis_mm)
            kayip += k
            maliyet += m
            for ad, v in u.items():
                urunler[ad] = urunler.get(ad, 0.0) + v
        return kayip, maliyet, urunler

    def raf_omru_uyarilari(self, tarih, esik_gun=7):
        uyarilar = []
        for d in self._depolar:
            for p in d.partiler:
                kalan = p.kalan_gun(tarih)
                if kalan <= 0:
                    uyarilar.append(f"KRİTİK: {p.no} ({p.urun_ad}, {p.kg:,.0f} kg) raf ömrü doldu! [{d.ad}]")
                elif kalan <= esik_gun:
                    uyarilar.append(f"UYARI: {p.no} ({p.urun_ad}, {p.kg:,.0f} kg) {kalan} gün içinde bozulacak. [{d.ad}]")
            if d.doluluk_orani >= 0.9:
                uyarilar.append(f"BİLGİ: {d.ad} %{d.doluluk_orani * 100:.0f} dolu.")
        return uyarilar

    def sozluge_cevir(self):
        return {"depolar": [d.sozluge_cevir() for d in self._depolar]}

    def yukle(self, d):
        self._depolar = [depo_olustur(x) for x in d.get("depolar", [])]
