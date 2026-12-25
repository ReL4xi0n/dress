import argparse
import json
import sys
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from .brands import BRANDS
from .classify import OTHER
from .merge import BY_HAND, merge, read_old, section, shoe_section

TURKEY = timezone(timedelta(hours=3))
ELLE = Path("data/elle")


def scrape(brand, out):
    try:
        products = BRANDS[brand]()
        if not products:
            raise RuntimeError("hiç ürün gelmedi")
    except Exception as e:
        print(f"{brand} başarısız: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(1)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{brand}.json").write_text(json.dumps([asdict(p) for p in products], ensure_ascii=False), "utf-8")
    counts = Counter(p.category for p in products)
    print(f"{brand}: {len(products)} ürün, {counts[OTHER]} diğer")
    print(dict(counts.most_common()))


def save(brand, folder, force=False):
    """Günlük taramada alınamayan mağazanın listesini tarihiyle repoya yazar. Eksik gelen liste sağlam olanı ezmez."""
    f = folder / f"{brand}.json"
    with TemporaryDirectory() as temp:
        scrape(brand, Path(temp))
        products = json.loads((Path(temp) / f.name).read_text("utf-8"))
    before = len(json.loads(f.read_text("utf-8"))["products"]) if f.exists() else 0
    if len(products) * 2 < before and not force:
        print(f"{brand}: {before} üründen {len(products)} ürüne düştü, eski liste kaldı. Doğruysa --force ile yaz.", file=sys.stderr)
        sys.exit(1)
    folder.mkdir(parents=True, exist_ok=True)
    part = f.with_suffix(".part")
    part.write_text(json.dumps({"date": datetime.now(TURKEY).date().isoformat(), "products": products},
                               ensure_ascii=False, separators=(",", ":")), "utf-8")
    part.replace(f)


def publish(new, old_url, out, summary, accept, by_hand):
    old = read_old(old_url) if old_url else None
    now = datetime.now(TURKEY)
    fresh = {f.stem: json.loads(f.read_text("utf-8")) for f in new.glob("*.json")}
    saved = {f.stem: json.loads(f.read_text("utf-8")) for f in by_hand.glob("*.json")}
    result = merge(fresh, old, now.date().isoformat(), accept, saved)
    if all(b["stale"] or b["id"] in BY_HAND for b in result["brands"]):
        print("Hiçbir marka alınamadı, yayındaki site olduğu gibi kalıyor.", file=sys.stderr)
        sys.exit(1)
    out.mkdir(parents=True, exist_ok=True)
    data = {"generated": now.isoformat(timespec="seconds"), **result}
    # products.json yarınki birleştirmenin okuduğu tam kayıt, site bölüm dosyalarını okur
    files = {"products": data, "erkek": section(data, "erkek"), "kadin": section(data, "kadin"), "ayakkabi": shoe_section(data)}
    for name, content in files.items():
        (out / f"{name}.json").write_text(json.dumps(content, ensure_ascii=False, separators=(",", ":")), "utf-8")
    other = [f"{p['brand']}: {p['name']}" for p in result["products"] if p["category"] == OTHER]
    summary.parent.mkdir(parents=True, exist_ok=True)
    summary.write_text(json.dumps({"generated": data["generated"], "brands": result["brands"], "other": other},
                                  ensure_ascii=False, indent=1) + "\n", "utf-8")
    for b in result["brands"]:
        print(f"{b['name']}: {b['count']} ürün" + (f", GÜNCELLENMEDİ (son: {b['updated']})" if b["stale"] else ""))


def check(summary):
    stale = [b["name"] for b in json.loads(summary.read_text("utf-8"))["brands"] if b["stale"] and b["id"] not in BY_HAND]
    if stale:
        print(f"Bugün güncellenmeyen markalar: {', '.join(stale)}", file=sys.stderr)
        sys.exit(1)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="bot")
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("scrape", help="tek bir markayı çek")
    s.add_argument("brand", choices=sorted(BRANDS))
    s.add_argument("--out", type=Path, default=Path("out"))
    v = sub.add_parser("save", help="günlük taramada alınamayan mağazayı data/elle klasörüne yaz")
    v.add_argument("brand", choices=sorted(BY_HAND))
    v.add_argument("--out", type=Path, default=ELLE)
    v.add_argument("--force", action="store_true", help="ürün sayısı yarıdan fazla düşse de yaz")
    m = sub.add_parser("merge", help="markaları birleştirip sitenin verisini yaz")
    m.add_argument("--new", type=Path, default=Path("out"))
    m.add_argument("--old-url", help="yayındaki products.json (tam kayıt)")
    m.add_argument("--out", type=Path, default=Path("site/data"))
    m.add_argument("--summary", type=Path, default=Path("data/summary.json"))
    m.add_argument("--accept", nargs="*", default=[], help="ürün sayısı yarıdan fazla düşse de kabul edilecek markalar")
    m.add_argument("--by-hand", type=Path, default=ELLE)
    c = sub.add_parser("check", help="güncellenmeyen marka varsa hata ver")
    c.add_argument("summary", type=Path)
    args = parser.parse_args(argv)
    if args.command == "scrape":
        scrape(args.brand, args.out)
    elif args.command == "save":
        save(args.brand, args.out, args.force)
    elif args.command == "check":
        check(args.summary)
    else:
        publish(args.new, args.old_url, args.out, args.summary, args.accept, args.by_hand)


if __name__ == "__main__":
    main()
