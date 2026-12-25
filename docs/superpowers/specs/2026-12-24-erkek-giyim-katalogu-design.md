# Erkek giyim kataloğu: tasarım

Tarih: 24 Aralık 2026. "(Benim kararım)" yazan yerler kullanıcının söylemediği, önerilen seçimlerdir.

## Amaç ve neden

Kullanıcı, seçtiği markaların erkek ürünlerini tek yerde görüp filtrelemek istiyor. Sistem kendisi için. Beğendiği ürüne tıklayıp markanın sitesine gidecek.

> **25 Aralık 2026 eki:** Aksesuarix ve altı yeni mağaza (Ticimax, Shopify ve T-Soft okuyucuları), Yeni ve İndirim bölümleri, kombinli ana sayfa ve yeni görünüm eklendi. Güncel davranış README'de.

## Hedefler

- Yedi marka: Zara, Bershka, Pull&Bear, H&M (Türkiye siteleri), VOID (voidtr.com), The Dad (thedad.com.tr), Hypetr (hypetr.com).
- Bu markaların bütün erkek **giyim, ayakkabı ve aksesuar** ürünleri.
- Her gün kendiliğinden yenilenme, bilgisayar kapalıyken de.
- Farklı markaların aynı tür ürünleri aynı kategoride.
- Marka başta olmak üzere filtreleme. Telefonda ve bilgisayarda rahat kullanım.
- Yeni marka eklemek: tek bir marka dosyası ve kategori eşleme satırları.

## Hedef olmayanlar

Fiyat geçmişi, bildirim, üyelik, favoriler, sepet, kadın ve çocuk ürünleri, ev ürünleri, hediye kartları.

## Olmaması gerekenler

- Bir marka bozulunca bütün listenin boşalması.
- Eski verinin güncelmiş gibi görünmesi.
- Eşleşmeyen ürünün sessizce kaybolması.
- Siteleri yoran, sık veya paralel istek yağdıran bir bot.

## Yaklaşımlar

1. **GitHub Actions + doğrudan veri çekme + GitHub Pages. Seçilen.** Hızlı ve ücretsiz, bilgisayardan bağımsız. Marka veri yapısını değiştirirse o markanın kodu düzeltilir.
2. Aynı yer, her sayfa gerçek tarayıcıyla. Yavaş ve ağır, şu an gereksiz.
3. Bot kullanıcının bilgisayarında. Engellenme ihtimali en düşük, ama bilgisayar kapalıyken yenilenmez. Bir marka GitHub'ı engellerse o marka için yedek yol. İlk sürümde yapılmaz, ama bot komutu yerelde de aynen çalışır.

CLI-Anything kullanılmıyor: yazılımlara komut satırı ekler, site verisi çekmez.

**reverse-api-engineer** (github.com/kalil0321/reverse-api-engineer) yardımcı araçtır, günlük botun parçası değildir. Tarayıcı trafiğini kaydedip yapay zekâya istemci kodu yazdırır. İki yerde kullanılır: Zara'nın beden verisini bulmak için bir deneme, ileride yeni marka eklerken veri adreslerini bulmak. Ürettiği kod okunmadan kullanılmaz, bulunan adres Scrapling'li marka okuyucuya elle taşınır.

## Denemelerde görülenler (24 Aralık 2026)

İstekler Scrapling 0.5.4 `Fetcher.get(url, impersonate="chrome", stealthy_headers=True)` ile, tarayıcısız. İlk dört marka böyle, VOID, The Dad ve Hypetr ise sıradan HTTP isteğiyle hem ev bağlantısından hem GitHub sunucusundan (`ubuntu-latest`) gerçek veri döndürdü.

