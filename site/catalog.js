// Filtre mantığı. Ekranla ilgisi yok, node --test ile denenir.

// bot/classify.py içindeki ZONES ile aynı
export const BODY = {
  "Baş": ["Şapka ve bere", "Gözlük"],
  "Üst": ["Tişört", "Atlet ve crop", "Polo", "Gömlek", "Bluz", "Sweatshirt", "Kazak ve hırka", "Elbise ve tulum"],
  "Dış": ["Ceket", "Mont ve kaban", "Yelek", "Blazer"],
  "Alt": ["Pantolon", "Jean", "Etek", "Tayt", "Şort", "Eşofman", "Mayo ve bikini"],
  "Ayak": ["Sneaker", "Bot ve çizme", "Topuklu", "Klasik, loafer ve babet", "Terlik ve sandalet"],
  "Yanına": ["Çanta", "Cüzdan", "Kemer", "Takı", "Atkı ve eldiven", "Kravat", "İç giyim", "Çorap", "Parfüm", "Takım", "Diğer"],
};

export const EMPTY = {
  who: "erkek", // "kadin" ya da "ayakkabi"
  brands: [], cats: [], sizes: [], colors: [], min: null, max: null, sale: false, multi: false, nosize: false, q: "", sort: "yeni",
  view: "", off: null, // view: "", "yeni" ya da "indirim". off: en az indirim yüzdesi
};

export const WHO = { erkek: "Erkek", kadin: "Kadın", ayakkabi: "Ayakkabı" };
export const VIEWS = ["", "yeni", "indirim"];
export const OFFS = [30, 50, 70];
export const defaultSort = (view) => (view === "indirim" ? "indirim" : "yeni");

// Bölüm değişince filtreler kalır, sıralama o bölümün kendi sıralamasına döner.
export const withView = (s, view) => ({ ...s, view, off: null, sort: defaultSort(view) });
export const toggleView = (s, view) => withView(s, s.view === view ? "" : view);

// Erkek ve Kadın arasında filtreler kalır. Ayakkabı ayrı bir dükkân: girerken ve çıkarken yalnızca arama taşınır.
export const moveTo = (s, who) => ((s.who === "ayakkabi") === (who === "ayakkabi") ? { ...s, who } : { ...EMPTY, who, q: s.q });

export function fold(s) {
  return s.toLocaleLowerCase("tr").replaceAll("ı", "i").normalize("NFD").replace(/\p{M}/gu, "");
}

const SORTS = {
  artan: (a, b) => a.color.price - b.color.price,
  azalan: (a, b) => b.color.price - a.color.price,
  fark: (a, b) => gap(b.product) - gap(a.product),
};

// Eşit sıradakiler tek markayla başlamasın diye markalara sırayla dağıtılır.
const RANKS = {
  yeni: ({ product: p }) => `${p.first_seen}${p.new ? 1 : 0}`,
  indirim: ({ color }) => percent(color),
};

// Arama kelimeleri. "&" silinir (h&m → hm), "t-shirt" tişört sayılır.
const tokens = (text) =>
  fold(text).replaceAll("&", "").replace(/\bt[- ]?shirt/g, "tisort").split(/[^a-z0-9]+/).filter(Boolean);

export const percent = (c) => (c.old_price ? Math.round((1 - c.price / c.old_price) * 100) : 0);

const any = (list, value) => !list.length || list.includes(value);

// Ayakkabı bölümünde her "renk" başka bir mağazanın teklifidir
export const shopOf = (p, c) => c.shop || p.brand;

// Ayakkabıyı şu an satan mağazalar, ucuzdan pahalıya
export const offers = (p) => p.colors.filter((c) => c.shop && c.in_stock).sort((a, b) => a.price - b.price);
export function gap(p) {
  const list = offers(p);
  return list.length ? list.at(-1).price - list[0].price : 0;
}

