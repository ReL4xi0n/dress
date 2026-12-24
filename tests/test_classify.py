import pytest

from bot.classify import category, color_group, norm_size, tr_lower


@pytest.mark.parametrize("args,want", [
    (("pullandbear", ["PANTOLON", "BASIC DENIM"], "", "Regular straight jean"), "Jean"),
    (("pullandbear", ["MONT"], "", "Dik yaka şişme mont"), "Ceket ve mont"),
    (("zara", ["BERMUDA"], "", "X"), "Şort"),
    (("zara", ["RUNNING SHOES"], "", "X"), "Sneaker"),
    (("zara", ["T-SHIRT"], "", "Triko polo"), "Polo"),
    (("hm", ["men_trousers_casual"], "", "Pantolon Relaxed Fit"), "Pantolon"),
    (("hm", ["men_hoodiessweatshirts_hoodies"], "", "X"), "Sweatshirt"),
    (("void", [], "Polo Yaka Tişört", "X"), "Polo"),
    (("void", [], "Çok satanlar", "KEMER SİYAH"), "Kemer"),
    (("void", [], "Yeni", "Bilinmeyen şey"), "Diğer"),
])
def test_category(args, want):
    assert category(*args) == want


@pytest.mark.parametrize("name,want", [
    ("SİYAH", "Siyah"), ("Koyu gri-bej", "Bej"), ("İNDİGO", "Mavi"),
    ("0-155", "Belirtilmemiş"), ("Dark Taupe", "Bej"), ("LACİVERT", "Lacivert"),
])
def test_color(name, want):
    assert color_group(name) == want


@pytest.mark.parametrize("args,want", [
    (("32", "Pantolon", "inch"), "42"),
    (("32/34", "Jean", "inch"), "42"),
    (("48", "Pantolon", "inch"), "48"),  # inçte 40'tan büyük sayı zaten Avrupa bedeni
    (("42", "Pantolon", "eu"), "42"),
    (("xl", "Tişört", "inch"), "XL"),
    (("42", "Sneaker", "inch"), "42"),
])
def test_size(args, want):
    assert norm_size(*args) == want


def test_turkish_lowercase():
    assert tr_lower("IŞIK İNCE") == "ışık ince"