| Marka | Kategoriler | Ürünler | Notlar |
|---|---|---|---|
| Zara | `/tr/tr/categories?ajax=true`, `sectionName=MAN` | `/tr/tr/category/{id}/products?ajax=true`, `productGroups[].elements[].commercialComponents[]` | Fiyat kuruş. `familyName`, `subfamilyName`, renkler, fotoğraf, `availability` var. **Beden yok.** Ürün detay adresleri ara sayfa veya 403 döndürdü |
| Bershka | `/itxrest/2/catalog/store/44109521/40259537/category?languageId=-43&appId=1&typeCatalog=1` | Aşağıda | 33 kategoride 2007 farklı ürün no. Bazı renk adları anlamsız (`0-155`) |
| Pull&Bear | Aynı yapı, `25009521/20309459` | Aşağıda | 20 kategoride 2341 farklı ürün no. `viewCategoryId` 0 değilse o kullanılır |
| H&M | Erkek menüsündeki `/tr_tr/erkek/...html` linkleri | Sayfadaki `__NEXT_DATA__` | Sayfalı (`totalPages`, `totalHits`). Pantolon 418, ayakkabı 70, aksesuar 156 ürün. Bedenler `sizes[].stock` ile |
| VOID, The Dad, Hypetr | Kategori sayfası: `/pantolon` gibi | `api.myikas.com/api/sf/graphql?op=searchProducts` | Üçü de **ikas** altyapısında, tek okuyucu yeter. Aşağıda |

**ikas:** Sayfanın içinde herkese gönderilen `apiKey`, `storefrontId`, `salesChannelId`, `merchantId` ve kategori no (`pageSpecificData.id`) var. Kategori sayfasındaki veri The Dad ve Hypetr'da `__NEXT_DATA__`, VOID'de `window.__IKAS_DATA__` içinde. İstek `x-api-key` ve `x-sfid` başlıklarıyla, sayfa başına 100 kayıtla atılır. Ürün **her renk için ayrı kayıt** gelir, `id` ile birleştirilir. Toplam kayıt: VOID 5127, The Dad 1052, Hypetr 610. Fiyat TL (`sellPrice`, indirimliyse `discountPrice`), stok `stocks[].stockCount`, fotoğraf `https://cdn.myikas.com/images/{merchantId}/{görsel no}/image_540.webp`. VOID kadın ürünü de satıyor: yalnızca marka dosyasında listelenen erkek ve ortak kategoriler taranır, `kadin` ile başlayanlar listeye girmez.

Bershka ve Pull&Bear: önce `/itxrest/3/catalog/store/{mağaza}/{katalog}/category/{id}/product?languageId=-43&appId=1&showProducts=false` ürün numaralarını, sonra `/productsArray?productIds=...` ayrıntıyı verir. Stok `sizes[].visibilityValue` ile anlaşılır: `SHOW` ve `RUNNING_OUT` var, `SOLD_OUT` yok. `isBuyable` tükenen bedende de `true` geliyor, **kullanılmaz**. Fiyat `price`, indirim öncesi `oldPrice` (kuruş). Tür `familyName` (`MONT`, `PANTOLON`), erkek `section == "2"`. Fotoğraf `deliveryUrl`, `clazz` 1 olan (2 renk karesi). Link `productUrl`.

H&M: `?page=2` çalışıyor, sayfa başına 36 ürün. `priceType` `redPrice` indirimli, `whitePrice` eski fiyat. Tür `category` (`men_trousers_casual`).

**Zara bedenleri alınamıyor (deneme sonucu):** beden stoğu yalnızca `robots.txt` dosyasının kapattığı `/availability` adresinden geliyor, ürün sayfası da bot doğrulaması istiyor. Zorlanmadı. Zara ürünleri bedensiz listelenir.

Canlı veride doğrulandı: Zara'da eski fiyat `oldPrice` alanında geliyor. ikas mağazalarında 40 ve altı pantolon bedenleri inç kabul edilir (`ikas.toml`, `scale`).

Fotoğraflar: dört markadan birer fotoğraf başka bir adresteki sayfada açıldı. H&M görünmez (headless) tarayıcı kimliğini reddediyor, normal kimlikle açılıyor; otomatik ekran testinde buna dikkat. H&M ve Zara'da genişlik istenebiliyor (`?imwidth=564`, `&w=563`). Bershka'da ilk fotoğraf 23x23'lük renk karesi olabiliyor, ürün fotoğrafı seçilmeli.

Pantolon bedenleri farklı ölçekte: örnekte Bershka 32-46 (Avrupa), H&M 28-38 (inç bel). Aynı "32" farklı beden demek.

## Parçalar

1. **Marka okuyucular** (Python, marka başına bir dosya): siteden okur, ortak ürün biçiminde döndürür.
2. **Kategori eşleme** (elle düzenlenebilir dosya): marka kategorisi ve ürün türü → ortak kategori.
3. **Birleştirici**: doğrular, eski veriyle karşılaştırır, sitenin okuduğu JSON'u yazar.
4. **Site**: sunucusuz statik sayfa. Filtreleme tarayıcıda.
5. **Günlük görev**: markalar ayrı işlerde, sonra birleştirme ve yayın.

