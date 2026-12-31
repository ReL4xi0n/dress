import copy
import json
from datetime import date, timedelta
from pathlib import Path

import pytest

from bot import __main__ as cli
from bot.brands import inditex
from bot.classify import best_source
from bot.fetch import Blocked, Missing

RAW = json.loads((Path(__file__).parent / "fixtures/inditex_products.json").read_text("utf-8"))["products"]
PUFFER, JEAN, JEAN_OTHER_COLOR = RAW


def sizes(product, color):
    return {s.name: s.stock for c in product.colors if c.name == color for s in c.sizes}


def test_parse_basics():
    p = inditex.parse("pullandbear", PUFFER)
    assert (p.id, p.name, p.category) == ("pullandbear:07720509", "Dik yaka şişme mont", "Mont ve kaban")
    assert p.url == "https://www.pullandbear.com/tr/dik-yaka-sisme-mont-l07720509"
    assert [(c.name, c.group) for c in p.colors] == [("Siyah", "Siyah"), ("Haki", "Haki")]


def test_sold_out_size_is_not_in_stock_even_if_buyable():
    raw = next(s for c in PUFFER["bundleProductSummaries"][0]["detail"]["colors"] for s in c["sizes"]
               if s["visibilityValue"] == "SOLD_OUT")
    assert raw["isBuyable"] is True
    assert sizes(inditex.parse("pullandbear", PUFFER), "Haki")["S"] is False


def test_running_out_is_in_stock():
    assert sizes(inditex.parse("pullandbear", PUFFER), "Haki")["L"] is True


def test_old_price():
    c = inditex.parse("pullandbear", PUFFER).colors[0]
    assert (c.price, c.old_price) == (139000, 161000)


def test_no_discount_means_no_old_price():
    raw = copy.deepcopy(PUFFER)
    for c in raw["bundleProductSummaries"][0]["detail"]["colors"]:
        for s in c["sizes"]:
            s["oldPrice"] = None
    assert inditex.parse("pullandbear", raw).colors[0].old_price is None


@pytest.mark.parametrize("section,want", [("1", "kadin"), ("2", "erkek"), ("3", None)])
def test_section_gives_gender(section, want):
    raw = copy.deepcopy(PUFFER)
    raw["section"] = raw["bundleProductSummaries"][0]["section"] = section
    p = inditex.parse("pullandbear", raw)
    assert (p and p.gender) == want


def test_image_skips_color_swatch():
    for c in inditex.parse("pullandbear", PUFFER).colors:
        assert c.image.startswith("https://static.pullandbear.net/") and "COLOR_" not in c.image
        assert c.image.endswith("&w=563")  # asıl boy 2000 piksel


def test_repeated_size_listed_once_and_in_stock_if_any_is():
    raw = copy.deepcopy(PUFFER)
    color = next(c for c in raw["bundleProductSummaries"][0]["detail"]["colors"] if c["name"] == "Haki")
    sold_out = next(s for s in color["sizes"] if s["name"] == "S")
    color["sizes"].append({**sold_out, "visibilityValue": "SHOW"})
    haki = next(c for c in inditex.parse("pullandbear", raw).colors if c.name == "Haki")
    assert [s.stock for s in haki.sizes if s.name == "S"] == [True]


def test_image_skips_video():
    def media(url):
        return {"clazz": 1, "extraInfo": {"deliveryUrl": url}}

    xmedia = [{"path": "/505", "xmediaItems": [{"medias": [media("https://s/a.m3u8?ts=1"), media("https://s/b.jpg?ts=1")]}]}]
    assert inditex.image(xmedia, "505") == "https://s/b.jpg?ts=1&w=563"


def test_long_photo_path_and_missing_name():
    raw = copy.deepcopy(PUFFER)
    raw["name"] = None
    item = raw["bundleProductSummaries"][0]
    item["name"], item["familyName"] = None, "Spor Ayakkabılar"
    for block in item["detail"]["xmedia"]:
        block["path"] = "/2027/V/1/2/p/2008/940" + block["path"]
    p = inditex.parse("pullandbear", raw)
    assert p.name == "Spor Ayakkabılar" and all(c.image for c in p.colors)


class FakeClient:
    def __init__(self):
        self.asked = []

    def json(self, url, **kw):
        if "productsArray" in url:
            self.asked.append(url)
            return {"products": [{"description": "Item not found", "key": "_ERR_PRODUCT_NOT_FOUND"}, *RAW]}
        if "/product?" in url:
            return {"productIds": [p["id"] for p in RAW]}
        men = [{"id": 1, "name": "Yeni", "viewCategoryId": 0},
               {"id": 2, "name": "Jean", "viewCategoryId": 22},
               {"id": 3, "name": "Hediye kartı", "viewCategoryId": 0}]
        return {"categories": [{"id": 9, "name": "KADIN", "nameEn": "WOMAN", "subcategories": [{"id": 8, "name": "x"}]},
                               {"id": 10, "name": "ERKEK", "nameEn": "MAN", "subcategories": men}]}


def test_same_product_in_two_categories_and_colors_once():
    client = FakeClient()
    products = inditex.scrape("pullandbear", client)
    assert sorted(p.id for p in products) == ["pullandbear:07660517", "pullandbear:07720509"]
    jean = next(p for p in products if p.id.endswith("07660517"))
    assert sorted(c.name for c in jean.colors) == ["Beyaz", "Orta mavi", "Tütün kahvesi"]
    assert len(client.asked) == 1


def test_removed_category_is_skipped():
    class Client(FakeClient):
        def json(self, url, **kw):
            if "/category/8/product" in url:
                raise Missing(url)
            return super().json(url, **kw)

    assert len(inditex.scrape("pullandbear", Client())) == 2


def test_best_source_prefers_last_meaningful_name():
    assert best_source(["Yeni", "Giyim", "Kargo Pantolon", "Çok satanlar"]) == "Kargo Pantolon"
    assert best_source(["Yeni", "Party"]) == "Yeni"


def test_failed_scrape_exits_1_and_writes_nothing(tmp_path, monkeypatch):
    def boom():
        raise Blocked("403")

    monkeypatch.setitem(cli.BRANDS, "bershka", boom)
    with pytest.raises(SystemExit) as e:
        cli.main(["scrape", "bershka", "--out", str(tmp_path)])
    assert e.value.code == 1 and not list(tmp_path.iterdir())


def test_scrape_writes_products(tmp_path, monkeypatch):
    monkeypatch.setitem(cli.BRANDS, "pullandbear", lambda: [inditex.parse("pullandbear", PUFFER)])
    cli.main(["scrape", "pullandbear", "--out", str(tmp_path)])
    data = json.loads((tmp_path / "pullandbear.json").read_text("utf-8"))
    assert data[0]["colors"][0]["sizes"][0] == {"name": "XS", "stock": True, "norm": "XS"}


@pytest.mark.parametrize("days,new", [(0, True), (30, True), (31, False), (-3, False)])
def test_new_comes_from_availability_date(days, new):
    day = date.today() - timedelta(days=days)
    assert inditex.parse("pullandbear", {**PUFFER, "availabilityDate": f"{day} 00:00:00"}).new is new
