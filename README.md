# Baştan ayağa

Yirmi dokuz mağazanın erkek, kadın ve ayakkabı ürünlerini tek sayfada, ortak kategorilerle gösteren kişisel katalog. Her sabah kendini yeniler, sunucusu yoktur.

**Site:** https://rel4xi0n.github.io/dress/

Mağazalar: Zara, Bershka, Pull&Bear, H&M, VOID, The Dad, Hypetr, Aksesuarix, Mattwear, Hafka, Flawwear, Slatra, Junior Crime, Soldoutclo, Lute Urban, Serline, Oath İstanbul, WesWear, ThatWay, Ghost Wear, Point2124, Voyant, Witth, Vamos, Mushroom.

Ayakkabıcılar: LNT Step, Lod Blan, Sneaker Life, Three Stars.

## Neler yapar

- **Erkek ve kadın:** iki ayrı bölüm, site erkekle açılır. İki bölümde de satılan ürün ikisinde de görünür. Bölüm değişince öteki bölümde de geçerli olan filtreler kalır.
- **Ayakkabı:** yalnızca dört ayakkabıcının olduğu üçüncü bölüm. Marka ve modele göre gezilir (Nike → Dunk), numaralar sayfanın üstünde durur. Giyim mağazalarının ayakkabıları Erkek ve Kadın bölümünde kalır.
- **Fiyat karşılaştırma:** aynı ayakkabı kaç mağazada olursa olsun tek karttır. Birden çok mağazada olanın kartı beyaz ve iki kat geniştir: aradaki fark kırmızıyla yazar, altında her mağazanın fiyatı ve numaraları ucuzdan pahalıya dizilir. Satıra tıklayınca o mağaza açılır. "Birden çok mağazada" düğmesi yalnızca bunları gösterir, "Fiyat farkı" sıralaması en büyük farkı üste alır.
- **Kombin:** ana sayfa her açılışta gerçek ürünlerden tepeden tırnağa bir kombin serer ve toplamını yazar. Parçalar tek tek ya da topluca değişir, kadın kombininde elbise üstün ve altın yerini tutabilir. Yalnızca düz beyaz fonda çekilmiş fotoğrafları olan Zara, Bershka ve Pull&Bear parçaları kullanılır.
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
  B --> C[bot/classify.py<br>kategori, cinsiyet, renk, beden]
  C --> D[bot/merge.py<br>dünkü kayıtla birleştirme]
  D --> G[products.json<br>tam kayıt, yarın yeniden okunur]
  D --> E[erkek.json ve kadin.json]
  D --> H[bot/shoes.py<br>aynı ayakkabıları birleştirme]
  H --> I[ayakkabi.json]
  L[data/elle<br>elle alınan listeler] --> D
  E --> F[GitHub Pages]
  I --> F
