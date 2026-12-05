from .base import FieldBase, FieldStatus
from .exceptions import InvalidFieldDataError
from .repository import FieldRepository


# Tahıl tarlalarını temsil eden parsel türü
class GrainField(FieldBase):
    # Tahıl parselini oluşturur
    def __init__(self, field_id, name, area_decare, soil_type, grain_type, yield_per_decare_kg):
        super().__init__(field_id, name, area_decare, soil_type)
        self.grain_type = grain_type
        self.yield_per_decare_kg = yield_per_decare_kg

    # Tahıl türünü döndürür
    @property
    def grain_type(self):
        return self._grain_type

    # Tahıl türünü doğrulayarak atar
    @grain_type.setter
    def grain_type(self, value):
        self._grain_type = self.validate_text(value, "grain_type")

    # Dekar başına beklenen verimi döndürür
    @property
    def yield_per_decare_kg(self):
        return self._yield_per_decare_kg

    # Dekar başına verimi doğrulayarak atar
    @yield_per_decare_kg.setter
    def yield_per_decare_kg(self, value):
        self._yield_per_decare_kg = self.validate_positive(value, "yield_per_decare_kg")

    # Parsel türünün adını verir
    def get_field_type(self):
        return "grain"

    # Verimi alan ile dekar verimini çarparak hesaplar
    def estimate_yield_kg(self):
        return self.area_decare * self._yield_per_decare_kg

    # Parseli tek satırda tanımlar
    def describe(self):
        return f"[Tahıl] {self.name} - {self.area_decare} dekar, {self.soil_type}, {self._grain_type}"
        # Ortak alanlara tahıl alanlarını ekleyerek sözlüğe çevirir
    def to_dict(self):
        data = super().to_dict()
        data.update({"grain_type": self._grain_type, "yield_per_decare_kg": self._yield_per_decare_kg})
        return data

# Sebze tarlalarını temsil eden parsel türü
class VegetableField(FieldBase):
    # Sebze parselini oluşturur
    def __init__(self, field_id, name, area_decare, soil_type, irrigation_frequency_days, yield_per_decare_kg):
        super().__init__(field_id, name, area_decare, soil_type)
        self.irrigation_frequency_days = irrigation_frequency_days
        self.yield_per_decare_kg = yield_per_decare_kg

    # Kaç günde bir sulandığını döndürür
    @property
    def irrigation_frequency_days(self):
        return self._irrigation_frequency_days

    # Sulama sıklığını pozitif tam sayı olarak doğrulayıp atar
    @irrigation_frequency_days.setter
    def irrigation_frequency_days(self, value):
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise InvalidFieldDataError("irrigation_frequency_days pozitif bir tam sayı olmalıdır")
        self._irrigation_frequency_days = value

    # Dekar başına beklenen verimi döndürür
    @property
    def yield_per_decare_kg(self):
        return self._yield_per_decare_kg

    # Dekar başına verimi doğrulayarak atar
    @yield_per_decare_kg.setter
    def yield_per_decare_kg(self, value):
        self._yield_per_decare_kg = self.validate_positive(value, "yield_per_decare_kg")

    # Parsel türünün adını verir
    def get_field_type(self):
        return "vegetable"

    # Verimi alan ile dekar verimini çarparak hesaplar
    def estimate_yield_kg(self):
        return self.area_decare * self._yield_per_decare_kg

    # Parseli tek satırda tanımlar
    def describe(self):
        return f"[Sebze] {self.name} - {self.area_decare} dekar, {self.soil_type}, {self._irrigation_frequency_days} günde bir sulama"

    # Haftada kaç kez sulandığını hesaplar
    def weekly_watering_count(self):
        return round(7 / self._irrigation_frequency_days, 2)
        # Ortak alanlara sebze alanlarını ekleyerek sözlüğe çevirir
    def to_dict(self):
        data = super().to_dict()
        data.update({"irrigation_frequency_days": self._irrigation_frequency_days, "yield_per_decare_kg": self._yield_per_decare_kg})
        return data

# Meyve bahçelerini temsil eden parsel türü
class OrchardField(FieldBase):
    # Bahçe parselini oluşturur
    def __init__(self, field_id, name, area_decare, soil_type, tree_count, yield_per_tree_kg):
        super().__init__(field_id, name, area_decare, soil_type)
        self.tree_count = tree_count
        self.yield_per_tree_kg = yield_per_tree_kg


    # Ağaç sayısını döndürür
    @property
    def tree_count(self):
        return self._tree_count

    # Ağaç sayısını pozitif tam sayı olarak doğrulayıp atar
    @tree_count.setter
    def tree_count(self, value):
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise InvalidFieldDataError("tree_count pozitif bir tam sayı olmalıdır")
        self._tree_count = value

    # Ağaç başına beklenen verimi döndürür
    @property
    def yield_per_tree_kg(self):
        return self._yield_per_tree_kg

    # Ağaç başına verimi doğrulayarak atar
    @yield_per_tree_kg.setter
    def yield_per_tree_kg(self, value):
        self._yield_per_tree_kg = self.validate_positive(value, "yield_per_tree_kg")

    # Parsel türünün adını verir
    def get_field_type(self):
        return "orchard"

    # Verimi ağaç sayısı ile ağaç verimini çarparak hesaplar
    def estimate_yield_kg(self):
        return self._tree_count * self._yield_per_tree_kg

    # Parseli tek satırda tanımlar
    def describe(self):
        return f"[Bahçe] {self.name} - {self.area_decare} dekar, {self.soil_type}, {self._tree_count} ağaç"

    # Dekara düşen ağaç sayısını hesaplar
    def trees_per_decare(self):
        return round(self._tree_count / self.area_decare, 2)
        # Ortak alanlara bahçe alanlarını ekleyerek sözlüğe çevirir
    def to_dict(self):
        data = super().to_dict()
        data.update({"tree_count": self._tree_count, "yield_per_tree_kg": self._yield_per_tree_kg})
        return data
