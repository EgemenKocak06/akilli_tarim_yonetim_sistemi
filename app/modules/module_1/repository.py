from .base import FieldBase, FieldStatus
from .exceptions import DuplicateFieldError, FieldNotFoundError, InvalidFieldDataError
from operator import attrgetter

# Parselleri bellekte sözlükte tutan depo sınıfı
class FieldRepository:
    # Boş bir depo oluşturur
    def __init__(self):
        self._fields = {}

    # Depodaki parsel sayısını verir
    def __len__(self):
        return len(self._fields)

    # Yeni parsel ekler (aynı kimlik reddedilir)
    def add(self, field):
        if not isinstance(field, FieldBase):
            raise InvalidFieldDataError("Depoya yalnızca parsel eklenebilir")
        if field.field_id in self._fields:
            raise DuplicateFieldError(f"Bu kimlikle parsel zaten var: {field.field_id}")
        self._fields[field.field_id] = field

    # Kimliğe göre parseli siler ve silinen parseli döndürür
    def remove(self, field_id):
        if field_id not in self._fields:
            raise FieldNotFoundError(f"Parsel bulunamadı: {field_id}")
        return self._fields.pop(field_id)

    # Kimliğe göre parseli bulur
    def find_by_id(self, field_id):
        if field_id not in self._fields:
            raise FieldNotFoundError(f"Parsel bulunamadı: {field_id}")
        return self._fields[field_id]
    #değişiklikleri kalıcı hale getirir
    def save(self):
        pass
    # Tüm parselleri liste olarak verir
    def list_all(self):
        return list(self._fields.values())

    # Duruma göre parselleri süzer
    def filter_by_status(self, status):
        return [field for field in self._fields.values() if field.status is status]

    # Toprak türüne göre parselleri süzer
    def filter_by_soil_type(self, soil_type):
        soil_type = FieldBase.validate_text(soil_type, "soil_type").lower()
        return [field for field in self._fields.values() if field.soil_type == soil_type]

    # Ekili ürün adına göre parselleri süzer
    def filter_by_crop(self, crop_name):
        crop_name = FieldBase.validate_text(crop_name, "crop_name").lower()
        return [field for field in self._fields.values() if field.crop_name and field.crop_name.lower() == crop_name]
        # Alanı verilen aralıktaki parselleri süzer
    def filter_by_area_range(self, min_area, max_area):
        for value in (min_area, max_area):
            if not isinstance(value, (int, float)) or isinstance(value, bool) or value < 0:
                raise InvalidFieldDataError("Alan sınırları negatif olmayan sayı olmalıdır")
        if min_area > max_area:
            raise InvalidFieldDataError("En küçük alan en büyük alandan büyük olamaz")
        return [field for field in self._fields.values() if min_area <= field.area_decare <= max_area]

    # Parselleri alana göre artan ya da azalan sırada verir
    def list_sorted_by_area(self, descending=False):
        return sorted(self._fields.values(), key=attrgetter("area_decare"), reverse=descending)