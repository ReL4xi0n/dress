import pytest

from bot import shoes


@pytest.mark.parametrize("a,b", [
    ("Air Jordan 4 Retro “Black Cat”", "Nike AJ4 Black Cat"),
    ("Samba OG “ Triple Black “", "Adidas Samba OG Triple Black"),
    ("Nike Air Jordan 4 Retro  Purple Metallic", "Air Jordan 4 “Metallic Purple” "),
    ("Air Jordan 4 “Tech Grey” (aka “White Oreo”) ", "AIR JORDAN 4 RETRO \"WHITE OREO\""),
    ("AİR JORDAN 4 SEA FOAM", "Nike Air Jordan 4 Seafoam"),
    ("NB 9060 Workwear", "NEW BALANCE 9060 \"WORKWEAR\""),
    ("P6000 “Black White”", "Nike P-6000 BLACK WHITE"),
    ("Air Force 1 '07 “White Black Outsole”", "Nike Air Force 1 Low White Black Outsole"),
    ("Nike Dunk Low Siyah Beyaz", "Dunk Low “Black White”"),
    ("Alexander McQueen Oversized White Black Leather", "Alexander Mcqueen Oversized White Black Leather "),
])
def test_same_shoe(a, b):
    assert shoes.keys(a) & shoes.keys(b)


@pytest.mark.parametrize("a,b", [
    ("Samba OG White Black", "Samba OG Black White"),  # beyaz üstüne siyah, siyah üstüne beyaz
    ("Air Jordan 1 Low “Mocha”", "Air Jordan 1 High “Mocha”"),
    ("Nike Air Force 1 Low “Valentine’s Day” 2024", "Air Force 1 Low “Valentine’s Day” 2026"),
    ("Air Jordan 1 “Denim”", "Air Jordan 1 Low “Denim”"),
    ("Air Jordan 4 Retro “Kaws”", "Air Jordan 4 Retro “Kaws” Black"),
    ("Adidas Sambae Leopard", "Samba OG Leopard"),
    ("New Balance 530 White Silver", "New Balance 550 White Silver"),
    ("Birkenstock Arizona Terlik", "Birkenstock Arizona Terlik"),  # rengi yok, aynısı mı bilinmez
    ("Hermes Paris “Men” Premium", "Hermes Paris “Men” Premium"),
    ("G.Goose Ball Star Woman Premium", "G.Goose Ball Star Woman Premium"),
    ("Gucci Boots Woman Premium", "Guccı Boots Women's Premium"),
    ("Birkenstock Loafer Terlik", "Birkenstock Loafer Terlik"),
])
def test_different_shoes(a, b):
    assert not shoes.keys(a) & shoes.keys(b)


def row(shop, name, price=300000, sizes=("41", "42"), old=None, n=1, stock=True, **more):
    return {"id": f"{shop}:{n}", "brand": shop, "name": name, "url": f"https://{shop}/{n}", "category": "Sneaker", "new": False,
            "gender": "unisex", "first_seen": "2026-12-20", "colors": [{
                "name": "x", "group": "Siyah", "image": f"https://{shop}/{n}.jpg", "price": price, "old_price": old, "url": "",
                "shop": "", "in_stock": stock, "sizes": [{"name": s, "stock": True, "norm": f"{s} numara"} for s in sizes]}]} | more


def test_offers_of_one_shoe_become_one_product_cheapest_first():
    [p] = shoes.group([row("lodblan", "Air Jordan 4 “Black Cat”", 340000), row("lntstep", "Nike Air Jordan 4 Retro Black Cat", 310000),
                       row("sneakerlife", "AİR JORDAN 4 BLACK CAT", 330000)])
    assert [(c["shop"], c["price"], c["url"]) for c in p["colors"]] == [
        ("lntstep", 310000, "https://lntstep/1"), ("sneakerlife", 330000, "https://sneakerlife/1"), ("lodblan", 340000, "https://lodblan/1")]
    assert (p["brand"], p["name"], p["category"]) == ("lntstep", "Nike Air Jordan 4 Retro Black Cat", "Jordan 4")
    assert p["id"].startswith("ayakkabi:") and {c["group"] for c in p["colors"]} == {"Siyah"}


def test_same_shop_twice_keeps_the_cheaper():
    [p] = shoes.group([row("lodblan", "Air Jordan 4 “Black Cat”", 340000), row("lodblan", "Air Jordan 4 “Black Cat”", 320000, n=2)])
    assert [c["price"] for c in p["colors"]] == [320000]


def test_editions_are_separate_only_where_one_shop_sells_both():
    def cards(*names):
        return sorted(sorted(c["name"] for c in p["colors"]) for p in shoes.group([row(s, x, n=n) for n, (s, x) in enumerate(names)]))

    # Mağazalar "OG" ve "SE" sözünü kimi zaman yazar kimi zaman yazmaz
    assert len(cards(("lodblan", "Air Jordan 1 Low OG Mystic Navy"), ("lntstep", "Air Jordan 1 Low Mystic Navy"))) == 1
    assert cards(("lodblan", "Air Jordan 1 Low True Blue"), ("bythreestars", "Air Jordan 1 Low SE True Blue"), ("bythreestars", "Air Jordan 1 Low True Blue")) == [
        ["Air Jordan 1 Low SE True Blue"], ["Air Jordan 1 Low True Blue", "Air Jordan 1 Low True Blue"]]
    assert len(cards(("lodblan", "Travis Scott x Air Jordan 1 Low OG SP Black Phantom"), ("lodblan", "Travis Scott x Air Jordan 1 Low Black Phantom"))) == 1


