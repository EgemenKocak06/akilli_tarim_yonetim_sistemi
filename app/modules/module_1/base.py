from .exceptions import InvalidAreaError,InvalidFieldDataError
from abc import ABC, abstractmethod
from enum import Enum

#Parselin alabileceği duruumlar
class FieldStatus(Enum):
    EMPTY = "empty"
    PLANTED = "planted"
    GROWİNG = "growing"
    HARVEST_READY = "harvest_ready"

#tüm parsel türlerinin ortak soyut taban sınıfı
class FieldBase(ABC):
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

    # Metni doğrular ve kenar boşluklarını temizler
    @staticmethod
    def validate_text(value, label):
        if not isinstance(value, str) or not value.strip():
            raise InvalidFieldDataError(f"{label} boş olmayan bir metin olmalıdır")
        return value.strip()

    #Parseli tek satırda tanımlar
    @abstractmethod
    def describe(self):
        pass