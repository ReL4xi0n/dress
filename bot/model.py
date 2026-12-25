from dataclasses import dataclass, field
from datetime import date

NEW_DAYS = 30


def is_recent(day, today=None):
    """Markanın verdiği tarih son bir ay içinde mi?"""
    return 0 <= ((today or date.today()) - day).days <= NEW_DAYS


@dataclass
class Size:
    name: str
    stock: bool
    norm: str = ""  # filtrede kullanılan beden


@dataclass
class Color:
    name: str
    group: str
    image: str
    price: int  # kuruş
    old_price: int | None
    in_stock: bool
    sizes: list[Size] = field(default_factory=list)
    url: str = ""  # rengin kendi sayfası varsa
    shop: str = ""  # ortak ayakkabıda bu teklifi veren mağaza


@dataclass
class Product:
    id: str  # "<marka>:<markanın ürün no>"
    brand: str
    name: str
    url: str
    category: str
    source_category: str
    colors: list[Color]
    new: bool = False  # marka kendisi "yeni" diyor
    gender: str = "erkek"  # "erkek", "kadin" ya da "unisex"
    types: list[str] = field(default_factory=list)  # markanın kendi tür adları
