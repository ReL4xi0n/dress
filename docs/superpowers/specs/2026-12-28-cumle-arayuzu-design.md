# Cümle arayüzü

**Neden:** Listeyi daraltan seçim ekranda görünmüyordu. "Yeni" açık unutuldu, 42 numara Kadın'a taşındı, iki kez ürünler kayboldu sanıldı.

**Fikir:** Sayfanın başlığı, menüsü ve filtresi tek bir cümle: *yeni siyah tişört, M beden, 2.000 TL altı, Zara*. Ne görüyorsan cümlede o yazar. Sözcüğe basınca seçenekleri altında açılır, × onu cümleden çıkarır.

**Kararlar**
- Sıra Türkçenin sıfat sırası: ara, yeni, indirimli, renk, kategori, beden, fiyat, mağaza.
- Seçili sözcük geniş ve kalın, seçilmemiş sözcük dar ve ince. Tek yazı ailesi: Archivo (genişlik ve kalınlık ekseni).
- Her bölümün bir rengi var: Erkek sarı, Kadın yeşil, Ayakkabı mavi. Kırmızı yalnızca indirim. Ürünler beyaz zeminde, renkleri bozulmaz.
- Cümle ekrandan çıkınca aynı cümle tek satır olarak üstte kalır ve orada da değiştirilebilir.
- Seçenekler pencerede değil sayfanın içinde açılır, liste arkada anında değişir.
- Fotoğraflar büyütülüp küçültülür: telefonda satırda 1-5, bilgisayarda 3-10 ürün. Seçim tarayıcıda kalır.
- Kalanlar: kombin, aynı ayakkabının mağaza fiyatları, adreste duran seçimler, eski bağlantılar.
- Kaldırılanlar: filtre penceresi, ana sayfadaki Yeni ve İndirim rafları (ikisi de artık cümlede birer sözcük).

**Seçilmeyen yollar:** Sola filtre sütunu (her mağazada var, seçimi yine kenara saklar). Her yöne kayan fotoğraf duvarı (14 bin üründe aradığını bulmak zor).

Skiller: `hallmark` (custom) yönü ve ölçümü, `unslop` son denetimi, `modern-web-guidance` geçişleri ve kart ölçülerini belirledi.
