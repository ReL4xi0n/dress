# Erkek Giyim Kataloğu Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Yedi markanın erkek ürünlerini her gün toplayıp tek, filtrelenebilir bir sitede göstermek.

**Architecture:** Python botu her markayı ayrı bir GitHub Actions işinde okur ve ortak biçimde JSON yazar. Birleştirme işi, yayındaki `products.json` ile karşılaştırıp yenisini üretir ve statik siteyle birlikte GitHub Pages'e koyar. Filtreleme tarayıcıda yapılır.

**Tech Stack:** Python 3.12, uv, Scrapling 0.5.4, pytest. Site: derleme adımı ve kütüphane olmadan HTML, CSS, ES modülleri, testler `node --test`. Ekran kontrolü: agent-browser.

**Spec:** `docs/superpowers/specs/2026-12-24-erkek-giyim-katalogu-design.md`

## Global Constraints

- Marka kimlikleri: `zara`, `bershka`, `pullandbear`, `hm`, `void`, `thedad`, `hypetr`.
- Fiyatlar her yerde **kuruş, tam sayı** (`219000` = 2.190 TL).
- Aynı markaya istekler sırayla, aralarında en az 1 saniye. 403 gelince tekrar denenmez.
- Kategori adları spec'teki "Ortak kategoriler" listesiyle birebir aynı. Eşleşmeyen: `Diğer`.
- Arayüz metni Türkçe. Site `noindex`, marka logosu yok.
- Repo herkese açık: kişisel bilgi yok, commit e-postası GitHub noreply adresi (repoda ayarlı).
- Testler siteye istek atmaz, `tests/fixtures/` içindeki küçültülmüş gerçek yanıtları kullanır.
- Site kodundan önce modern-web-guidance ve frontend-design okunur. İkincisi kurulu değil, dosyası: `~/.claude/plugins/marketplaces/claude-plugins-official/plugins/frontend-design/skills/frontend-design/SKILL.md`.

## Review Focus

1. Site 200 koduyla ürün yerine doğrulama sayfası döndürür → marka başarısız sayılır, "0 ürün" yayınlanmaz (Görev 1).
2. Bershka/Pull&Bear bedeni `SOLD_OUT` ama `isBuyable: true` → stokta yok (Görev 3).
3. Türkçe büyük/küçük harf: "ŞORT", "sort", "İndigo", "ındigo" aynı sonucu bulur (Görev 7).
4. Eski bir linkte artık olmayan marka veya kategori var → o seçim yok sayılır, sayfa boş kalmaz (Görev 7).
5. Yayındaki eski veri okunamaz (404 değil, ağ hatası) → yayın durur, eski site yerinde kalır (Görev 6).

## Dosyalar

```
bot/model.py          ürün biçimi            bot/brands/zara.py, hm.py, inditex.py, ikas.py
bot/fetch.py          istek, bekleme, hata   bot/brands/__init__.py   marka listesi
bot/classify.py       kategori, renk, beden  bot/merge.py             eski + yeni veri
bot/categories.toml   eşleme kuralları       bot/__main__.py          komutlar
site/index.html, style.css, app.js (ekran), catalog.js (filtre mantığı), fonts/
tests/ (pytest), site/catalog.test.js, .github/workflows/daily.yml, test.yml
```

---

### Task 1: Ürün biçimi ve istek katmanı

**Files:** Create `pyproject.toml`, `bot/model.py`, `bot/fetch.py`, `.gitignore`, `.gitattributes` (`* text=auto eol=lf`), `.github/workflows/test.yml`. Test `tests/test_fetch.py`.

**Interfaces — Produces:**
```python
@dataclass
class Size:    name: str; stock: bool; norm: str = ""       # norm: filtrede kullanılan beden
@dataclass
class Color:   name: str; group: str; image: str; price: int; old_price: int | None; sizes: list[Size]; in_stock: bool
@dataclass
class Product: id: str; brand: str; name: str; url: str; category: str; source_category: str; colors: list[Color]
# id = f"{brand}:{markanın ürün no}"
class Blocked(Exception)   # 403 ya da beklenmeyen içerik
class Client:
    def __init__(self, send, delay: float = 1.0, sleep=time.sleep)
    def text(self, url: str, must_contain: str, **kw) -> str
    def json(self, url: str, **kw) -> dict
def scrapling_send(url, **kw) -> tuple[int, str]   # Fetcher.get(impersonate="chrome", stealthy_headers=True)
```

