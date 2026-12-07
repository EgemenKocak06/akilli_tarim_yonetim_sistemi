"""KAYIT: JSON ile kaydet/yükle ve CSV dışa aktarma (dosya işlemleri)."""
import csv
import datetime
import json

from exceptions import DosyaHatasi
from field import Tarla
from hasat_depo.ortam import DemoOrtam
from hasat_depo.sistem import HasatDepoSistemi


def kaydet(sistem, yol):
    veri = {"tarih": sistem.ortam.tarih.isoformat(),
            "tarlalar": [t.sozluge_cevir() for t in sistem.ortam.tarlalar.values()],
            "sistem": sistem.sozluge_cevir()}
    try:
        with open(yol, "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False, indent=2)
    except OSError as e:
        raise DosyaHatasi(f"Kaydedilemedi: {e}")


def yukle(yol):
    try:
        with open(yol, encoding="utf-8") as f:
            veri = json.load(f)
    except FileNotFoundError:
        raise DosyaHatasi(f"Dosya bulunamadı: {yol}")
    except (OSError, json.JSONDecodeError) as e:
        raise DosyaHatasi(f"Dosya okunamadı: {e}")
    ortam = DemoOrtam(datetime.date.fromisoformat(veri["tarih"]))
    for t in veri["tarlalar"]:
        tarla = Tarla.sozlukten_olustur(t)
        ortam.tarlalar[tarla.id] = tarla
    sistem = HasatDepoSistemi(ortam)
    sistem.yukle(veri["sistem"])
    return sistem


def hasat_csv_yaz(sistem, yol):
    try:
        with open(yol, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["Kayıt", "Tarih", "Tarla", "Ürün", "Alan(da)", "Brüt kg", "Fire kg", "Net kg",
                        "Kalite", "Yöntem", "Maliyet TL"])
            for k in sistem.hasat.kayitlar:
                w.writerow([k.kayit_id, k.tarih, k.tarla_ad, k.urun_ad, k.alan, k.brut_kg, k.fire_kg,
                            k.net_kg, k.kalite.etiket, k.yontem, k.maliyet])
    except OSError as e:
        raise DosyaHatasi(f"CSV yazılamadı: {e}")
