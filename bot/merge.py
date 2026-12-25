import json
from datetime import date
import urllib.error
import urllib.request

from . import shoes
from .classify import OTHER, ZONES, category

BRAND_NAMES = {"zara": "Zara", "bershka": "Bershka", "pullandbear": "Pull&Bear", "hm": "H&M",
               "void": "VOID", "thedad": "The Dad", "hypetr": "Hypetr",
               "aksesuarix": "Aksesuarix", "mattwear": "Mattwear", "hafka": "Hafka", "flawwear": "Flawwear",
               "slatra": "Slatra", "juniorcrime": "Junior Crime", "soldoutclo": "Soldoutclo",
               "lute": "Lute Urban", "serline": "Serline", "lntstep": "LNT Step", "lodblan": "Lod Blan",
               "sneakerlife": "Sneaker Life", "bythreestars": "Three Stars"}
CATEGORIES = {c for cats in ZONES.values() for c in cats}
NEW_DAYS = 14


def read_old(url, opener=urllib.request.urlopen):
    """Yayındaki liste. Yalnızca 404 "ilk çalışma" demektir, başka hata yayını durdurur."""
    try:
        with opener(url, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def is_new(product, since, today):
    """Marka "yeni" diyorsa ya da biz son iki haftada ilk kez gördüysek. since: markanın siteye eklendiği gün."""
    seen = product["first_seen"]
    return bool(product.get("new")) or (
        seen > since and (date.fromisoformat(today) - date.fromisoformat(seen)).days <= NEW_DAYS)


def current(product):
    """Bugün alınamayan mağazanın eski kaydı: kategorisi artık yoksa yeni adlarla yeniden bulunur."""
    if product["category"] in CATEGORIES - {OTHER}:
        return product
    return {**product, "category": category(
        product["brand"], [product["category"]], product.get("source_category", ""), product["name"])}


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
        since = (old_rows.get(brand) or {}).get("since") or min((p["first_seen"] for p in before), default=today if fresh else None)
        if fresh:
            # Kadın bölümü sonradan açıldı: o gün ilk kez görülen ürünler yeni çıkmış değil, yeni taranmıştır
            unseen = since if before and not any("gender" in p for p in before) else today
            kept = [{**p, "first_seen": first_seen.get(p["id"], unseen)} for p in now]
            kept = [{**p, "new": is_new(p, since, today)} for p in kept]
        else:
            kept = [current(p) for p in before]
        updated = today if fresh else (old_rows.get(brand) or {}).get("updated")
        brands.append({"id": brand, "name": name, "updated": updated, "stale": not fresh, "count": len(kept),
                       "since": since})
        products += kept
    return {"brands": brands, "products": products}


HIDDEN = ("types", "source_category", "gender")  # sitenin kullanmadığı alanlar


def section(data, gender):
    """Sitenin bir bölümü: o cinsiyetin ve iki cinsiyetin ürünleri, replika ayakkabılar tek ürüne indirilmiş."""
    rows = [p for p in data["products"] if p["brand"] not in shoes.SHOPS]
    rows += shoes.group([p for p in data["products"] if p["brand"] in shoes.SHOPS])
    rows = [{k: v for k, v in p.items() if k not in HIDDEN} for p in rows if p.get("gender", "erkek") in (gender, "unisex")]
    sold = {c.get("shop") or p["brand"] for p in rows for c in p["colors"]}
    return {**data, "products": rows, "brands": [
        {k: b[k] for k in ("id", "name", "updated", "stale")} for b in data["brands"] if b["id"] in sold or not b["count"]]}
