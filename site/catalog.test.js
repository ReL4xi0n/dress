import test from "node:test";
import assert from "node:assert/strict";
import { BODY, EMPTY, PIECES, isDress, apply, choose, fold, fromQuery, gap, moveTo, offers, outfit, phrases, pickCat, pieces, sizeGroups, suggest, toQuery, toggleView, withCats, withView } from "./catalog.js";

const color = (group, sizes, extra = {}) => ({
  name: group, group, image: "", price: 100000, old_price: null,
  in_stock: sizes.length ? sizes.some((s) => s[1] !== false) : true,
  sizes: sizes.map(([norm, stock = true]) => ({ name: norm, norm, stock })), ...extra,
});
let n = 0;
const item = (brand, category, colors, extra = {}) =>
  ({ id: `${brand}:${++n}`, brand, name: `${category} ${n}`, category, colors, first_seen: "2026-12-24", ...extra });
const run = (items, state) => apply(items, { ...EMPTY, ...state });

const jeanZ = item("zara", "Jean", [color("Mavi", [])]);
const jeanH = item("hm", "Jean", [color("Siyah", [["42"], ["44", false]]), color("Mavi", [["44"]])]);
const shirtH = item("hm", "Gömlek", [color("Beyaz", [["M"]], { price: 50000, old_price: 80000 })], { name: "İndigo gömlek" });
const all = [jeanZ, jeanH, shirtH];

test("aynı filtrede veya, filtreler arasında ve", () => {
  assert.equal(run(all, { cats: ["Jean", "Gömlek"] }).items.length, 3);
  assert.deepEqual(run(all, { cats: ["Jean"], brands: ["hm"] }).items.map((r) => r.product), [jeanH]);
});

test("beden ve renk aynı renkte aranır", () => {
  assert.equal(run(all, { sizes: ["42"], colors: ["Mavi"] }).items.length, 0);
  const [hit] = run(all, { sizes: ["44"], colors: ["Mavi"] }).items;
  assert.equal(hit.product, jeanH);
  assert.equal(hit.color.group, "Mavi");
});

test("stokta olmayan beden eşleşmez", () => {
  assert.equal(run(all, { sizes: ["44"], colors: ["Siyah"] }).items.length, 0);
});

test("tükenen renk gösterilmez", () => {
  const p = item("hm", "Jean", [color("Siyah", [["42", false]]), color("Gri", [["42"]])]);
  assert.equal(run([p], {}).items[0].color.group, "Gri");
  assert.equal(run([p], { colors: ["Siyah"] }).items.length, 0);
});

test("bir filtrenin sayıları kendi seçimini yok sayar", () => {
  const { counts } = run(all, { brands: ["zara"] });
  assert.deepEqual(counts.brands, { zara: 1, hm: 2 });
  assert.deepEqual(counts.cats, { Jean: 1 });
});

test("bedensiz ürünler gizlenir ve markasıyla sayılır, istenirse gösterilir", () => {
  const r = run(all, { cats: ["Jean"], sizes: ["42"] });
  assert.deepEqual(r.items.map((i) => i.product), [jeanH]);
  assert.deepEqual(r.hiddenNoSize, { zara: 1 });
  assert.equal(run(all, { cats: ["Jean"], sizes: ["42"], nosize: true }).items.length, 2);
});

test("fiyat ve indirim gösterilen renge bakar", () => {
  assert.deepEqual(run(all, { sale: true }).items.map((r) => r.product), [shirtH]);
  assert.deepEqual(run(all, { max: 600 }).items.map((r) => r.product), [shirtH]);
  assert.equal(run(all, { min: 1000 }).items.length, 2);
});

test("Türkçe arama harf ve aksan ayırmaz", () => {
  assert.equal(fold("ŞORT"), fold("sort"));
  assert.equal(fold("İndigo"), fold("ındigo"));
  assert.equal(fold("Tişört"), "tisort");
  assert.deepEqual(run(all, { q: "gomlek INDIGO" }).items.map((r) => r.product), [shirtH]);
});

test("sıralama", () => {
  const prices = (sort) => run(all, { sort }).items.map((r) => r.color.price);
  assert.deepEqual(prices("artan"), [50000, 100000, 100000]);
  assert.deepEqual(prices("azalan"), [100000, 100000, 50000]);
  assert.equal(run(all, { sort: "indirim" }).items[0].product, shirtH);
});

