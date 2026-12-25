import json

import pytest

from bot.brands import ticimax

SHOP = {"base": "https://www.hafkagiyim.com", "categories": ["pantolon"]}
IMG = "https://static.ticimax.cloud/cdn-cgi/image/width=900,quality=85/39658/Uploads/UrunResimleri/buyuk/x-05.jpg"


def variant(name, stock, type_name="Beden", sub=()):
    return {"name": name, "stockAmount": stock, "typeName": type_name, "subVariantValues": list(sub)}


def raw(**changes):
    return {"productId": 11621, "name": "Siyah Soft Degrade Premium Flare Pantolon", "category": "PANTOLON",
            "url": "/siyah-flare-pantolon-11621", "imageThumbPath": IMG, "currencyISOCode": "TRY", "inStock": True,
            "productCartPriceStr": "₺1.200,00", "productSellPriceStr": "₺1.713,99",
            "variantTypeValues": [variant("Siyah", 2, "Renk", [variant("29", 2), variant("30", 0)])], **changes}


def parse(r):
    return ticimax.parse("hafka", SHOP, r, "PANTOLON", ticimax.options(r))


def test_parse_with_color_and_sizes():
    p = parse(raw())
    assert (p.id, p.category, p.url) == ("hafka:11621", "Pantolon", SHOP["base"] + "/siyah-flare-pantolon-11621")
    c = p.colors[0]
    assert (c.name, c.group, c.price, c.old_price, c.in_stock) == ("Siyah", "Siyah", 120000, 171399, True)
    assert [(s.name, s.stock, s.norm) for s in c.sizes] == [("29", True, "39"), ("30", False, "40")]
    assert c.image == IMG.replace("width=900", "width=600")


def test_image_without_resizing_gets_it():
    r = raw(imageThumbPath="https://static.ticimax.cloud/55886/Uploads/a.jpeg")
    assert parse(r).colors[0].image == "https://static.ticimax.cloud/cdn-cgi/image/width=600,quality=85/55886/Uploads/a.jpeg"


def test_same_price_is_not_a_discount():
    assert parse(raw(productSellPriceStr="₺1.200,00")).colors[0].old_price is None


def test_foreign_currency_stops():
    with pytest.raises(RuntimeError, match="TL"):
        parse(raw(currencyISOCode="EUR"))


def test_name_beats_wrong_color_field():
    r = raw(name="Erkek Gri Basic Oversize Hoodie", variantTypeValues=[variant("Kahverengi", 1, "Renk", [variant("S", 1)])])
    assert parse(r).colors[0].group == "Gri"


def test_page_options_join_sizes_of_one_color():
    row = lambda kind, name, stock: {"ekSecenekTipiTanim": kind, "tanim": name, "stokAdedi": stock}
    detail = {"productVariantData": [row("Renk", "Siyah", 3), row("Renk", "Siyah", 0), row("BEDEN", "S", 3), row("BEDEN", "M", 0)]}
    assert ticimax.page_options(detail) == [("Siyah", [("S", True), ("M", False)])]
    assert ticimax.page_options({"productVariantData": []}) == [(None, [])]


class FakeClient:
    def __init__(self, raws):
        self.raws, self.asked = raws, []

    def text(self, url, must_contain):
        self.asked.append(url)
        if must_contain == "productsModel":
            return 'var productsModel = {"targetId":6,"pageName":"PANTOLON"};'
        return "var productDetailModel = " + json.dumps(
            {"productVariantData": [{"ekSecenekTipiTanim": "beden", "tanim": "XL", "stokAdedi": 1}]}) + ";"

    def json(self, url):
        self.asked.append(url)
        n = sum("GetProductList" in u for u in self.asked) - 1
        return {"products": self.raws[n * 100:n * 100 + 100], "totalProductCount": len(self.raws)}


def test_reads_every_page_and_marks_latest_as_new():
    products = ticimax.scrape("hafka", FakeClient([raw(productId=i) for i in range(130)]), SHOP)
    assert len(products) == 130
    assert {int(p.id.split(":")[1]) for p in products if p.new} == set(range(100, 130))


def test_women_list_gives_gender():
    client = FakeClient([raw(productId=1, name="Kadın Crop"), raw(productId=2, name="Boxy Hoodie")])
    client.json = lambda url: {"products": client.raws, "totalProductCount": 2}
    genders = lambda **shop: [p.gender for p in ticimax.scrape("flawwear", client, {**SHOP, **shop})]
    assert (genders(), genders(women=["kadin"])) == (["kadin", "erkek"], ["kadin", "unisex"])


def test_sold_out_skipped_before_opening_pages():
    client = FakeClient([raw(productId=2, inStock=False), raw(productId=3)])
    products = ticimax.scrape("mattwear", client, {**SHOP, "pages": True})
    assert [(p.id, p.colors[0].sizes[0].name) for p in products] == [("mattwear:3", "XL")]
    assert len(client.asked) == 3  # kategori, liste, tek ürün sayfası
