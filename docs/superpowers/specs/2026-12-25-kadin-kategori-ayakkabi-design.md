# Kadın bölümü, yeni kategoriler ve tekilleştirilen ayakkabılar: tasarım

Tarih: 25 Aralık 2026. Kullanıcı planı onayladı. "(Benim kararım)" yazan yerler onun söylemediği seçimlerdir.

## Amaç

Katalog bütün mağazaların kadın ürünlerini de göstersin, kategoriler doğru olsun, dört replika ayakkabıcının ortak sattığı ayakkabı bir kez görünsün ve fiyatları karşılaştırılabilsin.

## Kullanıcının kararları

- Erkek ve kadın ayrı bölümler, site erkekle açılır. Kadında da aynı altı bölge (Baş, Üst, Dış, Alt, Ayak, Yanına).
- Aynı ayakkabı tek kart: en ucuz fiyat, kaç mağazada olduğu, açınca mağazaların fiyatları.
- Eşleştirme isimle yapılır (marka, model, renk). Fotoğraf karşılaştırması yok.
- Yayın için ayrıca onay alınır.

## Hedef olmayanlar

Çocuk ve ev ürünleri. Dört ayakkabıcının çanta, gözlük, parfüm ve giyim ürünleri: kullanıcı onları "sadece ayakkabıcı" diye verdi. (Benim kararım)

## Yaklaşımlar

1. **İsimden anahtar üretip tam eşleşme aramak. Seçilen.** Hafif, sonucu açıklanabilir. Farklı yazılan bazı aynı ayakkabılar ayrı kalır.
2. Fotoğraf parmak izi: binlerce fotoğraf indirmek gerekir.
3. İkisi birden: en isabetlisi, en çok iş. İlk yol yetmezse dönülür.

## Mağazalar

| Mağaza | Kadın ürünlerinin yeri |
|---|---|
| Zara | Kategori ağacında `sectionName` WOMAN, anahtarda `MUJER` |
| Bershka, Pull&Bear | Ağaçta WOMEN / WOMAN kökü |
| H&M | `/tr_tr/kadin/...` listeleri |
| VOID | `kadin-` ile başlayan kategoriler ve `etek` |
| Aksesuarix | `/kadin` listesi (`Crawl-delay: 30` yüzünden uzun sürer) |
| Flawwear | `/kadin` kategorisi |
| Junior Crime | `products.json` içinde, adından ve `kadin` koleksiyonlarından |
| luteurbanstore.com, serlinetr.com | Sonradan istendi, ikas. Ayrı kadın bölümü yok |
| Diğerleri | Ayrı bölüm yok. Adında "kadın" geçen ürün artık atılmaz, kadın sayılır |

| Ayakkabıcı | Altyapı |
|---|---|
| sneakerlifetr.com | ikas, var olan okuyucu |
| lntstep.com | Shopify, var olan okuyucu |
| shopier.com/lodblan, shopier.com/ByThreeStars | Shopier, yeni okuyucu: `POST /s/api/v1/search_product/{mağaza}` |

ThatWayClo ve Weswear da istendi, sitelerinin adresi bulunamadı.

Shopier çok istekte 403 veriyor. İstekler seyrek atılır, 403 gelirse zorlanmaz.

## Cinsiyet

`erkek`, `kadin` ya da `unisex`. Hem erkek hem kadın listesinde çıkan ürün unisex. Ayakkabıcılarda stoktaki numaralar söyler: en büyüğü 40 ve altıysa kadın, en küçüğü 40 ve üstüyse erkek, arada unisex. Numara yoksa unisex. (Benim kararım)

## Aynı ayakkabı

- Adın küçük harfli, aksansız hâlinden marka, kalıp sözleri ("retro", "og", "wmns", "premium") ve noktalama atılır, Türkçe renkler İngilizceye çevrilir.
- Kalanın bir kısmı **model** ("air jordan 4", "dunk low", "samba"), gerisi **renk adı**dır.
- İki ayakkabı ancak model ve renk adı tamamen aynıysa birleşir. Renk kelimelerinin sırası önemlidir ("white black", "black white" değildir), öteki kelimelerin sırası değildir.
- "Tech Grey (aka White Oreo)" iki ada da uyar.
- Modeli ya da renk adı çıkmayan ayakkabı birleştirilmez. Yanlış birleştirmek, ayrı bırakmaktan kötüdür: yanlış fiyat gösterir.
- Aynı mağaza aynı ayakkabıyı iki kez koymuşsa tek satır olur, ucuz olanı kalır.
- Kartlarda "Replika" yazar: site herkese açık, orijinal sanılmasınlar. (Benim kararım)

## Kategoriler

Baş: Şapka ve bere, Gözlük. Üst: Tişört, Atlet ve crop, Polo, Gömlek, Bluz, Sweatshirt, Kazak ve hırka, Elbise ve tulum. Dış: Ceket, Mont ve kaban, Yelek, Blazer. Alt: Pantolon, Jean, Etek, Tayt, Şort, Eşofman, Mayo ve bikini. Ayak: Sneaker, Bot ve çizme, Topuklu, Klasik, loafer ve babet, Terlik ve sandalet. Yanına: Çanta, Cüzdan, Kemer, Takı, Atkı ve eldiven, Kravat, İç giyim, Çorap, Parfüm, Takım, Diğer.

Ölçüt: "Diğer" her mağazada %1'in altında ve her mağazanın her kategorisinden elle bakılan örneklerde yanlış oranı %2'nin altında.

## Veri

`erkek.json` ve `kadin.json`. Unisex ürün ikisinde de durur. `products.json` gruplanmamış tam kayıttır, yalnızca ertesi günün birleştirmesi okur. Ayakkabı grubunda her mağazanın teklifi, ürünün `colors` listesinde `shop` alanıyla durur: fiyat, beden ve marka filtreleri böylece kendiliğinden çalışır.

Bir mağazaya sonradan eklenen bölümün bütün ürünleri "yeni" sayılmaz.

## Bitti sayılması için

20 mağaza gerçek veriyle çalışıyor, ölçütler tutuyor, iki bölüm telefonda ve bilgisayarda kullanılıyor, README mantığı ve skill kullanımını anlatıyor.