## Ürün bilgisi

Marka, marka ürün no, ad, ortak kategori, markanın kendi kategorisi, fiyat (TL), varsa eski fiyat, link, ilk görüldüğü gün ve renk listesi. Her renkte ad, ortak renk grubu, fotoğraf, bedenler (ad + stokta mı).

- Bir ürün birden çok kategoride çıksa da **bir kez** görünür. Renkler aynı kartta. H&M'de aynı ürünün renkleri numaranın ilk 7 hanesiyle birleştirilir. Bir rengin fiyatı farklıysa renkte ayrıca tutulur, kart seçili rengin fiyatını gösterir. (Benim kararım)
- Hiçbir bedeni stokta olmayan ürün gösterilmez. Zara'da `availability` esas alınır. (Benim kararım)
- Pantolon ve jean bedenleri filtrede Avrupa ölçüsüne çevrilir: inç bel + 10 (32 → 42). Bu yaklaşık bir çeviridir. Kartta markanın kendi bedeni yazar. Her marka dosyası hangi ölçeği kullandığını belirtir. Harf ve ayakkabı bedenleri olduğu gibi kalır, harf ile sayı birbirine çevrilmez. (Benim kararım)
- Beden ve renk birlikte seçilirse ikisi **aynı renkte** aranır.
- Zara'nın bedenleri için reverse-api-engineer ile bir deneme yapılır. Beden, siteyi yormayan bir istek sayısıyla ve GitHub'dan da alınabiliyorsa eklenir. Alınamazsa Zara'da ilk sürümde beden yok. Beden filtresi seçiliyken Zara ürünleri gizlenir ve ekranda "Zara beden bilgisi vermiyor, N ürün gizlendi" yazar, yanında göstermek için düğme olur. (Benim kararım)

## Ortak kategoriler (benim kararım, dosyadan değişir)

- **Giyim:** Tişört, Polo, Gömlek, Sweatshirt, Kazak ve hırka, Ceket ve mont, Blazer ve takım elbise, Pantolon, Jean, Şort, Eşofman, Mayo, İç giyim ve çorap
- **Ayakkabı:** Sneaker, Bot, Klasik ve loafer, Terlik ve sandalet
- **Aksesuar:** Çanta, Şapka ve bere, Kemer, Gözlük, Takı, Atkı ve eldiven, Kravat, Parfüm
- **Diğer:** eşleşmeyenler. Günlük özette sayıları ve adları yazar.

Kampanya, "çok satanlar", iş birliği gibi kategoriler ürün bulmak için taranır ama türü belirlemez. Öncelik: markanın ürün türü alanı, sonra en ayrıntılı ürün kategorisi, sonra ürün adındaki kelimeler.

## Günlük çalışma

- Her gün 06.17 (Türkiye). Elle de başlatılabilir.
- Marka içinde istekler sırayla ve aralıklı. Geçici hatada birkaç kez denenir. 403 gelirse zorlanmaz, o marka o gün başarısız sayılır.
- Marka başarısızsa veya ürün sayısı önceki günün yarısının altına düşerse **o markanın son sağlam verisi kalır**, sitede "Şu tarihten beri güncellenmedi" yazar ve görev başarısız işaretlenir. Diğer markalar yayınlanır. İlk çalışmada karşılaştırma yapılmaz.
- Listeden kalkan ürün siteden de kalkar.
- Önceki günün verisi yayındaki sitenin kendi `products.json` dosyasından okunur, repoda ürün verisi birikmez. Ana dala her gün yalnızca küçük bir özet dosyası işlenir. Bu, 60 gün hareketsizlikte görevin durmasını önlemek içindir. (Benim kararım)

## Site

Dil Türkçe. Yalnızca açık tema (kullanıcının isteği). Görünüm kullanıcının isteğiyle frontend-design skill'ine göre yapılır.

