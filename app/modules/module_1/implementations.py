from .base import FieldBase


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