from .exceptions import InvalidAreaError,InvalidFieldDataError,InvalidStatusTransitionError
from abc import ABC, abstractmethod
from enum import Enum

#Parselin alabileceği duruumlar
class FieldStatus(Enum):
    EMPTY = "empty"
    PLANTED = "planted"
    GROWING = "growing"
    HARVEST_READY = "harvest_ready"

#tüm parsel türlerinin ortak soyut taban sınıfı
class FieldBase(ABC):
        # Her durumdan sonra gelmesi gereken durum
    _ALLOWED_TRANSITIONS = {
        FieldStatus.EMPTY: FieldStatus.PLANTED,
        FieldStatus.PLANTED: FieldStatus.GROWING,
        FieldStatus.GROWING: FieldStatus.HARVEST_READY,
        FieldStatus.HARVEST_READY: FieldStatus.EMPTY,
    }
    #Parseli Oluşturur
    def __init__(self,field_id,name,area_decare,soil_type):
        self._field_id = self.validate_text(field_id,"field_id")
        self.name =name
        self.area_decare = area_decare
        self.soil_type = soil_type
        self._crop_name = None
        self._status = FieldStatus.EMPTY
        # Alanı dekar cinsinden döndürür
    @property
    def field_id(self):
        return self._field_id
    @property
    def area_decare(self):
        return self._area_decare

    # Alanı doğrulayarak atar (0 ve negatif reddedilir)
    @area_decare.setter
    def area_decare(self, value):
        if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
            raise InvalidAreaError(f"Alan pozitif bir sayı olmalıdır: {value!r}")
        self._area_decare = float(value)
        # Parsel adını döndürür
    @property
    def name(self):
        return self._name

    # Parsel adını doğrulayarak atar
    @name.setter
    def name(self, value):
        self._name = self.validate_text(value, "name")

    # Toprak türünü döndürür
    @property
    def soil_type(self):
        return self._soil_type

    # Toprak türünü doğrulayarak atar
    @soil_type.setter
    def soil_type(self, value):
        self._soil_type = self.validate_text(value, "soil_type").lower()
        # Ekili ürün adını döndürür
    @property
    def crop_name(self):
        return self._crop_name

    # Parsel durumunu döndürür
    @property
    def status(self):
        return self._status

    # Durumu sırayla ilerleterek değiştirir
    def change_status(self, new_status):
        if self._ALLOWED_TRANSITIONS[self._status] is not new_status:
            raise InvalidStatusTransitionError(f"{self._status.value} -> {new_status.value} geçişi geçersiz")
        self._status = new_status

    # Boş parsele ürün eker
    def plant(self, crop_name):
        crop = self.validate_text(crop_name, "crop_name")
        self.change_status(FieldStatus.PLANTED)
        self._crop_name = crop

    # Ekili parseli büyüme aşamasına alır
    def mark_growing(self):
        self.change_status(FieldStatus.GROWING)

    # Büyüyen parseli hasada hazır yapar
    def mark_harvest_ready(self):
        self.change_status(FieldStatus.HARVEST_READY)

    # Hasattan sonra parseli boşaltır
    def clear(self):
        self.change_status(FieldStatus.EMPTY)
        self._crop_name = None

    # Metni doğrular ve kenar boşluklarını temizler
    @staticmethod
    def validate_text(value, label):
        if not isinstance(value, str) or not value.strip():
            raise InvalidFieldDataError(f"{label} boş olmayan bir metin olmalıdır")
        return value.strip()
        # Değerin pozitif sayı olduğunu doğrular ve float döndürür
    @staticmethod
    def validate_positive(value, label):
        if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
            raise InvalidFieldDataError(f"{label} pozitif bir sayı olmalıdır")
        return float(value)
        # Sözlükten parsel nesnesi üretir (alt sınıfın ek alanları da geçer)
    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise InvalidFieldDataError("Parsel verisi sözlük olmalıdır")
        arguments = {key: value for key, value in data.items() if key not in ("field_type", "crop_name", "status")}
        try:
            field = cls(**arguments)
        except TypeError as error:
            raise InvalidFieldDataError(f"Eksik veya fazla alan: {error}") from error
        field._restore_state(data.get("crop_name"), data.get("status", "empty"))
        return field

    # Parseli sözlüğe çevirir (alt sınıflar ek alan ekler)
    def to_dict(self):
        return {
            "field_type": self.get_field_type(),
            "field_id": self._field_id,
            "name": self._name,
            "area_decare": self._area_decare,
            "soil_type": self._soil_type,
            "crop_name": self._crop_name,
            "status": self._status.value,
        }

    # Kayıtlı ürün ve durumu doğrulayarak geri yükler
    def _restore_state(self, crop_name, status):
        try:
            status = FieldStatus(status)
        except ValueError as error:
            raise InvalidFieldDataError(f"Geçersiz durum: {status!r}") from error
        crop = None if crop_name is None else self.validate_text(crop_name, "crop_name")
        if (status is FieldStatus.EMPTY) != (crop is None):
            raise InvalidFieldDataError("Durum ile ürün adı tutarsız")
        self._crop_name = crop
        self._status = status
    #Parseli tek satırda tanımlar
    @abstractmethod
    def describe(self):
        pass
        # Parsel türünün adını verir
    @abstractmethod
    def get_field_type(self):
        pass

    # Tahmini verimi kg olarak hesaplar
    @abstractmethod
    def estimate_yield_kg(self):
        pass