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
        self._field_id = field_id
        self._name =name
        self._area_decare = area_decare
        self._crop_name = None
        self._status = FieldStatus.EMPTY

    #Parseli tek satırda tanımlar
    @abstractmethod
    def describe(self):
        pass