import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from app.modules.module_1 import demo
from app.modules.module_1.base import FieldBase, FieldStatus
from app.modules.module_1.exceptions import DuplicateFieldError,FieldInUseError, FieldNotFoundError, InvalidAreaError, InvalidFieldDataError, InvalidStatusTransitionError
from app.modules.module_1.implementations import FieldService, GrainField, GreenhouseField, OrchardField, VegetableField
from app.modules.module_1.json_repository import JsonFieldRepository
from app.modules.module_1.repository import FieldRepository


# Testlerde ortak örnek parselleri hazırlayan taban sınıf
class FieldTestCase(unittest.TestCase):
    # Her testten önce örnek parseller hazırlanır
    def setUp(self):
        self.grain = GrainField("F1", "Kuzey Tarla", 40, "Killi", "Buğday", 350)
        self.vegetable = VegetableField("F2", "Sera Yanı", 8, "Kumlu", 3, 2500)
        self.orchard = OrchardField("F3", "Elma Bahçesi", 20, "Tınlı", 400, 45)


# Parsel oluşturma ve alan doğrulama testleri
class TestFieldCreation(FieldTestCase):
    # Tahıl parseli doğru alanlarla oluşur
    def test_grain_field_is_created(self):
        self.assertEqual(self.grain.field_id, "F1")
        self.assertEqual(self.grain.area_decare, 40.0)
        self.assertEqual(self.grain.soil_type, "killi")
        self.assertEqual(self.grain.status, FieldStatus.EMPTY)
        self.assertIsNone(self.grain.crop_name)

    # Üç parsel türü de soyut sınıftan türer
    def test_all_types_inherit_from_base(self):
        for field in (self.grain, self.vegetable, self.orchard):
            self.assertIsInstance(field, FieldBase)

    # Soyut sınıftan doğrudan parsel üretilemez
    def test_base_class_cannot_be_created(self):
        with self.assertRaises(TypeError):
            FieldBase("F9", "x", 1, "kum")

    # Sıfır alan reddedilir
    def test_zero_area_is_rejected(self):
        with self.assertRaises(InvalidAreaError):
            GrainField("F4", "x", 0, "kum", "Arpa", 100)

    # Negatif alan reddedilir
    def test_negative_area_is_rejected(self):
        with self.assertRaises(InvalidAreaError):
            self.grain.area_decare = -5

    # Sayı olmayan alan reddedilir
    def test_non_numeric_area_is_rejected(self):
        with self.assertRaises(InvalidAreaError):
            self.grain.area_decare = "çok"

    # Boş ad reddedilir
    def test_empty_name_is_rejected(self):
        with self.assertRaises(InvalidFieldDataError):
            self.grain.name = "   "

    # Geçerli alan güncellenebilir
    def test_valid_area_can_be_updated(self):
        self.grain.area_decare = 55
        self.assertEqual(self.grain.area_decare, 55.0)

    # Parsel kimliği değiştirilemez
    def test_field_id_is_read_only(self):
        with self.assertRaises(AttributeError):
            self.grain.field_id = "X"
        # Boş kimlik reddedilir
    def test_empty_field_id_is_rejected(self):
        with self.assertRaises(InvalidFieldDataError):
            GrainField("", "x", 5, "kum", "Arpa", 100)

    # Metin olmayan kimlik reddedilir
    def test_non_string_field_id_is_rejected(self):
        with self.assertRaises(InvalidFieldDataError):
            GrainField(123, "x", 5, "kum", "Arpa", 100)

    # Mantıksal değer alan olarak kabul edilmez
    def test_boolean_area_is_rejected(self):
        with self.assertRaises(InvalidAreaError):
            GrainField("F4", "x", True, "kum", "Arpa", 100)

    # Ad kenar boşluklarından temizlenir
    def test_name_is_trimmed(self):
        self.grain.name = "  Yeni Ad  "
        self.assertEqual(self.grain.name, "Yeni Ad")

    # Toprak türü küçük harfe çevrilir
    def test_soil_type_is_lowercased(self):
        self.grain.soil_type = "KUMLU"
        self.assertEqual(self.grain.soil_type, "kumlu")

    # Boş toprak türü reddedilir
    def test_empty_soil_type_is_rejected(self):
        with self.assertRaises(InvalidFieldDataError):
            self.grain.soil_type = ""

    # Ürün adı ve durum doğrudan atanamaz
    def test_crop_and_status_are_read_only(self):
        with self.assertRaises(AttributeError):
            self.grain.crop_name = "Arpa"
        with self.assertRaises(AttributeError):
            self.grain.status = FieldStatus.PLANTED

    # Ürün adı ekilirken kenar boşluklarından temizlenir
    def test_crop_name_is_trimmed(self):
        self.grain.plant("  Arpa ")
        self.assertEqual(self.grain.crop_name, "Arpa")

    # Soyut metotları eksik alt sınıf üretilemez
    def test_incomplete_subclass_cannot_be_created(self):
        class Incomplete(FieldBase):
            def describe(self):
                return "eksik"

        with self.assertRaises(TypeError):
            Incomplete("F9", "x", 1, "kum")