- [ ] Testleri yaz (`send` sahte): `test_403_raises_blocked_without_retry` (çağrı sayısı 1); `test_500_retries_three_times_then_raises` (çağrı 3); `test_challenge_page_with_200_is_blocked` (`json()` HTML alınca ve `text()` içinde `must_contain` yokken `Blocked`); `test_waits_between_requests` (iki istekte `sleep` en az bir kez `1.0` ile).
- [ ] `uv run pytest -q` → FAIL.
- [ ] Kodu yaz. `test.yml`: push'ta `uv run pytest -q` ve `node --test site/`.
- [ ] `uv run pytest -q` → PASS. Commit: `feat: product model and polite client`.

### Task 2: Kategori, renk ve beden eşleme

**Files:** Create `bot/classify.py`, `bot/categories.toml`. Test `tests/test_classify.py`.

**Interfaces — Produces:**
```python
def category(brand: str, types: list[str], source: str, name: str) -> str
def color_group(name: str) -> str      # Siyah Beyaz Gri Bej Kahverengi Lacivert Mavi Yeşil Haki Kırmızı Bordo Pembe Mor Sarı Turuncu "Çok renkli" Belirtilmemiş
def norm_size(name: str, category: str, scale: str) -> str   # scale: "eu" | "inch"
def tr_lower(s: str) -> str            # İ→i, I→ı
```
`category` sırası: markanın türü (`[types.<marka>]`, tam eşleşme) → `source` → `name` (ikisi de ortak kelime kuralları) → `Diğer`. Sonra düzeltme: sonuç Pantolon ve türde/adda `denim|jean|kot` varsa Jean; Tişört ve `polo` varsa Polo.

- [ ] Testleri yaz:
```python
@pytest.mark.parametrize("args,want", [
  (("pullandbear", ["PANTOLON", "BASIC DENIM"], "", "Regular straight jean"), "Jean"),
  (("pullandbear", ["MONT"], "", "Dik yaka şişme mont"), "Ceket ve mont"),
  (("zara", ["BERMUDA"], "", "X"), "Şort"),
  (("zara", ["RUNNING SHOES"], "", "X"), "Sneaker"),
  (("hm", ["men_trousers_casual"], "", "Pantolon Relaxed Fit"), "Pantolon"),
  (("hm", ["men_hoodiessweatshirts_hoodies"], "", "X"), "Sweatshirt"),
  (("void", [], "Polo Yaka Tişört", "X"), "Polo"),
  (("void", [], "Çok satanlar", "KEMER SİYAH"), "Kemer"),
  (("void", [], "Yeni", "Bilinmeyen şey"), "Diğer")])
def test_category(args, want): assert category(*args) == want
def test_color(): assert [color_group(x) for x in ("SİYAH","Koyu gri-bej","İNDİGO","0-155","Dark Taupe")] == ["Siyah","Bej","Mavi","Belirtilmemiş","Bej"]
def test_size():
    assert norm_size("32", "Pantolon", "inch") == "42" and norm_size("32/34", "Jean", "inch") == "42"
    assert norm_size("42", "Pantolon", "eu") == "42" and norm_size("48", "Pantolon", "inch") == "48"   # inçte 40'tan büyükse zaten Avrupa
    assert norm_size("xl", "Tişört", "inch") == "XL" and norm_size("42", "Sneaker", "inch") == "42"
```
- [ ] Çalıştır → FAIL. Kodu yaz → PASS. Commit: `feat: map brand categories, colors and sizes`.

### Task 3: Bershka ve Pull&Bear

**Files:** Create `bot/brands/__init__.py`, `bot/brands/inditex.py`, `bot/__main__.py`, `tests/fixtures/inditex_{categories,products}.json`. Test `tests/test_inditex.py`.

