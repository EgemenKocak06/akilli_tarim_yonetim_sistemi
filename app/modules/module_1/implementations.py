from .base import FieldBase
from .base import FieldBase
from .exceptions import InvalidFieldDataError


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