// Ürünün, seçimlerin hepsine birden uyan renkleri. skip: sayım için yok sayılan filtre.
function matches(p, s, words, skip) {
  if (s.view === "yeni" && !p.new) return [];
  if (s.multi && skip !== "multi" && offers(p).length < 2) return [];
  if (skip !== "cats" && !any(s.cats, p.category)) return [];
  if (words.length) {
    const brand = p.brand_name ?? "";
    p.tokens ??= tokens([p.name, p.category, p.maker ?? "", p.brand, brand, brand.replace("&", " "), ...p.colors.map((c) => c.name)].join(" "));
    if (!words.every((w) => p.tokens.some((t) => t.startsWith(w)))) return [];
  }
  return p.colors.filter((c) =>
    c.in_stock &&
    (skip === "brands" || any(s.brands, shopOf(p, c))) &&
    (skip === "colors" || any(s.colors, c.group)) &&
    (s.min == null || c.price >= s.min * 100) &&
    (s.max == null || c.price <= s.max * 100) &&
    (!s.sale && s.view !== "indirim" || c.old_price) &&
    (skip === "off" || s.off == null || percent(c) >= s.off) &&
    (skip === "sizes" || !s.sizes.length || (s.nosize && !c.sizes.length) ||
      c.sizes.some((z) => z.stock && s.sizes.includes(z.norm))));
}

function tally(products, s, words, key, valuesOf) {
  const out = {};
  for (const p of products) {
    const found = matches(p, s, words, key);
    if (found.length) for (const v of new Set(valuesOf(p, found))) out[v] = (out[v] ?? 0) + 1;
  }
  return out;
}

function spread(items, rankOf) {
  const turn = {};
  const keyed = items.map((r, i) => {
    const rank = rankOf(r), k = `${rank}|${shopOf(r.product, r.color ?? {})}`;
    return { r, i, rank, turn: (turn[k] = (turn[k] ?? 0) + 1) };
  });
  keyed.sort((a, b) => (a.rank < b.rank ? 1 : a.rank > b.rank ? -1 : a.turn - b.turn || a.i - b.i));
  return keyed.map((k) => k.r);
}

// Yalnızca liste. Filtre sayılarına gerek yoksa apply yerine bu yeter.
export function select(products, s) {
  const words = tokens(s.q);
  const items = [];
  const hiddenNoSize = {};
  for (const product of products) {
    const colors = matches(product, s, words);
    if (colors.length) {
      const rows = colors.map((color) => ({ product, color }));
      if (colors[0].shop) rows.sort(SORTS.artan); // kart en ucuz teklifi gösterir
      else if (SORTS[s.sort]) rows.sort(SORTS[s.sort]);
      else if (s.sort === "indirim") rows.sort((a, b) => percent(b.color) - percent(a.color));
      items.push(rows[0]);
    }
    else if (s.sizes.length) {
      const unknown = matches(product, s, words, "sizes").find((c) => !c.sizes.length);
      if (unknown) hiddenNoSize[shopOf(product, unknown)] = (hiddenNoSize[shopOf(product, unknown)] ?? 0) + 1;
    }
  }
  return { items: SORTS[s.sort] ? items.sort(SORTS[s.sort]) : spread(items, RANKS[s.sort]), hiddenNoSize };
}

export function apply(products, s) {
  const words = tokens(s.q);
  const count = (key, valuesOf) => tally(products, s, words, key, valuesOf);
  return {
    ...select(products, s),
    counts: {
      brands: count("brands", (p, cs) => cs.map((c) => shopOf(p, c))),
      cats: count("cats", (p) => [p.category]),
      colors: count("colors", (p, cs) => cs.map((c) => c.group)),
      multi: count("multi", (p) => (offers(p).length > 1 ? ["multi"] : [])).multi ?? 0,
      off: count("off", (p, cs) => OFFS.filter((n) => cs.some((c) => percent(c) >= n))),
      sizes: count("sizes", (p, cs) => cs.flatMap((c) => c.sizes.filter((z) => z.stock).map((z) => z.norm))),
    },
  };
}

const LISTS = { marka: "brands", kategori: "cats", beden: "sizes", renk: "colors" };

export function toQuery(s) {
  const q = new URLSearchParams();
  if (s.who !== EMPTY.who) q.set("kim", s.who);
  if (s.view) q.set("bolum", s.view);
  for (const [param, key] of Object.entries(LISTS)) for (const v of s[key]) q.append(param, v);
  if (s.min != null) q.set("enaz", s.min);
  if (s.max != null) q.set("encok", s.max);
  if (s.sale) q.set("indirim", "1");
  if (s.off != null) q.set("oran", s.off);
  if (s.multi) q.set("cok", "1");
  if (s.nosize) q.set("bedensiz", "1");
  if (s.q) q.set("ara", s.q);
  if (s.sort !== defaultSort(s.view)) q.set("sirala", s.sort);
  return q.size ? `?${q}` : "";
}

