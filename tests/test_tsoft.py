import json

import pytest

from bot.brands import tsoft

BASE = "https://www.soldoutclo.com"


def raw(**changes):
    return {"id": "3212", "name": "MAQHAM Ripstop Technical Bomber Jacket V2", "total_base_price": 4250,
            "total_sale_price": 3250, "available": True, "image": "https://x/a.webp", "url": "/maqham",
            "currency": "TL", "category": "Ceket / Mont", **changes}


def html(*raws):
    push = lambda r: "PRODUCT_DATA.push(JSON.parse('" + json.dumps(r).replace("\\", "\\\\").replace('"', '\\"') + "'))"
    size = lambda r, s, n: f'<div data-id="1" data-pid="{r["id"]}" data-target="t" data-type="{s}" data-stock="{n}" data-instock="{n}" >'
    return "".join(push(r) + size(r, "S-M", 1) + size(r, "L-XL", 0) for r in raws)


def test_parse():
    p = tsoft.parse("soldoutclo", BASE, raw(), [("S-M", True), ("L-XL", False)])
    c = p.colors[0]
    assert (p.id, p.category, p.url) == ("soldoutclo:3212", "Ceket ve mont", BASE + "/maqham")
    assert (c.price, c.old_price, c.in_stock, [(s.name, s.stock) for s in c.sizes]) == (
        325000, 425000, True, [("S-M", True), ("L-XL", False)])


def test_reads_escaped_data():
    r = raw(name='12" Çift Cepli Şort', url="/a/b")
    assert tsoft.read(html(r)) == [r]


def test_outfits_skipped():
    assert tsoft.parse("soldoutclo", BASE, raw(name="Hoodie + Pantolon"), []) is None


def test_foreign_currency_stops():
    with pytest.raises(RuntimeError, match="TL"):
        tsoft.parse("soldoutclo", BASE, raw(currency="USD"), [])


class FakeClient:
    def __init__(self, *pages):
        self.pages, self.asked = pages, 0

    def text(self, url, must_contain):
        self.asked += 1
        if self.asked > len(self.pages):
            raise RuntimeError(f"HTTP 404: {url}")
        return self.pages[self.asked - 1]


def test_stops_at_short_page_or_404():
    a, b, c, d = (raw(id=str(i)) for i in range(4))
    short = FakeClient(html(a, b), html(c))
    assert (len(tsoft.scrape("soldoutclo", short)), short.asked) == (3, 2)
    assert len(tsoft.scrape("soldoutclo", FakeClient(html(a, b), html(c, d)))) == 4


def test_missing_first_page_fails():
    with pytest.raises(RuntimeError):
        tsoft.scrape("soldoutclo", FakeClient())
