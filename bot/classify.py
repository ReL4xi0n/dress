import re
import tomllib
import unicodedata
from pathlib import Path

RULES = tomllib.loads((Path(__file__).parent / "categories.toml").read_text("utf-8"))
WORDS = {k: re.compile(v) for k, v in RULES["words"].items()}
COLORS = {k: re.compile(v) for k, v in RULES["colors"].items()}
OTHER, NO_COLOR = "Diğer", "Belirtilmemiş"
WAIST = {"Pantolon", "Jean", "Şort", "Eşofman"}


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
    found = (
        next((exact[t] for t in types if t in exact), None)
        or next((c for t in types if (c := by_words(t))), None)
        or by_words(source)
        or by_words(name)
        or OTHER
    )
    # "T-shirt ve polo yaka t-shirt" gibi karma başlıklar düzeltmede kanıt sayılmaz
    mixed = re.search(r"[|,&/]| ve | - ", source)
    hint = fold(" ".join([*types, name, "" if mixed else source]))
    if found == "Pantolon" and re.search(r"\bdenim|\bjean|\bkot\b", hint):
        return "Jean"
    if found == "Tişört" and re.search(r"\bpolo", hint):
        return "Polo"
    return found


def color_group(name):
    text = fold(name)
    return next((group for group, rx in COLORS.items() if rx.search(text)), NO_COLOR)


def norm_size(name, category, scale):
    name = name.strip().upper()
    if category in WAIST and (m := re.match(r"\d{2}(?!\d)", name)):
        n = int(m[0])
        return str(n + 10 if scale == "inch" and n <= 40 else n)
    return name