**Interfaces:**
- Consumes: Görev 1 ve 2.
- Produces: `inditex.scrape(brand: str, client: Client) -> list[Product]`, `inditex.parse(brand, raw: dict) -> Product | None`; `BRANDS: dict[str, Callable[[], list[Product]]]`; komut `uv run python -m bot scrape <marka> --out <klasör>` → `<klasör>/<marka>.json` (Product listesi). Hatada çıkış kodu 1 ve dosya yok.

Mağaza numaraları ve adresler spec tablosunda. Erkek kökünün (`nameEn` `MEN`/`MAN`) bütün alt kategorileri taranır, footer, hediye kartı ve deneme odası atlanır. Ürün ayrıntısı 20'şerlik gruplarla. Beden ölçeği `eu`. Ürün linki: `https://www.<alan>/tr/<productUrl>.html` biçimi varsayılmaz, üç üründe açılarak doğrulanır.

- [ ] Gerçek yanıttan küçük örnek kaydet: biri indirimli, biri `SOLD_OUT` bedenli, biri kadın (`section` "1") olmak üzere 4 ürün.
- [ ] Testleri yaz: `test_sold_out_size_is_not_in_stock_even_if_buyable`; `test_running_out_is_in_stock`; `test_old_price` (`old_price == 161000`); `test_women_product_returns_none`; `test_image_skips_color_swatch` (seçilen medya `clazz` 1); `test_same_product_in_two_categories_once`; `test_failed_scrape_exits_1_and_writes_nothing`.
- [ ] FAIL → kodu yaz → PASS.
- [ ] Canlı: iki markayı **aynı anda** arka planda çalıştır. Beklenen: her biri en az 1000 ürün, `Diğer` %5'ten az. Değilse `categories.toml` tamamlanır. Commit: `feat: Bershka and Pull&Bear`.

### Task 4: Zara ve H&M

**Files:** Create `bot/brands/zara.py`, `bot/brands/hm.py`, fixture'ları. Test `tests/test_zara.py`, `tests/test_hm.py`. Modify `bot/brands/__init__.py`.

**Interfaces — Produces:** `zara.scrape(client)`, `hm.scrape(client)` → `list[Product]`.

Zara: üstten aşağı inilir, ürün döndüren kategorinin altına inilmez. Zara Home, hediye kartı, mağaza dalları atlanır. `kind == "Marketing"` atlanır. Tür `[familyName, subfamilyName]`. `availability` küçük harfe çevrilip `in_stock` ile karşılaştırılır. `sizes` boş.
H&M: erkek menüsündeki `/tr_tr/erkek/(urune-gore-satin-al|ayakkabi|aksesuar|indirim)/...` sayfaları, `pagination.totalPages` kadar `?page=N`. Ürün numarasının ilk 7 hanesi aynı olanlar tek ürünün renkleri. Ölçek `inch`.

- [ ] Zara testleri: `test_marketing_tiles_skipped`, `test_coming_soon_not_in_stock`, `test_uppercase_IN_STOCK_counts`, `test_does_not_descend_when_parent_has_products`.
- [ ] H&M testleri: `test_colors_merged_by_first_seven_digits`, `test_red_price_is_current_white_is_old` (`79900`, `159900`), `test_reads_every_page` (3 sayfalık sahte istemci), `test_zero_stock_size`.
- [ ] FAIL → kodu yaz → PASS.
- [ ] Zara'da indirimli bir ürün bulunursa eski fiyat alanını doğrula ve testini ekle. Bulunmazsa `old_price` `None` kalır, spec'in "Doğrulanmadı" satırı durur.
- [ ] Canlı: ikisi aynı anda. Beklenen: H&M pantolon + jean sayısı sitedeki toplamla ±%5, Zara en az 500 ürün, `Diğer` %5'ten az. Commit: `feat: Zara and H&M`.

### Task 5: VOID, The Dad ve Hypetr

**Files:** Create `bot/brands/ikas.py`, `bot/brands/ikas.graphql` (gizli `dress-test` reposundaki `q.graphql`), `bot/brands/ikas.toml`, fixture'ı. Test `tests/test_ikas.py`. Modify `bot/brands/__init__.py`.

**Interfaces — Produces:** `ikas.scrape(brand: str, client: Client) -> list[Product]`; `ikas.page_config(html: str) -> dict` (anahtarlar `apiKey, storefrontId, salesChannelId, merchantId, categoryId`).

