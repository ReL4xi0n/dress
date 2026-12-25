# Kadın, kategori ve ayakkabı planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Kadın ürünleri, düzeltilmiş kategoriler ve dört replika ayakkabıcının tekilleştirilmiş, fiyat karşılaştırmalı kartları.

**Architecture:** Okuyucular `Product.gender` doldurur. Birleştirme eski kuralıyla mağaza mağaza çalışır, en sonda ayakkabılar gruplanır ve veri iki dosyaya yazılır. Site seçilen bölümün dosyasını yükler.

**Tech Stack:** Python 3.13, Scrapling, pytest; derlemesiz HTML/CSS/JS, `node --test`.

**Spec:** `docs/superpowers/specs/2026-12-25-kadin-kategori-ayakkabi-design.md`

## Global Constraints

- Sitede yeni bağımlılık yok. Tarayıcı desteği: Baseline Widely available.
- Birleştirme işi yalnızca standart kütüphaneyi kullanır.
- 403 gelirse zorlanmaz. TL olmayan fiyat hata verir.
- Kullanıcı onaylamadan push yok.

## Review Focus

- Bir ayakkabıcı o gün alınamazsa grubundaki eski teklifi kalmalı, ötekiler güncellenmeli.
- Kadın bölümü ilk geldiğinde binlerce ürün "yeni" görünmemeli.
- Eski `products.json`dan geçişte erkek ürünlerinin ilk görülme günü korunmalı.
- Beden seçilince karttaki fiyat, o bedeni satan en ucuz mağazanın fiyatı olmalı.
- Eski adresler (`?kategori=Ceket ve mont`) sayfayı bozmamalı.

## Görevler

- [ ] **1. Model ve cinsiyet.** `bot/model.py`: `Product.gender = "erkek"`, `Product.types: list[str]`, `Color.shop = ""`. `bot/classify.py`: `gender_of(name) -> str | None`, `both(a, b) -> str` (farklıysa `unisex`). Testler: `tests/test_classify.py`.
- [ ] **2. Kadın bölümleri.** Zara, Inditex, H&M, ikas, Aksesuarix, Ticimax, Shopify, T-Soft okuyucuları. Her birinin testine: kadın ürünü `kadin`, iki listede çıkan `unisex`.
- [ ] **3. Shopier okuyucusu.** `bot/brands/shopier.py`: `scrape(brand, client)`. Beden filtreyle alınır. Test: `tests/test_shopier.py`.
- [ ] **4. Ayakkabı grupları.** `bot/shoes.py`, `bot/shoes.toml`: `keys(name) -> set`, `group(products) -> list`, `ungroup(products) -> list`. Test: `tests/test_shoes.py`, gerçek adlarla birleşmesi ve ayrı kalması gereken çiftler.
- [ ] **5. Birleştirme.** `bot/merge.py`, `bot/__main__.py`: iki dosya, geçiş, "yeni" kuralı. Test: `tests/test_merge.py`.
- [ ] **6. Tam tarama ve kategoriler.** `bot/categories.toml`, `bot/classify.py`. Tarama verisinde ölçütler tutana kadar düzeltilir, her düzeltme bir test satırı olur.
- [ ] **7. Site.** Bölüm geçişi, kadın kombini, karşılaştırma kartı. `site/catalog.js` testleri, sonra tarayıcı denemesi.
- [ ] **8. README, `daily.yml`, bağımsız gözden geçirme.**
