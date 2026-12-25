# Ayakkabı bölümü

Onay: kullanıcı A yolunu seçti ve bitince yayına alınmasını istedi (25 Aralık 2026).

## Neden
Dört ayakkabıcının 2.504 ayakkabısı, giyim mağazalarının ayakkabılarını ve Yeni bölümünü boğuyordu. 1.588'i iki bölümde tekrar ediyordu. Birden çok mağazada satılan ayakkabılar da küçük bir düğmeyle anlatıldığı için fark edilmiyordu.

## Yollar
- **A (seçilen):** üst menüde üçüncü bölüm, yalnızca dört ayakkabıcı. Giyim mağazalarının ayakkabıları yerinde kalır.
- B: bütün ayakkabılar tek bölümde. Erkek ve Kadın'da "Ayak" boşalırdı.
- C: gizleme düğmesi. Karışıklık sürerdi.

## Davranış
- Menü: Erkek, Kadın, Ayakkabı (`?kim=ayakkabi`). Dört mağaza Erkek ve Kadın'da görünmez. "Replika" yazısı kalkar (kullanıcının isteği).
- Büyük yazılar marka, altındakiler model: Nike, Jordan, Adidas, New Balance, Diğer. Her ayakkabı bir kez görünür, kadın erkek ayrımı yoktur.
- **Numaran:** 36'dan 46'ya büyük rakamlar. Ana sayfada duvar yazısı, listede tek sıra.
- **Çok mağazalı ayakkabı:** iki sütunluk beyaz kart. Solda olağan kart, sağda mağazaların fiyatları ucuzdan pahalıya; her satır mağazaya gider. Düğme ve pencere yok. Satırın üzerine gelince o mağazanın fotoğrafı görünür.
- "Birden çok mağazada" süzgeci (`?cok=1`) ve "Fiyat farkı" sıralaması (`sirala=fark`).
- Ana sayfa: tek bir ayakkabı ve mağazalarının fiyatları, "Başka ayakkabı göster". Altında Numaran, mağazalar, fiyatı en çok değişenler ve yeni gelenler.
- İndirim bölümü burada yoktur, eski fiyatlar gösterilmiyor.
- Erkek ya da Kadın'da arama yapan, aynı aramayı Ayakkabı'da açabilir.

## Shopier
Lod Blan ve Three Stars yalnızca Shopier'de satıyor. Shopier otomatik isteklere 403 veriyor (evden ve GitHub'dan). Aşmaya çalışılmaz. İki mağaza günlük taramadan çıkar; listeleri `data/elle/` klasöründen gelir ve sayfa tarihini yazar. `uv run python -m bot save lodblan` listeyi elle yeniler.

## Benim kararlarım
Diğer grubunun içeriği, renkler (beyaz kart, tek kırmızı fark yazısı), fotoğrafların kare olması.
