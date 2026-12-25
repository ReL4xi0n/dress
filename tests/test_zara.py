import copy
import json
from pathlib import Path

import pytest

from bot.brands import zara

RAW = json.loads((Path(__file__).parent / "fixtures/zara_products.json").read_text("utf-8"))
FIRST = RAW["productGroups"][0]["elements"][0]["commercialComponents"][0]


def node(id, name="X", subs=(), key="I2024-HOMBRE-X", layout="products-category-view", redirect=None):
    return {"id": id, "name": name, "key": key, "layout": layout, "redirectCategoryId": redirect, "subcategories": list(subs)}


class FakeClient:
    def __init__(self, tree, listings):
        self.tree, self.listings, self.asked = tree, listings, []

    def json(self, url, **kw):
        if "/categories?" in url:
            return {"categories": [{"id": 0, "name": "KADIN", "sectionName": "WOMAN", "subcategories": [node(99, key="I2024-MUJER-X")]},
                                   {"id": 1, "name": "ERKEK", "sectionName": "MAN", "subcategories": self.tree}]}
        cat = int(url.split("/category/")[1].split("/")[0])
        self.asked.append(cat)
        return self.listings.get(cat, {"productGroups": []})


def test_parse_basics():
    p = zara.parse(FIRST)
    assert (p.id, p.category) == ("zara:01221767", "Pantolon")
    assert p.url == "https://www.zara.com/tr/tr/100-yun-regular-fit-takim-pantolonu-p01221767.html"
    c = p.colors[0]
    assert (c.name, c.group, c.price, c.old_price, c.in_stock, c.sizes) == ("Siyah", "Siyah", 489000, None, True, [])
    assert c.image.endswith("&w=563")


def test_photo_falls_back_to_first_still_image():
    raw = copy.deepcopy(FIRST)
    raw["detail"]["colors"][0] |= {"pdpMedia": None, "xmedia": [
        {"type": "hls", "url": "https://static.zara.net/a/master.m3u8"},
        {"type": "image", "url": "https://static.zara.net/b.jpg?ts=1&w={width}"}]}
    assert zara.parse(raw).colors[0].image == "https://static.zara.net/b.jpg?ts=1&w=563"


def test_old_price_only_when_higher():
    raw = copy.deepcopy(FIRST)
    raw["detail"]["colors"][0] |= {"price": 100000, "oldPrice": 150000}
    assert zara.parse(raw).colors[0].old_price == 150000
    raw["detail"]["colors"][0]["oldPrice"] = 100000
    assert zara.parse(raw).colors[0].old_price is None


def test_marketing_tiles_skipped():
    assert len(list(zara.components(RAW))) == 2


def test_coming_soon_not_in_stock():
    raw = copy.deepcopy(FIRST)
    raw["detail"]["colors"][0]["availability"] = "coming_soon"
    assert zara.parse(raw).colors[0].in_stock is False


def test_uppercase_IN_STOCK_counts():
    raw = copy.deepcopy(FIRST)
    raw["detail"]["colors"][0]["availability"] = "IN_STOCK"
    assert zara.parse(raw).colors[0].in_stock is True


def test_section_gives_gender():
    assert [zara.parse({**FIRST, "sectionName": s}).gender for s in ("MAN", "WOMAN")] == ["erkek", "kadin"]
    assert zara.parse({**FIRST, "sectionName": "KID"}) is None


def test_product_in_both_sections_is_unisex():
    women = copy.deepcopy(RAW)
    for group in women["productGroups"]:
        for element in group["elements"]:
            for c in element.get("commercialComponents") or []:
                c["sectionName"] = "WOMAN"
    assert {p.gender for p in zara.scrape(FakeClient([node(5)], {5: RAW, 99: women}))} == {"unisex"}
    assert {p.gender for p in zara.scrape(FakeClient([node(5)], {5: RAW}))} == {"erkek"}


def test_descends_even_when_parent_has_products():
    client = FakeClient([node(10, subs=[node(11)]), node(20, subs=[node(21)])], {10: RAW, 21: RAW})
    products = zara.scrape(client)
    assert client.asked == [99, 10, 11, 20, 21]  # üst liste yalnızca bir vitrin olabilir
    assert len(products) == 2


def test_follows_redirect_and_skips_other_departments():
    client = FakeClient([node(10, redirect=77), node(30, key="V2025-ZARA_HOME_EXTERNAS"),
                         node(50, key="I2024-HOMBRE-PERSONALIZED_SPACE-COLLECTION"),
                         node(40, layout="marketing-content-view", subs=[node(41)])], {77: RAW})
    zara.scrape(client)
    assert client.asked == [99, 77, 41]


def test_reply_without_product_groups_is_an_error():
    with pytest.raises(KeyError):
        zara.scrape(FakeClient([node(10)], {10: {"message": "verify"}}))


def test_new_category_marks_products_new():
    tree = [node(5, "PANTOLON"), node(6, "YENi GELENLER")]
    assert not any(p.new for p in zara.scrape(FakeClient(tree[:1], {5: RAW})))
    assert all(p.new for p in zara.scrape(FakeClient(tree, {5: RAW, 6: RAW})))