# Seraları temsil eden parsel türü
class GreenhouseField(FieldBase):
    # Sera veriminin açık alana göre artış katsayısı
    _YIELD_BOOST = 1.5

    # Sera parselini oluşturur
    def __init__(self, field_id, name, area_decare, soil_type, temperature_c, yield_per_decare_kg):
        super().__init__(field_id, name, area_decare, soil_type)
        self.temperature_c = temperature_c
        self.yield_per_decare_kg = yield_per_decare_kg

    # Sera sıcaklığını döndürür
    @property
    def temperature_c(self):
        return self._temperature_c

    # Sıcaklığı sayı olarak doğrulayıp atar (negatif olabilir)
    @temperature_c.setter
    def temperature_c(self, value):
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise InvalidFieldDataError("temperature_c bir sayı olmalıdır")
        self._temperature_c = float(value)

    # Dekar başına beklenen verimi döndürür
    @property
    def yield_per_decare_kg(self):
        return self._yield_per_decare_kg

    # Dekar başına verimi doğrulayarak atar
    @yield_per_decare_kg.setter
    def yield_per_decare_kg(self, value):
        self._yield_per_decare_kg = self.validate_positive(value, "yield_per_decare_kg")

    # Parsel türünün adını verir
    def get_field_type(self):
        return "greenhouse"

    # Verimi alan, dekar verimi ve sera katsayısıyla hesaplar
    def estimate_yield_kg(self):
        return self.area_decare * self._yield_per_decare_kg * self._YIELD_BOOST

    # Parseli tek satırda tanımlar
    def describe(self):
        return f"[Sera] {self.name} - {self.area_decare} dekar, {self.soil_type}, {self._temperature_c} °C"
        # Ortak alanlara sera alanlarını ekleyerek sözlüğe çevirir
    def to_dict(self):
        data = super().to_dict()
        data.update({"temperature_c": self._temperature_c, "yield_per_decare_kg": self._yield_per_decare_kg})
        return data

# Parsel iş kurallarını yöneten servis sınıfı
class FieldService:
    # Servisi verilen depoyla oluşturur
    def __init__(self, repository):
        if not isinstance(repository, FieldRepository):
            raise InvalidFieldDataError("Servis için geçerli bir depo gerekir")
        self._repository = repository

    # Boş bir depoyla yeni servis üretir
    @classmethod
    def create_empty(cls):
        return cls(FieldRepository())

    # Parsel listesinden dolu bir servis üretir
    @classmethod
    def from_fields(cls, fields):
        service = cls.create_empty()
        for field in fields:
            service.add_field(field)
        return service

    # Yeni parsel ekler
    def add_field(self, field):
        self._repository.add(field)
        return field

    # Parsele ürün eker
    
    def plant_crop(self, field_id, crop_name):
        field = self._repository.find_by_id(field_id)
        field.plant(crop_name)
        self._repository.save()
        return field

    # Parsel durumunu kurallara uyarak günceller
    def update_status(self, field_id, new_status):
        if not isinstance(new_status, FieldStatus):
            raise InvalidFieldDataError("Durum FieldStatus türünde olmalıdır")
        if new_status is FieldStatus.PLANTED:
            raise InvalidFieldDataError("Ekili duruma geçmek için plant_crop kullanılmalıdır")
        field = self._repository.find_by_id(field_id)
        if new_status is FieldStatus.EMPTY:
            field.clear()
        else:
            field.change_status(new_status)
        self._repository.save()
        return field

    # Ürün adına göre parselleri listeler
    def list_by_crop(self, crop_name):
        return self._repository.filter_by_crop(crop_name)

    # Hasada hazır parselleri listeler
    def list_harvest_ready(self):
        return self._repository.filter_by_status(FieldStatus.HARVEST_READY)

    # Ekili parsellerin toplam alanını hesaplar
    def total_planted_area(self):
        return sum(field.area_decare for field in self._repository.list_all() if field.status is not FieldStatus.EMPTY)

    # Ekili parsellerin tahmini toplam verimini hesaplar
    def total_estimated_yield_kg(self):
        return sum(field.estimate_yield_kg() for field in self._repository.list_all() if field.status is not FieldStatus.EMPTY)
        # Toprak türüne göre parsellerin toplam alanını hesaplar
    def total_area_by_soil_type(self, soil_type):
        return sum(field.area_decare for field in self._repository.filter_by_soil_type(soil_type))