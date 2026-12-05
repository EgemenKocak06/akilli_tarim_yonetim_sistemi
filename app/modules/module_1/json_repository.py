import json
from pathlib import Path

from .exceptions import InvalidFieldDataError
from .implementations import GrainField, GreenhouseField, OrchardField, VegetableField
from .repository import FieldRepository


# Parselleri JSON dosyasına kaydeden ve dosyadan yükleyen depo
class JsonFieldRepository(FieldRepository):
    # Kayıttaki tür adından parsel sınıfını bulmaya yarayan tablo
    _FIELD_CLASSES = {"grain": GrainField, "vegetable": VegetableField, "orchard": OrchardField, "greenhouse": GreenhouseField}

    # Depoyu dosya yoluyla oluşturur ve dosya varsa içeriği yükler
    def __init__(self, file_path):
        super().__init__()
        self._file_path = Path(file_path)
        self._load()

    # Kayıt dosyasının yolunu döndürür
    @property
    def file_path(self):
        return self._file_path

    # Kayıttaki tür adına göre doğru sınıftan parsel üretir
    @classmethod
    def field_from_record(cls, record):
        if not isinstance(record, dict) or record.get("field_type") not in cls._FIELD_CLASSES:
            raise InvalidFieldDataError(f"Bilinmeyen parsel kaydı: {record!r}")
        return cls._FIELD_CLASSES[record["field_type"]].from_dict(record)

    # Parsel ekler ve dosyayı günceller
    def add(self, field):
        super().add(field)
        self.save()

    # Parseli siler ve dosyayı günceller
    def remove(self, field_id):
        removed = super().remove(field_id)
        self.save()
        return removed

    # Tüm parselleri JSON dosyasına yazar
    def save(self):
        records = [field.to_dict() for field in self.list_all()]
        self._file_path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")

    # Dosyadaki kayıtları belleğe yükler
    def _load(self):
        if not self._file_path.exists():
            return
        try:
            records = json.loads(self._file_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise InvalidFieldDataError(f"Kayıt dosyası bozuk: {error}") from error
        if not isinstance(records, list):
            raise InvalidFieldDataError("Kayıt dosyası bir liste içermelidir")
        for record in records:
            super().add(self.field_from_record(record))