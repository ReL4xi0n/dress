# Baştan ayağa

On dört mağazanın erkek ürünlerini tek sayfada, ortak kategorilerle gösteren kişisel katalog. Her sabah kendini yeniler, sunucusu yoktur.

**Site:** https://rel4xi0n.github.io/dress/

Mağazalar: Zara, Bershka, Pull&Bear, H&M, VOID, The Dad, Hypetr, Aksesuarix, Mattwear, Hafka, Flawwear, Slatra, Junior Crime, Soldoutclo.

## Neler yapar

- **Kombin:** ana sayfa her açılışta gerçek ürünlerden tepeden tırnağa bir kombin serer ve toplamını yazar. Parçalar tek tek ya da topluca değişir. Yalnızca düz beyaz fonda çekilmiş fotoğrafları olan Zara, Bershka ve Pull&Bear parçaları kullanılır.
- **Baştan ayağa gezinme:** Baş, Üst, Dış, Alt, Ayak, Yanına. Her mağazanın kendi kategorileri bu düzene çevrilir.
- **Yeni:** mağazanın yeni diye sunduğu ürünler ve listeye son iki haftada eklenenler.
- **İndirim:** en çok ucuzlayan en üstte. %30, %50 ve %70 üstü tek dokunuşla süzülür.
- **Filtreler:** marka, kategori, beden, renk, fiyat. Seçimler adres çubuğunda durur, bağlantı kaydedilip paylaşılabilir.
- **Arama:** Türkçe harf gerekmez, "tisort" yazınca "Tişört" de bulunur.

Ürüne tıklayınca mağazanın kendi sayfası açılır. Sepet, üyelik ve fiyat geçmişi yoktur.

## Nasıl çalışır

```mermaid
flowchart LR
  A[Mağaza siteleri] -->|Scrapling| B[bot/brands<br>mağaza başına bir okuyucu]
  B --> C[bot/classify.py<br>ortak kategori, renk, beden]
  C --> D[bot/merge.py<br>dünkü listeyle birleştirme]
  D --> E[site/data/products.json]
  E --> F[GitHub Pages]
```

GitHub Actions her gün 06.17'de (Türkiye) mağazaları ayrı işlerde okur, birleştirir ve yayınlar. Bir mağaza okunamazsa diğerleri yine yayınlanır, okunamayanın son sağlam listesi tarihiyle kalır.

| Klasör | İçinde ne var |
|---|---|
| `bot/` | Okuyucular, sınıflandırma, birleştirme (Python) |
| `bot/categories.toml` | Kategori ve renk kuralları, elle düzenlenir |
| `site/` | Sayfanın kendisi: düz HTML, CSS ve JavaScript, derleme adımı yok |
| `tests/`, `site/*.test.js` | Kaydedilmiş küçük örneklerle testler |
| `docs/superpowers/` | Tasarım kararları ve plan |

## Elle çalıştırma

