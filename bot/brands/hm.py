import json
import re

from ..classify import OTHER, both, category, color_group, norm_size
from ..model import Color, Product, Size

BASE = "https://www2.hm.com"
LISTS = [
    "urune-gore-satin-al/view-all.html",
    "ayakkabi/hepsini-incele.html",
    "aksesuar/hepsini-incele.html",
    "spor/hepsini-incele.html",
    "indirim/hepsini-incele.html",
]
NEW = ["yeni-urunler/view-all.html", "spor/yeni.html"]
DATA = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)


def parse(raw, gender="erkek"):
    code, name = raw["articleCode"], raw["title"]
    kind = raw.get("category") or ""
    # Köpek ve ev ürünleri de aynı listelerde: "Köpek Atkısı" atkı değildir
    cat = OTHER if re.search(r"_dog|_pet|takecare", kind) else category("hm", [kind], "", name)
    scale = "eu" if gender == "kadin" else "inch"  # kadında 32, 34'ün bir küçüğüdür
    prices = {p["priceType"]: round(p["price"] * 100) for p in raw["prices"]}
    white, red = prices.get("whitePrice"), prices.get("redPrice")
    price = red or white
    if not price:
        return None
    sizes = [Size(s["name"], (s.get("stock") or 0) > 0, norm_size(s["name"], cat, scale, gender)) for s in raw.get("sizes") or []]
    color = raw["productColor"]["colorName"]
    image = raw.get("imageProductSrc") or raw.get("imageModelSrc")
    return Product(f"hm:{code[:7]}", "hm", name, BASE + raw["pdpUrl"], cat, raw.get("category") or "", [
        Color(color, color_group(color), f"{image}?imwidth=564" if image else "", price,
              white if red and white and white > red else None, any(s.stock for s in sizes), sizes, BASE + raw["pdpUrl"])],
        gender=gender, types=[raw.get("category") or ""])


def listing(html):
    props = json.loads(DATA.search(html)[1])["props"]["pageProps"]
    return props["plpProps"]["productListingSectionProps"]["productListingData"]


def scrape(client, lists=(*LISTS, *NEW)):
    products = {}
    for gender, path in [(g, path) for g in ("erkek", "kadin") for path in lists]:
        url, page, total = f"{BASE}/tr_tr/{gender}/{path}", 1, 1
        while page <= total:
            data = listing(client.text(url if page == 1 else f"{url}?page={page}", must_contain="__NEXT_DATA__"))
            if data["pagination"]["currentPage"] != page:  # bazı adresler ?page= değerini yok sayıp ilk sayfayı yolluyor
                raise RuntimeError(f"{path}: {page}. sayfa yerine başka sayfa geldi")
            total = data["pagination"]["totalPages"]
            for raw in data["hits"]:
                p = parse(raw, gender)
                if not p:
                    continue
                known = products.setdefault(p.id, p)
                known.new = known.new or path in NEW
                known.gender = both(known.gender, gender)
                # İlk 7 hane aynıysa aynı ürünün başka rengi
                if p.colors[0].name not in {c.name for c in known.colors}:
                    known.colors += p.colors
            page += 1
    return list(products.values())
