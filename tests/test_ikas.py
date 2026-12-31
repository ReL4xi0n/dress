import copy
import json
from pathlib import Path

import pytest

from bot.brands import ikas
from bot.classify import fold
from bot.fetch import Missing

RAW = json.loads((Path(__file__).parent / "fixtures/ikas_product.json").read_text("utf-8"))
SHOP = {"base": "https://thedad.com.tr", "scale": "inch"}
MERCHANT = "ce328a2a-c8e7-43a3-abc2-3b02e7f907f7"
FIELDS = ('"apiKey":"key","merchantId":"%s","storefrontId":"sf","salesChannelId":"sc",' % MERCHANT)


def html(wrapper, cat_id="c1", path=()):
    spec = json.dumps({"categoryPath": ["p"], "categoryPathItems": [{"name": n} for n in path], "id": cat_id, "name": "Pantolon"},
                      ensure_ascii=False, separators=(",", ":"))
    return wrapper % ('{"pageSpecificData":null,' + FIELDS + '"pageSpecificData":' + spec + "}")


NEXT = '<script id="__NEXT_DATA__" type="application/json">%s</script>'
IKAS = '<script id="__IKAS_DATA__">\n window.__IKAS_DATA__ = %s;</script>'


@pytest.mark.parametrize("wrapper", [NEXT, IKAS])
def test_page_config(wrapper):
    c = ikas.page_config(html(wrapper))
    assert c == {"apiKey": "key", "storefrontId": "sf", "salesChannelId": "sc", "merchantId": MERCHANT,
                 "categoryId": "c1", "name": "Pantolon", "path": []}


def test_page_config_with_shared_objects():
    table = json.dumps([{"name": "KADIN"}, {"id": "c1", "name": "Pantolon", "categoryPathItems": [{"__ikasRef": 0}]}])
    page = IKAS % ('(function(p){return p.d})({"t":%s,"d":{%s"pageSpecificData":{"__ikasRef":1}}})' % (table, FIELDS))
    c = ikas.page_config(page)
    assert (c["categoryId"], c["name"], c["path"]) == ("c1", "Pantolon", ["KADIN"])


def edited(**changes):
    raw = copy.deepcopy(RAW)
    for v in raw["variants"]:
        v.update(copy.deepcopy(changes))
    return raw


def test_parse_basics():
    p = ikas.parse("thedad", SHOP, MERCHANT, RAW, "Triko")
    assert (p.id, p.name, p.category) == (f"thedad:{RAW['id']}", "SKILL DESENLİ TRİKO", "Kazak ve hırka")
    assert p.url == "https://thedad.com.tr/skill-desenli-triko"
    assert [c.name for c in p.colors] == ["YEŞİL", "LACİVERT"]
    assert [s.name for s in p.colors[0].sizes] == ["S", "M", "L", "XL"]
    main = next(i["id"] for i in RAW["variants"][0]["images"] if i["isMain"])
    assert f"https://cdn.myikas.com/images/{MERCHANT}/{main}/image_540.webp" in [c.image for c in p.colors]


def test_price():
    c = ikas.parse("thedad", SHOP, MERCHANT, edited(prices=[{"sellPrice": 1999, "discountPrice": 999}])).colors[0]
    assert (c.price, c.old_price) == (99900, 199900)
    c = ikas.parse("thedad", SHOP, MERCHANT, edited(prices=[{"sellPrice": 2349.9, "discountPrice": None}])).colors[0]
    assert (c.price, c.old_price) == (234990, None)


@pytest.mark.parametrize("changes,want", [
    ({"stocks": [{"stockCount": 0}], "sellIfOutOfStock": False}, False),
    ({"stocks": [{"stockCount": 0}, {"stockCount": 3}], "sellIfOutOfStock": False}, True),
    ({"stocks": [{"stockCount": 0}], "sellIfOutOfStock": True}, True),
    ({"stocks": [{"stockCount": 5}], "isActive": False}, False),
])
def test_stock(changes, want):
    assert ikas.parse("thedad", SHOP, MERCHANT, edited(**changes)).colors[0].in_stock is want


