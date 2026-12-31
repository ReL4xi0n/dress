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
               "lute": "Lute Urban", "serline": "Serline", "oath": "Oath İstanbul",
               "weswear": "WesWear", "thatway": "ThatWay", "ghostwear": "Ghost Wear", "point2124": "Point2124", "voyant": "Voyant", "witth": "Witth", "mushroom": "Mushroom", "vamos": "Vamos",
               "lntstep": "LNT Step", "lodblan": "Lod Blan",
               "sneakerlife": "Sneaker Life", "bythreestars": "Three Stars"}
# Shopier ve Vamos otomatik isteği reddediyor: bu mağazaların listesi elle alınıp data/elle klasörüne konur
BY_HAND = {"lodblan", "bythreestars", "vamos"}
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


def merge(new, old, today, accept=(), saved=None):
    """accept: ürün sayısı yarıdan fazla düşse de yeni verisi alınacak markalar.
    saved: elle alınmış listeler, marka -> {"date", "products"}."""
    saved = saved or {}
    old = old or {"brands": [], "products": []}
    old_rows = {b["id"]: b for b in old["brands"]}
    first_seen = {p["id"]: p["first_seen"] for p in old["products"]}
    brands, products = [], []
    for brand, name in BRAND_NAMES.items():
        before = [p for p in old["products"] if p["brand"] == brand]
        listed, day, by_hand = new.get(brand, []), today, saved.get(brand)
        if not listed and by_hand and by_hand["date"] >= ((old_rows.get(brand) or {}).get("updated") or ""):
            listed, day = by_hand["products"], by_hand["date"]
        now = [p for p in listed if any(c["in_stock"] for c in p["colors"])]
        fresh = bool(now) and (brand in accept or day < today or len(now) * 2 >= len(before))
        since = (old_rows.get(brand) or {}).get("since") or min((p["first_seen"] for p in before), default=day if fresh else None)
        if fresh:
            # Kadın bölümü sonradan açıldı: o gün ilk kez görülen ürünler yeni çıkmış değil, yeni taranmıştır
            unseen = since if before and not any("gender" in p for p in before) else day
            kept = [{**p, "first_seen": first_seen.get(p["id"], unseen)} for p in now]
            kept = [{**p, "new": is_new(p, since, today)} for p in kept]
        else:
            kept = [current(p) for p in before]
        updated = day if fresh else (old_rows.get(brand) or {}).get("updated")
        if updated and (date.fromisoformat(today) - date.fromisoformat(updated)).days > NEW_DAYS:
            kept = [{**p, "new": False} for p in kept]  # uzun süre alınamayan mağazanın "yeni"si eskir
        brands.append({"id": brand, "name": name, "updated": updated, "stale": not fresh or day < today, "count": len(kept),
                       "since": since})
        products += kept
    return {"brands": brands, "products": products}


HIDDEN = ("types", "source_category", "gender")  # sitenin kullanmadığı alanlar


def visible(product):
    return {k: v for k, v in product.items() if k not in HIDDEN}


def store(row):
    return {k: row[k] for k in ("id", "name", "updated", "stale")}


def section(data, gender):
    """Erkek ya da Kadın bölümü: o cinsiyetin ve iki cinsiyetin ürünleri. Ayakkabıcıların kendi bölümü var."""
    rows = [p for p in data["products"] if p["brand"] not in shoes.SHOPS]
    rows = [visible(p) for p in rows if p.get("gender", "erkek") in (gender, "unisex")]
    sold = {p["brand"] for p in rows}
    return {**data, "products": rows, "brands": [
        store(b) for b in data["brands"] if b["id"] not in shoes.SHOPS and (b["id"] in sold or not b["count"])]}


def shoe_section(data):
    """Ayakkabı bölümü: aynı ayakkabı tek ürün, kategoriler modeldir, zones markaların modellerini söyler."""
    rows = [visible(p) for p in shoes.group([p for p in data["products"] if p["brand"] in shoes.SHOPS])]
    return {**data, "products": rows, "zones": shoes.zones({p["category"] for p in rows}),
            "brands": [store(b) for b in data["brands"] if b["id"] in shoes.SHOPS]}
