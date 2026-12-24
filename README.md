# Baştan ayağa

Yedi markanın erkek ürünleri tek sayfada, ortak kategorilerle: Zara, Bershka, Pull&Bear, H&M, VOID, The Dad, Hypetr.
Her sabah GitHub Actions markaları tek tek okur, sonucu birleştirir ve GitHub Pages'e koyar.

## Elle çalıştırma

[uv](https://docs.astral.sh/uv/) gerekir.

```
uv run python -m bot scrape zara --out out      # tek marka, out/zara.json yazar
uv run python -m bot merge --new out            # site/data/products.json yazar
python -m http.server -d site 8000              # http://localhost:8000
```

GitHub'da hemen yenilemek için: Actions → daily → Run workflow.

## Bir şey ters giderse

- Bir marka alınamazsa sitede önceki verisi tarihiyle kalır, `daily` görevi hata verir ve GitHub e-posta atar.
- Ürün sayısı bir günde yarıdan fazla düşen marka da bozulmuş sayılır. Düşüş gerçekse: Actions → daily → Run workflow, `accept` alanında markayı seç.
- Ürün yanlış kategorideyse kural `bot/categories.toml` içindedir. Eşleşmeyen ürünlerin adları her gün `data/summary.json` dosyasına yazılır.

## Yeni marka

- **ikas altyapılı mağaza:** `bot/brands/ikas.toml` dosyasına adresi, beden ölçeğini ve erkek kategorilerini ekle.
- **Başka altyapı:** `bot/brands/` içine `scrape(client)` fonksiyonu olan bir dosya yaz.
- İkisinde de markayı `bot/brands/__init__.py` ve `bot/merge.py` içindeki listelere ve `daily.yml` matrisine ekle.

## Testler

```
uv run pytest -q
node --test "site/*.test.js"
```

Yazı tipi Schibsted Grotesk, SIL Open Font License (`site/fonts/OFL.txt`).