export function fromQuery(search, known) {
  const q = new URLSearchParams(search);
  const number = (name) => (/^\d+$/.test(q.get(name) ?? "") ? Number(q.get(name)) : null);
  const s = { ...EMPTY };
  const who = Object.hasOwn(WHO, q.get("kim")) ? q.get("kim") : EMPTY.who;
  const shoes = who === "ayakkabi"; // ayakkabıcılar eski fiyat göstermiyor, bu yüzden orada indirim yok
  const view = VIEWS.includes(q.get("bolum")) && !(shoes && q.get("bolum") === "indirim") ? q.get("bolum") : "";
  const sorts = ["yeni", "artan", "azalan", shoes ? "fark" : "indirim"];
  for (const [param, key] of Object.entries(LISTS))
    s[key] = q.getAll(param).filter((v) => !known[key] || known[key].includes(v));
  if (shoes) s.sizes = s.sizes.filter((z) => z.endsWith(" numara"));
  return {
    ...s,
    who,
    view,
    off: view === "indirim" ? OFFS.find((n) => n === number("oran")) ?? null : null,
    min: number("enaz"),
    max: number("encok"),
    sale: !shoes && q.get("indirim") === "1",
    multi: shoes && q.get("cok") === "1",
    nosize: q.get("bedensiz") === "1",
    q: q.get("ara") ?? "",
    sort: sorts.includes(q.get("sirala")) ? q.get("sirala") : defaultSort(view),
  };
}

const LETTERS = ["XXS", "XS", "S", "M", "L", "XL", "XXL", "3XL", "4XL", "5XL", "6XL"];

export function sizeGroups(counts) {
  const groups = { Harf: [], "Pantolon ve takım": [], Ayakkabı: [], Diğer: [] };
  for (const size of Object.keys(counts)) {
    const group = LETTERS.includes(size) ? "Harf"
      : size.endsWith(" numara") ? "Ayakkabı"
      : /^[2-6]\d$/.test(size) ? "Pantolon ve takım" : "Diğer";
    groups[group].push(size);
  }
  groups.Harf.sort((a, b) => LETTERS.indexOf(a) - LETTERS.indexOf(b));
  for (const g of ["Pantolon ve takım", "Ayakkabı", "Diğer"])
    groups[g].sort((a, b) => a.localeCompare(b, "tr", { numeric: true }));
  return Object.entries(groups).filter(([, sizes]) => sizes.length);
}

// "price" iki alanı birden kapsar.
export const without = (s, key) =>
  key === "view" ? withView(s, "") : key === "price" ? { ...s, min: null, max: null } : { ...s, [key]: EMPTY[key] };

export const toggle = (list, value) => (list.includes(value) ? list.filter((v) => v !== value) : [...list, value]);

// Bölgenin tamamı seçiliyken bir türe basmak listeyi yalnızca o türe indirir.
export const pickCat = (cats, zone, cat) =>
  zone.length > 1 && zone.every((c) => cats.includes(c)) ? [...cats.filter((c) => !zone.includes(c)), cat] : toggle(cats, cat);

// Kategori değişince beden seçimi, yeni kategoride de varsa kalır.
export function withCats(products, s, cats) {
  const next = { ...s, cats };
  const { sizes } = apply(products, next).counts;
  return { ...next, sizes: s.sizes.filter((z) => sizes[z]) };
}

export function suggest(products, s) {
  let best = null;
  for (const key of ["brands", "cats", "sizes", "colors", "price", "sale", "multi", "off", "q", "view"]) {
    const count = select(products, without(s, key)).items.length;
    if (count > (best?.count ?? 0)) best = { key, count };
  }
  return best;
}

