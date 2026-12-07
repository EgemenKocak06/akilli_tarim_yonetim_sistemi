import tempfile
from pathlib import Path
from .base import FieldStatus
from .exceptions import FieldError
from .implementations import FieldService, GrainField, OrchardField, VegetableField
from .json_repository import JsonFieldRepository

# Demoda kullanılacak örnek parselleri üretir
def build_fields():
    return [
        GrainField("F1", "Kuzey Tarla", 40, "Killi", "Buğday", 350),
        VegetableField("F2", "Sera Yanı", 8, "Kumlu", 3, 2500),
        OrchardField("F3", "Elma Bahçesi", 20, "Tınlı", 400, 45),
    ]


# Bölüm başlığı yazdırır
def print_title(text):
    print(f"\n=== {text} ===")


# Verilen işlemi dener ve beklenen hatayı yazdırır
def attempt(label, action, *args):
    try:
        action(*args)
    except FieldError as error:
        print(f"{label}: {type(error).__name__} - {error}")
# İş kurallarını ve raporları gösterir
def run_rules_demo(service, fields):
    print_title("İş kuralları")
    attempt("Ekili parseli silme", service.remove_field, "F3")
    service.resize_field("F1", 45)
    print("Boş parselin yeni alanı:", fields[0].area_decare)
    attempt("Ekili parselin alanını değiştirme", service.resize_field, "F3", 30)
    print_title("Raporlar")
    print("Durum özeti:", service.status_summary())
    print("Toprak türüne göre alan:", service.area_report_by_soil_type())
    print("Ürün raporu:", service.crop_report())
    print("En büyük iki parsel:", [field.name for field in service.list_largest_fields(2)])
# Parsellerin JSON dosyasına kaydedilip geri yüklendiğini gösterir
def run_persistence_demo():
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "fields.json"
        service = FieldService(JsonFieldRepository(path))
        for field in build_fields():
            service.add_field(field)
        service.plant_crop("F1", "Buğday")
        service.update_status("F1", FieldStatus.GROWING)
        print_title("JSON kaydı")
        print("Dosya oluştu:", path.exists())
        reloaded = JsonFieldRepository(path)
        print("Yeniden yüklenen parsel sayısı:", len(reloaded))
        print("F1 durumu:", reloaded.find_by_id("F1").status.value, reloaded.find_by_id("F1").crop_name)

# Parsel modülünün demo senaryosunu çalıştırır
def run_demo():
    fields = build_fields()
    service = FieldService.from_fields(fields)
    print_title("Parseller (aynı metot, farklı sonuç)")
    for field in fields:
        print(field.describe(), "->", field.estimate_yield_kg(), "kg")
    print_title("Ürün ekme")
    service.plant_crop("F1", "Buğday")
    service.plant_crop("F3", "Elma")
    print("Toplam ekili alan:", service.total_planted_area(), "dekar")
    print("Tahmini toplam verim:", service.total_estimated_yield_kg(), "kg")
    print_title("Durum ilerletme")
    service.update_status("F1", FieldStatus.GROWING)
    service.update_status("F1", FieldStatus.HARVEST_READY)
    print("Hasada hazır:", [field.name for field in service.list_harvest_ready()])
    print_title("Hasattan sonra parsel boşalır")
    service.update_status("F1", FieldStatus.EMPTY)
    print(fields[0].status.value, fields[0].crop_name)
    print_title("Hata yönetimi (program çökmez)")
    attempt("Boş parseli büyütme", service.update_status, "F2", FieldStatus.GROWING)
    attempt("Olmayan parsele ekim", service.plant_crop, "YOK", "Arpa")
    attempt("Negatif alanlı parsel", GrainField, "F9", "x", -3, "kum", "Arpa", 100)
    attempt("Aynı kimlikle parsel", service.add_field, GrainField("F1", "y", 5, "kum", "Arpa", 100))
    run_rules_demo(service, fields)
    run_persistence_demo()


if __name__ == "__main__":
    run_demo()