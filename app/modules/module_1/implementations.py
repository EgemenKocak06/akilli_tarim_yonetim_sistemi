from .base import FieldBase, FieldStatus
from .exceptions import FieldInUseError,InvalidFieldDataError,InvalidStatusTransitionError
from .repository import FieldRepository


# Tahıl tarlalarını temsil eden parsel türü

# Dekar başına verimle çalışan parsellerin ortak soyut sınıfı
class AreaYieldField(FieldBase):
    # Ortak alanları ve dekar verimini kurar
    def __init__(self, field_id, name, area_decare, soil_type, yield_per_decare_kg):
        super().__init__(field_id, name, area_decare, soil_type)
        self.yield_per_decare_kg = yield_per_decare_kg

    # Dekar başına beklenen verimi döndürür
    @property
    def yield_per_decare_kg(self):
        return self._yield_per_decare_kg

    # Dekar başına verimi doğrulayarak atar
    @yield_per_decare_kg.setter
    def yield_per_decare_kg(self, value):
        self._yield_per_decare_kg = self.validate_positive(value, "yield_per_decare_kg")

    # Verimi alan ile dekar verimini çarparak hesaplar
    def estimate_yield_kg(self):
        return self.area_decare * self._yield_per_decare_kg

    # Ortak alanlara dekar verimini ekleyerek sözlüğe çevirir
    def to_dict(self):
        data = super().to_dict()
        data["yield_per_decare_kg"] = self._yield_per_decare_kg
        return data


# Tahıl tarlalarını temsil eden parsel türü
class GrainField(AreaYieldField):
    # Tahıl parselini oluşturur
    def __init__(self, field_id, name, area_decare, soil_type, grain_type, yield_per_decare_kg):
        super().__init__(field_id, name, area_decare, soil_type, yield_per_decare_kg)
        self.grain_type = grain_type

    # Tahıl türünü döndürür
    @property
    def grain_type(self):
        return self._grain_type

    # Tahıl türünü doğrulayarak atar
    @grain_type.setter
    def grain_type(self, value):
        self._grain_type = self.validate_text(value, "grain_type")

    # Parsel türünün adını verir
    def get_field_type(self):
        return "grain"

    # Parseli tek satırda tanımlar
    def describe(self):
        return f"[Tahıl] {self.name} - {self.area_decare} dekar, {self.soil_type}, {self._grain_type}"

    # Ortak alanlara tahıl türünü ekleyerek sözlüğe çevirir
    def to_dict(self):
        data = super().to_dict()
        data["grain_type"] = self._grain_type
        return data
# Sebze tarlalarını temsil eden parsel türü
class VegetableField(AreaYieldField):
    # Sebze parselini oluşturur
    def __init__(self, field_id, name, area_decare, soil_type, irrigation_frequency_days, yield_per_decare_kg):
        super().__init__(field_id, name, area_decare, soil_type, yield_per_decare_kg)
        self.irrigation_frequency_days = irrigation_frequency_days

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

    # Parsel türünün adını verir
    def get_field_type(self):
        return "vegetable"

    # Parseli tek satırda tanımlar
    def describe(self):
        return f"[Sebze] {self.name} - {self.area_decare} dekar, {self.soil_type}, {self._irrigation_frequency_days} günde bir sulama"

    # Haftada kaç kez sulandığını hesaplar
    def weekly_watering_count(self):
        return round(7 / self._irrigation_frequency_days, 2)

    # Ortak alanlara sulama sıklığını ekleyerek sözlüğe çevirir
    def to_dict(self):
        data = super().to_dict()
        data["irrigation_frequency_days"] = self._irrigation_frequency_days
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
# Seraları temsil eden parsel türü
class GreenhouseField(AreaYieldField):
    # Sera veriminin açık alana göre artış katsayısı
    _YIELD_BOOST = 1.5

    # Sera parselini oluşturur
    def __init__(self, field_id, name, area_decare, soil_type, temperature_c, yield_per_decare_kg):
        super().__init__(field_id, name, area_decare, soil_type, yield_per_decare_kg)
        self.temperature_c = temperature_c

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

    # Parsel türünün adını verir
    def get_field_type(self):
        return "greenhouse"

    # Üst sınıfın verimini sera katsayısıyla çarpar
    def estimate_yield_kg(self):
        return super().estimate_yield_kg() * self._YIELD_BOOST

    # Parseli tek satırda tanımlar
    def describe(self):
        return f"[Sera] {self.name} - {self.area_decare} dekar, {self.soil_type}, {self._temperature_c} °C"

    # Ortak alanlara sıcaklığı ekleyerek sözlüğe çevirir
    def to_dict(self):
        data = super().to_dict()
        data["temperature_c"] = self._temperature_c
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
        # Toprak türlerine göre toplam alanı sözlük olarak verir
    def area_report_by_soil_type(self):
        report = {}
        for field in self._repository.list_all():
            report[field.soil_type] = report.get(field.soil_type, 0) + field.area_decare
        return report

    # Her durumdaki parsel sayısını sözlük olarak verir
    def status_summary(self):
        summary = {status.value: 0 for status in FieldStatus}
        for field in self._repository.list_all():
            summary[field.status.value] += 1
        return summary

    # Ürün adına göre ekili alan ve tahmini verimi raporlar
    def crop_report(self):
        report = {}
        for field in self._repository.list_all():
            if field.crop_name is None:
                continue
            entry = report.setdefault(field.crop_name, {"area_decare": 0, "estimated_yield_kg": 0})
            entry["area_decare"] += field.area_decare
            entry["estimated_yield_kg"] += field.estimate_yield_kg()
        return report
        # Boş parseli depodan siler, ekili parsel silinemez
    def remove_field(self, field_id):
        field = self._repository.find_by_id(field_id)
        if field.status is not FieldStatus.EMPTY:
            raise FieldInUseError(f"Ekili parsel silinemez: {field_id}")
        self._repository.remove(field_id)
        return field

    # Boş parselin alanını günceller, ekili parselin alanı değiştirilemez
    def resize_field(self, field_id, new_area_decare):
        field = self._repository.find_by_id(field_id)
        if field.status is not FieldStatus.EMPTY:
            raise FieldInUseError(f"Ekili parselin alanı değiştirilemez: {field_id}")
        field.area_decare = new_area_decare
        self._repository.save()
        return field

    # Parselleri tür adına göre listeler
    def list_by_type(self, field_type):
        return [field for field in self._repository.list_all() if field.get_field_type() == field_type]

    # Alanı en büyük parselleri büyükten küçüğe verir
    def list_largest_fields(self, count):
        if not isinstance(count, int) or isinstance(count, bool) or count <= 0:
            raise InvalidFieldDataError("count pozitif bir tam sayı olmalıdır")
        return self._repository.list_sorted_by_area(descending=True)[:count]
        # Kimliğe göre parseli verir (diğer modüller parseli buradan okur)
    def get_field(self, field_id):
        return self._repository.find_by_id(field_id)

    # Hasada hazır parseli boşaltır ve hasat edilen ürünün bilgisini verir
    def release_field(self, field_id):
        field = self._repository.find_by_id(field_id)
        if field.status is not FieldStatus.HARVEST_READY:
            raise InvalidStatusTransitionError(f"Parsel hasada hazır değil: {field_id}")
        harvested = {"field_id": field.field_id, "crop_name": field.crop_name, "area_decare": field.area_decare, "estimated_yield_kg": field.estimate_yield_kg()}
        field.clear()
        self._repository.save()
        return harvested