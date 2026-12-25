import io
import json
import urllib.error

import pytest

from bot import __main__ as cli
from bot.merge import merge, read_old, section, shoe_section

TODAY = "2026-12-25"


def product(brand, n, stock=True, category="Jean"):
    return {"id": f"{brand}:{n}", "brand": brand, "name": f"Ürün {n}", "url": "https://x", "category": category, "gender": "erkek",
            "source_category": "", "colors": [{"name": "Siyah", "group": "Siyah", "image": "", "price": 100,
                                               "old_price": None, "url": "", "in_stock": stock, "sizes": []}]}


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
    cli.main(["merge", "--new", str(new), "--out", str(tmp_path / "data"), "--summary", str(tmp_path / "s.json"), "--by-hand", str(tmp_path / "yok")])
    data = json.loads((tmp_path / "data/products.json").read_text("utf-8"))
    summary = json.loads((tmp_path / "s.json").read_text("utf-8"))
    assert len(data["products"]) == 2 and data["generated"].startswith("20")
    assert summary["other"] == ["zara: Ürün 2"]
    assert len(json.loads((tmp_path / "data/erkek.json").read_text("utf-8"))["products"]) == 2
    assert json.loads((tmp_path / "data/kadin.json").read_text("utf-8"))["products"] == []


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


def test_sections_share_unisex_products():
    rows = [{**product("void", n), "gender": g, "types": []} for n, g in enumerate(["erkek", "kadin", "unisex"])]
    data = merge({"void": rows}, None, TODAY)
    men, women = section(data, "erkek"), section(data, "kadin")
    assert (ids(men), ids(women)) == (["void:0", "void:2"], ["void:1", "void:2"])
    assert not {"gender", "types", "source_category"} & set(men["products"][0])


def test_section_lists_its_own_stores_and_the_ones_that_never_arrived():
    data = merge({"void": [{**product("void", 1), "gender": "kadin"}], "thedad": [{**product("thedad", 1), "gender": "erkek"}]}, None, TODAY)
    women = {b["id"] for b in section(data, "kadin")["brands"]}
    assert "void" in women and "thedad" not in women and "zara" in women


def test_shoe_shops_have_their_own_section():
    shoe = lambda shop, name: {**product(shop, 1, category="Sneaker"), "name": name, "gender": "unisex"}
    data = merge({"lodblan": [shoe("lodblan", "Air Jordan 4 Black Cat")], "lntstep": [shoe("lntstep", "Nike Air Jordan 4 Retro Black Cat")]}, None, TODAY)
    assert len(data["products"]) == 2
    [p] = shoe_section(data)["products"]
    assert {c["shop"] for c in p["colors"]} == {"lodblan", "lntstep"}
    assert shoe_section(data)["zones"]["Jordan"] == ["Jordan 4"]
    assert {b["id"] for b in shoe_section(data)["brands"]} == {"lntstep", "lodblan", "sneakerlife", "bythreestars"}
    for who in ("erkek", "kadin"):
        assert section(data, who)["products"] == [] and "lodblan" not in {b["id"] for b in section(data, who)["brands"]}


def test_list_saved_by_hand_shows_its_own_date():
    by_hand = {"lodblan": {"date": "2026-12-20", "products": many("lodblan", 3)}}
    r = merge({}, None, TODAY, saved=by_hand)
    row = brand_row(r, "lodblan")
    assert (row["count"], row["updated"], row["stale"]) == (3, "2026-12-20", True) and not any(p["new"] for p in r["products"])
    # yayındaki veri daha yeniyse elle alınan liste onu ezmez
    newer = {"brands": [{**row, "updated": "2026-12-22"}], "products": r["products"][:1]}
    assert brand_row(merge({}, newer, TODAY, saved=by_hand), "lodblan")["count"] == 1
    # aynı gün düzeltilen liste de geçer, "yeni"ler iki hafta sonra eskir
    again = {"lodblan": {"date": "2026-12-20", "products": [{**p, "new": True} for p in many("lodblan", 2)]}}
    fixed = merge({}, r, TODAY, saved=again)
    assert brand_row(fixed, "lodblan")["count"] == 2 and all(p["new"] for p in fixed["products"])
    for saved in (again, None):
        assert not any(p["new"] for p in merge({}, fixed, "2027-01-04", saved=saved)["products"])
    # elle alınan daha yeni liste küçülmüş olsa da geçer
    fewer = {"lodblan": {"date": "2026-12-23", "products": many("lodblan", 1)}}
    assert brand_row(merge({}, r, TODAY, saved=fewer), "lodblan")["count"] == 1


def test_save_keeps_the_good_list_when_the_new_one_is_short(tmp_path, monkeypatch):
    from bot.model import Color, Product
    shoe = lambda n: Product(f"lodblan:{n}", "lodblan", "Dunk", "https://x", "Sneaker", "", [Color("x", "Siyah", "", 100, None, True)])
    ask = lambda count, *extra: (monkeypatch.setitem(cli.BRANDS, "lodblan", lambda: [shoe(n) for n in range(count)]),
                                 cli.main(["save", "lodblan", "--out", str(tmp_path), *extra]))
    saved = lambda: len(json.loads((tmp_path / "lodblan.json").read_text("utf-8"))["products"])
    ask(10)
    for short in (0, 4):
        with pytest.raises(SystemExit):
            ask(short)
        assert saved() == 10
    ask(4, "--force")
    assert saved() == 4 and [f.name for f in tmp_path.iterdir()] == ["lodblan.json"]


def test_first_run_with_women_does_not_mark_everything_new():
    before = old("zara", 3, "2026-12-01")
    for p in before["products"]:
        del p["gender"]  # kadın bölümünden önceki kayıt
    now = [{**p, "gender": "kadin"} for p in many("zara", 5)]
    r = merge({"zara": now}, before, "2026-12-10")
    assert not any(p["new"] for p in r["products"])
    later = merge({"zara": now + [{**product("zara", 9), "gender": "kadin"}]}, r, "2026-12-11")
    assert [p["id"] for p in later["products"] if p["new"]] == ["zara:9"]


@pytest.mark.parametrize("was,name,want", [
    ("Ceket ve mont", "Siyah Şişme Mont", "Mont ve kaban"), ("Ceket ve mont", "Kapitone Yelek", "Yelek"),
    ("Bot", "Deri model", "Bot ve çizme"), ("İç giyim ve çorap", "3'lü Boxer", "İç giyim"),
    ("Klasik ve loafer", "Deri model", "Klasik, loafer ve babet"), ("Mayo", "Desenli model", "Mayo ve bikini"),
    ("Diğer", "Metal Anahtarlık", "Takı"), ("Tişört", "Ürün", "Tişört")])
def test_store_that_failed_today_gets_the_new_category_names(was, name, want):
    before = merge({"zara": [{**product("zara", 1), "name": name}]}, None, "2026-12-24")
    before["products"][0]["category"] = was
    assert merge({}, before, TODAY)["products"][0]["category"] == want