# Durum geçişi testleri
class TestStatusTransitions(FieldTestCase):
    # Parsel tam döngüyü sırayla tamamlar
    def test_full_cycle(self):
        self.grain.plant("Buğday")
        self.assertEqual(self.grain.status, FieldStatus.PLANTED)
        self.grain.mark_growing()
        self.grain.mark_harvest_ready()
        self.grain.clear()
        self.assertEqual(self.grain.status, FieldStatus.EMPTY)
        self.assertIsNone(self.grain.crop_name)

    # Boş parsel doğrudan büyümeye geçemez
    def test_empty_cannot_grow(self):
        with self.assertRaises(InvalidStatusTransitionError):
            self.grain.mark_growing()

    # Dolu parsele ikinci kez ürün ekilemez
    def test_cannot_plant_twice(self):
        self.grain.plant("Buğday")
        with self.assertRaises(InvalidStatusTransitionError):
            self.grain.plant("Arpa")

    # Geçersiz ürün adında durum bozulmaz
    def test_invalid_crop_keeps_status(self):
        with self.assertRaises(InvalidFieldDataError):
            self.grain.plant("")
        self.assertEqual(self.grain.status, FieldStatus.EMPTY)

    # Hasada hazır parsel geri dönemez
    def test_cannot_go_backwards(self):
        self.grain.plant("Buğday")
        self.grain.mark_growing()
        self.grain.mark_harvest_ready()
        with self.assertRaises(InvalidStatusTransitionError):
            self.grain.mark_growing()


# Çok biçimlilik testleri
class TestPolymorphism(FieldTestCase):
    # Her tür kendi verim hesabını yapar
    def test_yield_differs_by_type(self):
        self.assertEqual(self.grain.estimate_yield_kg(), 14000.0)
        self.assertEqual(self.vegetable.estimate_yield_kg(), 20000.0)
        self.assertEqual(self.orchard.estimate_yield_kg(), 18000.0)

    # Her tür kendi tanımını verir
    def test_describe_differs_by_type(self):
        self.assertIn("[Tahıl]", self.grain.describe())
        self.assertIn("[Sebze]", self.vegetable.describe())
        self.assertIn("[Bahçe]", self.orchard.describe())


# Alt sınıflara özgü özellik testleri
class TestSubclasses(FieldTestCase):
    # Her tür kendi tür adını döndürür
    def test_field_type_names(self):
        self.assertEqual(self.grain.get_field_type(), "grain")
        self.assertEqual(self.vegetable.get_field_type(), "vegetable")
        self.assertEqual(self.orchard.get_field_type(), "orchard")

    # Negatif dekar verimi reddedilir
    def test_grain_rejects_negative_yield(self):
        with self.assertRaises(InvalidFieldDataError):
            self.grain.yield_per_decare_kg = -1

    # Geçersiz sulama sıklığı reddedilir
    def test_vegetable_rejects_bad_frequency(self):
        with self.assertRaises(InvalidFieldDataError):
            VegetableField("F5", "x", 5, "kum", 0, 100)
        with self.assertRaises(InvalidFieldDataError):
            self.vegetable.irrigation_frequency_days = 2.5

    # Haftalık sulama sayısı doğru hesaplanır
    def test_weekly_watering_count(self):
        self.assertEqual(self.vegetable.weekly_watering_count(), 2.33)

    # Geçersiz ağaç sayısı reddedilir
    def test_orchard_rejects_bad_tree_count(self):
        with self.assertRaises(InvalidFieldDataError):
            OrchardField("F6", "x", 5, "kum", 0, 45)
        with self.assertRaises(InvalidFieldDataError):
            self.orchard.tree_count = True

    # Dekara düşen ağaç sayısı doğru hesaplanır
    def test_trees_per_decare(self):
        self.assertEqual(self.orchard.trees_per_decare(), 20.0)

