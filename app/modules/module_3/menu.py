"""MENÜ: konsol arayüzü. İş mantığı yok; sadece girdi alır ve sistemi çağırır."""
from crops import urun_adlari
from exceptions import TarimHatasi
from hasat_depo import kayit, raporlar
from hasat_depo.depo import AcikHangar, KuruAmbar, SiloDeposu, SogukHavaDeposu
from hasat_depo.ekip import Isci
from utils import (alt_baslik, baslik, bekle, girdi_float, girdi_int, girdi_secim, girdi_str,
                   onay, para, tablo_yaz)

DOSYA = "hasat_depo_kayit.json"


class HasatDepoMenusu:
    def __init__(self, sistem):
        self._s = sistem

    def calistir(self):
        islemler = {"1": self.hasat_menusu, "2": self.depo_menusu, "3": self.stok_menusu,
                    "4": self.satis_menusu, "5": self.makine_ekip_menusu, "6": self.zaman_ilerlet,
                    "7": self.rapor_menusu, "8": self.dosya_menusu}
        while True:
            baslik(f"HASAT & DEPO MODÜLÜ | {self._s.ortam.tarih} | Kasa: {para(self._s.bakiye)}")
            print(" 1) Hasat   2) Depo   3) Stok   4) Satış\n 5) Makine & Ekip   6) Zamanı ilerlet\n"
                  " 7) Raporlar   8) Kaydet / Yükle   0) Çıkış")
            sec = input("\nSeçim: ").strip()
            if sec == "0":
                print("Güle güle!")
                return
            islem = islemler.get(sec)
            if islem is None:
                print("  ! Geçersiz seçim.")
                continue
            try:
                islem()
            except TarimHatasi as e:
                print(f"\n  ✗ Hata: {e}")
                bekle()

    # ---------- yardımcılar ----------
    def _tarla_sec(self):
        tarlalar = list(self._s.ortam.tarlalar.values())
        i = girdi_secim("Tarla: ", [str(t) for t in tarlalar])
        return None if i is None else tarlalar[i]

    def _depo_sec(self):
        depolar = self._s.stok.depolar
        i = girdi_secim("Depo: ", [str(d) for d in depolar])
        return None if i is None else depolar[i]

    # ---------- hasat ----------
    def hasat_menusu(self):
        print("\n1) Hasat planı oluştur  2) Hasat yap  3) Planlar  4) Hasat kayıtları  5) Hasada hazır tarlalar")
        sec = input("Seçim: ").strip()
        tarih = self._s.ortam.tarih
        if sec == "1":
            t = self._tarla_sec()
            if t:
                plan = self._s.hasat_plani_olustur(t.id)
                print(f"\n  ✓ Plan oluşturuldu: {plan}\n  Gerekçe: {plan.aciklama}")
        elif sec == "2":
            t = self._tarla_sec()
            if t:
                zorla = False
                if not t.bos_mu and not t.urun.hasat_hazir_mi(t.bitki_yasi(tarih)):
                    print(f"  ! Ürün henüz olgunlaşmadı (yaş {t.bitki_yasi(tarih)}/{t.urun.buyume_gun}).")
                    zorla = onay("  Yine de erken hasat edilsin mi (verim ve kalite düşer)?")
                    if not zorla:
                        return
                k, yerlesim = self._s.hasat_et(t.id, zorla)
                print(f"\n  ✓ Hasat tamamlandı:\n  {k}")
                for depo_id, kg in yerlesim:
                    print(f"    -> {self._s.stok.depo_bul(depo_id).ad}: {kg:,.0f} kg yerleştirildi")
        elif sec == "3":
            alt_baslik("Hasat planları")
            for p in self._s.hasat.planlar:
                print(" ", p)
            if not self._s.hasat.planlar:
                print("  (plan yok)")
        elif sec == "4":
            print(raporlar.hasat_raporu(self._s.hasat))
        elif sec == "5":
            for t in self._s.ortam.tarlalar.values():
                if not t.bos_mu and t.urun.hasat_hazir_mi(t.bitki_yasi(tarih)):
                    print(f"  ✓ {t}  (yaş {t.bitki_yasi(tarih)} gün)")
        bekle()

    # ---------- depo ----------
    def depo_menusu(self):
        print("\n1) Depo listesi  2) Depo detayı  3) Yeni depo  4) Depo sil  5) Soğuk depo sıcaklığı")
        sec = input("Seçim: ").strip()
        if sec == "1":
            for d in self._s.stok.depolar:
                print(" ", d)
        elif sec == "2":
            d = self._depo_sec()
            if d:
                print(d.rapor_uret())
        elif sec == "3":
            self._depo_ekle()
        elif sec == "4":
            d = self._depo_sec()
            if d and onay(f"{d.ad} silinsin mi?"):
                self._s.stok.depo_sil(d.id)
                print("  ✓ Silindi.")
        elif sec == "5":
            soguklar = [d for d in self._s.stok.depolar if isinstance(d, SogukHavaDeposu)]
            i = girdi_secim("Depo: ", [str(d) for d in soguklar])
            if i is not None:
                soguklar[i].hedef_sicaklik = girdi_float("Yeni sıcaklık (°C): ")
                print("  ✓ Güncellendi.")
        bekle()

    def _depo_ekle(self):
        turler = ["Soğuk Hava Deposu", "Silo", "Açık Hangar", "Kuru Ambar"]
        i = girdi_secim("Depo türü: ", turler)
        if i is None:
            return
        ad = girdi_str("Depo adı: ")
        kap = girdi_float("Kapasite (kg): ", 1000)
        depo = [SogukHavaDeposu, SiloDeposu, AcikHangar, KuruAmbar][i](ad, kap)
        self._s.stok.depo_ekle(depo)
        print(f"  ✓ {depo.id} eklendi.")

    # ---------- stok ----------
    def stok_menusu(self):
        print("\n1) Stok özeti  2) Tüm partiler  3) Raf ömrü uyarıları")
        sec = input("Seçim: ").strip()
        if sec == "1":
            print(raporlar.depo_raporu(self._s.stok))
            print(f"\n  Stok değeri: {para(self._s.stok.stok_degeri(self._s.fiyatlar))}")
        elif sec == "2":
            for p in self._s.stok.tum_partiler():
                print(" ", p, f"| kalan raf ömrü {p.kalan_gun(self._s.ortam.tarih)} gün")
        elif sec == "3":
            for u in self._s.uyarilar() or ["Uyarı yok."]:
                print(" ", u)
        bekle()

    # ---------- satış ----------
    def satis_menusu(self):
        print("\n1) Satış yap  2) Müşteriler  3) Satış geçmişi  4) Ürün fiyatı güncelle")
        sec = input("Seçim: ").strip()
        if sec == "1":
            musteriler = self._s.satis.musteriler
            i = girdi_secim("Müşteri: ", [str(m) for m in musteriler])
            if i is None:
                return
            ozet = self._s.stok.stok_ozeti()
            urunler = list(ozet)
            j = girdi_secim("Ürün: ", [f"{u} ({ozet[u]:,.0f} kg stokta)" for u in urunler])
            if j is None:
                return
            kg = girdi_float("Miktar (kg): ", 1)
            k = self._s.satis_yap(musteriler[i].id, urunler[j], kg)
            print(f"\n  ✓ {k}")
            for no, miktar, kalite in k.detay:
                print(f"    - {no}: {miktar:,.0f} kg ({kalite})")
        elif sec == "2":
            for m in self._s.satis.musteriler:
                print(" ", m)
        elif sec == "3":
            print(raporlar.satis_raporu(self._s.satis))
        elif sec == "4":
            u = urun_adlari()
            i = girdi_secim("Ürün: ", [f"{x} (şu an {self._s.fiyatlar[x]:.2f} TL/kg)" for x in u])
            if i is not None:
                self._s.fiyat_guncelle(u[i], girdi_float("Yeni fiyat (TL/kg): ", 0.01))
                print("  ✓ Fiyat güncellendi.")
        bekle()

    # ---------- makine & ekip ----------
    def makine_ekip_menusu(self):
        print("\n1) Makineler  2) Bakım yap  3) Ekipler  4) Ekibe işçi ekle")
        sec = input("Seçim: ").strip()
        if sec == "1":
            for m in self._s.makine_parki.makineler:
                print(" ", m)
        elif sec == "2":
            liste = self._s.makine_parki.makineler
            i = girdi_secim("Makine: ", [str(m) for m in liste])
            if i is not None:
                liste[i].bakim_yap()
                print("  ✓ Bakım yapıldı.")
        elif sec == "3":
            for e in self._s.ekipler.ekipler:
                print(" ", e)
                for isci in e.isciler:
                    print(f"     - {isci.ad} ({isci.gunluk_ucret:,.0f} TL/gün, verim {isci.verim:.2f})")
        elif sec == "4":
            ekipler = self._s.ekipler.ekipler
            i = girdi_secim("Ekip: ", [str(e) for e in ekipler])
            if i is not None:
                ekipler[i].isci_ekle(Isci(girdi_str("İşçi adı: "), girdi_float("Günlük ücret: ", 100),
                                          girdi_int("Tecrübe (yıl): ", 0, 50)))
                print("  ✓ İşçi eklendi.")
        bekle()

    # ---------- zaman ----------
    def zaman_ilerlet(self):
        gun = girdi_int("Kaç gün ilerletilsin? ", 1, 365)
        for o in self._s.gun_ilerlet(gun):
            print(" ", o)
        print(f"\n  ✓ Tarih: {self._s.ortam.tarih}")
        for u in self._s.uyarilar():
            print(" ", u)
        bekle()

    # ---------- raporlar ----------
    def rapor_menusu(self):
        print("\n1) Hasat  2) Depo  3) Satış  4) Mali özet  5) Genel rapor (dosyaya yaz)")
        sec = input("Seçim: ").strip()
        if sec == "1":
            print(raporlar.hasat_raporu(self._s.hasat))
        elif sec == "2":
            print(raporlar.depo_raporu(self._s.stok))
        elif sec == "3":
            print(raporlar.satis_raporu(self._s.satis))
        elif sec == "4":
            print(raporlar.mali_ozet(self._s))
        elif sec == "5":
            raporlar.dosyaya_yaz(raporlar.genel_rapor(self._s), "hasat_depo_rapor.txt")
            print("  ✓ hasat_depo_rapor.txt yazıldı.")
        bekle()

    # ---------- dosya ----------
    def dosya_menusu(self):
        print("\n1) Kaydet (JSON)  2) Yükle  3) Hasat kayıtlarını CSV'ye aktar")
        sec = input("Seçim: ").strip()
        if sec == "1":
            kayit.kaydet(self._s, DOSYA)
            print(f"  ✓ {DOSYA} kaydedildi.")
        elif sec == "2":
            self._s = kayit.yukle(DOSYA)
            print("  ✓ Yüklendi.")
        elif sec == "3":
            kayit.hasat_csv_yaz(self._s, "hasat_kayitlari.csv")
            print("  ✓ hasat_kayitlari.csv yazıldı.")
        bekle()
