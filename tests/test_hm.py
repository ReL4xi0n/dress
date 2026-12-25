import copy
import json
from pathlib import Path

import pytest

from bot.brands import hm

DATA = json.loads((Path(__file__).parent / "fixtures/hm_listing.json").read_text("utf-8"))
HIT = DATA["hits"][0]


def page(hits, current=1, total=1):
    data = {"hits": hits, "pagination": {"currentPage": current, "totalPages": total}}
    props = {"props": {"pageProps": {"plpProps": {"productListingSectionProps": {"productListingData": data}}}}}
    return f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(props)}</script>'


class FakeClient:
    def __init__(self, pages):
        self.pages, self.asked = pages, []

    def text(self, url, must_contain, **kw):
        self.asked.append(url)
        n = int(url.split("page=")[1]) if "page=" in url else 1
        return page(self.pages[n - 1], n, len(self.pages))


def variant(code, color):
    raw = copy.deepcopy(HIT)
    raw["articleCode"], raw["productColor"]["colorName"] = code, color
    return raw


def test_parse_basics():
    p = hm.parse(HIT)
    assert (p.id, p.name, p.category) == ("hm:1341400", "Pantolon Relaxed Fit", "Pantolon")
    assert p.url == "https://www2.hm.com/tr_tr/productpage.1341400003.html"
    c = p.colors[0]
    assert (c.name, c.price, c.old_price) == ("Koyu gri-bej", 244900, None)
    assert c.image == HIT["imageProductSrc"] + "?imwidth=564"


def test_colors_merged_by_first_seven_digits():
    client = FakeClient([[variant("1341400003", "Bej"), variant("1341400001", "Siyah"), variant("9999999001", "Mavi")]])
    products = hm.scrape(client, ["x.html"])
    assert {p.id: [c.name for c in p.colors] for p in products} == {"hm:1341400": ["Bej", "Siyah"], "hm:9999999": ["Mavi"]}


def test_red_price_is_current_white_is_old():
    raw = copy.deepcopy(HIT)
    raw["prices"] = [{"price": 799, "priceType": "redPrice"}, {"price": 1599, "priceType": "whitePrice"}]
    c = hm.parse(raw).colors[0]
    assert (c.price, c.old_price) == (79900, 159900)


def test_reads_every_page():
    client = FakeClient([[variant(f"{n}{n}{n}{n}{n}{n}{n}001", "Mavi")] for n in (1, 2, 3)])
    assert len(hm.scrape(client, ["x.html"])) == 3
    assert [url.split("/")[4] for url in client.asked] == ["erkek"] * 3 + ["kadin"] * 3


def test_zero_stock_size():
    raw = copy.deepcopy(HIT)
    for s in raw["sizes"]:
        s["stock"] = 0
    raw["sizes"][1]["stock"] = 4
    c = hm.parse(raw).colors[0]
    assert [s.stock for s in c.sizes][:3] == [False, True, False] and c.in_stock


def test_womens_32_is_already_european():
    raw = {**copy.deepcopy(HIT), "category": "ladies_jeans_wide", "title": "Wide High Waist Jeans"}
    raw["sizes"] = [{**raw["sizes"][0], "name": n} for n in ("32", "34")]
    assert [s.norm for s in hm.parse(raw, "kadin").colors[0].sizes] == ["32", "34"]
    assert [s.norm for s in hm.parse(raw, "erkek").colors[0].sizes] == ["42", "44"]


def test_dog_clothes_are_not_clothes():
    assert hm.parse({**HIT, "category": "ladies_dog", "title": "Köpek Atkısı"}, "kadin").category == "Diğer"


def test_each_color_links_to_its_own_page():
    raw = {**variant("1341400007", "Mavi"), "pdpUrl": "/tr_tr/productpage.1341400007.html"}
    [p] = hm.scrape(FakeClient([[HIT, raw]]), lists=["x.html"])
    assert [c.url for c in p.colors] == ["https://www2.hm.com/tr_tr/productpage.1341400003.html",
                                         "https://www2.hm.com/tr_tr/productpage.1341400007.html"]


def test_products_in_new_list_are_new():
    products = hm.scrape(FakeClient([[HIT]]), lists=["x.html", hm.NEW[0]])
    assert [p.new for p in products] == [True]
    assert not hm.scrape(FakeClient([[HIT]]), lists=["x.html"])[0].new


def test_repeated_first_page_is_an_error():
    class Stuck(FakeClient):
        def text(self, url, must_contain, **kw):
            return page([HIT], 1, 2)

    with pytest.raises(RuntimeError):
        hm.scrape(Stuck([]), lists=["x.html"])