# Sera parseli testleri
class TestGreenhouseField(FieldTestCase):
    # Sera verimi artış katsayısıyla hesaplanır
    def test_greenhouse_yield_has_boost(self):
        greenhouse = GreenhouseField("F7", "Sera 1", 5, "Tınlı", 22.5, 4000)
        self.assertEqual(greenhouse.estimate_yield_kg(), 30000.0)

    # Negatif sıcaklık kabul edilir
    def test_negative_temperature_is_allowed(self):
        greenhouse = GreenhouseField("F8", "Soğuk Sera", 5, "kum", -3, 1000)
        self.assertEqual(greenhouse.temperature_c, -3.0)

    # Sayı olmayan sıcaklık reddedilir
    def test_non_numeric_temperature_is_rejected(self):
        with self.assertRaises(InvalidFieldDataError):
            GreenhouseField("F9", "x", 5, "kum", "sıcak", 1000)

    # Sera türü adını ve tanımını verir
    def test_greenhouse_type_and_description(self):
        greenhouse = GreenhouseField("F7", "Sera 1", 5, "Tınlı", 22.5, 4000)
        self.assertEqual(greenhouse.get_field_type(), "greenhouse")
        self.assertIn("[Sera]", greenhouse.describe())


# Repository testleri
class TestFieldRepository(FieldTestCase):
    # Her testten önce üç parselli bir depo hazırlanır
    def setUp(self):
        super().setUp()
        self.repo = FieldRepository()
        for field in (self.grain, self.vegetable, self.orchard):
            self.repo.add(field)

    # Eklenen parseller sayılır ve listelenir
    def test_add_and_list(self):
        self.assertEqual(len(self.repo), 3)
        self.assertEqual(len(self.repo.list_all()), 3)

    # Aynı kimlikle ikinci parsel reddedilir
    def test_duplicate_id_is_rejected(self):
        with self.assertRaises(DuplicateFieldError):
            self.repo.add(GrainField("F1", "x", 5, "kum", "Arpa", 100))

    # Parsel olmayan nesne reddedilir
    def test_non_field_is_rejected(self):
        with self.assertRaises(InvalidFieldDataError):
            self.repo.add("F9")

    # Kimliğe göre parsel bulunur
    def test_find_by_id(self):
        self.assertIs(self.repo.find_by_id("F2"), self.vegetable)

    # Olmayan kimlik hata verir
    def test_find_missing_raises(self):
        with self.assertRaises(FieldNotFoundError):
            self.repo.find_by_id("YOK")

    # Silinen parsel depodan çıkar
    def test_remove(self):
        removed = self.repo.remove("F1")
        self.assertIs(removed, self.grain)
        self.assertEqual(len(self.repo), 2)
        with self.assertRaises(FieldNotFoundError):
            self.repo.find_by_id("F1")

    # Olmayan parseli silmek hata verir
    def test_remove_missing_raises(self):
        with self.assertRaises(FieldNotFoundError):
            self.repo.remove("YOK")

    # Duruma göre süzme çalışır
    def test_filter_by_status(self):
        self.grain.plant("Buğday")
        self.assertEqual(self.repo.filter_by_status(FieldStatus.PLANTED), [self.grain])
        self.assertEqual(len(self.repo.filter_by_status(FieldStatus.EMPTY)), 2)

    # Toprak türüne göre süzme büyük küçük harften etkilenmez
    def test_filter_by_soil_type(self):
        self.assertEqual(self.repo.filter_by_soil_type("KILLI"), [self.grain])
        self.assertEqual(self.repo.filter_by_soil_type("kumlu"), [self.vegetable])

    # Boş toprak türü hata verir
    def test_filter_by_empty_soil_type_raises(self):
        with self.assertRaises(InvalidFieldDataError):
            self.repo.filter_by_soil_type("")

    # Ürün adına göre süzme çalışır
    def test_filter_by_crop(self):
        self.orchard.plant("Elma")
        self.assertEqual(self.repo.filter_by_crop("elma"), [self.orchard])
        self.assertEqual(self.repo.filter_by_crop("buğday"), [])
        # Alan aralığına göre süzme çalışır
    def test_filter_by_area_range(self):
        self.assertEqual(self.repo.filter_by_area_range(10, 40), [self.grain, self.orchard])
        self.assertEqual(self.repo.filter_by_area_range(100, 200), [])

    # Ters verilen alan aralığı reddedilir
    def test_area_range_rejects_reversed_limits(self):
        with self.assertRaises(InvalidFieldDataError):
            self.repo.filter_by_area_range(50, 10)

    # Sayı olmayan veya negatif alan sınırı reddedilir
    def test_area_range_rejects_bad_limits(self):
        with self.assertRaises(InvalidFieldDataError):
            self.repo.filter_by_area_range("a", 10)
        with self.assertRaises(InvalidFieldDataError):
            self.repo.filter_by_area_range(-1, 10)

    # Alana göre artan ve azalan sıralama çalışır
    def test_list_sorted_by_area(self):
        self.assertEqual(self.repo.list_sorted_by_area(), [self.vegetable, self.orchard, self.grain])
        self.assertEqual(self.repo.list_sorted_by_area(descending=True), [self.grain, self.orchard, self.vegetable])
        # Dönen liste depoyu etkilemez
    def test_list_all_returns_copy(self):
        listed = self.repo.list_all()
        listed.clear()
        self.assertEqual(len(self.repo), 3)

    # Taban depo save çağrısında bir şey yapmaz
    def test_base_save_does_nothing(self):
        self.assertIsNone(self.repo.save())