// Ana sayfadaki kombin: gövdenin her bölgesinden bir parça.
export const PIECES = {
  erkek: {
    "Baş": ["Şapka ve bere"],
    "Üst": ["Tişört", "Polo", "Gömlek", "Sweatshirt", "Kazak ve hırka"],
    "Dış": ["Ceket", "Mont ve kaban"],
    "Alt": ["Pantolon", "Jean"],
    "Ayak": ["Sneaker", "Bot ve çizme", "Klasik, loafer ve babet"],
    "Yanına": ["Çanta"],
  },
  kadin: {
    "Baş": ["Şapka ve bere"],
    "Üst": ["Tişört", "Atlet ve crop", "Gömlek", "Bluz", "Kazak ve hırka"],
    "Dış": ["Ceket", "Mont ve kaban", "Blazer"],
    "Alt": ["Pantolon", "Jean", "Etek"],
    "Ayak": ["Sneaker", "Bot ve çizme", "Topuklu", "Klasik, loafer ve babet"],
    "Yanına": ["Çanta"],
  },
};
const DRESS = "Elbise ve tulum";
const DRESS_ODDS = 1 / 3;
export const isDress = (piece) => piece?.product.category === DRESS;
// Bu markaların bu adla biten fotoğrafları düz beyaz fonda ve aynı ölçekte: sayfanın zemininde fon görünmez.
const PLAIN = { zara: /-[ef]1\.jpg/, bershka: /-s\.jpg/, pullandbear: /-C\.jpg/ };
const SMALL = /cuzdan|kartlik|neseser|makyaj/; // "Çanta" sayılıyor ama kombinde çanta yerine geçmez
const CALM = new Set(["Siyah", "Beyaz", "Gri", "Bej", "Kahverengi", "Lacivert", "Haki"]);

export function pieces(products, who) {
  const out = {};
  const zones = who === "kadin" ? { ...PIECES[who], [DRESS]: [DRESS] } : PIECES[who];
  for (const [zone, cats] of Object.entries(zones)) out[zone] = products.flatMap((product) =>
    !cats.includes(product.category) || !PLAIN[product.brand] || SMALL.test(fold(product.name)) ? [] :
      product.colors.filter((c) => c.in_stock && PLAIN[product.brand].test(c.image)).map((color) => ({ product, color })));
  return out;
}

const calm = ({ product, color }) => CALM.has(color.group) || product.category === "Jean";

// Bir kombinde en çok bir parça canlı renkte olur, gerisi birbirine uyar.
export function choose(pool, worn, zone, random = Math.random) {
  const others = Object.entries(worn).filter(([z, piece]) => z !== zone && piece).map(([, piece]) => piece);
  const fits = (pool[isDress(worn[zone]) ? DRESS : zone] ?? []).filter((r) => r.product !== worn[zone]?.product && (others.every(calm) || calm(r)));
  return fits[Math.floor(random() * fits.length)] ?? worn[zone] ?? null;
}

// Elbise hem üstün hem altın yerini tutar.
export function outfit(pool, random = Math.random) {
  const worn = {};
  const dress = pool[DRESS]?.length && random() < DRESS_ODDS;
  for (const zone of Object.keys(PIECES.erkek)) {
    if (dress && zone === "Alt") continue;
    worn[zone] = choose(dress && zone === "Üst" ? { [zone]: pool[DRESS] } : pool, worn, zone, random);
  }
  return worn;
}

export const ZONE = { "Baş": "şapka ve gözlük", "Üst": "üst giyim", "Dış": "dış giyim", "Alt": "alt giyim", "Ayak": "ayakkabı", "Yanına": "aksesuar" };

// Seçimlerin yazıyla karşılığı. Seçilmemişse boş döner.
export function phrases(s, tree, nameOf) {
  const shoes = s.who === "ayakkabi";
  const low = (t) => (shoes ? t : t.toLocaleLowerCase("tr"));
  const tl = (n) => n.toLocaleString("tr-TR");
  const list = (all, rest) => (all.length < 3 ? all.join(" ve ") : `${all[0]} ve ${all.length - 1} ${rest}`);
  const zone = Object.entries(tree).find(([, cats]) => s.cats.length > 1 && cats.length === s.cats.length && s.cats.every((c) => cats.includes(c)))?.[0];
  return {
    colors: list(s.colors.map((c) => c.toLocaleLowerCase("tr")), "renk daha"),
    cats: zone ? ZONE[zone] ?? zone : list(s.cats.map(low), shoes ? "model daha" : "tür daha"),
    sizes: s.sizes.length ? shoes || s.sizes.some((z) => z.endsWith(" numara"))
      ? list(s.sizes.map((z) => z.replace(" numara", "").replace(".", ",")), "numara daha") + (s.sizes.length < 3 ? " numara" : "")
      : list(s.sizes, "beden daha") + (s.sizes.length < 3 ? " beden" : "") : "",
    price: s.min != null && s.max != null ? `${tl(s.min)}-${tl(s.max)} TL` : s.max != null ? `${tl(s.max)} TL altı` : s.min != null ? `${tl(s.min)} TL üstü` : "",
    brands: list(s.brands.map(nameOf), "mağaza daha"),
  };
}