test("yeni gelenler önce, aynı günde markalar karışık", () => {
  const items = [1, 2].map(() => item("zara", "Jean", [color("Mavi", [])]))
    .concat([1, 2].map(() => item("hm", "Jean", [color("Mavi", [])])),
      item("void", "Jean", [color("Mavi", [])], { first_seen: "2026-12-25" }));
  assert.deepEqual(run(items, {}).items.map((r) => r.product.brand), ["void", "zara", "hm", "zara", "hm"]);
});

test("adres çubuğu gidiş dönüş", () => {
  const known = { brands: ["zara", "hm"], cats: ["Jean", "Şapka ve bere"], colors: ["Mavi"] };
  const state = { ...EMPTY, brands: ["hm", "zara"], cats: ["Şapka ve bere"], sizes: ["42", "32/34"], colors: ["Mavi"],
    min: 100, max: 900, sale: true, nosize: true, q: "a&b", sort: "artan" };
  assert.deepEqual(fromQuery(toQuery(state), known), state);
  assert.equal(toQuery(EMPTY), "");
});

test("bilinmeyen değerler atılır", () => {
  const known = { brands: ["zara"], cats: ["Jean"], colors: [] };
  const s = fromQuery("?marka=yok&kategori=Jean&enaz=abc&sirala=xyz", known);
  assert.deepEqual(s, { ...EMPTY, cats: ["Jean"] });
});

test("her kategori bedende tam bir yerde", () => {
  const cats = Object.values(BODY).flat();
  assert.equal(new Set(cats).size, cats.length);
});

test("bedenler gruplanır ve sıralanır", () => {
  const counts = { L: 1, "42 numara": 2, 44: 1, S: 3, "Tek beden": 1, 38: 1, "9 numara": 1, "39/42": 1, "3XL": 1, XXS: 1 };
  assert.deepEqual(sizeGroups(counts), [
    ["Harf", ["XXS", "S", "L", "3XL"]],
    ["Pantolon ve takım", ["38", "44"]],
    ["Ayakkabı", ["9 numara", "42 numara"]],
    ["Diğer", ["39/42", "Tek beden"]],
  ]);
  assert.deepEqual(sizeGroups({ M: 1 }), [["Harf", ["M"]]]);
});

test("sonuç yoksa kaldırılınca en çok ürün getiren filtre önerilir", () => {
  const color = { name: "Siyah", group: "Siyah", price: 100000, old_price: null, in_stock: true, sizes: [{ norm: "M", stock: true }] };
  const product = (id, brand, category) => ({ id, brand, category, name: "x", first_seen: "2026-12-24", colors: [color] });
  const list = [product("1", "zara", "Jean"), product("2", "zara", "Jean"), product("3", "hm", "Tişört")];
  const state = { ...EMPTY, brands: ["hm"], cats: ["Jean"] };
  assert.deepEqual(suggest(list, state), { key: "brands", count: 2 });
  assert.equal(suggest(list, { ...EMPTY, brands: ["hm"], cats: ["Jean"], q: "olmayan kelime" }), null);
  assert.deepEqual(suggest(list, { ...EMPTY, max: 1 }), { key: "price", count: 3 });
});

test("arama kelime başından eşleşir, t-shirt tişört sayılır", () => {
  const tee = item("zara", "Tişört", [color("Siyah", [["M"]])], { name: "BASIC T-SHIRT" });
  const sweat = item("zara", "Sweatshirt", [color("Siyah", [["M"]])], { name: "Kapüşonlu sweatshirt" });
  const shorts = item("hm", "Şort", [color("Siyah", [["42"]])], { name: "Keten bermuda" });
  const find = (q) => run([tee, sweat, shorts], { q }).items.map((r) => r.product);
  assert.deepEqual(find("şort"), [shorts]);
  for (const q of ["tshirt", "t-shirt", "tişört", "T SHIRT", "tiş"]) assert.deepEqual(find(q), [tee], q);
});

test("marka adıyla aranır", () => {
  const list = [item("hm", "Jean", [color("Mavi", [["42"]])], { brand_name: "H&M" }),
    item("pullandbear", "Jean", [color("Mavi", [["42"]])], { brand_name: "Pull&Bear" })];
  const find = (q) => run(list, { q }).items.map((r) => r.product.brand);
  for (const q of ["h&m jean", "hm", "HM jean"]) assert.deepEqual(find(q), ["hm"], q);
  for (const q of ["pull&bear", "pull bear jean", "pullandbear"]) assert.deepEqual(find(q), ["pullandbear"], q);
});

