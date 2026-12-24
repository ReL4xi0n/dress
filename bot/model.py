from dataclasses import dataclass, field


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


@dataclass
class Product:
    id: str  # "<marka>:<markanın ürün no>"
    brand: str
    name: str
    url: str
    category: str
    source_category: str
    colors: list[Color]
