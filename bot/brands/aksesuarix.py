"""Aksesuarix. Hipotenus altyapısı: ürünler listenin HTML'inde, beden bilgisi yalnızca ürün sayfalarında."""
import math
import re
from html import unescape

from ..classify import NO_COLOR, both, category, color_group, fold, gender_of
from ..model import Color, Product

BASE = "https://www.aksesuarix.com"
DELAY = 30  # robots.txt: Crawl-delay
PAGE = 48
CARD = re.compile(r'<div class="product-item"')
# Hazır kombinler ("... Fit KM1391") ve ev eşyaları
SKIP = re.compile(r"\bkm\d{3,}\b|\bbayra[kg]|\bflama|\bkupa|\bbardak|\bfigur|\bobje\b|\bcakmak|aydinlatma|\bposter|\btablo\b|\bkul tablasi|\blamba|\bhali(si)?$|\bhavlu")


def find(pattern, text):
    m = re.search(pattern, text, re.S)
    return unescape(m[1]).strip() if m else ""


def kurus(text):
    return round(float(text.replace(".", "").replace(",", ".")) * 100) if text else 0


def parse(card, gender="erkek"):
    card = card.split('class="mobile-click"')[0]  # son kartın arkasında sayfanın kalanı var
    name = re.sub(r"\s+", " ", find(r'class="name">(.*?)</a>', card))
    price = kurus(find(r'class="(?:discounted|last)-price">\s*([\d.,]+)', card))
    folded = fold(name)
    if not name or not price or SKIP.search(folded):
        return None
    old = kurus(find(r'class="old-price">\s*([\d.,]+)', card))
    image = find(r'data-src="([^"]+)"', card)
    group = color_group(name)
    if group == NO_COLOR:  # renk bazen yalnızca fotoğrafın adında: "...-pantolon-antrasit-01.jpg"
        group = color_group(image.rsplit("/", 1)[-1].replace("-", " "))
    # Beden değişince adres değişiyor, data-urun-id değişmiyor
    return Product(f"aksesuarix:{find(r'data-urun-id="(\d+)"', card)}", "aksesuarix", name,
                   find(r'<a href="([^"]+)"', card), category("aksesuarix", [], "", name), "",
                   [Color(group, group, "https:" + image if image.startswith("//") else image,
                          price, old if old > price else None, True)],
                   new=find(r'class="new" data-value="(\d)"', card) == "1", gender=gender_of(name) or gender)


def listing(client, url):
    """Mağaza yurt dışından gelene (GitHub da öyle) fiyatı döviz gösteriyor. TL seçilir, yine olmazsa durulur."""
    lira = "ParaBirimi = 'TRY'"
    html = client.text(url, must_contain="var toplam")
    if lira not in html:
        html = client.text(url, must_contain="var toplam", data={"ParaBirimiDegistir": "TRY"})
    if lira not in html:
        raise RuntimeError(f"fiyatlar TL değil: {url}")
    return html


def section(client, gender):
    page, pages = 1, 1
    while page <= pages:
        html = listing(client, f"{BASE}/{gender}" + (f"?sayfa={page}" if page > 1 else ""))
        pages = math.ceil(int(find(r"var toplam = (\d+)", html)) / PAGE)
        cards = CARD.split(html)[1:]
        if not cards:
            raise RuntimeError(f"{page}. sayfada ürün yok")
        if all('class="soldout"' in card for card in cards):  # tükenenler listenin sonunda
            return
        for card in cards:
            if p := parse(card, gender):
                yield p
        page += 1


def scrape(client):
    products = {}
    for gender in ("erkek", "kadin"):
        for p in section(client, gender):
            known = products.setdefault(p.id, p)
            known.gender = both(known.gender, p.gender)
    return list(products.values())
