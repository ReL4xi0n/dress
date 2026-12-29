"""Shopify altyapısındaki mağazalar: Junior Crime, LNT Step, Oath İstanbul, Voyant, Witth, Vamos. Ürünlerin tamamı products.json içinde."""
import re
from datetime import datetime

from ..classify import NO_COLOR, category, color_group, fold, listed_gender, norm_size
from ..model import Color, Product, Size, is_recent

SHOPS = {"juniorcrime": "https://juniorcrime.com", "lntstep": "https://lntstep.com",
         "oath": "https://oathistanbul.com", "voyant": "https://shopvoyant.com", "witth": "https://witth.store",
         "vamos": "https://vamosclo.com"}
UNISEX = {"witth"}  # kadın bölümü yok, aynı parçayı iki cinsiyette modelle çekiyor
PAGE = 250


def kurus(text):
    return round(float(text or 0) * 100)


def parse(brand, base, raw):
    name = re.sub(r"\s+", " ", raw["title"]).strip()
    tags = fold(" ".join(raw.get("tags") or []))
    kinds = [fold(o["name"]) for o in raw["options"]]
    at = lambda v, kind: v[f"option{kinds.index(kind) + 1}"] if kind in kinds else None
    size_kind = next((k for k in kinds if re.search(r"beden|boyut|size|numara", k)), None)
    cat, group = category(brand, [raw.get("product_type") or ""], "", name), color_group(name)
    women = "kadin" in tags or cat == "Etek" or bool(re.search(r"\(w\)|\bcorset|\bbaby tee", fold(name)))
    shared = brand in UNISEX and not women
    colors = {}
    for v in raw["variants"]:
        price, full = kurus(v["price"]), kurus(v.get("compare_at_price"))
        if not price:
            continue
        color_name = at(v, "renk") or at(v, "color") or group
        c = colors.get(color_name)
        if not c:
            photo = next((i for i in raw["images"] if v["id"] in i["variant_ids"]), next(iter(raw["images"]), None))
            own = color_group(color_name)
            image = photo["src"] + ("&" if "?" in photo["src"] else "?") + "width=600" if photo else ""
            c = colors[color_name] = Color(color_name, group if own == NO_COLOR else own, image, price,
                                           full if full > price else None, False)
        c.in_stock = c.in_stock or v["available"]
        if size := size_kind and at(v, size_kind):
            c.sizes.append(Size(size, v["available"], norm_size(size, cat, "inch")))
    if not colors:
        return None
    return Product(f"{brand}:{raw['id']}", brand, name, f"{base}/products/{raw['handle']}", cat, "",
                   list(colors.values()),
                   new=is_recent(datetime.fromisoformat(raw["published_at"]).date()),
                   gender=listed_gender(name, women or shared, not women or "erkek" in tags),
                   types=[raw.get("product_type") or ""])


def scrape(brand, client, base=None):
    base = base or SHOPS[brand]
    # products.json para birimini söylemiyor, ana sayfa söylüyor
    if not re.search(r'Shopify\.currency = \{"active":"TRY"', client.text(f"{base}/?country=TR", must_contain="Shopify")):
        raise RuntimeError("fiyatlar TL değil")
    products, page = [], 1
    while True:
        raws = client.json(f"{base}/products.json?limit={PAGE}&page={page}")["products"]
        products += [p for raw in raws if (p := parse(brand, base, raw))]
        if len(raws) < PAGE:
            return products
        page += 1
