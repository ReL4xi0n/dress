import json
import re
from pathlib import Path

import pytest

from bot.classify import WORDS, ZONES, category, color_group, norm_size, tr_lower


@pytest.mark.parametrize("args,want", [
    (("pullandbear", ["PANTOLON", "BASIC DENIM"], "", "Regular straight jean"), "Jean"),
    (("pullandbear", ["MONT"], "", "Dik yaka şişme mont"), "Mont ve kaban"),
    (("zara", ["BERMUDA"], "", "X"), "Şort"),
    (("zara", ["RUNNING SHOES"], "", "X"), "Sneaker"),
    (("zara", ["TROUSERS"], "", "RELAXED FIT EŞOFMAN ALTI"), "Eşofman"),
    (("zara", ["T-SHIRT"], "", "Triko polo"), "Polo"),
    (("hm", ["men_trousers_casual"], "", "Pantolon Relaxed Fit"), "Pantolon"),
    (("hm", ["men_hoodiessweatshirts_hoodies"], "", "X"), "Sweatshirt"),
    (("void", [], "Polo Yaka Tişört", "X"), "Polo"),
    (("void", [], "Çok satanlar", "KEMER SİYAH"), "Kemer"),
    (("hypetr", [], "T Shirt", "X"), "Tişört"),
    (("aksesuarix", [], "", "Clover Drip Iced Out Yonca Grillz"), "Takı"),
    (("aksesuarix", [], "", "Kahve Signature Super Baggy Erkek Sweatpant Eşofmanaltı"), "Eşofman"),
    (("zara", ["POLO SHIRT"], "", "CROPPED FIT POLO T-SHIRT"), "Polo"),
    (("void", [], "DIŞ GİYİM", "Premium Zip Oversize Hoodie"), "Sweatshirt"),
    (("void", [], "DIŞ GİYİM", "Bilinmeyen şey"), "Ceket"),
    (("void", [], "VOID | DENIM", "Oversize Kot Ceket"), "Ceket"),
    (("void", [], "VOID | DENIM", "Premium Baggy Pantolon"), "Jean"),
    (("void", [], "ERKEK", "Half-Zip Oversize Peluş"), "Sweatshirt"),
    (("hypetr", [], "Alt Giyim", "Camo Jorts"), "Şort"),
    (("hm", ["men_shorts_joggers"], "", "Scuba Şort Relaxed Fit"), "Şort"),
    (("hm", ["men_shoes_dressed"], "", "Derby Ayakkabı"), "Klasik, loafer ve babet"),
    (("hm", ["sportswear_men_activity_training_tops"], "", "Spor Üstü Muscle Fit"), "Tişört"),
    (("hm", ["sportswear_men_clothing_tops_vest"], "", "Kolsuz Spor Üstü"), "Atlet ve crop"),
    (("hm", ["sportswear_men_clothing_socks"], "", "5'li Spor Çorabı"), "Çorap"),
    (("hm", ["sportswear_women_activity_skiing_accessories"], "", "Spor Kar Maskesi"), "Şapka ve bere"),
    (("zara", [], "ZARA ATHLETICZ", "YÜN VE İPEK KOŞU BERESİ"), "Şapka ve bere"),
    (("pullandbear", ["SHOE", "SHOES"], "", "Dokulu makosenler"), "Klasik, loafer ve babet"),
    (("pullandbear", ["SHOE", "SHOES"], "", "Tokalı deri sabo"), "Terlik ve sandalet"),
    (("pullandbear", ["AYAKKABILAR", "SWIMWEAR"], "", "Deri tokalı sandalet"), "Terlik ve sandalet"),
    (("pullandbear", ["BATHROOM / FLIP-FLOP", "SWIMWEAR"], "", "Lastikli Terlik"), "Terlik ve sandalet"),
    (("pullandbear", [], "Ayakkabı", "Graffik Wood Parfüm"), "Parfüm"),
    (("zara", ["SWIMWEAR"], "", "DESENLİ BERMUDA"), "Mayo ve bikini"),
    (("hm", ["men_shorts_chinos"], "", "Chino Şort Loose Fit"), "Şort"),
    (("bershka", ["TRIKO"], "", "Baskılı kapüşonlu sweatshirt"), "Sweatshirt"),
    (("pullandbear", ["CEKET"], "", "Basic hırka"), "Kazak ve hırka"),
    (("void", [], "SWEATSHIRT", "Baskılı Oversize Long Sleeve Tişört"), "Tişört"),
    (("hm", ["sportswear_men_hoodies"], "", "Kapüşonlu Spor Üstü"), "Sweatshirt"),
    (("thedad", [], "SWEATSHIRT", "YIKAMALI BASİC SWEETSHİRT"), "Sweatshirt"),
    (("hm", ["men_jacketscoats_shirtjackets"], "", "Gabardin Overshirt Gömlek"), "Ceket"),
    (("bershka", [], "Fular ve kravat", "Klasik baskılı bandana"), "Atkı ve eldiven"),
    (("zara", ["DRESS"], "", "TRİKO MİDİ ELBİSE"), "Elbise ve tulum"),
    (("zara", ["BLAZER"], "", "TAKIM ELBİSE CEKETİ"), "Blazer"),
    (("zara", ["TROUSERS"], "", "TAKIM ELBİSE PANTOLONU"), "Pantolon"),
    (("zara", ["HEELED SANDAL"], "", "TOPUKLU DERİ SANDALET"), "Topuklu"),
    (("zara", ["HEELED ANKLE BOOT"], "", "TOPUKLU BİLEKTE BOT"), "Bot ve çizme"),
    (("zara", ["STOCKINGS-TIGHTS"], "", "20 DEN KÜLOTLU ÇORAP"), "Çorap"),
    (("zara", ["SHIRT"], "", "ZİNCİR BASKILI"), "Gömlek"),
    (("zara", ["WAISTCOAT"], "", "KAPİTONE YELEK"), "Yelek"),
    (("void", [], "Kadın Crop & Body", "Basic Crop"), "Atlet ve crop"),
    (("soldoutclo", [], "TAKIMLAR", "Eşofman Takımı"), "Takım"),
    (("hypetr", [], "Boxer", "3'lü Boxer Şort"), "İç giyim"),
    (("aksesuarix", [], "", "Deri Kartlık Cüzdan"), "Cüzdan"),
    (("juniorcrime", [], "", "Yıkama Efektli Baggy Jean Pantolon"), "Jean"),
    (("voyant", ["Zip-Up"], "", "Nocturno Zip-Up - Siyah"), "Sweatshirt"),
    (("witth", [""], "", "WITTH x Mattét Two-Tone Crewneck"), "Sweatshirt"),
    (("witth", [""], "", "WITTH x Deja Blue Corset Zip Up"), "Sweatshirt"),
    (("mushroom", [], "All Products", "Real Camo Paneled Zip"), "Sweatshirt"),
    (("hafka", [], "PANTOLON", "Gri Dokulu Soft Jogger Pantolon"), "Eşofman"),
    (("hafka", [], "PANTOLON", "Siyah Premium Basic Boxy Fit Takım Elbise"), "Takım"),
    (("void", [], "Kadın Crop & Body", "Basic Premium Body Suit"), "Atlet ve crop"),
    (("pullandbear", ["GÖMLEK", "TOP GÖMLEK"], "", "Pullu kuşaklı top"), "Bluz"),
    (("pullandbear", ["AYAKKABILAR", "SANDALET"], "", "Parçalı spor ayakkabı"), "Sneaker"),
    (("pullandbear", ["WALLETS"], "", "Çapraz askılı çanta"), "Çanta"),
    (("pullandbear", ["PLAJ", "BİKİNİ"], "", "Tie-dye bikini külot"), "Mayo ve bikini"),
    (("void", [], "PUFFER", "Puffer Ceket"), "Mont ve kaban"),
    (("bershka", ["Parfümeri"], "Yeni", "Eau de parfum BERSHKA Smoke Sandalwood 75 ml"), "Parfüm"),
    (("bershka", ["Parfümeri"], "Yeni", "Eau de Parfum Bershka LATE NIGHT AIR 100 ml"), "Parfüm"),
    (("bershka", ["Mayo Ve Bikini"], "", "Bağcıklı brezilya modeli külot"), "Mayo ve bikini"),
    (("zara", ["NIGHTIE/PYJAMAS"], "", "SATEN"), "İç giyim"),
    (("aksesuarix", [], "", "Off White Maske PG1054SY"), "Şapka ve bere"),
    (("aksesuarix", [], "", "Led Işıklı Peluş Kalp Yastık FT2507PM"), "Diğer"),
    (("flawwear", [], "Ayakkabı Ve Aksesuar", "Iphone 15 Pro Uyumlu Silikon Düz Mor Kılıf"), "Diğer"),
    (("pullandbear", ["SWEATSHIRT"], "", "Nakışlı panelli eşofman üstü"), "Sweatshirt"),
    (("zara", ["TROUSERS", "C-LEGGING"], "", "BARREL PANTOLON"), "Pantolon"),
    (("zara", ["LEGGINGS"], "", "SUNİ SÜET KEMERLİ TAYT"), "Tayt"),
    (("zara", ["ACCESSORIES"], "", "DERİ AYAKKABI ÇEKECEĞİ"), "Diğer"),
    (("zara", ["ACCESSORIES"], "", "NAYLON TAKIM ELBİSE KILIFI"), "Diğer"),
    (("zara", ["HAIR COSMETICS", "CARE HAIR"], "", "ZARA SAÇ SPREYİ DENİZ SUYU ETKİLİ 150ML"), "Diğer"),
    (("zara", ["HAIR COSMETICS", "CARE HAIR"], "", "SOLAR MANGO SAÇ PARFÜMÜ 75 ML"), "Parfüm"),
    (("zara", ["NIGHTIE/PYJAMAS"], "", "KARELİ PİJAMA TAKIMI"), "İç giyim"),
    (("hm", ["ladies_lingerie_shapewear_tights"], "", "Külotlu Çorap Control Top 40 Denye Lycra®"), "Çorap"),
    (("hm", ["ladies_tops_camisoles"], "", "Etek Ucu Balon Kesimli Kısa Üst"), "Bluz"),
    (("hm", ["ladies_dresses_flared"], "", "Etek Ucu Fırfırlı Elbise"), "Elbise ve tulum"),
    (("hm", ["ladies_shoes_slingback"], "", "Sivri Burunlu Arkası Açık Ayakkabı"), "Klasik, loafer ve babet"),
    (("hm", ["ladies_shoes_heels_pumps"], "", "Topuklu Arkası Açık Ayakkabı"), "Topuklu"),
    (("bershka", ["Topuklu Sandalet"], "", "TOKALI ARKASI AÇIK AYAKKABI"), "Topuklu"),
    (("hm", ["ladies_maternity_bottoms"], "", "MAMA 2 Parçalı Jarse Set"), "Takım"),
    (("hm", ["ladies_premium_selection_accessories"], "", "İpek Kumaş Kaplı Saç Lastiği"), "Takı"),
    (("hm", ["ladies_tops_bralette"], "", "Pullu Büstiyer Üst"), "Atlet ve crop"),
    (("hm", ["ladies_lingerie_bodiescorsets"], "", "V Yakalı Dantel Body"), "İç giyim"),
    (("void", [], "Yeni", "Bilinmeyen şey"), "Diğer"),
])
def test_category(args, want):
    assert category(*args) == want


