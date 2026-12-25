"""Ayakkabıcılar: yalnızca ayakkabıları alınır, dördünde de olan ayakkabı tek ürüne iner."""
import re
import tomllib
from pathlib import Path

from .classify import NO_COLOR, OTHER, SHOES, category, color_group, fold, norm_size

RULES = tomllib.loads((Path(__file__).parent / "shoes.toml").read_text("utf-8"))
DROP = re.compile(RULES["drop"].replace("\n", ""))
SAME = [(re.compile(v), k) for k, v in RULES["same"].items()]
MODELS = [(re.compile(rf"\b(?:{k})\b"), v) for k, v in RULES["models"].items()]
ORDER = set(RULES["order"]["words"])
EXTRA = set(RULES["extra"])
GENERIC = set(RULES["generic"])
APART = RULES["apart"]
MAKERS = ("Nike", "Jordan", "Adidas", "New Balance", "Diğer")  # sitedeki sıra
FAMILIES = [(maker, label, re.compile(rx)) for maker, rows in RULES["families"].items() for label, rx in rows.items()]
SHOPS = ("lntstep", "lodblan", "sneakerlife", "bythreestars")
ONLY_SHOES = {"lodblan", "bythreestars"}
PREFIX = "ayakkabi:"
EDITION = re.compile(r"\b(og|se)\b")


def plain(name):
    text = re.sub(r"[^a-z0-9]+", " ", fold(name))
    for rx, word in SAME:
        text = rx.sub(word, text)
    return text


def model(text):
    """(model, modelin dışında kalan yazı, kategori) ya da None."""
    for rx, cat in MODELS:
        if m := rx.search(text):
            return m[0], text[:m.start()] + " " + text[m.end():], cat
    return None


def one_key(text):
    found = model(text)
    words = [w for w in found[1].split() if w not in EXTRA] if found else text.split()
    colors = [w for w in words if w in ORDER]
    rest = sorted({w for w in words if w not in ORDER})
    if found:
        # Rengi yazmayan ad ("Birkenstock Arizona Terlik") hangi ayakkabı olduğunu söylemez
        return "-".join([*re.sub(r"(dunk|air force 1) low", r"\1", found[0]).split(), *colors, *rest]) if colors or len(rest) > (found[0] in GENERIC) else None
    # Modeli tanınmayan ayakkabı ancak adı bütünüyle aynıysa ve rengini de söylüyorsa eşleşir
    return "-".join([*rest, *colors]) if colors and len(words) > 3 else None


def keys(name):
    """Ayakkabının eşleştirme anahtarları. "Tech Grey (aka White Oreo)" iki ada da uyar."""
    head, *others = (" ".join(DROP.sub(" ", plain(part)).split()) for part in re.split(r"\baka\b", name, flags=re.I))
    found = model(head)
    return {k for k in (one_key(head), *(one_key(f"{found[0]} {o}") for o in others if found)) if k}


def tidy(name):
    return " ".join(re.sub(r"[“”\"″]|''|[‘’'](?=\s|$)|(?<=\s)[‘’']", " ", name).split()).strip(" -.")


def color_of(name):
    """Adda ilk geçen renk: "White Black" beyaz ayakkabıdır."""
    return next((g for w in plain(name).split() if (g := color_group(w)) != NO_COLOR), NO_COLOR)


def family(name):
    """(marka, model): sitedeki ağaçta ayakkabının yeri."""
    text = plain(name)
    return next((maker, label) for maker, label, rx in FAMILIES if rx.search(text))


def zones(labels):
    """Marka -> o markanın listede bulunan modelleri."""
    return {maker: [label for m, label, _ in FAMILIES if m == maker and label in labels] for maker in MAKERS}


