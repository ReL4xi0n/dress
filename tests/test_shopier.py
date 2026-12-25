import json
from urllib.parse import parse_qs

import pytest

from bot.brands import shopier

HOME = '<meta name="csrf-token" content="abc">'


def raw(pid, name="Air Jordan 4 &quot;Black Cat&quot;", price=317900, old=1168900, **labels):
    money = lambda amount: {"masterpass_amount": amount, "price_code": "TL"}
    return {"id": pid, "name": name, "link": f"https://www.shopier.com/dukkan/{pid}", "price": money(price),
            "original_price": money(old), "is_discounted": old > price, "primary_image": f"{pid}.jpeg",
            "labels": {"out_of_stock": {"enabled": False}, "new": {"enabled": False}, **labels}}


class FakeClient:
    """sizes: beden numarası -> (adı, o bedeni olan ürünler)"""
    def __init__(self, raws, sizes):
        self.raws, self.sizes, self.asked = raws, sizes, []

    def text(self, url, must_contain):
        return HOME

    def json(self, url, data, headers):
        assert headers["X-CSRF-TOKEN"] == "abc"
        if "get_filter_sorting" in url:
            rows = [{"data_id": k, "sub_variation_name": name} for k, (name, _) in self.sizes.items()]
            return {"filter_sorting": {"variations": [{"main_variation_name": "Numara", "sub_variations": rows}]}}
        q = parse_qs(data)
        self.asked.append(q)
        have = self.raws
        if box := q.get("activeCheckBoxes[]"):
            have = [r for r in have if r["id"] in self.sizes[int(box[0])][1]]
        at, count = int(q["offset"][0]), int(q["start"][0])
        return {"status": 1 if have else 0, "products": have[at:at + count], "show_more": at + count < len(have)}


def test_products_with_sizes_in_stock():
    client = FakeClient([raw(1), raw(2, name="Çanta")], {77: ("40", [1]), 78: ("41", [1])})
    shoe, bag = shopier.scrape("lodblan", client)
    c = shoe.colors[0]
    assert (shoe.id, shoe.name, shoe.url) == ("lodblan:1", 'Air Jordan 4 "Black Cat"', "https://www.shopier.com/dukkan/1")
    assert (c.price, c.old_price, c.in_stock) == (317900, 1168900, True)
    assert c.image == "https://cdn.shopier.app/pictures_mid/1.jpeg"
    assert [(s.name, s.stock) for s in c.sizes] == [("40", True), ("41", True)]
    assert bag.colors[0].sizes == []


def test_reads_every_page():
    client = FakeClient([raw(i) for i in range(230)], {})
    assert len(shopier.scrape("lodblan", client)) == 230
    assert [q["offset"][0] for q in client.asked] == ["0", "100", "200"]


def test_sold_out_and_foreign_currency():
    client = FakeClient([raw(1, out_of_stock={"enabled": True})], {})
    assert shopier.scrape("lodblan", client)[0].colors[0].in_stock is False
    usd = raw(1)
    usd["price"]["price_code"] = "USD"
    with pytest.raises(RuntimeError, match="TL"):
        shopier.scrape("lodblan", FakeClient([usd], {}))
