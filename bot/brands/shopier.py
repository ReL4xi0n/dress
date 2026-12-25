"""Shopier altyapısındaki mağazalar: Lod Blan, Three Stars. Liste, sayfanın kendi kullandığı arama isteğinden gelir."""
import re
from html import unescape
from urllib.parse import urlencode

from ..classify import category, color_group, norm_size
from ..model import Color, Product, Size

SHOPS = {"lodblan": "lodblan", "bythreestars": "ByThreeStars"}
BASE = "https://www.shopier.com"
IMAGES = "https://cdn.shopier.app/pictures_mid/"
PAGE = 100
DELAY = 6  # sık istekte 403 veriyor


def parse(brand, raw, sizes):
    if raw["price"]["price_code"] != "TL":
        raise RuntimeError(f"fiyat TL değil: {raw['price']['price_code']} {raw['link']}")
    name = re.sub(r"\s+", " ", unescape(raw["name"])).strip()
    price, full = raw["price"]["masterpass_amount"], (raw.get("original_price") or {}).get("masterpass_amount") or 0
    cat, group = category(brand, [], "", name), color_group(name)
    return Product(f"{brand}:{raw['id']}", brand, name, raw["link"], cat, "", [
        Color(group, group, IMAGES + raw["primary_image"], price, full if full > price else None,
              not raw["labels"]["out_of_stock"]["enabled"], [Size(s, True, norm_size(s, cat, "eu")) for s in sizes])],
        new=raw["labels"]["new"]["enabled"])


def scrape(brand, client):
    shop = SHOPS[brand]
    home = f"{BASE}/{shop}"
    token = re.search(r'csrf-token" content="([^"]+)', client.text(home, must_contain="csrf-token"))[1]

    def ask(what, data=""):
        return client.json(f"{BASE}/s/api/v1/{what}/{shop}", data=data, headers={
            "X-CSRF-TOKEN": token, "X-Requested-With": "XMLHttpRequest", "Referer": home,
            "Content-Type": "application/x-www-form-urlencoded"})

    def products(*boxes):
        offset, more = 0, True
        while more:
            # Adları yanıltıcı: "start" kaç ürün istendiği, "offset" nereden başlandığı
            fields = [("start", PAGE), ("offset", offset), ("filter", 0), ("sort", 0), ("filterMinPrice", ""),
                      ("filterMaxPrice", ""), ("datesort", ""), ("pricesort", ""), ("value", "")]
            reply = ask("search_product", urlencode([*fields, *(("activeCheckBoxes[]", b) for b in boxes)]))
            yield from reply.get("products") or []
            offset, more = offset + PAGE, reply.get("show_more")

    raws = {r["id"]: r for r in products()}
    # Liste bedenleri söylemiyor. Ürün sayfalarını tek tek açmak yerine her beden için liste bir kez süzülür.
    sizes = {}
    for variation in ask("get_filter_sorting")["filter_sorting"].get("variations") or []:
        for size in variation["sub_variations"]:
            name = size["sub_variation_name"].strip()
            if re.fullmatch(r"\d{2}([.,]\d)?", name):
                for r in products(size["data_id"]):
                    sizes.setdefault(r["id"], {})[name] = True
    return [parse(brand, r, sorted(sizes.get(pid, {}))) for pid, r in raws.items()]