test("fiyat ve indirim sıralaması en uygun rengi gösterir", () => {
  const two = item("hm", "Jean", [color("Siyah", [["42"]], { price: 90000 }), color("Mavi", [["42"]], { price: 40000, old_price: 80000 })]);
  assert.equal(run([two], { sort: "artan" }).items[0].color.group, "Mavi");
  assert.equal(run([two], { sort: "indirim" }).items[0].color.group, "Mavi");
  assert.equal(run([two], { sort: "azalan" }).items[0].color.group, "Siyah");
  assert.equal(run([two], {}).items[0].color.group, "Siyah");
});

test("kategori değişince o kategoride de olan beden kalır", () => {
  const list = [item("hm", "Tişört", [color("Siyah", [["L"]])]), item("hm", "Gömlek", [color("Siyah", [["L"]])]), item("hm", "Jean", [color("Siyah", [["42"]])])];
  const s = { ...EMPTY, cats: ["Tişört"], sizes: ["L"] };
  assert.deepEqual(withCats(list, s, ["Tişört", "Gömlek"]), { ...s, cats: ["Tişört", "Gömlek"] });
  assert.deepEqual(withCats(list, s, ["Jean"]).sizes, []);
});

test("Yeni bölümü yalnızca yeni ürünleri, İndirim yalnızca indirimlileri gösterir", () => {
  const color = (price, old_price) => ({ name: "Siyah", group: "Siyah", price, old_price, in_stock: true, sizes: [] });
  const item = (id, brand, extra, c) => ({ id, brand, name: id, category: "Jean", first_seen: "2026-12-24", colors: [c], ...extra });
  const list = [
    item("a", "zara", { new: true }, color(100, null)),
    item("b", "zara", {}, color(70, 100)),
    item("c", "zara", {}, color(70, 100)),
    item("d", "hm", {}, color(70, 100)),
    item("e", "hm", {}, color(40, 100)),
  ];
  const ids = (s) => apply(list, s).items.map((i) => i.product.id);
  assert.deepEqual(ids(withView(EMPTY, "yeni")), ["a"]);
  const sale = withView(EMPTY, "indirim");
  assert.deepEqual(ids(sale), ["e", "b", "d", "c"]); // eşit indirimde markalar sırayla
  assert.deepEqual(ids({ ...sale, off: 50 }), ["e"]);
  assert.deepEqual(apply(list, { ...sale, off: 50 }).counts.off, { 30: 4, 50: 1 });
});

test("bölüm adreste durur, filtreleri korur, sıralamayı kendine çeker", () => {
  const s = withView({ ...EMPTY, brands: ["hm"], sort: "artan" }, "indirim");
  assert.deepEqual([s.brands, s.sort], [["hm"], "indirim"]);
  assert.equal(toQuery(s), "?bolum=indirim&marka=hm");
  assert.deepEqual(fromQuery(toQuery({ ...s, off: 50 }), {}), { ...s, off: 50 });
  assert.equal(fromQuery("?bolum=yok&oran=13", {}).view, "");
  assert.equal(fromQuery("?oran=13", {}).off, null);
});

const garment = (id, category, group, more = {}) => ({
  id, brand: "zara", name: id, category, colors: [{ group, in_stock: true, price: 100, image: `https://x/${id}-f1.jpg?w=5` }], ...more,
});
const wardrobe = Object.values(PIECES.erkek).flatMap(([cat], i) => [garment(`a${i}`, cat, "Siyah"), garment(`b${i}`, cat, "Kırmızı")]);

test("kombin: yalnızca düz fonlu, stoktaki parçalar", () => {
  const bag = (id, more) => garment(id, "Çanta", "Siyah", more);
  const pool = pieces([
    bag("tamam"), bag("Deri cüzdan"), bag("model", { colors: [{ group: "Siyah", in_stock: true, image: "https://x/1-p.jpg" }] }),
    bag("yok", { colors: [{ group: "Siyah", in_stock: false, image: "https://x/1-f1.jpg" }] }), bag("baska", { brand: "hm" }),
  ], "erkek");
  assert.deepEqual(pool["Yanına"].map((r) => r.product.id), ["tamam"]);
});

test("kombin: her bölgeden bir parça, en çok biri canlı renkte", () => {
  const pool = pieces(wardrobe, "erkek");
  for (let i = 0; i < 50; i++) {
    const worn = Object.values(outfit(pool));
    assert.equal(worn.filter(Boolean).length, 6);
    assert.ok(worn.filter((r) => r.color.group === "Kırmızı").length <= 1);
  }
});