`ikas.toml` marka başına `base`, `scale` ve taranacak kategori adreslerini tutar. Her kategori sayfasından no okunur, o no ile bütün sayfalar istenir. Ürünün `source` değeri, bulunduğu en ayrıntılı kategorinin adıdır.

- [ ] Testleri yaz: `test_page_config_next_data`, `test_page_config_ikas_data`, `test_same_id_per_color_rows_become_one_product`, `test_price` (`discountPrice` 999, `sellPrice` 1999 → `99900`, `199900`; indirim yoksa `old_price is None`), `test_stock` (`stockCount` 0 → yok; `sellIfOutOfStock` → var; `isActive` false → yok), `test_config_has_no_women_slugs` (`kadin`, `etek`, `crop` ile başlayan yok).
- [ ] FAIL → kodu yaz → PASS.
- [ ] Beden adlarına bakıp `scale` değerini belirle. Üçünü aynı anda canlı çalıştır. Beklenen: üçünde de ürün var, `Diğer` %5'ten az, VOID'de rastgele 20 üründe kadın ürünü yok. Commit: `feat: VOID, The Dad and Hypetr`.

### Task 6: Birleştirme ve günlük görev

**Files:** Create `bot/merge.py`, `.github/workflows/daily.yml`. Modify `bot/__main__.py`. Test `tests/test_merge.py`.

**Interfaces — Produces:**
```python
def merge(new: dict[str, list[dict]], old: dict | None, today: str) -> dict
```
Çıktı `products.json`: `{"generated": ISO, "brands": [{"id","name","updated","stale","count"}], "products": [Product alanları + "first_seen"]}`. Komut: `uv run python -m bot merge --new <klasör> --old-url <adres> --out site/data`. Yanına `summary.json` (marka sayıları, `Diğer` ürünlerin adları) yazar.

- [ ] Testleri yaz: `test_missing_brand_keeps_old_products_and_date`; `test_drop_below_half_keeps_old_and_marks_stale` (100 → 49 eski kalır, 100 → 50 yenisi alınır); `test_first_run_without_old`; `test_first_seen_preserved`; `test_removed_product_disappears`; `test_out_of_stock_product_dropped`; `test_old_404_is_first_run_but_other_error_aborts`.
- [ ] FAIL → kodu yaz → PASS.
- [ ] `daily.yml`: `cron: "17 3 * * *"` (06.17 Türkiye) + `workflow_dispatch`. `scrape` işi: 7 markalık matrix, `fail-fast: false`, 45 dakika sınır, sonucu artifact. `publish` işi: `if: !cancelled()`, birleştir, `data/summary.json` dosyasını ana dala işle, Pages'e koy, en son bayat marka varsa hata ver ki GitHub e-posta atsın. `concurrency: daily`. Commit: `feat: merge and daily workflow`.

### Task 7: Filtre mantığı

**Files:** Create `site/catalog.js`. Test `site/catalog.test.js`.

**Interfaces — Produces:**
```js
export const BODY = {Baş:[...], Üst:[...], Dış:[...], Alt:[...], Ayak:[...], Yanına:[...]}  // her ortak kategori tam bir yerde
export function fold(s)                    // tr küçük harf + aksansız
export function apply(products, state)     // → {items, counts, hiddenNoSize}
export function toQuery(state), fromQuery(search, known)   // bilinmeyen değerleri atar
export function dolapUrl(state)            // https://dolap.com/arama?text=erkek ...
// state: {brands, cats, sizes, colors: string[], min, max, sale, q, sort}
```
Dizilim: Baş: Şapka ve bere, Gözlük. Üst: Tişört, Polo, Gömlek, Sweatshirt, Kazak ve hırka. Dış: Ceket ve mont, Blazer ve takım elbise. Alt: Pantolon, Jean, Şort, Eşofman, Mayo. Ayak: dört ayakkabı. Yanına: kalanlar ve Diğer.