def only_shoes(products):
    """Bu mağazaların bir kısmı çanta, gözlük ve giyim de satıyor. Ayakkabı, ayakkabı numarası olan üründür;
    beden yazmayan ürün ancak yalnızca ayakkabı satan mağazada ayakkabı sayılır ("mini" çanta da olur, bot da)."""
    kept = []
    for p in products:
        found = model(plain(p.name))
        # "Blazer Mid 77" ceket, "Dunk Low Denim" kot, "Dunk Low Montreal" mont değil
        text = re.sub(r"\b(denim|cargo|chain|tie|montreal|beach)\b", " ", found[1]) if found else p.name
        said = category(p.brand, p.types, "" if fold(p.source_category).startswith("tum ") else p.source_category, text)
        sizes = [s.name.strip() for c in p.colors for s in c.sizes]
        numbered = any(re.match(r"(3[4-9]|4\d)(?!\d)", s) for s in sizes)
        if not (numbered or not sizes and p.brand in ONLY_SHOES):
            continue
        # Bilinen bir sneaker modelinin adında "Shorts", "Pony Hair" geçse de o ayakkabıdır
        if said not in SHOES | {OTHER} and not (found and found[2] == "Sneaker"):
            continue
        p.category = found[2] if found else said if said in SHOES else "Sneaker"
        for c in p.colors:
            c.old_price = None  # dördünde de her ürün her gün indirimli, eski fiyat bir şey söylemiyor
            for s in c.sizes:
                s.norm = norm_size(s.name, p.category, "eu")
        kept.append(p)
    return kept


def offers(products):
    """Her ürünün her rengi ayrı bir ayakkabıdır."""
    for p in products:
        many = len(p["colors"]) > 1
        for c in p["colors"]:
            name = tidy(f"{p['name']} {c['name']}" if many else p["name"])
            yield {**p, "id": f"{p['id']}:{fold(c['name'])}" if many else p["id"], "name": name, "color": {
                **c, "name": name, "group": color_of(name), "url": c["url"] or p["url"], "shop": p["brand"]}}


def edition(key, name):
    """Jordan 1 Low'un OG ve SE sürümleri ayrı ayakkabıdır. Travis Scott'ınkilerin hepsi OG'dir."""
    found = key.startswith("jordan-1-low") and "travis" not in key and EDITION.search(plain(name))
    return f"-{found[0]}" if found else ""


def group(products):
    """Aynı ayakkabının teklifleri tek üründe, ucuzdan pahalıya. Anahtarı olmayan ayakkabı tek başına kalır."""
    root = {}

    def top(key):
        while root.setdefault(key, key) != key:
            key = root[key]
        return key

    rows = [(o, sorted(keys(o["name"]))) for o in offers(products)]
    for _, found in rows:
        for k in found[1:]:
            a, b = sorted((top(found[0]), top(k)))
            root[b] = a
    rows = [(o, found and top(found[0])) for o, found in rows]
    rows = [(o, None if key and o["brand"] in APART.get(key, ()) else key) for o, key in rows]
    # Mağazalar sürümü çoğu kez yazmaz. Ayrı ayakkabı olduğu ancak bir mağaza ikisini birden satıyorsa bellidir.
    sold = {}
    for o, key in rows:
        if key:
            sold.setdefault((key, o["brand"]), set()).add(edition(key, o["name"]))
    split = {key for (key, _), editions in sold.items() if len(editions) > 1}
    groups = {}
    for o, key in rows:
        groups.setdefault(PREFIX + key + (edition(key, o["name"]) if key in split else "") if key else o["id"], []).append(o)

    result = []
    for key, members in groups.items():
        members.sort(key=lambda o: (not o["color"]["in_stock"], o["color"]["price"]))
        best = {}
        for o in members:
            best.setdefault(o["brand"], o)
        colors = [o["color"] for o in best.values()]
        shown = next((c["group"] for c in colors if c["group"] != NO_COLOR), NO_COLOR)
        # BÜYÜK HARFLE yazılmamış ilk ad
        name = next((o["name"] for shop in SHOPS if (o := best.get(shop)) and not o["name"].isupper()), members[0]["name"])
        result.append({"id": key, "brand": members[0]["brand"], "name": name, "url": colors[0]["url"], "category": family(name)[1],
                       "colors": [{**c, "group": shown} for c in colors], "new": all(o["new"] for o in members),
                       "first_seen": min(o["first_seen"] for o in members)})
    return result
