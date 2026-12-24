import json
import urllib.error
import urllib.request

BRAND_NAMES = {"zara": "Zara", "bershka": "Bershka", "pullandbear": "Pull&Bear", "hm": "H&M",
               "void": "VOID", "thedad": "The Dad", "hypetr": "Hypetr"}


def read_old(url, opener=urllib.request.urlopen):
    """Yayındaki liste. Yalnızca 404 "ilk çalışma" demektir, başka hata yayını durdurur."""
    try:
        with opener(url, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def merge(new, old, today, accept=()):
    """accept: ürün sayısı yarıdan fazla düşse de yeni verisi alınacak markalar."""
    old = old or {"brands": [], "products": []}
    old_rows = {b["id"]: b for b in old["brands"]}
    first_seen = {p["id"]: p["first_seen"] for p in old["products"]}
    brands, products = [], []
    for brand, name in BRAND_NAMES.items():
        before = [p for p in old["products"] if p["brand"] == brand]
        now = [p for p in new.get(brand, []) if any(c["in_stock"] for c in p["colors"])]
        fresh = bool(now) and (brand in accept or len(now) * 2 >= len(before))
        kept = [{**p, "first_seen": first_seen.get(p["id"], today)} for p in now] if fresh else before
        updated = today if fresh else (old_rows.get(brand) or {}).get("updated")
        brands.append({"id": brand, "name": name, "updated": updated, "stale": not fresh, "count": len(kept)})
        products += kept
    return {"brands": brands, "products": products}