def test_aka_connects_two_names():
    names = ["Air Jordan 4 “Tech Grey”", "Air Jordan 4 “Tech Grey” (aka “White Oreo”)", "Air Jordan 4 “White Oreo”"]
    assert len(shoes.group([row(s, n) for s, n in zip(shoes.SHOPS, names)])) == 1


def test_id_does_not_depend_on_which_shops_answered():
    a, b = row("lodblan", "Air Jordan 4 “Black Cat”"), row("lntstep", "Nike Air Jordan 4 Black Cat")
    assert shoes.group([a, b])[0]["id"] == shoes.group([b])[0]["id"]


def test_unnamed_shoe_stays_alone():
    r = [row("bythreestars", "Hermes Paris “Men” Premium", n=n) for n in (1, 2)]
    assert [(p["id"], p["colors"][0]["shop"]) for p in shoes.group(r)] == [
        ("bythreestars:1", "bythreestars"), ("bythreestars:2", "bythreestars")]


def test_colors_of_one_product_are_separate_shoes():
    r = row("sneakerlife", "Golden Goose Super-Star")
    r["colors"] = [{**r["colors"][0], "name": n} for n in ("Siyah", "Leopar")]
    assert [p["name"] for p in shoes.group([r])] == ["Golden Goose Super-Star Siyah", "Golden Goose Super-Star Leopar"]


def test_new_only_when_new_everywhere_and_first_day_is_the_oldest():
    [p] = shoes.group([row("lodblan", "Dunk Low “Panda”", new=True), row("lntstep", "Dunk Low Panda", first_seen="2026-12-01")])
    assert (p["new"], p["first_seen"]) == (False, "2026-12-01")


@pytest.mark.parametrize("name,want", [
    ("Nike Dunk Low Panda", ("Nike", "Dunk")), ("SB Dunk Low x Jordan 4", ("Jordan", "Jordan 4")),
    ("Travis Scott x Air Jordan 1 Low OG Mocha", ("Jordan", "Jordan 1 Low")), ("Nike AJ4 Black Cat", ("Jordan", "Jordan 4")),
    ("NB 9060 Sea Salt", ("New Balance", "9060")), ("Samba OG White", ("Adidas", "Samba")), ("Superstar Core Black", ("Adidas", "Superstar")),
    ("G.Goose Superstar White", ("Diğer", "Golden Goose")), ("U.G Classic Clear Mini", ("Diğer", "UGG")), ("Camper Pelotas", ("Diğer", "Öbür markalar")),
    ("Air Max Plus Black", ("Nike", "Air Max Plus")), ("Nike Pegasus 41", ("Nike", "Diğer Nike")),
    ("Air Jordan 1 Smoke Grey Low", ("Jordan", "Jordan 1 Low")), ("Air Jordan I Low Travis Scott", ("Jordan", "Jordan 1 Low")),
    ("Nike Air Jordan Retro 4 Navy", ("Jordan", "Jordan 4")), ("Air Jordan 11 Cool Grey", ("Jordan", "Diğer Jordan"))])
def test_family(name, want):
    assert shoes.family(name) == want


def test_zones_list_only_what_is_there():
    assert shoes.zones({"Dunk", "UGG", "Air Force 1"}) == {
        "Nike": ["Dunk", "Air Force 1"], "Jordan": [], "Adidas": [], "New Balance": [], "Diğer": ["UGG"]}


def test_model_names_are_unique():
    labels = [label for _, label, _ in shoes.FAMILIES]
    assert len(labels) == len(set(labels))


def test_same_name_but_another_shoe_stays_apart():
    rows = [row("lntstep", "Nike Blazer Mid 77 Vintage"), row("lodblan", "Nike Blazer Mid 77 Vintage"), row("bythreestars", "Blazer Mid 77 Vintage")]
    assert sorted(len(p["colors"]) for p in shoes.group(rows)) == [1, 2]


def test_only_shoes_are_kept():
    from bot.model import Color, Product, Size

    def product(name, sizes, category="Diğer"):
        return Product("lntstep:1", "lntstep", name, "", category, "", [
            Color("x", "Siyah", "", 1, None, True, [Size(s, True, s) for s in sizes])])

    kept = shoes.only_shoes([product("Nike Dunk Low Panda", ["41"]), product("Longchamp Le Pliage", []), product("Alo Yoga Şort", ["S"]),
                             product("Miu Miu Hırka", ["38"], "Kazak ve hırka"), product("UGG Tazz Slipper", ["38"]),
                             product("Nike Blazer Mid 77 Vintage", ["42"], "Blazer"), product("Nike Dunk Low Denim Turquoise", ["42"], "Jean"),
                             product("Nike Ayakkabı Çantası", ["41"], "Çanta")])
    assert [(p.name, p.category) for p in kept] == [
        ("Nike Dunk Low Panda", "Sneaker"), ("UGG Tazz Slipper", "Terlik ve sandalet"), ("Nike Blazer Mid 77 Vintage", "Sneaker"),
        ("Nike Dunk Low Denim Turquoise", "Sneaker")]
    assert kept[0].colors[0].sizes[0].norm == "41 numara"

    # Renk ve ad sözleri giyim sözüne benzeyebilir
    named = ["Air Force 1 Low Color of the Month", "Jordan 1 Low Diamond Shorts", "Chuck 70 High Top Black", "Adidas Nite Jogger Crystal White",
             "Nike Blazer 77 Jumbo University Blue", "NB 9060 Nightwatch", "Golden Goose True-Star Silver Heel Tab"]
    assert [(p.name, p.category) for p in shoes.only_shoes([product(n, ["41"]) for n in named])] == [(n, "Sneaker") for n in named]
    # Çanta ve termos ayakkabı numarası taşımaz
    assert shoes.only_shoes([product(n, []) for n in ("Fendi Baguette Mini", "Stanley Quencher Pipetli Termos Bardak")]) == []
