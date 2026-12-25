"""T-Soft altyapısındaki mağazalar: Soldoutclo. Ürün verisi ve bedenler listenin HTML'inde."""
import json
import re

from ..classify import category, color_group, listed_gender, norm_size
from ..model import Color, Product, Size

SHOPS = {"soldoutclo": ("https://www.soldoutclo.com", "tum-urunler")}
NEW_COUNT = 30
MAX_PAGES = 100
DATA = re.compile(r"PRODUCT_DATA\.push\(JSON\.parse\('(.*?)'\)\)")
SIZE = re.compile(r'<div [^>]*data-pid="(\d+)"[^>]*data-type="([^"]*)"[^>]*data-instock="(\d)"')


def read(html):
    """Sayfadaki ürünler. Veri, JavaScript metni içinde kaçışlı JSON."""
    return [json.loads(re.sub(r"\\(.)", r"\1", text)) for text in DATA.findall(html)]


def parse(brand, base, raw, sizes):
    name = re.sub(r"\s+", " ", raw["name"]).strip()
    if raw["currency"] != "TL":
        raise RuntimeError(f"fiyat TL değil: {raw['currency']} {raw['url']}")
    if " + " in name:  # hazır kombin
        return None
    price, full = round(float(raw["total_sale_price"]) * 100), round(float(raw["total_base_price"]) * 100)
    if not price:
        return None
    source = raw.get("category") or ""
    cat, group = category(brand, [], source, name), color_group(name)
    stock = any(s for _, s in sizes) if sizes else bool(raw["available"])
    return Product(f"{brand}:{raw['id']}", brand, name, base + raw["url"], cat, source,
                   [Color(group, group, raw["image"], price, full if full > price else None, stock,
                          [Size(s, ok, norm_size(s, cat, "inch")) for s, ok in sizes])],
                   gender=listed_gender(name, False, True))


def pages(client, url):
    """Son sayfa eksik doludur. Tam doluysa bir sonrakinin adresi 404 verir."""
    full = None
    for page in range(1, MAX_PAGES):
        try:
            html = client.text(url + (f"?pg={page}" if page > 1 else ""), must_contain="PRODUCT_DATA")
        except RuntimeError as e:
            if page > 1 and "HTTP 404" in str(e):
                return
            raise
        found = read(html)
        yield html, found
        full = full or len(found)
        if len(found) < full:
            return


def scrape(brand, client):
    base, slug = SHOPS[brand]
    raws, sizes = {}, {}
    for html, found in pages(client, f"{base}/{slug}"):
        raws |= {r["id"]: r for r in found}
        for pid, size, stock in SIZE.findall(html):
            sizes.setdefault(pid, {})[size.strip()] = stock == "1"
    new = set(sorted(raws, key=int, reverse=True)[:NEW_COUNT])
    products = []
    for pid, raw in raws.items():
        if p := parse(brand, base, raw, list(sizes.get(pid, {}).items())):
            p.new = pid in new
            products.append(p)
    return products