# Servis testleri
class TestFieldService(FieldTestCase):
    # Her testten önce üç parselli bir servis hazırlanır
    def setUp(self):
        super().setUp()
        self.service = FieldService.from_fields([self.grain, self.vegetable, self.orchard])

    # Boş servis sınıf metoduyla üretilir
    def test_create_empty(self):
        service = FieldService.create_empty()
        self.assertEqual(service.total_planted_area(), 0)

    # Parsel listesinden servis üretilir
    def test_from_fields(self):
        self.assertEqual(len(self.service.list_by_crop("buğday")), 0)
        self.assertIs(self.service.plant_crop("F1", "Buğday"), self.grain)

    # Geçersiz depo reddedilir
    def test_invalid_repository_is_rejected(self):
        with self.assertRaises(InvalidFieldDataError):
            FieldService("depo")

    # Parsele ürün ekilir
    def test_plant_crop(self):
        self.service.plant_crop("F1", "Buğday")
        self.assertEqual(self.grain.status, FieldStatus.PLANTED)
        self.assertEqual(self.grain.crop_name, "Buğday")

    # Olmayan parsele ürün ekilemez
    def test_plant_unknown_field(self):
        with self.assertRaises(FieldNotFoundError):
            self.service.plant_crop("YOK", "Buğday")

    # Ekilmeden önce toplam ekili alan sıfırdır
    def test_area_ignores_empty_fields(self):
        self.assertEqual(self.service.total_planted_area(), 0)

    # Toplam ekili alan yalnızca ekili parselleri sayar
    def test_total_planted_area(self):
        self.service.plant_crop("F1", "Buğday")
        self.service.plant_crop("F3", "Elma")
        self.assertEqual(self.service.total_planted_area(), 60.0)

    # Toplam tahmini verim yalnızca ekili parselleri sayar
    def test_total_estimated_yield(self):
        self.service.plant_crop("F1", "Buğday")
        self.service.plant_crop("F3", "Elma")
        self.assertEqual(self.service.total_estimated_yield_kg(), 32000.0)

    # Durum güncellemeleri döngüyü tamamlar
    def test_update_status_cycle(self):
        self.service.plant_crop("F1", "Buğday")
        self.service.update_status("F1", FieldStatus.GROWING)
        self.service.update_status("F1", FieldStatus.HARVEST_READY)
        self.assertEqual(self.service.list_harvest_ready(), [self.grain])
        self.service.update_status("F1", FieldStatus.EMPTY)
        self.assertEqual(self.grain.status, FieldStatus.EMPTY)
        self.assertIsNone(self.grain.crop_name)

    # Ekili duruma update_status ile geçilemez
    def test_update_status_rejects_planted(self):
        with self.assertRaises(InvalidFieldDataError):
            self.service.update_status("F1", FieldStatus.PLANTED)

    # Durum enum değilse reddedilir
    def test_update_status_rejects_non_enum(self):
        with self.assertRaises(InvalidFieldDataError):
            self.service.update_status("F1", "growing")

    # Geçersiz geçiş hata verir
    def test_update_status_invalid_transition(self):
        with self.assertRaises(InvalidStatusTransitionError):
            self.service.update_status("F2", FieldStatus.GROWING)

    # Ürüne göre listeleme çalışır
    def test_list_by_crop(self):
        self.service.plant_crop("F1", "Buğday")
        self.assertEqual(self.service.list_by_crop("buğday"), [self.grain])
        # Toprak türüne göre toplam alan hesaplanır
    def test_total_area_by_soil_type(self):
        self.assertEqual(self.service.total_area_by_soil_type("killi"), 40.0)
        self.assertEqual(self.service.total_area_by_soil_type("yok"), 0)
            # Boş parsel silinebilir
    def test_remove_empty_field(self):
        self.assertIs(self.service.remove_field("F2"), self.vegetable)
        with self.assertRaises(FieldNotFoundError):
            self.service.plant_crop("F2", "Domates")

    # Ekili parsel silinemez ve depoda kalır
    def test_cannot_remove_planted_field(self):
        self.service.plant_crop("F1", "Buğday")
        with self.assertRaises(FieldInUseError):
            self.service.remove_field("F1")
        self.service.update_status("F1", FieldStatus.GROWING)

    # Hasattan sonra boşalan parsel silinebilir
    def test_remove_after_harvest(self):
        self.service.plant_crop("F1", "Buğday")
        self.service.update_status("F1", FieldStatus.GROWING)
        self.service.update_status("F1", FieldStatus.HARVEST_READY)
        self.service.update_status("F1", FieldStatus.EMPTY)
        self.assertIs(self.service.remove_field("F1"), self.grain)

    # Boş parselin alanı güncellenir
    def test_resize_empty_field(self):
        self.service.resize_field("F1", 55)
        self.assertEqual(self.grain.area_decare, 55.0)

    # Ekili parselin alanı değiştirilemez
    def test_cannot_resize_planted_field(self):
        self.service.plant_crop("F1", "Buğday")
        with self.assertRaises(FieldInUseError):
            self.service.resize_field("F1", 55)
        self.assertEqual(self.grain.area_decare, 40.0)

    # Geçersiz yeni alan reddedilir
    def test_resize_rejects_invalid_area(self):
        with self.assertRaises(InvalidAreaError):
            self.service.resize_field("F1", 0)

    # Türe göre listeleme çalışır
    def test_list_by_type(self):
        self.assertEqual(self.service.list_by_type("grain"), [self.grain])
        self.assertEqual(self.service.list_by_type("orchard"), [self.orchard])
        self.assertEqual(self.service.list_by_type("yok"), [])

    # En büyük parseller alana göre sıralanır
    def test_list_largest_fields(self):
        self.assertEqual(self.service.list_largest_fields(2), [self.grain, self.orchard])

    # Geçersiz adet reddedilir
    def test_list_largest_rejects_bad_count(self):
        with self.assertRaises(InvalidFieldDataError):
            self.service.list_largest_fields(0)
        # Kimliğe göre parsel alınır
    def test_get_field(self):
        self.assertIs(self.service.get_field("F1"), self.grain)
        with self.assertRaises(FieldNotFoundError):
            self.service.get_field("YOK")

    # Hasada hazır parsel boşaltılır ve hasat bilgisi döner
    def test_release_field_returns_harvest_info(self):
        self.service.plant_crop("F1", "Buğday")
        self.service.update_status("F1", FieldStatus.GROWING)
        self.service.update_status("F1", FieldStatus.HARVEST_READY)
        info = self.service.release_field("F1")
        expected = {"field_id": "F1", "crop_name": "Buğday", "area_decare": 40.0, "estimated_yield_kg": 14000.0}
        self.assertEqual(info, expected)
        self.assertEqual(self.grain.status, FieldStatus.EMPTY)
        self.assertIsNone(self.grain.crop_name)

    # Hasada hazır olmayan parsel boşaltılamaz
    def test_release_requires_harvest_ready(self):
        self.service.plant_crop("F1", "Buğday")
        with self.assertRaises(InvalidStatusTransitionError):
            self.service.release_field("F1")
        self.assertEqual(self.grain.status, FieldStatus.PLANTED)

    # Boş parsel boşaltılamaz
    def test_release_rejects_empty_field(self):
        with self.assertRaises(InvalidStatusTransitionError):
            self.service.release_field("F2")
        # Servis eklenen parseli geri döndürür
    def test_add_field_returns_field(self):
        new_field = GrainField("F8", "Yeni", 12, "kum", "Arpa", 200)
        self.assertIs(self.service.add_field(new_field), new_field)

    # Servis aynı kimlikli parseli reddeder
    def test_add_field_rejects_duplicate(self):
        with self.assertRaises(DuplicateFieldError):
            self.service.add_field(GrainField("F1", "Kopya", 5, "kum", "Arpa", 100))

    # Geçersiz ürün adı parselin durumunu bozmaz
    def test_invalid_crop_keeps_field_empty(self):
        with self.assertRaises(InvalidFieldDataError):
            self.service.plant_crop("F1", "  ")
        self.assertEqual(self.grain.status, FieldStatus.EMPTY)

    # Hasattan sonra ekili alan sıfıra döner
    def test_planted_area_is_zero_after_harvest(self):
        self.service.plant_crop("F1", "Buğday")
        self.service.update_status("F1", FieldStatus.GROWING)
        self.service.update_status("F1", FieldStatus.HARVEST_READY)
        self.service.release_field("F1")
        self.assertEqual(self.service.total_planted_area(), 0)

    # Hasada hazır parsel yoksa liste boştur
    def test_list_harvest_ready_is_empty_by_default(self):
        self.assertEqual(self.service.list_harvest_ready(), [])