- **Filtreler:** marka, kategori, fiyat aralığı, beden, renk grubu, sadece indirimdekiler. Aynı filtrede seçilenler "veya", farklı filtreler "ve" ile birleşir. Her seçeneğin yanında ürün sayısı yazar. Beden listesi kategoriye göre değişir (harf, pantolon, ayakkabı).
- İlk günkü bütün ürünler "yeni" sayılmaz, "yeni gelenler" ikinci günden itibaren anlam kazanır.
- **Arama:** ürün adında. "tisort" yazınca "Tişört" de bulunur.
- **Sıralama:** yeni gelenler (varsayılan), artan fiyat, azalan fiyat, indirim oranı.
- Filtreler adres çubuğunda durur: geri tuşu çalışır, link kaydedilebilir.
- Karta tıklayınca ürün markanın sitesinde yeni sekmede açılır. Renge basınca karttaki fotoğraf değişir.
- Sonuç yoksa hangi filtrenin kaldırılacağı önerilir. Üstte son güncelleme zamanı yazar.
- Yaklaşık 8-12 bin üründe (tahmin) telefonda takılmadan çalışır. Fotoğraflar markanın adresinden, göründükçe yüklenir.
- Arama motorlarına kapalı (`noindex`), marka logoları kullanılmaz. (Benim kararım)

```
Bilgisayar                                     Telefon
+----------------------------------------+     +------------------+
| Ara...              Bugün güncellendi  |     | Ara...           |
|----------------------------------------|     | Baş Üst Alt Ayak |
| Baş     | 418 pantolon     Sırala  v   |     | 418 pantolon     |
| Üst     | +------+ +------+ +------+   |     | +-----+ +-----+  |
| Dış     | | foto | | foto | | foto |   |     | |foto | |foto |  |
| Alt   < | |      | |      | |      |   |     | |     | |     |  |
|  Jean   | +------+ +------+ +------+   |     | +-----+ +-----+  |
|  Şort   | Ad       Ad       Ad         |     | Ad      Ad       |
| Ayak    | Zara     H&M      Bershka    |     | H&M     Zara     |
| Yanına  | 2.190 TL 1.290 TL 990 TL     |     | 1.290   2.190    |
|---------|                              |     |                  |
| Marka, Beden, Renk, Fiyat              |     | [ Filtrele (2) ] |
+----------------------------------------+     +------------------+
```

**Görsel yön (benim kararım):** Akılda kalacak tek fikir, kategorilerin **baştan ayağa** dizilmesi: Baş, Üst, Dış, Alt, Ayak, Yanına. Bu yalnızca gezinme düzeni, veri kategorileri yukarıdaki gibi kalır. Gerisi sakin, öne çıkan ürün fotoğrafları.
Renkler: beyaz `#FFFFFF`, soğuk gri `#E9EDF2`, mürekkep `#1B2230`, denim `#27406B`, indirim için etiket sarısı `#FFD23F`. Tek yazı tipi: Schibsted Grotesk, siteyle birlikte sunulur. Kesin hali çalışan sayfada ekran görüntüsüyle değerlendirilir.

## Dolap

Bu sürümde yok. Kullanıcı "Dolap'ta ara" düğmesini yeterli bulmadı, ilanların Android emülatöründe gerçek uygulamadan okunmasını istiyor. Ana sistemden sonra ayrı bir deneme olarak ele alınacak.

## Kısıtlar

- Ücretsiz GitHub: repo ve site **herkese açık**. Kişisel bilgi konmaz, commit'lerde GitHub'ın gizli e-posta adresi kullanılır.
- GitHub'ın Actions şartlarında veri çekme açıkça izinli veya yasak değil, gri alan. Kullanım günde bir kez ve hafif.
- Bershka, Pull&Bear ve H&M sıradan bot isteklerini reddediyor. İleride engelleyebilirler.
- GitHub yoğunsa günlük görev gecikebilir veya atlanabilir.

## Bitti sayılması için

- Yedi marka GitHub'da gerçek veriyle çalışıyor, site telefondan açılıyor.
- Her markadan rastgele 10 ürünün adı, fiyatı ve linki markanın sitesiyle elle karşılaştırılmış.
- "Diğer" ürünlerin %5'inden az.
- Bir marka bilerek bozulduğunda diğerleri yayınlanıyor, eski veri tarihiyle görünüyor.
- Okuyucular ve kategori eşleme, kaydedilmiş küçük örneklerle otomatik test ediliyor.

## Yapana bırakılanlar

Site için kütüphane seçimi, JSON'un biçimi, istek aralıkları, dosya düzeni, renk gruplarının tam listesi.
