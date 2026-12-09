"""RAPORLAR: hasat, depo, stok ve satış raporlarını metin olarak üretir."""
from exceptions import DosyaHatasi
from utils import cubuk, para


def hasat_raporu(hasat):
    s = ["HASAT RAPORU", "-" * 72]
    if not hasat.kayitlar:
        return "\n".join(s + ["Henüz hasat yapılmadı."])
    s.extend(str(k) for k in hasat.kayitlar)
    s.append("-" * 72)
    s.append("Ürün bazında verim analizi:")
    for urun, a in hasat.verim_analizi().items():
        s.append(f"  {urun:<9}: {a['adet']} hasat | {a['alan']:.0f} da | net {a['net']:,.0f} kg | "
                 f"verim {a['verim']:,.0f} kg/da | fire %{a['fire_orani'] * 100:.1f} | maliyet {para(a['maliyet'])}")
    s.append(f"Toplam hasat maliyeti: {para(hasat.toplam_maliyet())}")
    return "\n".join(s)


def depo_raporu(stok):
    s = ["DEPO DURUM RAPORU", "-" * 72]
    for d in stok.depolar:
        s.append(f"{d.id} {d.ad:<16} {cubuk(d.doluluk_orani, 1, 30)} %{d.doluluk_orani * 100:5.1f}  "
                 f"({d.doluluk_kg:,.0f}/{d.kapasite_kg:,.0f} kg)")
    s.append("-" * 72)
    s.append("Ürün bazında stok:")
    ozet = stok.stok_ozeti()
    if not ozet:
        s.append("  (stok yok)")
    for urun, kg in ozet.items():
        s.append(f"  {urun:<9}: {kg:>12,.0f} kg")
    return "\n".join(s)


def satis_raporu(satis):
    s = ["SATIŞ RAPORU", "-" * 72]
    if not satis.kayitlar:
        return "\n".join(s + ["Henüz satış yapılmadı."])
    s.extend(str(k) for k in satis.kayitlar)
    s.append("-" * 72)
    s.append(f"Toplam gelir: {para(satis.toplam_gelir())} | Brüt kâr (parti maliyetine göre): {para(satis.toplam_kar())}")
    return "\n".join(s)


def mali_ozet(sistem):
    stok_degeri = sistem.stok.stok_degeri(sistem.fiyatlar)
    s = ["MALİ ÖZET", "-" * 72,
         f"Kasa bakiyesi        : {para(sistem.bakiye)}",
         f"Hasat maliyeti       : {para(sistem.hasat.toplam_maliyet())}",
         f"Depo işletme gideri  : {para(sistem.depo_gideri)}",
         f"Bozulma (fire) kaybı : {sistem.bozulan_toplam_kg:,.0f} kg",
         f"Satış geliri         : {para(sistem.satis.toplam_gelir())}",
         f"Eldeki stok değeri   : {para(stok_degeri)}"]
    return "\n".join(s)


def genel_rapor(sistem):
    parcalar = [hasat_raporu(sistem.hasat), depo_raporu(sistem.stok), satis_raporu(sistem.satis), mali_ozet(sistem)]
    return ("\n\n").join(parcalar)


def dosyaya_yaz(metin, yol):
    try:
        with open(yol, "w", encoding="utf-8") as f:
            f.write(metin)
    except OSError as e:
        raise DosyaHatasi(f"Rapor yazılamadı: {e}")