@pytest.mark.parametrize("name,want", [
    ("SİYAH", "Siyah"), ("Koyu gri-bej", "Bej"), ("İNDİGO", "Mavi"),
    ("0-155", "Belirtilmemiş"), ("Dark Taupe", "Bej"), ("LACİVERT", "Lacivert"),
    ("Şarap rengi", "Bordo"), ("Kömür", "Gri"), ("Kestane", "Kahverengi"), ("Koyu erik rengi", "Mor"),
    ("Çi̇zgi̇li̇", "Çok renkli"), ("Çokrenkli", "Çok renkli"), ("Fildişi", "Beyaz"), ("Kemik", "Bej"),
    ("Orta-devetüyü", "Bej"), ("Nane", "Yeşil"), ("KOYU ANTRA", "Gri"), ("Koyusarı", "Sarı"), ("Saydam", "Belirtilmemiş"), ("Karadut moru", "Mor"), ("Duman", "Gri"), ("Safran", "Sarı"), ("Fuchsia", "Pembe"),
])
def test_color(name, want):
    assert color_group(name) == want


@pytest.mark.parametrize("args,want", [
    (("32", "Pantolon", "inch"), "42"),
    (("1 (XS-S)", "Mont ve kaban", "inch"), "XS-S"), (("3 (XL-2XL)", "Eşofman", "inch"), "XL-XXL"),
    (("Medium", "Tişört", "inch"), "M"), (("X Large", "Tişört", "inch"), "XL"), (("XXLARGE", "Pantolon", "inch"), "XXL"), (("X-Large", "Ceket", "inch"), "XL"),
    (("Standart Beden ( S-XL arası uyumlu)", "Şapka ve bere", "inch"), "Tek beden"),
    (("32/34", "Jean", "inch"), "42"),
    (("48", "Pantolon", "inch"), "48"),  # inçte 40'tan büyük sayı zaten Avrupa bedeni
    (("42", "Pantolon", "eu"), "42"),
    (("xl", "Tişört", "inch"), "XL"),
    (("42", "Sneaker", "inch"), "42 numara"),  # pantolon 42 ile karışmasın
    (("42,5", "Bot ve çizme", "eu"), "42.5 numara"),
    (("NOSIZE", "Çanta", "inch"), "Tek beden"),
    (("One Size", "Kemer", "inch"), "Tek beden"),
    (("2XL", "Tişört", "inch"), "XXL"),
    (("XXXL", "Tişört", "inch"), "3XL"),
])
def test_size(args, want):
    assert norm_size(*args) == want


def test_turkish_lowercase():
    assert tr_lower("IŞIK İNCE") == "ışık ince"


def test_site_shows_the_same_categories():
    js = (Path(__file__).parent.parent / "site/catalog.js").read_text("utf-8")
    body = re.search(r"export const BODY = (\{.*?\n\});?", js, re.S)[1].rstrip(";")
    assert json.loads(re.sub(r",(\s*\})", r"\1", body)) == ZONES
    assert set(WORDS) | {"Diğer"} == {c for cats in ZONES.values() for c in cats}