```

GitHub Actions her gün 06.17'de (Türkiye) mağazaları ayrı işlerde okur, birleştirir ve yayınlar. Bir mağaza okunamazsa diğerleri yine yayınlanır, okunamayanın son sağlam listesi tarihiyle kalır.

| Klasör | İçinde ne var |
|---|---|
| `bot/` | Okuyucular, sınıflandırma, birleştirme (Python) |
| `bot/categories.toml` | Kategori ve renk kuralları, elle düzenlenir |
| `bot/shoes.toml` | Ayakkabı modelleri, sitedeki model ağacı ve yazım birlikleri, elle düzenlenir |
| `data/elle/` | Günlük taramada alınamayan mağazaların tarihli listeleri |
| `site/` | Sayfanın kendisi: düz HTML, CSS ve JavaScript, derleme adımı yok |
| `tests/`, `site/*.test.js` | Kaydedilmiş küçük örneklerle testler |
| `docs/superpowers/` | Tasarım kararları ve plan |

## Kategoriler nasıl bulunur

Her mağaza ürünlerini başka adlarla ayırır: birinde "Dış Giyim", ötekinde `WIND-JACKET`, bir başkasında hiçbir şey. Hepsi `bot/classify.py` içinde aynı 37 kategoriye çevrilir.

1. **Önce ürünün adı.** Adda geçen son tür kelimesi kazanır: "kemerli pantolon" pantolondur, "pantolon kemeri" kemer.
2. **Ad bir şey söylemiyorsa mağazanın türü**, o da yoksa ürünün bulunduğu liste.
3. **Mağaza adı ayrıntılandırabilir, değiştiremez.** Adı "Baggy pantolon", listesi "Denim" olan ürün Jean olur. "Dış Giyim" listesindeki hoodie ise hoodie kalır.
4. Hiçbiri tutmazsa **Diğer**. Bunların adları her gün `data/summary.json` dosyasına yazılır.

| Bölge | Kategoriler |
|---|---|
| Baş | Şapka ve bere; Gözlük |
| Üst | Tişört; Atlet ve crop; Polo; Gömlek; Bluz; Sweatshirt; Kazak ve hırka; Elbise ve tulum |
| Dış | Ceket; Mont ve kaban; Yelek; Blazer |
| Alt | Pantolon; Jean; Etek; Tayt; Şort; Eşofman; Mayo ve bikini |
| Ayak | Sneaker; Bot ve çizme; Topuklu; Klasik, loafer ve babet; Terlik ve sandalet |
| Yanına | Çanta; Cüzdan; Kemer; Takı; Atkı ve eldiven; Kravat; İç giyim; Çorap; Parfüm; Takım; Diğer |

**Cinsiyet:** ürün hangi bölümün listesinde görüldüyse odur, iki listede de görüldüyse unisex. Adında "erkek", "kadın" ya da "unisex" yazıyorsa ad geçerlidir. Ayakkabı bölümünde cinsiyet ayrımı yoktur, numara seçilir.

## Aynı ayakkabı nasıl tek ürün olur

Dört mağaza aynı ayakkabıya ayrı ad verir: "Air Jordan 4 Retro “Black Cat”", "Nike AJ4 Black Cat", "AİR JORDAN 4 BLACK CAT". `bot/shoes.py` her addan bir **anahtar** çıkarır, anahtarı tamamen aynı olanları birleştirir.

1. Küçük harfe çevirir, aksanları ve noktalamayı atar, yazımları birleştirir (`AJ4` → `jordan 4`, `NB` → `new balance`, `siyah` → `black`).
2. Ayakkabıyı tanıtmayan sözleri atar: retro, og, wmns, premium.
3. Modeli bulur (`jordan 4`), kalanı renk adı sayar (`black cat`).
4. Renk kelimelerinin **sırası korunur**, çünkü "White Black" ile "Black White" ayrı ayakkabılardır. Öteki kelimelerin sırası önemsizdir: "Metallic Purple" ile "Purple Metallic" aynıdır.
5. "Tech Grey (aka White Oreo)" gibi adlar iki anahtar verir ve iki yazımı da birbirine bağlar.
6. Jordan 1 Low'un OG ve SE sürümleri aslında ayrı ayakkabılardır ama mağazalar bu sözü gelişigüzel yazar. Bir mağaza ikisini birden satıyorsa ayrılır, yoksa birleşir.

Kural bilerek katıdır: **emin olunamayan ayakkabı birleştirilmez.** Rengi yazmayan "Birkenstock Arizona Terlik" ya da yılı farklı iki "Valentine's Day" ayrı kalır, çünkü yanlış birleştirme yanlış fiyat gösterir. Karşılığında bazı aynı ayakkabılar da ayrı kalabilir. Eksik bir model ya da yazım `bot/shoes.toml` dosyasına eklenir.

- Adı aynı olduğu halde kendisi başka olan ayakkabılar `[apart]` listesinde ayrı tutulur. Bunlar 25 Aralık 2026'da eşleşen 444 ayakkabının fotoğraflarına tek tek bakılarak bulundu.
- Bir mağaza aynı ayakkabıyı iki kez koymuşsa ucuz olanı kalır.
- Bu mağazaların çanta, gözlük, parfüm ve giyim ürünleri alınmaz. LNT Step ve Sneaker Life'ta ayakkabı sayılmak için ayakkabı numarası gerekir.
- Üstü çizili eski fiyatları gösterilmez: neredeyse bütün ürünleri her gün "indirimli" olduğu için İndirim bölümünü doldururlardı.

## Elle çalıştırma

[uv](https://docs.astral.sh/uv/) gerekir.

```
uv run python -m bot scrape zara --out out      # tek mağaza, out/zara.json yazar
uv run python -m bot save lodblan               # Shopier mağazasının listesini data/elle içine yazar
uv run python -m bot merge --new out            # site/data içine dört dosya yazar
python -m http.server -d site 8000              # http://localhost:8000
```

GitHub'da hemen yenilemek için: Actions → daily → Run workflow. `site/` klasöründeki değişiklikler tarama beklemez, `main` dalına gönderilince `site.yml` yayındaki veriyle bir dakikada yayınlar.

Testler:

```
uv run pytest -q
node --test "site/*.test.js"
```

## Mağazalar ve bilinen sınırlar

| Mağaza | Okuyucu | "Yeni" nereden gelir | Not |
|---|---|---|---|
| Zara | `zara.py` | Yeni ürünler kategorileri | Beden bilgisi yok. Bütün alt kategoriler gezilir |
| Bershka, Pull&Bear | `inditex.py` | Satışa çıkış tarihi, son 30 gün | |
| H&M | `hm.py` | Yeni ürünler listesi | |
| VOID, The Dad, Hypetr, Lute Urban, Serline, WesWear, ThatWay, Ghost Wear, Point2124, Mushroom, Sneaker Life | `ikas.py` | Mağazanın en son eklediği 30 ürün. Point2124'te listeye son iki haftada eklenenler | Hepsi ikas altyapısında. Mushroom'un kadın bölümü yok, ürünleri iki bölümde de görünür |
| Aksesuarix | `aksesuarix.py` | Ürün kartındaki "Yeni" işareti | Beden bilgisi yok, tarama iki bölümle bir saate yaklaşır |
| Hafka | `ticimax.py` | Mağazanın en son eklediği 30 ürün | |
| Mattwear, Flawwear, Slatra | `ticimax.py` | Mağazanın en son eklediği 30 ürün | Bedenler için her ürünün sayfası açılır, Slatra yaklaşık yarım saat sürer |
| Junior Crime, LNT Step, Oath İstanbul, Voyant, Witth | `shopify.py` | Yayın tarihi, son 30 gün | Witth'in kadın bölümü yok, ürünleri iki bölümde de görünür |
| Vamos | `shopify.py` | Yayın tarihi, son 30 gün | Otomatik isteğe doğrulama sayfası açıyor (403), bot zorlamaz. Listesi `data/elle/` klasöründen gelir |
| Soldoutclo | `tsoft.py` | Mağazanın en son eklediği 30 ürün | Hazır kombinler listeye girmez |
| Lod Blan, Three Stars | `shopier.py` | Ürünün "yeni" etiketi | Shopier otomatik isteği reddediyor (403), bot zorlamaz. Listeleri `data/elle/` klasöründen gelir, numaraları bilinmez |

- Aksesuarix'in `robots.txt` dosyası istekler arasında 30 saniye istiyor, bot buna uyar. Bedenler yalnızca tek tek ürün sayfalarında olduğu için alınmaz. Hazır kombinler ve ev eşyaları listeye girmez.
- Bazı mağazalar yurt dışından gelene fiyatı döviz gösterir, GitHub'ın sunucuları da yurt dışındadır. Aksesuarix, Shopify, Soldoutclo ve Ticimax okuyucuları para biriminin TL olduğunu doğrular, değilse durur.
- Beden filtresi seçiliyken bedeni bilinmeyen ürünler gizlenir, sayfa bunu yazar ve geri getirme düğmesi koyar.
- Lod Blan, Three Stars ve Vamos günlük taramada yoktur. Sayfa listelerinin tarihini yazar. Yenilemek için `uv run python -m bot save lodblan` (`bythreestars`, `vamos`) çalıştırılıp `data/elle/` gönderilir; mağaza o sırada da reddederse eski liste kalır.
- Fiyat ve stok günde bir kez okunur. Satın almadan önce mağazanın sayfasına bak.

## Bir şey ters giderse

- Bir mağaza alınamazsa sitede önceki verisi tarihiyle kalır, `daily` görevi hata verir ve GitHub e-posta atar.
- ikas mağazalarında, Bershka'da ve Pull&Bear'da kaldırılmış tek bir kategori (404) mağazayı düşürmez: atlanır ve görevin kaydına yazılır.
- Ürün sayısı bir günde yarıdan fazla düşen mağaza da bozulmuş sayılır. Düşüş gerçekse: Actions → daily → Run workflow, `accept` alanında mağazayı seç.
- Ürün yanlış kategorideyse kural `bot/categories.toml`, ayakkabı yanlış eşleştiyse `bot/shoes.toml` içindedir. Eşleşmeyen ürünlerin adları her gün `data/summary.json` dosyasına yazılır.

## Yeni mağaza ekleme

- **ikas altyapılı mağaza:** `bot/brands/ikas.toml` dosyasına adresini, beden ölçeğini, erkek ve kadın kategorilerini ve varsa yeni gelenler kategorisini ekle.
- **Ticimax altyapılı mağaza:** `bot/brands/ticimax.toml` dosyasına adresini, erkek ve varsa kadın (`women`) kategorilerini ekle. Listede beden gelmiyorsa `pages = true` yaz.
- **Shopify altyapılı mağaza:** `bot/brands/shopify.py` içindeki `SHOPS` listesine adresini ekle.
- **Başka altyapı:** `bot/brands/` içine `scrape(client)` fonksiyonu olan bir dosya yaz. Önce sitenin `robots.txt` dosyasına bak, bekleme süresi istiyorsa `Client(delay=...)` ile ver.
- Hepsinde mağazayı `bot/brands/__init__.py` ve `bot/merge.py` içindeki listelere, `daily.yml` içindeki matrise ve `accept` seçeneklerine ekle.

## Kullanılan skiller

Bu proje Claude Code ile yazıldı. Skill, yapay zekâya bir işin nasıl yapılacağını anlatan talimat paketidir. Botun ya da sitenin parçası değildir, çalıştırmak için gerekmez.

| Skill | Nerede kullanıldı |
|---|---|
| `superpowers:brainstorming` | Kadın ve Ayakkabı bölümlerinin, kategorilerin ve ayakkabı eşleştirmenin tasarımı: seçenekler, kararlar, hedef olmayanlar. Sonuç `docs/superpowers/specs/` içinde |
| `superpowers:writing-plans` | Tasarımın sırayla yapılacak işlere bölünmesi. Sonuç `docs/superpowers/plans/` içinde |
| `superpowers:test-driven-development`, `superpowers:requesting-code-review` | Kuralların önce testle yazılması, biten işin ayrı bir gözle incelenmesi |
| `frontend-design`, `taste-skill` (design-taste-frontend) | Sitenin görsel yönü: gri stüdyo zemini, dar ve iri yazı, ana sayfada serilen kombin, beyaz karşılaştırma kartı |
| `impeccable` | Arayüzün gözden geçirilmesi: hiyerarşi, boşluklar, telefon düzeni |
| `ui-ux-pro-max` | Kullanım kuralları: klavye, dokunma alanı, yapışkan başlık |
| `modern-web-guidance` | Tarayıcı özellikleri: seçili bölümün `aria-current` ile gösterilmesi, panellerin yerleşik `<dialog>` ile kurulması ve dışarı tıklayınca kapanması, karşılaştırma kartının ekrana değil kendi genişliğine göre dizilmesi |

## Kullanılan projeler

| Proje | Burada ne işe yarıyor | Lisans |
|---|---|---|
| [Scrapling](https://github.com/D4Vinci/Scrapling) | Bütün mağaza isteklerini gönderir. Botun tek çalışma zamanı bağımlılığı | BSD-3-Clause |
| [reverse-api-engineer](https://github.com/kalil0321/reverse-api-engineer) | Mağazaların veri adreslerini araştırmak için yardımcı araç. Günlük botun parçası değildir, kurulması gerekmez | MIT |
| [uv](https://github.com/astral-sh/uv) | Python sürümü ve paketleri | MIT / Apache-2.0 |
| [pytest](https://github.com/pytest-dev/pytest) | Bot testleri | MIT |
| [Sofia Sans](https://github.com/lettersoup/Sofia-Sans) | Yazı tipi, siteyle birlikte sunulur | SIL OFL 1.1 (`site/fonts/OFL.txt`) |

Bu, mağazalarla bağlantısı olmayan kişisel bir projedir. Ürün adları, fotoğrafları ve markalar sahiplerine aittir. Fotoğraflar kopyalanmaz, mağazaların kendi adreslerinden yüklenir.
