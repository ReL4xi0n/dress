# Ayakkabı Bölümü Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans.

**Goal:** Dört ayakkabıcıyı kendi bölümüne taşımak ve çok mağazalı ayakkabıların bütün fiyatlarını kartta göstermek.
**Architecture:** Bot `ayakkabi.json` yazar: gruplanmış ayakkabılar, `category` = model, `zones` = marka → modeller. Site aynı filtre koduyla bu ağacı kullanır.
**Tech Stack:** Python (stdlib birleştirme), düz HTML/CSS/JS, `node --test`.
**Spec:** docs/superpowers/specs/2026-12-25-ayakkabi-bolumu-design.md

## Review Focus
- Giyim bölümünde "M" bedeni seçiliyken Ayakkabı'ya geçiş: liste boş kalmamalı.
- İndirim bölümündeyken Ayakkabı'ya geçiş.
- Numarası bilinmeyen mağaza: seçili numarada yanlış "yok" yazmamalı.
- Elle alınmış liste, yayındaki daha yeni veriyi ezmemeli.
- Tek sütunluk boşluk, 320 px ekran ve klavye sırası.

- [ ] 1. `bot/shoes.toml [families]`, `shoes.family(name) -> (marka, model)`, `shoes.zones(products)`; `gender()` kalkar
- [ ] 2. `merge.section` ayakkabıcıları almaz; `merge.shoe_section(data)`; `ayakkabi.json`
- [ ] 3. `merge(..., saved={marka: {"date", "products"}})`, `data/elle/*.json`, `bot save`; Shopier günlük taramadan çıkar
- [ ] 4. `catalog.js`: `treeOf`, `gap`, `multi`, `fark`, bölüm geçişinde beden ve İndirim temizliği
- [ ] 5. Arayüz: menü, numaralar, beyaz karşılaştırma kartı, ana sayfa, raflar
- [ ] 6. En büyük fiyat farklarının gözle denetimi, tarayıcı denetimleri, bağımsız inceleme, README, yayın
