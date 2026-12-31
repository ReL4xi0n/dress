"""Bershka ve Pull&Bear: ikisi de aynı Inditex servisini kullanıyor."""
import re
import sys
from datetime import date

from ..classify import best_source, both, category, color_group, norm_size
from ..fetch import Missing
from ..model import Color, Product, Size, is_recent

SHOPS = {
    "bershka": ("https://www.bershka.com", "44109521", "40259537"),
    "pullandbear": ("https://www.pullandbear.com", "25009521", "20309459"),
}
Q = "languageId=-43&appId=1"
SECTIONS = {"1": "kadin", "2": "erkek"}
ROOTS = ("MEN", "MAN", "WOMEN", "WOMAN")
SKIP = re.compile(r"footer|hediye kart|fitting|newsletter|yard[iı]m|mmbrs", re.I)
BATCH = 20


def adult_categories(tree):
    """Erkek ve kadın bölümlerinin bütün alt kategorileri: (istek numarası, ad)."""
    found = {}

    def walk(node):
        if SKIP.search(node.get("name") or ""):
            return
        found[node.get("viewCategoryId") or node["id"]] = node.get("name") or ""
        for sub in node.get("subcategories") or []:
            walk(sub)

    for root in tree["categories"]:
        if (root.get("nameEn") or "").upper() in ROOTS:
            for sub in root.get("subcategories") or []:
                walk(sub)
    return found


def image(xmedia, color_id):
    for block in xmedia:
        if block["path"].endswith(f"/{color_id}"):
            for item in block["xmediaItems"]:
                for media in item["medias"]:
                    url = media["extraInfo"].get("deliveryUrl") or ""
                    # clazz 2 küçük renk karesi, m3u8 video
                    if media["clazz"] == 1 and url and ".m3u8" not in url:
                        return f"{url}&w=563"
    return ""


def parse(brand, raw, source=""):
    item = (raw.get("bundleProductSummaries") or [raw])[0]
    code = re.search(r"-l(\d+)$", raw.get("productUrl") or item.get("productUrl") or "")
    gender = SECTIONS.get(raw.get("section") or item.get("section"))
    if not gender or not code:
        return None
    types = [t.strip() for t in (item.get("familyName"), item.get("subFamilyName")) if t and t.strip()]
    name = raw.get("name") or item.get("name") or types[0]
    cat = category(brand, types, source, name)
    colors = []
    for c in item["detail"]["colors"]:
        priced = [s for s in c["sizes"] if s.get("price")]
        if not priced:
            continue
        cheapest = min(priced, key=lambda s: int(s["price"]))
        price, old = int(cheapest["price"]), int(cheapest.get("oldPrice") or 0)
        # isBuyable tükenen bedende de true geliyor, stok visibilityValue'da
        stock = {}  # aynı beden farklı kalıplarla iki kez gelebiliyor
        for s in priced:
            stock[s["name"]] = stock.get(s["name"], False) or s.get("visibilityValue") in ("SHOW", "RUNNING_OUT")
        sizes = [Size(size, there, norm_size(size, cat, "eu", gender)) for size, there in stock.items()]
        colors.append(Color(c["name"], color_group(c["name"]), image(item["detail"]["xmedia"], c["id"]),
                            price, old if old > price else None, any(s.stock for s in sizes), sizes))
    if not colors:
        return None
    url = f"{SHOPS[brand][0]}/tr/{raw.get('productUrl') or item['productUrl']}"
    added = (raw.get("availabilityDate") or item.get("availabilityDate") or "")[:10]
    return Product(f"{brand}:{code[1]}", brand, name, url, cat, source, colors,
                   new=bool(added) and is_recent(date.fromisoformat(added)),
                   gender=gender, types=types)


def scrape(brand, client):
    base, store, catalog = SHOPS[brand]
    api = f"{base}/itxrest/{{}}/catalog/store/{store}/{catalog}"
    tree = client.json(f"{api.format(2)}/category?{Q}&typeCatalog=1")
    names = {}
    for cat_id, name in adult_categories(tree).items():
        try:
            listing = client.json(f"{api.format(3)}/category/{cat_id}/product?{Q}&showProducts=false")
        except Missing as e:  # menüde duran ama kaldırılmış liste
            print(f"{brand}: kategori atlandı, {name}: {e}", file=sys.stderr)
            continue
        for pid in listing["productIds"]:
            names.setdefault(pid, []).append(name)

    products = {}
    ids = list(names)
    for i in range(0, len(ids), BATCH):
        joined = "%2C".join(map(str, ids[i:i + BATCH]))
        for raw in client.json(f"{api.format(3)}/productsArray?{Q}&productIds={joined}")["products"]:
            if "id" not in raw:  # listede duran ama kaldırılmış ürün: "Item not found"
                continue
            p = parse(brand, raw, best_source(names.get(raw["id"], [])))
            if not p:
                continue
            # aynı ürün her rengi için ayrı numarayla gelebiliyor
            known = products.setdefault(p.id, p)
            have = {c.name for c in known.colors}
            known.colors += [c for c in p.colors if c.name not in have]
            known.new = known.new or p.new
            known.gender = both(known.gender, p.gender)
    return list(products.values())
