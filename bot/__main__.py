import argparse
import json
import sys
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .brands import BRANDS
from .classify import OTHER
from .merge import merge, read_old, section

TURKEY = timezone(timedelta(hours=3))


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


def publish(new, old_url, out, summary, accept):
    old = read_old(old_url) if old_url else None
    now = datetime.now(TURKEY)
    fresh = {f.stem: json.loads(f.read_text("utf-8")) for f in new.glob("*.json")}
    result = merge(fresh, old, now.date().isoformat(), accept)
    if all(b["stale"] for b in result["brands"]):
        print("Hiçbir marka alınamadı, yayındaki site olduğu gibi kalıyor.", file=sys.stderr)
        sys.exit(1)
    out.mkdir(parents=True, exist_ok=True)
    data = {"generated": now.isoformat(timespec="seconds"), **result}
    # products.json yarınki birleştirmenin okuduğu tam kayıt, site bölüm dosyalarını okur
    files = {"products": data, "erkek": section(data, "erkek"), "kadin": section(data, "kadin")}
    for name, content in files.items():
        (out / f"{name}.json").write_text(json.dumps(content, ensure_ascii=False, separators=(",", ":")), "utf-8")
    other = [f"{p['brand']}: {p['name']}" for p in result["products"] if p["category"] == OTHER]
    summary.parent.mkdir(parents=True, exist_ok=True)
    summary.write_text(json.dumps({"generated": data["generated"], "brands": result["brands"], "other": other},
                                  ensure_ascii=False, indent=1) + "\n", "utf-8")
    for b in result["brands"]:
        print(f"{b['name']}: {b['count']} ürün" + (f", GÜNCELLENMEDİ (son: {b['updated']})" if b["stale"] else ""))


def check(summary):
    stale = [b["name"] for b in json.loads(summary.read_text("utf-8"))["brands"] if b["stale"]]
    if stale:
        print(f"Bugün güncellenmeyen markalar: {', '.join(stale)}", file=sys.stderr)
        sys.exit(1)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="bot")
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("scrape", help="tek bir markayı çek")
    s.add_argument("brand", choices=sorted(BRANDS))
    s.add_argument("--out", type=Path, default=Path("out"))
    m = sub.add_parser("merge", help="markaları birleştirip sitenin verisini yaz")
    m.add_argument("--new", type=Path, default=Path("out"))
    m.add_argument("--old-url", help="yayındaki products.json (tam kayıt)")
    m.add_argument("--out", type=Path, default=Path("site/data"))
    m.add_argument("--summary", type=Path, default=Path("data/summary.json"))
    m.add_argument("--accept", nargs="*", default=[], help="ürün sayısı yarıdan fazla düşse de kabul edilecek markalar")
    c = sub.add_parser("check", help="güncellenmeyen marka varsa hata ver")
    c.add_argument("summary", type=Path)
    args = parser.parse_args(argv)
    if args.command == "scrape":
        scrape(args.brand, args.out)
    elif args.command == "check":
        check(args.summary)
    else:
        publish(args.new, args.old_url, args.out, args.summary, args.accept)


if __name__ == "__main__":
    main()
