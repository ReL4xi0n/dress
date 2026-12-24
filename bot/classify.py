import re
import tomllib
import unicodedata
from pathlib import Path

RULES = tomllib.loads((Path(__file__).parent / "categories.toml").read_text("utf-8"))
WORDS = {k: re.compile(v) for k, v in RULES["words"].items()}
COLORS = {k: re.compile(v) for k, v in RULES["colors"].items()}
OTHER, NO_COLOR = "Diğer", "Belirtilmemiş"
WAIST = {"Pantolon", "Jean", "Şort", "Eşofman"}
# Ürün adının söylediği tür -> markanın bu türlere koyduğu ürünlerde ad haklı
NAME_WINS = {
    "Şort": WAIST,
    "Sweatshirt": {"Kazak ve hırka", "Tişört", "Ceket ve mont"},
    "Kazak ve hırka": {"Sweatshirt", "Ceket ve mont"},
    "Tişört": {"Sweatshirt"},
    "Atkı ve eldiven": {"Kravat"},
}
SHOES = {"Sneaker", "Bot", "Klasik ve loafer", "Terlik ve sandalet"}
SAME_SIZE = {"2XL": "XXL", "XXXL": "3XL", "XXXXL": "4XL", "2XS": "XXS",
             **dict.fromkeys(("ONE SIZE", "ONESIZE", "NOSIZE", "STANDART", "STD", "TEK BEDEN", "TEK EBAT"), "Tek beden")}


def tr_lower(s):
    return s.replace("I", "ı").replace("İ", "i").lower()


def fold(s):
    s = unicodedata.normalize("NFKD", tr_lower(s).replace("ı", "i"))
    return "".join(c for c in s if not unicodedata.combining(c))


def by_words(text):
    """Metinde en sonda biten eşleşme kazanır, eşitlikte uzun olan."""
    text, best = fold(text), None
    for cat, rx in WORDS.items():
        for m in rx.finditer(text):
            key = (m.end(), m.end() - m.start())
            if best is None or key > best[0]:
                best = (key, cat)
    return best[1] if best else None


def category(brand, types, source, name):
    exact = RULES["types"].get(brand, {})
    by_source, by_name = by_words(source), by_words(name)
    # "Dış giyim" ve "Denim" listelerinde hoodie ya da kot ceket de var: ürün adı daha doğru söyler
    if by_name and re.search(r"dis giyim|outerwear|denim", fold(source)) and (by_source, by_name) != ("Jean", "Pantolon"):
        by_source = by_name
    found = (
        next((exact[t] for t in types if t in exact), None)
        or next((c for t in types if (c := by_words(t))), None)
        or by_source
        or by_name
        or OTHER
    )
    # "T-shirt ve polo yaka t-shirt" gibi karma başlıklar düzeltmede kanıt sayılmaz
    mixed = re.search(r"[|,&/]| ve | - ", source)
    hint = fold(" ".join([*types, name, "" if mixed else source]))
    # "SHOE" ve "PLAJ" gibi türler makosenden terliğe her şeyi kapsıyor
    if by_name and (found == "Sneaker" or found == "Mayo" and by_name in SHOES or found in NAME_WINS.get(by_name, ())):
        found = by_name
    if found == "Pantolon" and re.search(r"\bdenim|\bjean|\bkot\b", hint):
        return "Jean"
    if found == "Pantolon" and re.search(r"esofman|jogger|sweatpant", hint):
        return "Eşofman"
    if found == "Eşofman" and re.search(r"\bsort|\bshorts?\b|bermuda", hint):
        return "Şort"
    if found == "Tişört" and re.search(r"\bpolo", hint):
        return "Polo"
    return found


def best_source(names):
    """Ürünün bulunduğu kategorilerden türü anlatan sonuncusu ("Yeni" gibi başlıklar anlatmaz)."""
    return next((n for n in reversed(names) if by_words(n)), names[0] if names else "")


def color_group(name):
    text = fold(name)
    return next((group for group, rx in COLORS.items() if rx.search(text)), NO_COLOR)


def norm_size(name, category, scale):
    name = name.strip().upper()
    if category in WAIST and (m := re.match(r"\d{2}(?!\d)", name)):
        n = int(m[0])
        return str(n + 10 if scale == "inch" and n <= 40 else n)
    if category in SHOES and re.fullmatch(r"\d{2}([.,]\d)?", name):
        return name.replace(",", ".") + " numara"
    return SAME_SIZE.get(name, name)
