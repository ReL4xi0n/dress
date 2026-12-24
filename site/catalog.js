// Filtre mantığı. Ekranla ilgisi yok, node --test ile denenir.

export const BODY = {
  "Baş": ["Şapka ve bere", "Gözlük"],
  "Üst": ["Tişört", "Polo", "Gömlek", "Sweatshirt", "Kazak ve hırka"],
  "Dış": ["Ceket ve mont", "Blazer ve takım elbise"],
  "Alt": ["Pantolon", "Jean", "Şort", "Eşofman", "Mayo"],
  "Ayak": ["Sneaker", "Bot", "Klasik ve loafer", "Terlik ve sandalet"],
  "Yanına": ["Çanta", "Kemer", "Takı", "Atkı ve eldiven", "Kravat", "İç giyim ve çorap", "Parfüm", "Diğer"],
};

export const EMPTY = {
  brands: [], cats: [], sizes: [], colors: [], min: null, max: null, sale: false, nosize: false, q: "", sort: "yeni",
};

export function fold(s) {
  return s.toLocaleLowerCase("tr").replaceAll("ı", "i").normalize("NFD").replace(/\p{M}/gu, "");
}

const SORTS = {
  artan: (a, b) => a.color.price - b.color.price,
  azalan: (a, b) => b.color.price - a.color.price,
  indirim: (a, b) => discount(b.color) - discount(a.color),
};

// Arama kelimeleri. "&" silinir (h&m → hm), "t-shirt" tişört sayılır.
const tokens = (text) =>
  fold(text).replaceAll("&", "").replace(/\bt[- ]?shirt/g, "tisort").split(/[^a-z0-9]+/).filter(Boolean);

export const discount = (c) => (c.old_price ? 1 - c.price / c.old_price : 0);

const any = (list, value) => !list.length || list.includes(value);

// Ürünün, seçimlerin hepsine birden uyan renkleri. skip: sayım için yok sayılan filtre.
function matches(p, s, words, skip) {
  if (skip !== "brands" && !any(s.brands, p.brand)) return [];
  if (skip !== "cats" && !any(s.cats, p.category)) return [];
  if (words.length) {
    const brand = p.brand_name ?? "";
    p.tokens ??= tokens([p.name, p.category, p.brand, brand, brand.replace("&", " "), ...p.colors.map((c) => c.name)].join(" "));
    if (!words.every((w) => p.tokens.some((t) => t.startsWith(w)))) return [];
  }
  return p.colors.filter((c) =>
    c.in_stock &&
    (skip === "colors" || any(s.colors, c.group)) &&
    (s.min == null || c.price >= s.min * 100) &&
    (s.max == null || c.price <= s.max * 100) &&
    (!s.sale || c.old_price) &&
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

// Aynı gün gelenler tek markayla başlamasın: her markadan sırayla bir ürün.
function newest(items) {
  const turn = {};
  const keyed = items.map((r, i) => {
    const k = `${r.product.first_seen}|${r.product.brand}`;
    return { r, i, turn: (turn[k] = (turn[k] ?? 0) + 1) };
  });
  keyed.sort((a, b) =>
    b.r.product.first_seen.localeCompare(a.r.product.first_seen) || a.turn - b.turn || a.i - b.i);
  return keyed.map((k) => k.r);
}

export function apply(products, s) {
  const words = tokens(s.q);
  let items = [];
  const hiddenNoSize = {};
  for (const product of products) {
    const colors = matches(product, s, words);
    if (colors.length) {
      const rows = colors.map((color) => ({ product, color }));
      items.push(SORTS[s.sort] ? rows.sort(SORTS[s.sort])[0] : rows[0]);
    }
    else if (s.sizes.length && matches(product, s, words, "sizes").some((c) => !c.sizes.length))
      hiddenNoSize[product.brand] = (hiddenNoSize[product.brand] ?? 0) + 1;
  }
  items = SORTS[s.sort] ? items.sort(SORTS[s.sort]) : newest(items);
  const count = (key, valuesOf) => tally(products, s, words, key, valuesOf);
  return {
    items,
    hiddenNoSize,
    counts: {
      brands: count("brands", (p) => [p.brand]),
      cats: count("cats", (p) => [p.category]),
      colors: count("colors", (p, cs) => cs.map((c) => c.group)),
      sizes: count("sizes", (p, cs) => cs.flatMap((c) => c.sizes.filter((z) => z.stock).map((z) => z.norm))),
    },
  };
}

const LISTS = { marka: "brands", kategori: "cats", beden: "sizes", renk: "colors" };

export function toQuery(s) {
  const q = new URLSearchParams();
  for (const [param, key] of Object.entries(LISTS)) for (const v of s[key]) q.append(param, v);
  if (s.min != null) q.set("enaz", s.min);
  if (s.max != null) q.set("encok", s.max);
  if (s.sale) q.set("indirim", "1");
  if (s.nosize) q.set("bedensiz", "1");
  if (s.q) q.set("ara", s.q);
  if (s.sort !== EMPTY.sort) q.set("sirala", s.sort);
  return q.size ? `?${q}` : "";
}

export function fromQuery(search, known) {
  const q = new URLSearchParams(search);
  const number = (name) => (/^\d+$/.test(q.get(name) ?? "") ? Number(q.get(name)) : null);
  const s = { ...EMPTY };
  for (const [param, key] of Object.entries(LISTS))
    s[key] = q.getAll(param).filter((v) => !known[key] || known[key].includes(v));
  return {
    ...s,
    min: number("enaz"),
    max: number("encok"),
    sale: q.get("indirim") === "1",
    nosize: q.get("bedensiz") === "1",
    q: q.get("ara") ?? "",
    sort: Object.hasOwn(SORTS, q.get("sirala") ?? "") ? q.get("sirala") : EMPTY.sort,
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
  key === "price" ? { ...s, min: null, max: null } : { ...s, [key]: EMPTY[key] };

// Kategori değişince beden seçimi, yeni kategoride de varsa kalır.
export function withCats(products, s, cats) {
  const next = { ...s, cats };
  const { sizes } = apply(products, next).counts;
  return { ...next, sizes: s.sizes.filter((z) => sizes[z]) };
}

export function suggest(products, s) {
  let best = null;
  for (const key of ["brands", "cats", "sizes", "colors", "price", "sale", "q"]) {
    const count = apply(products, without(s, key)).items.length;
    if (count > (best?.count ?? 0)) best = { key, count };
  }
  return best;
}
