import pytest

from bot.brands import shopify

BASE = "https://juniorcrime.com"
HOME = 'Shopify.currency = {"active":"TRY","rate":"1.0"}'


def variant(vid, color, size, available, **more):
    return {"id": vid, "option1": color, "option2": size, "option3": None, "available": available,
            "price": "1299.00", "compare_at_price": "1899.00", **more}


def raw(**changes):
    return {"id": 7, "title": "Desenli Oversize  Kazak", "handle": "kazak", "product_type": "",
            "published_at": "2020-01-01T10:00:00+03:00", "options": [{"name": "Renk"}, {"name": "Beden"}],
            "images": [{"src": "https://cdn.shopify.com/a.jpg?v=1", "variant_ids": []},
                       {"src": "https://cdn.shopify.com/b.jpg?v=1", "variant_ids": [3]}],
            "variants": [variant(1, "BORDO", "S", False), variant(2, "BORDO", "M", True), variant(3, "SİYAH", "S", False)],
            **changes}


def test_parse():
    p = shopify.parse("juniorcrime", BASE, raw())
    assert (p.id, p.name, p.category, p.url, p.new) == (
        "juniorcrime:7", "Desenli Oversize Kazak", "Kazak ve hırka", BASE + "/products/kazak", False)
    red, black = p.colors
    assert (red.group, red.price, red.old_price, red.in_stock) == ("Bordo", 129900, 189900, True)
    assert [(s.name, s.stock) for s in red.sizes] == [("S", False), ("M", True)]
    assert (black.in_stock, black.image) == (False, "https://cdn.shopify.com/b.jpg?v=1&width=600")


@pytest.mark.parametrize("title,tags,want", [
    ("Siyah Uzun Kollu Kadın Fit Tshirt", [], "kadin"), ("Oversize Kazak", [], "erkek"),
    ("Oversize Kazak", ["Kadın"], "kadin"), ("Cropped Cable Knit (W) - Grey", [], "kadin"), ("Sheer Layered Skirt", [], "kadin"), ("Oversize Kazak", ["Kadın", "Erkek"], "unisex")])
def test_gender(title, tags, want):
    assert shopify.parse("juniorcrime", BASE, raw(title=title, tags=tags)).gender == want


@pytest.mark.parametrize("title,want", [("WITTH x Garsly Red Tank Top", "unisex"), ("WITTH x Deja Blue Corset Zip Up", "kadin"),
                                        ("WITTH x Deja Blue Baby Tee", "kadin")])
def test_shared_shop_is_unisex(title, want):
    assert shopify.parse("witth", BASE, raw(title=title)).gender == want


def test_size_option_has_many_names():
    top = raw(options=[{"name": "Boyut"}], variants=[variant(1, "M", None, True)])
    assert [s.name for s in shopify.parse("witth", BASE, top).colors[0].sizes] == ["M"]
    shoe = raw(options=[{"name": "Ayak Numaraları "}], variants=[variant(1, "42", None, True)])
    assert [s.name for s in shopify.parse("lntstep", BASE, shoe).colors[0].sizes] == ["42"]


class FakeClient:
    def __init__(self, home, count):
        self.home, self.count, self.pages = home, count, 0

    def text(self, url, must_contain):
        return self.home

    def json(self, url):
        self.pages += 1
        left = self.count - (self.pages - 1) * 250
        return {"products": [raw(id=self.pages * 1000 + i) for i in range(min(left, 250))]}


def test_reads_every_page():
    assert len(shopify.scrape("juniorcrime", FakeClient(HOME, 412))) == 412


def test_foreign_currency_stops():
    with pytest.raises(RuntimeError, match="TL"):
        shopify.scrape("juniorcrime", FakeClient(HOME.replace("TRY", "USD"), 1))