# Statik doğrulama metodu testleri
class TestStaticValidators(unittest.TestCase):
    # Metin doğrulayıcı kenar boşluklarını temizler
    def test_validate_text_trims_value(self):
        self.assertEqual(FieldBase.validate_text("  a ", "etiket"), "a")

    # Metin doğrulayıcı geçersiz değerleri reddeder
    def test_validate_text_rejects_bad_values(self):
        for value in ("", "   ", 5, None):
            with self.assertRaises(InvalidFieldDataError):
                FieldBase.validate_text(value, "etiket")

    # Pozitif sayı doğrulayıcı sayıyı float yapar
    def test_validate_positive_returns_float(self):
        self.assertEqual(FieldBase.validate_positive(3, "etiket"), 3.0)

    # Pozitif sayı doğrulayıcı geçersiz değerleri reddeder
    def test_validate_positive_rejects_bad_values(self):
        for value in (0, -2, "a", True, None):
            with self.assertRaises(InvalidFieldDataError):
                FieldBase.validate_positive(value, "etiket")

# Sözlüğe çevirme ve sözlükten oluşturma testleri
class TestSerialization(FieldTestCase):
    # Sözlük tür adını ve özel alanları içerir
    def test_to_dict_contains_type_and_fields(self):
        data = self.grain.to_dict()
        self.assertEqual(data["field_type"], "grain")
        self.assertEqual(data["grain_type"], "Buğday")
        self.assertEqual(data["status"], "empty")

    # Durum ve ürün bilgisi sözlükten geri yüklenir
    def test_round_trip_keeps_state(self):
        self.grain.plant("Buğday")
        self.grain.mark_growing()
        restored = GrainField.from_dict(self.grain.to_dict())
        self.assertEqual(restored.status, FieldStatus.GROWING)
        self.assertEqual(restored.crop_name, "Buğday")

    # Her tür sözlükten aynı değerlerle yeniden oluşur
    def test_round_trip_for_every_type(self):
        greenhouse = GreenhouseField("F7", "Sera 1", 5, "Tınlı", 22.5, 4000)
        for field in (self.grain, self.vegetable, self.orchard, greenhouse):
            restored = type(field).from_dict(field.to_dict())
            self.assertEqual(restored.to_dict(), field.to_dict())
            self.assertIsNot(restored, field)

    # Sözlük olmayan veri reddedilir
    def test_from_dict_rejects_non_dict(self):
        with self.assertRaises(InvalidFieldDataError):
            GrainField.from_dict("parsel")

    # Eksik alanlı sözlük reddedilir
    def test_from_dict_rejects_missing_fields(self):
        with self.assertRaises(InvalidFieldDataError):
            GrainField.from_dict({"field_id": "F1"})

    # Geçersiz durum adı reddedilir
    def test_from_dict_rejects_bad_status(self):
        data = self.grain.to_dict()
        data["status"] = "uçuyor"
        with self.assertRaises(InvalidFieldDataError):
            GrainField.from_dict(data)

    # Durumla çelişen ürün bilgisi reddedilir
    def test_from_dict_rejects_inconsistent_state(self):
        data = self.grain.to_dict()
        data["crop_name"] = "Buğday"
        with self.assertRaises(InvalidFieldDataError):
            GrainField.from_dict(data)
