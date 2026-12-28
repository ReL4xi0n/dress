# Katalog arayüzü

Aynı gün yapılan "cümle" arayüzünün yerine geçti. Onda üç parlak bölüm rengi vardı, renkleri bir skill değil Claude seçmişti ve `unslop`'un nötr zemin önerisiyle çelişiyordu. Bu sürüm sıfırdan yapıldı, `unslop` kullanılmadı.

**Kim neye karar verdi**

| Karar | Kaynak |
|---|---|
| Tema: Ink. Beyaz kağıt, siyah, tek turkuaz, Epilogue, 12 px köşe, ince çizgiler | `hallmark` tema dağıtımı, 3 öneriden 3.'sü |
| Turkuazın tek anlamı var: seçili. Kırmızı yok, indirim siyah etiket | `hallmark`, Ink temasının kuralları |
| Üst çubuk, solda filtre sütunu, sabit yazı ölçeği, süssüz hareketsiz ekran | `hallmark`, uygulama ekranı kuralları |
| Filtre grupları `details`, telefonda "Süz" arkasında | `modern-web-guidance`: `accordion`, `content-first-noise-reduction` |
| Üç temadan Ink'in seçilmesi: Loom krem zeminiyle ürün rengini bozuyor, Almanac tablo için | Claude |
| İmza: yere serili kombin ve yanında fişi, aynı düzende aynı ayakkabının mağaza fiyatları | Claude |
| Temadan bilinçli sapma: tema fotoğraf rengini kısar, burada renk ürün bilgisi olduğu için kısılmaz | Claude |

**Davranış**
- Listeyi belirleyen her seçim başlığın altındaki satırda yazar, satır kaydırınca da ekranda kalır. Geçmişteki "ürünler nereye gitti" karışıklığı gizli kalan filtrelerdendi.
- Bölgeye (Üst giyim) basınca hem süzer hem türlerini açar. Bölge seçiliyken türe basmak listeyi o türe indirir.
- Bütün ürünler eşit boydadır. Yalnızca birden çok mağazada olan ayakkabı iki sütun kaplar.
- Adresteki seçimler ve eski bağlantılar aynen çalışır.