def test_bundle_skipped():
    assert ikas.parse("void", SHOP, MERCHANT, {**RAW, "type": "BUNDLE"}) is None


@pytest.mark.parametrize("name,women,men,want", [
    ("Velvet EDP Kadın Parfüm", False, True, "kadin"), ("Erkek Parfüm", True, True, "erkek"),
    ("Basic Oversize Sweatshirt", True, True, "unisex"), ("Basic Oversize Sweatshirt", False, True, "erkek"),
    ("Chest Logo Premium Cropped", True, True, "kadin"), ("Basic Oversize Sweatshirt", True, False, "kadin")])
def test_gender(name, women, men, want):
    assert ikas.parse("void", SHOP, MERCHANT, {**RAW, "name": name}, "", women, men).gender == want


def test_product_without_color_option_uses_its_name():
    raw = copy.deepcopy(RAW)
    raw["name"], raw["productVariantTypes"] = "Baskılı Tişört Siyah", raw["productVariantTypes"][1:]
    p = ikas.parse("void", SHOP, MERCHANT, raw)
    assert [(c.name, c.group) for c in p.colors] == [("Siyah", "Siyah")]


class FakeClient:
    def __init__(self, paths):
        self.paths, self.queries = paths, []

    def text(self, url, must_contain, **kw):
        slug = url.rsplit("/", 1)[1]
        return html(NEXT, slug, self.paths[slug])

    def json(self, url, **kw):
        query = kw["json"]["variables"]["input"]
        self.queries.append((query["categoryIdList"][0], query["page"]))
        # aynı ürün her rengi için ayrı satır gelir
        rows = [RAW] * (100 if query["page"] == 1 else 50)
        return {"data": {"searchProducts": {"results": rows, "totalCount": 150}}}


def test_same_id_per_color_rows_become_one_product_and_all_pages_read():
    client = FakeClient({"triko": ["ÜST GİYİM"]})
    products = ikas.scrape("thedad", client, {**SHOP, "categories": ["triko"]})
    assert len(products) == 1
    assert client.queries == [("triko", 1), ("triko", 2)]


def test_women_category_gives_gender():
    client = FakeClient({"pantolon-1": ["KADIN", "ALT GİYİM"], "pantolon": []})
    genders = lambda *slugs: [p.gender for p in ikas.scrape("void", client, {**SHOP, "categories": slugs})]
    assert (genders("pantolon-1"), genders("pantolon", "pantolon-1")) == (["kadin"], ["unisex"])


def test_new_list_only_flags_known_products():
    client = FakeClient({"triko": [], "yeni": []})
    shop = {**SHOP, "categories": ["triko"]}
    assert [p.new for p in ikas.scrape("thedad", client, shop)] == [False]
    assert [p.new for p in ikas.scrape("thedad", client, {**shop, "new": "yeni"})] == [True]
    assert client.queries[-1] == ("yeni", 1)  # tek sayfa yeter
    assert ikas.scrape("thedad", client, {**shop, "categories": [], "new": "yeni"}) == []


def test_removed_category_is_skipped():
    class Client(FakeClient):
        def text(self, url, must_contain, **kw):
            if url.endswith("/plaj"):
                raise Missing(url)
            return super().text(url, must_contain, **kw)

    shop = {**SHOP, "categories": ["plaj", "triko"], "new": "plaj"}
    assert [p.new for p in ikas.scrape("thedad", Client({"triko": []}), shop)] == [False]


@pytest.mark.parametrize("name,want", [("Mushroom Sprayed Jacket", "unisex"), ("Banger Black Baby Tee", "kadin")])
def test_unisex_shop(name, want, monkeypatch):
    monkeypatch.setitem(RAW, "name", name)
    shop = {**SHOP, "categories": ["triko"], "unisex": True}
    assert [p.gender for p in ikas.scrape("mushroom", FakeClient({"triko": []}), shop)] == [want]
