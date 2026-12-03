# Parsel modülündeki tüm hataların ortak atası
class FieldError(Exception):
    pass


# Geçersiz alan değeri hatası
class InvalidAreaError(FieldError):
    pass


# Eksik veya hatalı parsel verisi hatası
class InvalidFieldDataError(FieldError):
    pass


class InvalidStatusTransitionError(FieldError):
    pass