test("kombin: parça değişince aynısı gelmez, başka seçenek yoksa kalır", () => {
  const pool = pieces(wardrobe, "erkek"), worn = outfit(pool, () => 0);
  assert.notEqual(choose(pool, worn, "Alt", () => 0).product, worn["Alt"].product);
  const only = { "Alt": [worn["Alt"]] };
  assert.equal(choose(only, worn, "Alt"), worn["Alt"]);
});

test("kadın kombini: elbise üstün ve altın yerini tutar, değiştirilince yine elbise gelir", () => {
  const women = Object.values(PIECES.kadin).flatMap(([cat], i) => [garment(`a${i}`, cat, "Siyah"), garment(`b${i}`, cat, "Siyah")]);
  const pool = pieces([...women, garment("e1", "Elbise ve tulum", "Siyah"), garment("e2", "Elbise ve tulum", "Siyah")], "kadin");
  const worn = outfit(pool, () => 0);
  assert.ok(isDress(worn["Üst"]));
  assert.equal(worn["Alt"], undefined);
  assert.ok(isDress(choose(pool, worn, "Üst", () => 0)));
  const plain = outfit(pool, () => 0.9);
  assert.ok(!isDress(plain["Üst"]) && plain["Alt"]);
  assert.ok(!isDress(outfit(pieces([...wardrobe, garment("e", "Elbise ve tulum", "Siyah")], "erkek"), () => 0)["Üst"]));
});

test("ayakkabı: mağaza filtresi teklife bakar, sayım her mağazayı sayar", () => {
  const offer = (shop, price, size) => color("Siyah", [[size]], { shop, price });
  const shoe = item("lodblan", "Sneaker", [offer("lodblan", 299900, "42 numara"), offer("lntstep", 329900, "43 numara")]);
  const list = [shoe, item("zara", "Sneaker", [color("Siyah", [])])];
  assert.deepEqual(run(list, {}).counts.brands, { lodblan: 1, lntstep: 1, zara: 1 });
  assert.equal(run(list, { brands: ["lntstep"] }).items[0].color.shop, "lntstep");
  assert.equal(run(list, { sizes: ["43 numara"] }).items[0].color.shop, "lntstep");
  assert.equal(run(list, { brands: ["lodblan"], sizes: ["43 numara"] }).items.length, 0);
  assert.equal(run([shoe], {}).items[0].color.price, 299900);
  assert.equal(run([shoe], { sort: "azalan" }).items[0].color.price, 299900); // kart hep en ucuz teklifi gösterir
});

test("bölüm (erkek, kadın) adreste durur, varsayılan erkektir", () => {
  assert.equal(fromQuery("", {}).who, "erkek");
  assert.equal(fromQuery("?kim=baska", {}).who, "erkek");
  assert.equal(toQuery({ ...EMPTY, who: "kadin", view: "yeni" }), "?kim=kadin&bolum=yeni");
  assert.deepEqual(fromQuery("?kim=kadin&bolum=yeni", {}), { ...withView(EMPTY, "yeni"), who: "kadin" });
});

test("eski kategori adıyla gelen adres sayfayı boşaltmaz", () => {
  const known = { brands: ["zara"], cats: ["Ceket"], colors: [] };
  assert.deepEqual(fromQuery("?kategori=Ceket ve mont&marka=zara", known), { ...EMPTY, brands: ["zara"] });
});

test("ayakkabı: çok mağazalılar süzülür, fiyat farkına göre dizilir", () => {
  const offer = (shop, price, extra) => color("Siyah", [], { shop, price, ...extra });
  const one = item("lodblan", "Dunk", [offer("lodblan", 100)]);
  const near = item("lodblan", "Dunk", [offer("lntstep", 300), offer("lodblan", 200)]);
  const far = item("lodblan", "Dunk", [offer("lntstep", 200), offer("lodblan", 900)]);
  const gone = item("lodblan", "Dunk", [offer("lntstep", 200), offer("lodblan", 900, { in_stock: false })]);
  const list = [one, near, far, gone];
  assert.deepEqual(offers(near).map((c) => c.price), [200, 300]);
  assert.deepEqual([one, near, far, gone].map(gap), [0, 100, 700, 0]);
  assert.deepEqual(run(list, { multi: true, sort: "fark" }).items.map((r) => r.product), [far, near]);
  assert.equal(run(list, {}).counts.multi, 2);
  assert.equal(gap(jeanH), 0);
});

test("ayakkabı: numarası bilinmeyen teklif kendi mağazasıyla sayılır", () => {
  const shoe = item("lntstep", "Dunk", [color("Siyah", [["41 numara"]], { shop: "lntstep" }), color("Siyah", [], { shop: "lodblan" })]);
  assert.deepEqual(run([shoe], { sizes: ["42 numara"] }).hiddenNoSize, { lodblan: 1 });
});