# JSON dosyasına kaydeden repository testleri
class TestJsonFieldRepository(FieldTestCase):
    # Her testten önce geçici bir kayıt dosyası yolu hazırlanır
    def setUp(self):
        super().setUp()
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "fields.json"

    # Dosya yoksa depo boş açılır ve dosya oluşmaz
    def test_missing_file_gives_empty_repository(self):
        repo = JsonFieldRepository(self.path)
        self.assertEqual(len(repo), 0)
        self.assertFalse(self.path.exists())

    # Parsel eklenince dosya oluşur ve kayıt yazılır
    def test_add_creates_file(self):
        repo = JsonFieldRepository(self.path)
        repo.add(self.grain)
        records = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["field_id"], "F1")

    # Kaydedilen parseller yeniden açılınca geri gelir
    def test_data_survives_reload(self):
        repo = JsonFieldRepository(self.path)
        repo.add(self.grain)
        repo.add(self.orchard)
        self.grain.plant("Buğday")
        repo.save()
        reloaded = JsonFieldRepository(self.path)
        self.assertEqual(len(reloaded), 2)
        self.assertEqual(reloaded.find_by_id("F1").status, FieldStatus.PLANTED)
        self.assertIsInstance(reloaded.find_by_id("F3"), OrchardField)

    # Silinen parsel dosyadan da çıkar
    def test_remove_updates_file(self):
        repo = JsonFieldRepository(self.path)
        repo.add(self.grain)
        repo.add(self.vegetable)
        repo.remove("F1")
        self.assertEqual(len(JsonFieldRepository(self.path)), 1)

    # Aynı kimlikle ikinci parsel yine reddedilir
    def test_duplicate_is_still_rejected(self):
        repo = JsonFieldRepository(self.path)
        repo.add(self.grain)
        with self.assertRaises(DuplicateFieldError):
            repo.add(GrainField("F1", "x", 5, "kum", "Arpa", 100))

    # Bozuk JSON dosyası hata verir
    def test_corrupt_file_raises(self):
        self.path.write_text("{bozuk", encoding="utf-8")
        with self.assertRaises(InvalidFieldDataError):
            JsonFieldRepository(self.path)

    # Liste olmayan dosya içeriği hata verir
    def test_non_list_file_raises(self):
        self.path.write_text('{"a": 1}', encoding="utf-8")
        with self.assertRaises(InvalidFieldDataError):
            JsonFieldRepository(self.path)

    # Bilinmeyen parsel türü hata verir
    def test_unknown_type_raises(self):
        self.path.write_text('[{"field_type": "ufo"}]', encoding="utf-8")
        with self.assertRaises(InvalidFieldDataError):
            JsonFieldRepository(self.path)

    # Servis üzerinden yapılan değişiklikler dosyaya yazılır
    def test_service_changes_are_saved(self):
        service = FieldService(JsonFieldRepository(self.path))
        service.add_field(self.grain)
        service.plant_crop("F1", "Buğday")
        service.update_status("F1", FieldStatus.GROWING)
        reloaded = JsonFieldRepository(self.path)
        self.assertEqual(reloaded.find_by_id("F1").status, FieldStatus.GROWING)
        # Servisle silme ve boyutlandırma dosyaya yazılır
    def test_service_remove_and_resize_are_saved(self):
        service = FieldService(JsonFieldRepository(self.path))
        service.add_field(self.grain)
        service.add_field(self.vegetable)
        service.remove_field("F2")
        service.resize_field("F1", 60)
        reloaded = JsonFieldRepository(self.path)
        self.assertEqual(len(reloaded), 1)
        self.assertEqual(reloaded.find_by_id("F1").area_decare, 60.0)
        # Dosya Türkçe karakterleri olduğu gibi saklar
    def test_file_keeps_turkish_characters(self):
        repo = JsonFieldRepository(self.path)
        repo.add(self.grain)
        self.assertIn("Buğday", self.path.read_text(encoding="utf-8"))

    # Alanları eksik kayıt hata verir
    def test_record_with_missing_fields_raises(self):
        self.path.write_text('[{"field_type": "grain", "field_id": "F1"}]', encoding="utf-8")
        with self.assertRaises(InvalidFieldDataError):
            JsonFieldRepository(self.path)

    # Geçersiz durumlu kayıt hata verir
    def test_record_with_bad_status_raises(self):
        data = self.grain.to_dict()
        data["status"] = "uçuyor"
        self.path.write_text(json.dumps([data]), encoding="utf-8")
        with self.assertRaises(InvalidFieldDataError):
            JsonFieldRepository(self.path)

    # Son parsel silinince dosya boş liste olur
    def test_removing_last_field_writes_empty_list(self):
        repo = JsonFieldRepository(self.path)
        repo.add(self.grain)
        repo.remove("F1")
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), [])

    # Dosya yolu özelliği verilen yolu döndürür
    def test_file_path_property(self):
        self.assertEqual(JsonFieldRepository(self.path).file_path, self.path)
        # Kayıttan her tür doğru sınıfla üretilir
    def test_field_from_record_builds_every_type(self):
        greenhouse = GreenhouseField("F7", "Sera 1", 5, "Tınlı", 22.5, 4000)
        for field in (self.grain, self.vegetable, self.orchard, greenhouse):
            built = JsonFieldRepository.field_from_record(field.to_dict())
            self.assertIs(type(built), type(field))
