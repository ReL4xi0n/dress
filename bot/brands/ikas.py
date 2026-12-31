"""ikas altyapısındaki mağazalar: VOID, The Dad, Hypetr, Lute Urban Store, Serline, WesWear, ThatWay, Ghost Wear, Point2124, Mushroom, Sneaker Life."""
import json
import re
import sys
import tomllib
from itertools import islice
from pathlib import Path

from ..classify import best_source, category, color_group, fold, listed_gender, norm_size
from ..fetch import Missing
from ..model import Color, Product, Size

HERE = Path(__file__).parent
SHOPS = tomllib.loads((HERE / "ikas.toml").read_text("utf-8"))
QUERY = (HERE / "ikas.graphql").read_text("utf-8")
API = "https://api.myikas.com/api/sf/graphql?op=searchProducts"
PAGE = 100
NEW_COUNT = 30
REF = "__ikasRef"


def page_config(html):
    """Sayfanın içinde gelen mağaza ve kategori bilgisi."""
    config = {k: re.search(rf'"{k}":"([^"]+)"', html)[1]
              for k in ("apiKey", "storefrontId", "salesChannelId", "merchantId")}
    start = re.search(r'"pageSpecificData":(?=\{)', html).end()
    read = json.JSONDecoder().raw_decode
    spec, _ = read(html[start:])
    if REF in spec:  # yeni sayfalarda nesneler "t" tablosunda duruyor, yerlerinde sıra numaraları var
        table, _ = read(html[html.index('({"t":[') + 6:])
        real = lambda x: table[x[REF]] if REF in x else x
        spec = real(spec)
        spec["categoryPathItems"] = [real(i) for i in spec.get("categoryPathItems") or []]
    path = [i.get("name") or "" for i in spec.get("categoryPathItems") or []]
    return {**config, "categoryId": spec["id"], "name": spec["name"], "path": path}


def parse(brand, shop, merchant, raw, source="", women=False, men=True):
    if raw.get("type") != "PHYSICAL":  # "kombin" paketleri
        return None
    values, color_type, size_type = {}, None, None
    for t in raw.get("productVariantTypes") or []:
        kind = t["variantType"]
        values |= {v["id"]: v["name"] for v in kind["values"]}
        if kind.get("selectionType") == "COLOR":
            color_type = kind["id"]
        else:
            size_type = kind["id"]
    name = re.sub(r"\s+", " ", raw["name"]).strip()
    gender = listed_gender(name, women, men)
    group = color_group(name)
    # başlık listelenen rengin adıyla bitiyor: "SKILL DESENLİ TRİKO - YEŞİL"
    head, dash, tail = name.rpartition(" - ")
    if dash and tail in values.values():
        name = head.strip()
    cat = category(brand, [], source, name)

    colors = {}
    for v in raw["variants"]:
        picked = {x["variantTypeId"]: values.get(x["variantValueId"], "") for x in v.get("variantValues") or []}
        price = (v.get("prices") or [{}])[0]
        if not price.get("sellPrice"):
            continue
        full, sale = round(price["sellPrice"] * 100), round((price.get("discountPrice") or 0) * 100)
        now = sale or full
        stock = v.get("isActive") is not False and (
            bool(v.get("sellIfOutOfStock")) or sum(s.get("stockCount") or 0 for s in v.get("stocks") or []) > 0)
        color_name = picked.get(color_type) or group
        c = colors.get(color_name)
        if not c:
            c = colors[color_name] = Color(color_name, color_group(color_name), "", now, full if full > now else None, False)
        photos = [i for i in v.get("images") or [] if not i.get("isVideo")]
        if photos and not c.image:
            photo = next((i for i in photos if i.get("isMain")), photos[0])
            c.image = f"https://cdn.myikas.com/images/{merchant}/{photo['id']}/image_540.webp"
        c.in_stock = c.in_stock or stock
        if size := picked.get(size_type):
            c.sizes.append(Size(size, stock, norm_size(size, cat, shop["scale"], gender)))
    if not colors:
        return None
    return Product(f"{brand}:{raw['id']}", brand, name, f"{shop['base']}/{raw['metaData']['slug']}",
                   cat, source, list(colors.values()), gender=gender)


def rows(client, base, config, order=("MANUAL_SORT", "ASC")):
    page = 1
    while True:
        query = {"locale": "tr", "page": page, "perPage": PAGE, "filterList": [], "facetList": [],
                 "categoryIdList": [config["categoryId"]], "salesChannelId": config["salesChannelId"], "query": "",
                 "order": [{"direction": order[1], "type": order[0]}], "showStockOption": "SHOW_OUT_OF_STOCK_AT_END"}
        reply = client.json(API, json={"query": QUERY, "variables": {"input": query}},
                            headers={"x-api-key": config["apiKey"], "x-sfid": config["storefrontId"], "Origin": base})
        found = (reply.get("data") or {}).get("searchProducts")
        if not found:
            raise RuntimeError(f"ikas hatası: {str(reply.get('errors'))[:200]}")
        yield from found["results"]
        if page * PAGE >= found["totalCount"]:
            return
        page += 1


def open_category(client, shop, slug):
    """Kategorinin bilgisi, mağaza kategoriyi kaldırdıysa None."""
    try:
        return page_config(client.text(f"{shop['base']}/{slug}", must_contain='"apiKey"'))
    except Missing as e:
        print(f"kategori atlandı: {e}", file=sys.stderr)


def scrape(brand, client, shop=None):
    shop = shop or SHOPS[brand]
    raws, names, women, men = {}, {}, set(), set()
    for slug in shop["categories"]:
        config = open_category(client, shop, slug)
        if not config:
            continue
        side = women if any("kadin" in fold(n) for n in [*config["path"], config["name"]]) else men
        for raw in rows(client, shop["base"], config):
            raws[raw["id"]] = (config["merchantId"], raw)
            side.add(raw["id"])
            seen = names.setdefault(raw["id"], [])
            if config["name"] not in seen:
                seen.append(config["name"])
    # Mağazalar neredeyse her şeyi "yeni" listesinde tutuyor (VOID'de 400 ürünün 393'ü) ve createdAt boş geliyor,
    # o yüzden en son eklenenler alınır. Liste yalnızca işaretler, ürün eklemez: içinde kadın ürünleri de var.
    new = set()
    if (slug := shop.get("new")) and (config := open_category(client, shop, slug)):
        latest = islice(rows(client, shop["base"], config, ("CREATED_AT", "DESC")), PAGE)
        new = set(list(dict.fromkeys(raw["id"] for raw in latest))[:NEW_COUNT])
    products = []
    for pid, (merchant, raw) in raws.items():
        if p := parse(brand, shop, merchant, raw, best_source(names[pid]), pid in women or shop.get("unisex"), pid in men):
            p.new = pid in new
            products.append(p)
    return products
