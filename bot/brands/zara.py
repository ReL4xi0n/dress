import re

from ..classify import both, category, color_group, fold
from ..model import Color, Product

BASE = "https://www.zara.com/tr/tr"
SECTIONS = {"MAN": "erkek", "WOMAN": "kadin"}
# Zara Home ve seyahat dallarının anahtarında HOMBRE ya da MUJER geçmez. Kişiye özel liste girişsiz 500 döner.
OURS = re.compile(r"(HOMBRE|MUJER)(?!.*(GIFTCARD|PERSO(NALIZED)?$|PERSONALIZED))")
NEW = re.compile(r"\byeni (urunler|gelenler)|\bthe new\b")


def components(listing):
    for group in listing["productGroups"]:
        for element in group.get("elements") or []:
            for c in element.get("commercialComponents") or []:
                if c.get("kind") != "Marketing" and c.get("seo") and c.get("detail"):
                    yield c


def parse(raw, source=""):
    if raw.get("sectionName") not in SECTIONS:
        return None
    types = [t for t in (raw.get("familyName"), raw.get("subfamilyName")) if t]
    colors = []
    for c in raw["detail"].get("colors") or []:
        price = c.get("price") or raw.get("price")
        if not price:
            continue
        old = c.get("oldPrice") or 0
        stills = [m["url"] for m in c.get("xmedia") or [] if m.get("type") == "image" and m.get("url")]
        image = ((c.get("pdpMedia") or {}).get("url") or next(iter(stills), "")).replace("{width}", "563")
        in_stock = (c.get("availability") or "").lower() == "in_stock"
        colors.append(Color(c["name"], color_group(c["name"]), image, price, old if old > price else None, in_stock))
    if not colors:
        return None
    seo = raw["seo"]
    return Product(f"zara:{seo['seoProductId']}", "zara", raw["name"],
                   f"{BASE}/{seo['keyword']}-p{seo['seoProductId']}.html",
                   category("zara", types, source, raw["name"]), source, colors,
                   gender=SECTIONS[raw["sectionName"]], types=types)


def scrape(client):
    tree = client.json(f"{BASE}/categories?ajax=true")
    products, seen = {}, set()

    def visit(node):
        if not OURS.search(node.get("key") or ""):
            return
        cat_id = node.get("redirectCategoryId") or node["id"]
        if "products-category-view" in (node.get("layout") or "") and cat_id not in seen:
            seen.add(cat_id)
            for raw in components(client.json(f"{BASE}/category/{cat_id}/products?ajax=true")):
                p = parse(raw, node.get("name") or "")
                if not p:
                    continue
                known = products.setdefault(p.id, p)
                known.gender = both(known.gender, p.gender)
                known.new = known.new or bool(NEW.search(fold(node.get("name") or "")))
                have = {c.name for c in known.colors}
                known.colors += [c for c in p.colors if c.name not in have]
        # Üst başlığın listesi yalnızca bir vitrin olabilir ("Koleksiyon" 8 ürün, altında 3.000): altlara her zaman inilir
        for sub in node.get("subcategories") or []:
            visit(sub)

    for root in tree["categories"]:
        if root.get("sectionName") in SECTIONS:
            for sub in root.get("subcategories") or []:
                visit(sub)
    return list(products.values())