- [ ] Testleri yaz: aynı filtrede "veya", filtreler arası "ve"; beden ve renk **aynı renkte** aranır; stokta olmayan beden eşleşmez; bir filtrenin sayıları kendi seçimini yok sayar; beden seçiliyken bedensiz ürünler `hiddenNoSize` sayısına girer; `fold("ŞORT") === fold("sort")` ve `fold("İndigo") === fold("ındigo")`; `fromQuery("?marka=yok&kategori=Jean")` markayı atar; `toQuery`→`fromQuery` aynı durumu verir; ilk gün eşitliğinde "yeni gelenler" markaları karıştırarak dizer; `dolapUrl({cats:["Jean"],brands:["Zara"],q:""})` → `...text=erkek%20zara%20jean`; `BODY` 26 kategorinin hepsini bir kez içerir.
- [ ] `node --test site/` → FAIL → kodu yaz → PASS. Commit: `feat: catalogue filtering`.

### Task 8: Arayüz

**Files:** Create `site/index.html`, `site/style.css`, `site/app.js`, `site/fonts/` (Schibsted Grotesk, Türkçe karakterli woff2, lisansıyla).

**Interfaces — Consumes:** Görev 6'nın `data/products.json` biçimi, Görev 7'nin fonksiyonları.

Yerleşim, renkler ve davranış spec'in "Site" bölümünde. Eklenenler:
- Liste 60'ar ürün büyür. Fotoğraf `loading="lazy"`, sabit 2:3 oran, açılmazsa düz gri alan ve ürün adı. H&M ve Zara'da küçük genişlik istenir.
- Telefon filtresi yerleşik `<dialog>`. Bütün kontroller klavyeyle kullanılır, hareket azaltma ayarına uyar.
- Durumlar: yükleniyor; "Ürün listesi yüklenemedi. Sayfayı yenile."; sonuç yok + kaldırılınca en çok ürün getiren filtreyi öneren düğme; bayat marka için "Zara 24 Aralık'tan beri güncellenmedi".
- Sonuç başlığının yanında "Dolap'ta ara" linki.

- [ ] Görev 3-5'in canlı verisiyle birleştirme yapıp siteyi yerelde aç.
- [ ] agent-browser kur (`npm i -g agent-browser`, `agent-browser skills get core`), 1400 ve 390 genişlikte ekran görüntüsü al. H&M için normal tarayıcı kimliği kullan. frontend-design ilkelerine göre eleştir, düzelt, tekrar bak.
- [ ] agent-browser ile dene: marka + beden seç, sayfayı yenile (seçim kalır), geri tuşu, renge bas (fotoğraf değişir), klavyeyle filtre, boş sonuç, `products.json` yokken hata metni. Konsolda hata olmamalı. Commit: `feat: catalogue site`.

### Task 9: Zara bedenleri denemesi

- [ ] reverse-api-engineer ile Zara ürün sayfasında beden isteğini yakala, üretilen kodu oku. Yalnızca şu üçü birden doğruysa `zara.py`'ye testiyle ekle: Scrapling ile çalışıyor, GitHub'dan çalışıyor, Zara'nın tamamı 45 dakikaya sığıyor. `robots.txt` `*/availability` adresini kapatıyor, o kullanılmaz.
- [ ] Olmadıysa spec'e tek satır sonuç yaz. Commit: `feat: Zara sizes` veya `docs: Zara sizes not available`.

### Task 10: Yayın ve son kontrol

**Files:** Create `README.md` (nasıl marka eklenir, elle nasıl çalıştırılır).

- [ ] Herkese açık `dress` reposunu aç, gönder. Pages kaynağını Actions yap: `gh api -X POST repos/{owner}/dress/pages -f build_type=workflow`. Görevi elle başlat.
- [ ] Yayındaki siteyi telefon ve bilgisayar genişliğinde aç. Yedi markanın da ürünü görünmeli, konsolda hata olmamalı.
- [ ] Her markadan rastgele 10 ürünün adını, fiyatını ve linkini markanın sayfasıyla karşılaştır, sonucu tabloya dök.
- [ ] Ayrı bir dalda bir markanın adresini boz, görevi yayınlamadan çalıştır: diğer altısı yenilenmeli, bozuk marka eski tarihiyle kalmalı.
- [ ] Ertesi gün zamanlanmış çalışmanın kendiliğinden geçtiğini kontrol et.
