import io
import json
import urllib.error

import pytest

from bot import __main__ as cli
from bot.merge import merge, read_old

TODAY = "2026-12-25"


def product(brand, n, stock=True, category="Jean"):
    return {"id": f"{brand}:{n}", "brand": brand, "name": f"Ürün {n}", "url": "https://x", "category": category,
            "source_category": "", "colors": [{"name": "Siyah", "group": "Siyah", "image": "", "price": 100,
                                               "old_price": None, "in_stock": stock, "sizes": []}]}


def many(brand, count):
    return [product(brand, n) for n in range(count)]


def old(brand, count, day="2026-12-24"):
    return merge({brand: many(brand, count)}, None, day)


def brand_row(result, brand):
    return next(b for b in result["brands"] if b["id"] == brand)


def ids(result):
    return [p["id"] for p in result["products"]]


def test_first_run_without_old():
    r = merge({"zara": many("zara", 3)}, None, TODAY)
    assert brand_row(r, "zara") == {"id": "zara", "name": "Zara", "updated": TODAY, "stale": False, "count": 3,
                                     "since": TODAY}
    assert {p["first_seen"] for p in r["products"]} == {TODAY}


def test_missing_brand_keeps_old_products_and_date():
    r = merge({"hm": many("hm", 2)}, old("zara", 3), TODAY)
    row = brand_row(r, "zara")
    assert (row["stale"], row["updated"], row["count"]) == (True, "2026-12-24", 3)
    assert len(ids(r)) == 5


def test_brand_never_seen_is_reported_stale():
    row = brand_row(merge({"hm": many("hm", 2)}, None, TODAY), "zara")
    assert (row["stale"], row["updated"], row["count"]) == (True, None, 0)


@pytest.mark.parametrize("count,stale,kept", [(49, True, 100), (50, False, 50)])
def test_drop_below_half_keeps_old_and_marks_stale(count, stale, kept):
    r = merge({"zara": many("zara", count)}, old("zara", 100), TODAY)
    assert (brand_row(r, "zara")["stale"], len(ids(r))) == (stale, kept)


def test_first_seen_preserved():
    r = merge({"zara": many("zara", 4)}, old("zara", 3), TODAY)
    assert [p["first_seen"] for p in r["products"]] == ["2026-12-24"] * 3 + [TODAY]


def test_removed_product_disappears():
    assert "zara:3" not in ids(merge({"zara": many("zara", 3)}, old("zara", 4), TODAY))


def test_out_of_stock_product_dropped():
    r = merge({"zara": [product("zara", 1), product("zara", 2, stock=False)]}, None, TODAY)
    assert ids(r) == ["zara:1"]


def test_old_404_is_first_run_but_other_error_aborts():
    def fail(code):
        def opener(url, timeout):
            raise urllib.error.HTTPError(url, code, "", {}, None)
        return opener

    assert read_old("https://x", fail(404)) is None
    with pytest.raises(urllib.error.HTTPError):
        read_old("https://x", fail(500))
    assert read_old("https://x", lambda url, timeout: io.BytesIO(b'{"products": []}')) == {"products": []}


def test_merge_command_writes_files(tmp_path):
    new = tmp_path / "new"
    new.mkdir()
    (new / "zara.json").write_text(json.dumps([product("zara", 1), product("zara", 2, category="Diğer")]), "utf-8")
    cli.main(["merge", "--new", str(new), "--out", str(tmp_path / "data"), "--summary", str(tmp_path / "s.json")])
    data = json.loads((tmp_path / "data/products.json").read_text("utf-8"))
    summary = json.loads((tmp_path / "s.json").read_text("utf-8"))
    assert len(data["products"]) == 2 and data["generated"].startswith("20")
    assert summary["other"] == ["zara: Ürün 2"]


def test_check_fails_when_a_brand_is_stale(tmp_path, capsys):
    f = tmp_path / "s.json"
    row = {"id": "zara", "name": "Zara", "updated": TODAY, "count": 5}
    f.write_text(json.dumps({"brands": [{**row, "stale": False}]}), "utf-8")
    cli.main(["check", str(f)])
    f.write_text(json.dumps({"brands": [{**row, "stale": True}]}), "utf-8")
    with pytest.raises(SystemExit) as e:
        cli.main(["check", str(f)])
    assert e.value.code == 1 and "Zara" in capsys.readouterr().err


def test_accepted_brand_may_shrink():
    r = merge({"zara": many("zara", 10), "hm": many("hm", 10)}, old("zara", 100), TODAY, accept=["zara"])
    assert (brand_row(r, "zara")["stale"], len([i for i in ids(r) if i.startswith("zara")])) == (False, 10)
    assert brand_row(merge({}, old("zara", 100), TODAY, accept=["zara"]), "zara")["stale"]


def test_nothing_is_written_when_no_brand_arrived(tmp_path):
    with pytest.raises(SystemExit) as e:
        cli.main(["merge", "--new", str(tmp_path / "yok"), "--out", str(tmp_path / "data"), "--summary", str(tmp_path / "s.json")])
    assert e.value.code == 1 and not list(tmp_path.iterdir())


def test_new_is_brand_flag_or_seen_after_brand_joined():
    start = merge({"zara": [{**product("zara", 1), "new": True}, product("zara", 2)]}, None, "2026-12-01")
    assert [p["new"] for p in start["products"]] == [True, False]  # ilk günkü ürünlerin hepsi yeni sayılmaz
    now = {"zara": many("zara", 4)}
    later = merge(now, start, "2026-12-10")
    assert [p["new"] for p in later["products"]] == [True, False, False, True]  # 0 ve 3 sonradan geldi
    assert brand_row(later, "zara")["since"] == "2026-12-01"
    assert not any(p["new"] for p in merge(now, later, "2026-12-25")["products"])


def test_since_is_derived_from_data_without_it():
    before = old("zara", 3)
    for b in before["brands"]:
        del b["since"]
    r = merge({"zara": many("zara", 4)}, before, TODAY)
    assert [p["new"] for p in r["products"]] == [False] * 3 + [True]


def test_brand_that_failed_on_its_first_day_is_not_all_new():
    failed = merge({"hm": many("hm", 1)}, None, "2026-12-24")
    assert brand_row(failed, "zara")["since"] is None
    r = merge({"zara": many("zara", 3)}, failed, TODAY)
    assert not any(p["new"] for p in r["products"] if p["brand"] == "zara")