# Servis rapor testleri
class TestFieldReports(FieldTestCase):
    # Her testten önce üç parselli bir servis hazırlanır
    def setUp(self):
        super().setUp()
        self.service = FieldService.from_fields([self.grain, self.vegetable, self.orchard])

    # Toprak türüne göre alan raporu doğru toplanır
    def test_area_report_by_soil_type(self):
        expected = {"killi": 40.0, "kumlu": 8.0, "tınlı": 20.0}
        self.assertEqual(self.service.area_report_by_soil_type(), expected)

    # Başlangıçta tüm parseller boş sayılır
    def test_status_summary_initially_all_empty(self):
        expected = {"empty": 3, "planted": 0, "growing": 0, "harvest_ready": 0}
        self.assertEqual(self.service.status_summary(), expected)

    # Ekimden sonra durum özeti güncellenir
    def test_status_summary_after_planting(self):
        self.service.plant_crop("F1", "Buğday")
        summary = self.service.status_summary()
        self.assertEqual(summary["empty"], 2)
        self.assertEqual(summary["planted"], 1)

    # Ekili olmayan depoda ürün raporu boştur
    def test_crop_report_is_empty_without_crops(self):
        self.assertEqual(self.service.crop_report(), {})

    # Ürün raporu alan ve verimi ürüne göre toplar
    def test_crop_report_groups_by_crop(self):
        self.service.plant_crop("F1", "Buğday")
        self.service.plant_crop("F3", "Elma")
        report = self.service.crop_report()
        self.assertEqual(report["Buğday"], {"area_decare": 40.0, "estimated_yield_kg": 14000.0})
        self.assertEqual(report["Elma"], {"area_decare": 20.0, "estimated_yield_kg": 18000.0})

    # Aynı ürünü ekili iki parsel tek satırda toplanır
    def test_crop_report_sums_same_crop(self):
        self.service.add_field(GrainField("F4", "Güney Tarla", 10, "Kum", "Buğday", 300))
        self.service.plant_crop("F1", "Buğday")
        self.service.plant_crop("F4", "Buğday")
        entry = self.service.crop_report()["Buğday"]
        self.assertEqual(entry["area_decare"], 50.0)
        self.assertEqual(entry["estimated_yield_kg"], 17000.0)

