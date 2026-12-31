import re
import tomllib
import unicodedata
from pathlib import Path

RULES = tomllib.loads((Path(__file__).parent / "categories.toml").read_text("utf-8"))
WORDS = {k: re.compile(v) for k, v in RULES["words"].items()}
COLORS = {k: re.compile(v) for k, v in RULES["colors"].items()}
OTHER, NO_COLOR = "Diğer", "Belirtilmemiş"
REFINE = {k: set(v) for k, v in RULES["refine"].items()}
ZONES = {
    "Baş": ["Şapka ve bere", "Gözlük"],
    "Üst": ["Tişört", "Atlet ve crop", "Polo", "Gömlek", "Bluz", "Sweatshirt", "Kazak ve hırka", "Elbise ve tulum"],
    "Dış": ["Ceket", "Mont ve kaban", "Yelek", "Blazer"],
    "Alt": ["Pantolon", "Jean", "Etek", "Tayt", "Şort", "Eşofman", "Mayo ve bikini"],
    "Ayak": ["Sneaker", "Bot ve çizme", "Topuklu", "Klasik, loafer ve babet", "Terlik ve sandalet"],
    "Yanına": ["Çanta", "Cüzdan", "Kemer", "Takı", "Atkı ve eldiven", "Kravat", "İç giyim", "Çorap", "Parfüm", "Takım", OTHER],
}
WAIST = set(ZONES["Alt"])
SHOES = set(ZONES["Ayak"])
CLOTHES = {c for z in ("Üst", "Dış", "Alt", "Ayak") for c in ZONES[z]}
SAME_SIZE = {"2XL": "XXL", "XXXL": "3XL", "XXXXL": "4XL", "2XS": "XXS",
             **dict.fromkeys(("ONE SIZE", "ONESIZE", "NOSIZE", "STANDART", "STD", "TEK BEDEN", "TEK EBAT"), "Tek beden")}


def tr_lower(s):
    return s.replace("I", "ı").replace("İ", "i").lower()


def fold(s):
    s = unicodedata.normalize("NFKD", tr_lower(s).replace("ı", "i"))
    return "".join(c for c in s if not unicodedata.combining(c))


def gender_of(name):
    """Adın söylediği cinsiyet, söylemiyorsa None."""
    text = fold(name)
    women = re.search(r"\bkadin|\bbayan\b|\bwom[ae]n|\bwmns\b", text)
    men = re.search(r"\berkek|\bm[ae]n('?s)?\b", text)
    if "unisex" in text or women and men:
        return "unisex"
    return "kadin" if women else "erkek" if men else None


def listed_gender(name, women, men):
    """Mağazanın kadın ve öteki listelerinde görülen ürün. Ortak listelerde kadına özel parçalar da duruyor."""
    if said := gender_of(name):
        return said
    if women and (not men or re.search(r"\bcrop|\bbaby tee|\betek|skirt|elbise|dress|bikini|sutyen|\bbra\b|buste", fold(name))):
        return "kadin"
    return "unisex" if women else "erkek"


def both(a, b):
    return a if a == b else "unisex"


def by_words(text):
    """Metinde en sonda biten eşleşme kazanır, eşitlikte uzun olan."""
    text, best = fold(text).replace("_", " "), None
    for cat, rx in WORDS.items():
        for m in rx.finditer(text):
            key = (m.end(), m.end() - m.start())
            if best is None or key > best[0]:
                best = (key, cat)
    return best[1] if best else None


def category(brand, types, source, name):
    """Önce ürünün adı, sonra mağazanın türü, en son bulunduğu liste. Mağaza yalnızca adı ayrıntılandırabilir."""
    exact = RULES["types"].get(brand, {})
    by_name = by_words(name)
    by_type = next((exact[t] for t in types if t in exact), None) or next((c for t in types if (c := by_words(t))), None)
    # "Ayakkabı ve aksesuar" listesinde telefon kılıfı da durur, tek başına kanıt değildir
    by_source = None if "aksesuar" in fold(source) else by_words(source)
    # Adında "zincir", "yüzük" geçen gömlek yine gömlektir
    if by_name and by_type in CLOTHES and by_name not in CLOTHES | {"Çorap", "İç giyim", "Takım", OTHER}:
        by_name = by_type
    found = by_name or by_type or by_source or OTHER
    # "Ayakkabı" genel bir sözdür, "spor ayakkabı" değildir
    finer = () if re.search(r"spor ayakkab|sneaker", fold(name)) else REFINE.get(found, ())
    # "T-shirt ve polo yaka t-shirt" gibi karma başlıklar düzeltmede kanıt sayılmaz
    listed = "" if re.search(r"[|,&/]| ve | - ", source) and not re.search(r"\| denim$", fold(source)) else source
    for said in [exact.get(t) or by_words(t) for t in types] + [by_words(listed)]:
        if said in finer:
            return said
    hint = fold(" ".join([*types, name, listed])).replace("_", " ")
    if found in ("Pantolon", OTHER) and re.search(r"\bdenim\b|\bkot\b|\bjeans?\b", hint):
        return "Jean"
    if found == "Pantolon" and re.search(r"esofman|jogger|sweat ?pant", hint):
        return "Eşofman"
    if found == "Tişört" and re.search(r"\bpolo\b", hint):
        return "Polo"
    return found


def best_source(names):
    """Ürünün bulunduğu kategorilerden türü anlatan sonuncusu ("Yeni" gibi başlıklar anlatmaz)."""
    return next((n for n in reversed(names) if by_words(n)), names[0] if names else "")


def color_group(name):
    text = fold(name)
    # "Denim" kumaştır, mavi olduğu ancak başka renk yazmıyorsa anlaşılır
    return next((group for t in (text.replace("denim", " "), text) for group, rx in COLORS.items() if rx.search(t)), NO_COLOR)


def norm_size(name, category, scale, gender="erkek"):
    name = name.strip().upper()
    if category in WAIST and (m := re.match(r"\d{2}(?!\d)", name)):
        n = int(m[0])
        # Kadında 34 ve üstü zaten Avrupa bedeni
        return str(n + 10 if scale == "inch" and n <= (33 if gender == "kadin" else 40) else n)
    if category in SHOES and re.fullmatch(r"\d{2}([.,]\d)?", name):
        return name.replace(",", ".") + " numara"
    if m := re.fullmatch(r"(X*)[ -]?(SMALL|MEDIUM|LARGE)", name):  # "X LARGE"
        name = m[1] + m[2][0]
    if m := re.fullmatch(r"\d \(([^)]+)\)", name):  # "1 (XS-S)"
        name = "-".join(SAME_SIZE.get(s, s) for s in m[1].split("-"))
    if name.startswith("STANDART BEDEN"):
        return "Tek beden"
    return SAME_SIZE.get(name, name)
