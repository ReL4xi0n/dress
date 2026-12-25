from pathlib import Path

import re

import pytest

from bot.brands import aksesuarix

CARD = (Path(__file__).parent / "fixtures/aksesuarix_card.html").read_text("utf-8")
NAME = "Air Ash Washed Super Baggy Erkek Kargo Pantolon"


def test_parse_basics():
    p = aksesuarix.parse(CARD)
    assert (p.id, p.name, p.category, p.new) == ("aksesuarix:23541", NAME, "Pantolon", True)
    assert p.url == "https://www.aksesuarix.com/u/89734/air-ash-washed-super-baggy-erkek-kargo-pantolon"
    c = p.colors[0]
    assert (c.price, c.old_price, c.in_stock, c.sizes) == (185500, 265000, True, [])
    assert c.image == ("https://cdn.aksesuarix.com/Fotograflar/575/"
                       "110143-air-ash-washed-super-baggy-erkek-kargo-pantolon-antrasit-01.jpg")


def test_color_falls_back_to_photo_name():
    assert aksesuarix.parse(CARD).colors[0].group == "Gri"
    assert aksesuarix.parse(CARD.replace(NAME, "Siyah Erkek Pantolon")).colors[0].group == "Siyah"


def test_full_price_and_not_new():
    card = CARD.replace("discounted-price", "last-price").replace('class="old-price"', 'class="x"')
    p = aksesuarix.parse(card.replace('class="new" data-value="1"', 'class="new" data-value="0"'))
    assert (p.colors[0].price, p.colors[0].old_price, p.new) == (185500, None, False)


@pytest.mark.parametrize("name,skipped", [
    ("Silent Disorder Fit KM1391", True), ("Crupt Studio Bayrak 80x150cm", True), ("Crupt Red Kupa", True),
    ("Gümüş Kadın Küpe", False), ("Unisex Kadın Erkek Bere", False), ("Royal Erkek Kolye", False)])
def test_outfits_and_home_skipped(name, skipped):
    assert (aksesuarix.parse(CARD.replace(NAME, name)) is None) is skipped


def test_last_card_ignores_rest_of_page():
    p = aksesuarix.parse(CARD + '<div class="old-price">9.999,00</div>')
    assert p.colors[0].old_price == 265000


TRY = "ParaBirimi = 'TRY';"


class FakeClient:
    def __init__(self, total, empty=()):
        self.total, self.empty, self.asked = total, empty, []

    def text(self, url, must_contain):
        self.asked.append(url)
        n = int((re.search(r"sayfa=(\d+)", url) or [0, 1])[1])
        return f"var toplam = {self.total};{TRY}" + ("" if n in self.empty else CARD.replace("23541", str(n)))


def test_reads_every_page():
    client = FakeClient(97)
    products = aksesuarix.scrape(client)
    assert len(products) == 3
    assert client.asked == [f"https://www.aksesuarix.com/{g}{page}" for g in ("erkek", "kadin")
                            for page in ("", "?sayfa=2", "?sayfa=3")]


def test_page_without_products_fails():
    with pytest.raises(RuntimeError):
        aksesuarix.scrape(FakeClient(97, empty={2}))


SOLD_OUT = CARD.replace("1.855,00", '<span class="soldout">SOLD OUT</span>')


def test_sold_out_card_skipped():
    assert aksesuarix.parse(SOLD_OUT) is None


def test_stops_at_first_page_with_only_sold_out():
    class Client(FakeClient):
        def text(self, url, must_contain):
            return super().text(url, must_contain) if "sayfa" not in url else (
                self.asked.append(url) or f"var toplam = {self.total};{TRY}{SOLD_OUT}")

    client = Client(480)
    assert len(aksesuarix.scrape(client)) == 1
    assert len(client.asked) == 4  # her bölümde iki sayfa


class AbroadClient:
    """Yurt dışından gelen ziyaretçi: TL seçilene kadar fiyatlar döviz."""
    def __init__(self, obeys):
        self.obeys, self.currency, self.asked = obeys, "USD", []

    def text(self, url, must_contain, data=None):
        self.asked.append(data)
        if data and self.obeys:
            self.currency = data["ParaBirimiDegistir"]
        card = CARD if self.currency == "TRY" else CARD.replace("1.855,00", "61,83").replace("2.650,00", "88,33")
        return f"var toplam = 96;ParaBirimi = '{self.currency}';{card}"


def test_switches_to_lira_when_store_shows_foreign_currency():
    client = AbroadClient(obeys=True)
    assert [p.colors[0].price for p in aksesuarix.scrape(client)] == [185500]
    assert client.asked == [None, {"ParaBirimiDegistir": "TRY"}, None, None, None]


def test_never_reports_foreign_prices():
    with pytest.raises(RuntimeError, match="TL"):
        aksesuarix.scrape(AbroadClient(obeys=False))


def test_product_in_both_lists_is_unisex_unless_its_name_says_otherwise():
    class Client(FakeClient):
        def text(self, url, must_contain):
            return super().text(url, must_contain).replace(NAME, self.name)

    def gender(name):
        client = Client(1)
        client.name = name
        return [p.gender for p in aksesuarix.scrape(client)]

    assert (gender("Zincir Kolye"), gender("Erkek Kolye"), gender("Kadın Küpe")) == (["unisex"], ["erkek"], ["kadin"])