# Demo senaryosu testleri
class TestDemo(unittest.TestCase):
    # Demo örnek parselleri üç farklı türde üretir
    def test_build_fields_gives_three_types(self):
        types = [field.get_field_type() for field in demo.build_fields()]
        self.assertEqual(types, ["grain", "vegetable", "orchard"])

    # Demo çökmeden çalışır ve bölüm başlıklarını yazar
    def test_run_demo_prints_all_sections(self):
        output = io.StringIO()
        with redirect_stdout(output):
            demo.run_demo()
        for title in ("Parseller", "İş kuralları", "Raporlar", "JSON kaydı"):
            self.assertIn(title, output.getvalue())

    # attempt beklenen hatanın adını yazdırır
    def test_attempt_prints_error_name(self):
        output = io.StringIO()
        with redirect_stdout(output):
            demo.attempt("Deneme", GrainField, "F9", "x", -1, "kum", "Arpa", 100)
        self.assertIn("InvalidAreaError", output.getvalue())

    # attempt hata olmayınca hiçbir şey yazmaz
    def test_attempt_is_silent_on_success(self):
        output = io.StringIO()
        with redirect_stdout(output):
            demo.attempt("Deneme", GrainField, "F9", "x", 5, "kum", "Arpa", 100)
        self.assertEqual(output.getvalue(), "")


if __name__ == "__main__":
    unittest.main()