[uv](https://docs.astral.sh/uv/) gerekir.

```
uv run python -m bot scrape zara --out out      # tek mağaza, out/zara.json yazar
uv run python -m bot merge --new out            # site/data/products.json yazar
python -m http.server -d site 8000              # http://localhost:8000
```

GitHub'da hemen yenilemek için: Actions → daily → Run workflow.

Testler:

```
uv run pytest -q
node --test "site/*.test.js"
```

## Mağazalar ve bilinen sınırlar

| Mağaza | Okuyucu | "Yeni" nereden gelir | Not |
|---|---|---|---|
| Zara | `zara.py` | Yeni ürünler kategorileri | Beden bilgisi yok |
| Bershka, Pull&Bear | `inditex.py` | Satışa çıkış tarihi, son 30 gün | |
| H&M | `hm.py` | Yeni ürünler listesi | |
| VOID, The Dad, Hypetr | `ikas.py` | Mağazanın en son eklediği 30 ürün | Üçü de ikas altyapısında |
| Aksesuarix | `aksesuarix.py` | Ürün kartındaki "Yeni" işareti | Beden bilgisi yok, tarama yaklaşık 20 dakika sürer |
| Hafka | `ticimax.py` | Mağazanın en son eklediği 30 ürün | |
| Mattwear, Flawwear, Slatra | `ticimax.py` | Mağazanın en son eklediği 30 ürün | Bedenler için her ürünün sayfası açılır, Slatra yaklaşık yarım saat sürer |
| Junior Crime | `shopify.py` | Yayın tarihi, son 30 gün | |
| Soldoutclo | `tsoft.py` | Mağazanın en son eklediği 30 ürün | Hazır kombinler listeye girmez |

- Aksesuarix'in `robots.txt` dosyası istekler arasında 30 saniye istiyor, bot buna uyar. Bedenler yalnızca tek tek ürün sayfalarında olduğu için alınmaz. Hazır kombinler ve ev eşyaları listeye girmez.
- Bazı mağazalar yurt dışından gelene fiyatı döviz gösterir, GitHub'ın sunucuları da yurt dışındadır. Aksesuarix, Junior Crime, Soldoutclo ve Ticimax okuyucuları para biriminin TL olduğunu doğrular, değilse durur.
- Beden filtresi seçiliyken bedeni bilinmeyen ürünler gizlenir, sayfa bunu yazar ve geri getirme düğmesi koyar.
- Fiyat ve stok günde bir kez okunur. Satın almadan önce mağazanın sayfasına bak.

## Bir şey ters giderse

- Bir mağaza alınamazsa sitede önceki verisi tarihiyle kalır, `daily` görevi hata verir ve GitHub e-posta atar.
- Ürün sayısı bir günde yarıdan fazla düşen mağaza da bozulmuş sayılır. Düşüş gerçekse: Actions → daily → Run workflow, `accept` alanında mağazayı seç.
- Ürün yanlış kategorideyse kural `bot/categories.toml` içindedir. Eşleşmeyen ürünlerin adları her gün `data/summary.json` dosyasına yazılır.

## Yeni mağaza ekleme

- **ikas altyapılı mağaza:** `bot/brands/ikas.toml` dosyasına adresini, beden ölçeğini, erkek kategorilerini ve varsa yeni gelenler kategorisini ekle.
- **Ticimax altyapılı mağaza:** `bot/brands/ticimax.toml` dosyasına adresini ve erkek kategorilerini ekle. Listede beden gelmiyorsa `pages = true` yaz.
- **Başka altyapı:** `bot/brands/` içine `scrape(client)` fonksiyonu olan bir dosya yaz. Önce sitenin `robots.txt` dosyasına bak, bekleme süresi istiyorsa `Client(delay=...)` ile ver.
- Hepsinde mağazayı `bot/brands/__init__.py` ve `bot/merge.py` içindeki listelere, `daily.yml` içindeki matrise ve `accept` seçeneklerine ekle.

## Kullanılan projeler

| Proje | Burada ne işe yarıyor | Lisans |
|---|---|---|
| [Scrapling](https://github.com/D4Vinci/Scrapling) | Bütün mağaza isteklerini gönderir. Botun tek çalışma zamanı bağımlılığı | BSD-3-Clause |
| [reverse-api-engineer](https://github.com/kalil0321/reverse-api-engineer) | Mağazaların veri adreslerini araştırmak için yardımcı araç. Günlük botun parçası değildir, kurulması gerekmez | MIT |
| [uv](https://github.com/astral-sh/uv) | Python sürümü ve paketleri | MIT / Apache-2.0 |
| [pytest](https://github.com/pytest-dev/pytest) | Bot testleri | MIT |
| [Sofia Sans](https://github.com/lettersoup/Sofia-Sans) | Yazı tipi, siteyle birlikte sunulur | SIL OFL 1.1 (`site/fonts/OFL.txt`) |

Bu, mağazalarla bağlantısı olmayan kişisel bir projedir. Ürün adları, fotoğrafları ve markalar sahiplerine aittir. Fotoğraflar kopyalanmaz, mağazaların kendi adreslerinden yüklenir.
