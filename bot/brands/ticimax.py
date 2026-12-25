"""Ticimax altyapısındaki mağazalar: Mattwear, Hafka, Flawwear, Slatra."""
import json
import re
import tomllib
from pathlib import Path
from urllib.parse import urlencode

from ..classify import NO_COLOR, best_source, category, color_group, fold, listed_gender, norm_size
from ..model import Color, Product, Size

SHOPS = tomllib.loads((Path(__file__).parent / "ticimax.toml").read_text("utf-8"))
PAGE = 100
NEW_COUNT = 30


def model(html, name):
    """Sayfanın içindeki "var <name> = {...}" verisi."""
    start = re.search(rf"\b{name}\s*=\s*(?=\{{)", html).end()
    return json.JSONDecoder().raw_decode(html[start:])[0]


def kurus(text):
    """"₺1.049,00" -> 104900"""
    digits = re.sub(r"[^\d,]", "", text or "")
    return round(float(digits.replace(",", ".")) * 100) if digits else 0


def is_size(type_name):
    return not re.search(r"renk|color", fold(type_name or ""))


def options(raw):
    """Listedeki seçenekler: [(renk ya da None, [(beden, stokta mı)])]. Renk varsa bedenler onun altında."""
    values = raw.get("variantTypeValues") or []
    sizes = lambda vs: [(v["name"], v["stockAmount"] > 0) for v in vs]
    if values and is_size(values[0]["typeName"]):
        return [(None, sizes(values))]
    return [(v["name"], sizes(v.get("subVariantValues") or [])) for v in values]


def page_options(detail):
    """Ürün sayfasındaki seçenekler. Bu mağazalarda her rengin kendi sayfası var."""
    values = detail.get("productVariantData") or []
    color = next((v["tanim"] for v in values if not is_size(v["ekSecenekTipiTanim"])), None)
    sizes = {}
    for v in values:
        if is_size(v["ekSecenekTipiTanim"]):
            sizes[v["tanim"]] = sizes.get(v["tanim"], False) or v["stokAdedi"] > 0
    return [(color, list(sizes.items()))]


def parse(brand, shop, raw, source, found, women=False, men=True):
    name = re.sub(r"\s+", " ", raw["name"]).strip()
    if raw["currencyISOCode"] != "TRY":
        raise RuntimeError(f"fiyat TL değil: {raw['currencyISOCode']} {raw['url']}")
    price, full = kurus(raw["productCartPriceStr"]), kurus(raw["productSellPriceStr"])
    if not price:
        return None
    cat, group = category(brand, [], source, name), color_group(name)
    gender = listed_gender(name, women, men)
    image = re.sub(r"/cdn-cgi/image/[^/]+", "", raw["imageThumbPath"]).replace(
        "ticimax.cloud/", "ticimax.cloud/cdn-cgi/image/width=600,quality=85/", 1)
    colors = []
    for color_name, sizes in found or [(None, [])]:
        # Renk alanı bazen yanlış ("Gri Hoodie" için "Kahverengi"): tek renkte ürün adı daha doğru söyler
        own = group if group != NO_COLOR and len(found) < 2 else color_group(color_name or "")
        colors.append(Color(color_name or own, own, image, price, full if full > price else None,
                            any(s for _, s in sizes) if sizes else raw["inStock"],
                            [Size(s, stock, norm_size(s, cat, "inch", gender)) for s, stock in sizes]))
    return Product(f"{brand}:{raw['productId']}", brand, name, shop["base"] + raw["url"], cat, source, colors, gender=gender)


def rows(client, base, target):
    page = 1
    while True:
        query = urlencode({
            "c": "trtry0", "PageType": 1, "PageId": target, "FilterJson": json.dumps({"CategoryIdList": [target]}),
            "PagingJson": json.dumps({"PageItemCount": PAGE, "PageNumber": page,
                                      "OrderBy": "EKLEMETARIHI", "OrderDirection": "DESC"})})
        reply = client.json(f"{base}/api/product/GetProductList?{query}")
        if reply.get("isError"):
            raise RuntimeError(f"Ticimax hatası: {reply.get('errorMessage')}")
        yield from reply["products"]
        if page * PAGE >= reply["totalProductCount"]:
            return
        page += 1


def scrape(brand, client, shop=None):
    shop = shop or SHOPS[brand]
    raws, names, women, men = {}, {}, set(), set()
    for slug in [*shop["categories"], *shop.get("women", [])]:
        page = model(client.text(f"{shop['base']}/{slug}", must_contain="productsModel"), "productsModel")
        for raw in rows(client, shop["base"], page["targetId"]):
            if not raw["inStock"]:
                continue
            raws[raw["productId"]] = raw
            (women if slug in shop.get("women", []) else men).add(raw["productId"])
            seen = names.setdefault(raw["productId"], [])
            for title in (page["pageName"], raw.get("category") or ""):
                if title and title not in seen:
                    seen.append(title)
    # Mağazaların kendi "yeni" işareti ya hiç yok ya da her üründe var: en son eklenenler alınır
    new = set(sorted(raws, reverse=True)[:NEW_COUNT])
    products = []
    for pid, raw in raws.items():
        if shop.get("pages"):
            found = page_options(model(client.text(shop["base"] + raw["url"], must_contain="productDetailModel"),
                                       "productDetailModel"))
        else:
            found = options(raw)
        if p := parse(brand, shop, raw, best_source(names[pid]), found, pid in women, pid in men):
            p.new = pid in new
            products.append(p)
    return products
