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



# Aynı kimlikle ikinci parsel eklenince oluşan hata
class DuplicateFieldError(FieldError):
    pass


# İstenen parsel bulunamayınca oluşan hata
class FieldNotFoundError(FieldError):
    pass

#ekili parselde yapılamayan işlem hatası
class FieldInUseError(FieldError):
    pass