test("ayakkabı bölümünde olmayan seçimler düşer, dönünce onunkiler düşer", () => {
  const s = fromQuery("?kim=ayakkabi&bolum=indirim&indirim=1&oran=50&beden=M&beden=42 numara&cok=1&sirala=fark&ara=samba", {});
  assert.deepEqual(s, { ...EMPTY, who: "ayakkabi", sizes: ["42 numara"], multi: true, sort: "fark", q: "samba" });
  assert.deepEqual(fromQuery(toQuery(s), {}), s);
  assert.deepEqual(fromQuery(toQuery({ ...s, who: "kadin" }), {}), { ...EMPTY, who: "kadin", sizes: ["42 numara"], q: "samba" });
});

test("açık bölüme ikinci basış kapatır, filtreler kalır", () => {
  const open = toggleView({ ...EMPTY, brands: ["hafka"] }, "indirim");
  assert.deepEqual([open.view, open.sort], ["indirim", "indirim"]);
  assert.deepEqual(toggleView({ ...open, off: 50 }, "indirim"), { ...EMPTY, brands: ["hafka"] });
  assert.equal(toggleView(open, "yeni").view, "yeni");
});

test("ayakkabıya girerken ve çıkarken yalnızca arama taşınır", () => {
  const s = { ...EMPTY, who: "ayakkabi", sizes: ["42 numara"], colors: ["Siyah"], max: 3000, view: "yeni", multi: true, sort: "fark", q: "siyah" };
  assert.deepEqual(moveTo(s, "kadin"), { ...EMPTY, who: "kadin", q: "siyah" });
  assert.deepEqual(moveTo({ ...s, who: "erkek" }, "ayakkabi"), { ...EMPTY, who: "ayakkabi", q: "siyah" });
  assert.deepEqual(moveTo({ ...s, who: "erkek" }, "kadin"), { ...s, who: "kadin" });
});

test("seçimler cümleye dönüşür", () => {
  const say = (s) => phrases({ ...EMPTY, ...s }, BODY, (b) => b.toUpperCase());
  assert.deepEqual(say({}), { colors: "", cats: "", sizes: "", price: "", brands: "" });
  assert.deepEqual(say({ colors: ["Siyah", "Beyaz"], cats: ["Tişört"], sizes: ["M"], max: 2000, brands: ["zara"] }),
    { colors: "siyah ve beyaz", cats: "tişört", sizes: "M beden", price: "2.000 TL altı", brands: "ZARA" });
  assert.equal(say({ cats: BODY["Üst"] }).cats, "üst giyim");
  assert.equal(say({ cats: ["Tişört", "Gömlek"] }).cats, "tişört ve gömlek"); // bölgenin bir kısmı bölge diye yazılmaz
  assert.equal(say({ cats: ["Tişört", "Jean", "Çanta"] }).cats, "tişört ve 2 tür daha");
  assert.equal(say({ sizes: ["S", "M", "L"] }).sizes, "S ve 2 beden daha");
  assert.equal(say({ sizes: ["42 numara"] }).sizes, "42 numara");
  assert.equal(say({ min: 500, max: 1500 }).price, "500-1.500 TL");
  const shoes = { ...EMPTY, who: "ayakkabi" }, tree = { Nike: ["Nike Dunk", "Air Max"] };
  assert.equal(phrases({ ...shoes, cats: tree.Nike }, tree, String).cats, "Nike");
  assert.equal(phrases({ ...shoes, cats: ["Nike Dunk"], sizes: ["42.5 numara"] }, tree, String).cats, "Nike Dunk");
  assert.equal(phrases({ ...shoes, sizes: ["42 numara", "42.5 numara"] }, tree, String).sizes, "42 ve 42,5 numara");
});

test("bölge seçiliyken türe basmak listeyi o türe indirir", () => {
  const top = ["Tişört", "Polo", "Gömlek"];
  assert.deepEqual(pickCat([...top, "Jean"], top, "Polo"), ["Jean", "Polo"]);
  assert.deepEqual(pickCat(["Polo"], top, "Tişört"), ["Polo", "Tişört"]);
  assert.deepEqual(pickCat(["Polo", "Tişört"], top, "Polo"), ["Tişört"]);
  assert.deepEqual(pickCat(["Gözlük"], ["Gözlük"], "Gözlük"), []); // tek türlü bölge yeniden basınca kapanır
});
