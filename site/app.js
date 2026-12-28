import { BODY, EMPTY, OFFS, WHO, apply, choose, defaultSort, fromQuery, gap, isDress, mix, moveTo, offers, outfit, percent, pieces, select, shopOf, sizeGroups, suggest, toQuery, toggleView, withCats, withView, without } from "./catalog.js";

const STEP = 60;
const SHELF = 16;
const SWATCH = {
  "Siyah": "#15171c", "Beyaz": "#ffffff", "Gri": "#9aa0a8", "Bej": "#d9c7a7", "Kahverengi": "#6d4a33",
  "Lacivert": "#1d2b4f", "Mavi": "#4a7ab8", "Yeşil": "#3f7d53", "Haki": "#6f7048", "Kırmızı": "#c5282f",
  "Bordo": "#6e1f2f", "Pembe": "#e8a3b6", "Mor": "#7a5a9c", "Sarı": "#efc83c", "Turuncu": "#e2792f",
};
const $ = (id) => document.getElementById(id);
const number = new Intl.NumberFormat("tr-TR");
const money = (kurus) => `${(kurus / 100).toLocaleString("tr-TR", { minimumFractionDigits: kurus % 100 ? 2 : 0 })} TL`;
const whole = (kurus) => money(Math.round(kurus / 100) * 100);
const day = (date) => new Date(date).toLocaleDateString("tr-TR", { day: "numeric", month: "long", timeZone: "Europe/Istanbul" });

const blank = () => ({ ...EMPTY, who: state.who });
const stocked = (c) => c.sizes.filter((z) => z.stock).map((z) => z.name).join("  ");
let products = [], brands = [], tree = BODY, known = {}, state = EMPTY, results = [], shown = 0;
let waiting = null, turn = 0, failed = false; // verisi inmekte olan görünüm, geçiş sırası, son yükleme hatası

function h(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else if (v === true) node.setAttribute(k, "");
    else if (v !== false && v != null) node.setAttribute(k, v);
  }
  node.append(...children.filter((c) => c != null && c !== false));
  return node;
}

const toggle = (list, value) => (list.includes(value) ? list.filter((v) => v !== value) : [...list, value]);
const same = (a, b) => a.length === b.length && a.every((v) => b.includes(v));
const shoes = () => state.who === "ayakkabi";
const brandName = (id) => brands.find((b) => b.id === id)?.name ?? id;

// push: geri tuşu bu adıma döner. Yazarken adım biriktirmemek için replace.
function change(next, push = true) {
  // Öteki bölümün verisi inerken yapılan seçim kaybolmasın, beklenen görünüme eklenir
  if (waiting) {
    waiting = { ...waiting, ...Object.fromEntries(Object.entries(next).filter(([key, value]) => value !== state[key])) };
    renderNav(waiting);
    return;
  }
  state = next;
  history[push ? "pushState" : "replaceState"](null, "", toQuery(state) || location.pathname);
  render();
  if (scrollY > 0 && push) scrollTo({ top: 0 });
}

const pick = (key, pressed, label, count, onclick, ...extra) =>
  h("button", { type: "button", "data-key": key, "aria-pressed": String(pressed), onclick }, ...extra,
    h("span", {}, label), count != null && h("small", {}, number.format(count)));

function renderBody(counts) {
  $("body").replaceChildren(h("ul", {}, ...Object.entries(tree).map(([zone, cats]) => {
    const all = cats.filter((c) => known.cats.includes(c));
    const whole = all.length > 0 && same(all, state.cats);
    const open = all.some((c) => state.cats.includes(c));
    return h("li", { class: open && "open" },
      h("button", { type: "button", class: "zone", "data-key": `zone:${zone}`, "aria-pressed": String(whole), "aria-expanded": String(open),
        onpointerenter: () => light(zone), onpointerleave: () => light(null), onfocus: () => light(zone), onblur: () => light(null),
        // Ayakkabıda marka adı her zaman o markanın hepsini açar, Yeni bölümü arkada açık kalmaz
        onclick: () => change(withCats(products, shoes() && state.view ? withView(state, "") : state, whole && !(shoes() && state.view) ? [] : all)) }, zone),
      open && h("ul", {}, ...all.map((c) => h("li", {},
        pick(`cat:${c}`, !whole && state.cats.includes(c), c, counts[c] ?? 0,
          () => change(withCats(products, state, whole && all.length > 1 ? [c] : toggle(state.cats, c))))))));
  })));
}

function renderFilters(counts) {
  $("brands").replaceChildren(...brands.filter((b) => counts.brands[b.id] || state.brands.includes(b.id)).map((b) =>
    pick(`brand:${b.id}`, state.brands.includes(b.id), b.name, counts.brands[b.id] ?? 0,
      () => change({ ...state, brands: toggle(state.brands, b.id) }))));

  // Seçili beden sayımdan düşse de listede kalır, yoksa kaldırılamaz.
  const sizes = { ...Object.fromEntries(state.sizes.map((s) => [s, 0])), ...counts.sizes };
  $("sizes").querySelector(".options").replaceChildren(...sizeGroups(sizes).map(([group, list]) => {
    const buttons = h("div", { class: "grid" }, ...list.map((s) => h("button", {
      type: "button", "data-key": `size:${s}`, "aria-pressed": String(state.sizes.includes(s)),
      "aria-label": `${s}, ${sizes[s]} ürün`, onclick: () => change({ ...state, sizes: toggle(state.sizes, s) }),
    }, s.replace(" numara", ""))));
    const picked = list.some((s) => state.sizes.includes(s));
    return h("details", { open: picked || openGroups.has(group), ontoggle: (e) => openGroups[e.target.open ? "add" : "delete"](group) },
      h("summary", { "data-key": `group:${group}` }, group), buttons);
  }));

  $("sizes").hidden = shoes() || !Object.keys(sizes).length;
  renderNumbers(shoes() ? sizes : {});

  const groups = known.colors.filter((c) => counts.colors[c] || state.colors.includes(c));
  $("colors").hidden = !groups.length;
  $("colors").querySelector(".options").replaceChildren(...groups.map((c) => {
    const dot = h("i", { class: SWATCH[c] ? "dot" : c === "Çok renkli" ? "dot many" : "dot none" });
    if (SWATCH[c]) dot.style.background = SWATCH[c];
    return pick(`color:${c}`, state.colors.includes(c), c, counts.colors[c] ?? 0,
      () => change({ ...state, colors: toggle(state.colors, c) }), dot);
  }));

  for (const key of ["min", "max"]) if (document.activeElement !== $(key)) $(key).value = state[key] ?? "";
  $("reset").hidden = !count();
  $("only-sale").hidden = shoes() || state.view === "indirim";
  $("sale").checked = state.sale;
  $("sort").value = state.sort;
  if (document.activeElement !== $("q")) $("q").value = state.q;
}
const openGroups = new Set(["Harf"]);

// Ayakkabı bölümünde numaralar panelde değil sayfada durur
function renderNumbers(sizes) {
  $("fit").hidden = !shoes();
  $("numbers").replaceChildren(...Object.keys(sizes).sort((a, b) => parseFloat(a) - parseFloat(b)).map((s) => {
    const name = s.replace(" numara", "");
    return h("button", { type: "button", class: name.includes(".") && "half", "data-key": `size:${s}`, "aria-pressed": String(state.sizes.includes(s)),
      "aria-label": `${name} numara, ${sizes[s]} ayakkabı`, onclick: () => change({ ...state, sizes: toggle(state.sizes, s) }) }, name.replace(".", ","));
  }));
}

// Paneldeki seçimlerin sayısı
const count = () => (shoes() ? 0 : state.sizes.length) + state.colors.length + (state.min != null || state.max != null ? 1 : 0) + (state.sale ? 1 : 0);

const LABEL = { brands: "Marka", cats: "Kategori", sizes: "Beden", colors: "Renk", price: "Fiyat", sale: "İndirim", multi: "Birden çok mağazada", off: "İndirim oranı", q: "Arama", view: "Bölüm" };

function renderChosen() {
  const chip = (label, next) => h("button", { type: "button", "data-key": `chip:${label}`, "aria-label": `${label}, kaldır`, onclick: () => change(next) },
    label, h("span", { "aria-hidden": "true" }, "×"));
  const range = state.min != null && state.max != null ? `${number.format(state.min)} – ${number.format(state.max)} TL`
    : state.min != null ? `En az ${number.format(state.min)} TL`
    : state.max != null ? `En çok ${number.format(state.max)} TL` : null;
  const chips = [
    ...state.sizes.map((s) => chip(shoes() ? s : `Beden ${s}`, { ...state, sizes: toggle(state.sizes, s) })),
    ...state.colors.map((c) => chip(c, { ...state, colors: toggle(state.colors, c) })),
    range && chip(range, without(state, "price")),
    state.sale && chip("İndirimdekiler", without(state, "sale")),
    state.q.trim() && chip(`“${state.q.trim()}”`, without(state, "q")),
  ].filter(Boolean);
  const any = chips.length || state.multi || state.off != null || state.brands.length || state.cats.length;
  $("chosen").replaceChildren(...chips,
    ...(any ? [h("button", { type: "button", class: "clear", "data-key": "clear", onclick: () => change({ ...blank(), view: state.view, sort: state.sort }) }, "Hepsini temizle")] : []));
  const n = count();
  $("open").textContent = n ? `Filtrele (${n})` : "Filtrele";
}

function renderNotes(hidden) {
  const late = Object.groupBy(brands.filter((b) => b.stale), (b) => b.updated ?? "");
  const notes = Object.entries(late).map(([date, list]) => {
    const names = new Intl.ListFormat("tr").format(list.map((b) => b.name));
    return h("p", {}, date ? `${names} bugün alınamadı. Gördüklerin ${day(date)} tarihli.` : `${names} henüz alınamadı.`);
  });
  const total = Object.values(hidden).reduce((a, b) => a + b, 0);
  if (total || state.nosize) {
    const who = Object.entries(hidden).sort((a, b) => b[1] - a[1]).map(([b, n]) => `${brandName(b)} ${number.format(n)}`).join(", ");
    notes.push(h("p", {},
      state.nosize ? `${shoes() ? "Numara" : "Beden"} bilgisi olmayan ürünler de listede. ` : `${number.format(total)} üründe ${shoes() ? "numara" : "beden"} bilgisi yok, gizlendi (${who}). `,
      h("button", { type: "button", "data-key": "nosize", onclick: () => change({ ...state, nosize: !state.nosize }) }, state.nosize ? "Gizle" : "Yine de göster")));
  }
  if (!results.length) {
    const s = suggest(products, state);
    notes.push(h("p", { class: "empty" }, "Bu seçimlere uyan ürün yok. ", s
      ? h("button", { type: "button", "data-key": "suggest", onclick: () => change(without(state, s.key)) }, `${LABEL[s.key]} seçimini kaldır, ${number.format(s.count)} ürün gör`)
      : h("button", { type: "button", "data-key": "suggest", onclick: () => change(blank()) }, "Hepsini temizle")));
  }
  const q = state.q.trim();
  if (q && !shoes()) notes.push(h("p", {}, h("a", { href: toQuery({ ...EMPTY, who: "ayakkabi", q }), "data-go": true }, `Ayakkabı bölümünde de “${q}” ara`)));
  $("notes").replaceChildren(...notes);
}

const HEAD = {
  "": ["Bütün ürünler", ""],
  yeni: ["Yeni gelenler", "Markaların yeni diye sunduğu ve listeye yeni eklenen ürünler."],
  indirim: ["İndirim", "En çok ucuzlayan en üstte."],
  fark: ["En büyük fiyat farkları", ""],
};
const SORTS = { yeni: "Yeni gelenler", artan: "Artan fiyat", azalan: "Azalan fiyat", indirim: "İndirim oranı", fark: "Fiyat farkı" };

// Listenin adı: seçilen kategori, bölge ya da mağaza. Hiçbiri yoksa bölümün adı.
function heading() {
  const zone = Object.entries(tree).find(([, cats]) => state.cats.length > 1 && state.cats.every((c) => cats.includes(c)));
  if (state.cats.length === 1) return state.cats[0];
  if (zone) return zone[0];
  if (state.brands.length === 1) return brandName(state.brands[0]);
  if (state.q.trim()) return `“${state.q.trim()}”`;
  if (state.multi) return "Fiyatını karşılaştır";
  return HEAD[state.view][0];
}

// Üst menü. Öteki bölümün verisi inerken de hemen seçilen yeri gösterir.
function renderNav(s) {
  const mark = (a, on, value) => (on ? a.setAttribute("aria-current", value) : a.removeAttribute("aria-current"));
  const front = { ...EMPTY, who: s.who };
  for (const a of $("views").children) {
    mark(a, a.dataset.view === s.view, "true");
    a.href = toQuery(toggleView({ ...front, view: s.view }, a.dataset.view)) || "./"; // açık olana basınca kapanır
  }
  for (const a of $("who").children) mark(a, a.dataset.who === s.who, "page");
  document.querySelector("[data-home]").href = toQuery(front) || "./";
  document.body.dataset.who = s.who;
}

function renderHead(counts, multi, total) {
  renderNav(state);
  const title = heading();
  const section = WHO[state.who];
  document.title = title === HEAD[""][0] ? `${section}, Baştan ayağa` : `${title}, ${section}, Baştan ayağa`;
  document.body.dataset.view = state.view;
  $("title").replaceChildren(title, " ", h("small", { role: "status" }, h("span", { class: "sr" }, "Ürün sayısı "), number.format(total)));
  // Yeni ya da İndirim içinde kategori seçiliyken listenin eksik olduğu ve hepsinin nerede olduğu yazar
  const inside = state.view && title !== HEAD[state.view][0];
  $("lead").replaceChildren(...(inside
    ? [state.view === "yeni" ? "Yalnızca yeni gelenler. " : "Yalnızca indirimdekiler. ",
      h("button", { type: "button", "data-key": "all", onclick: () => change(withView(state, "")) }, `${number.format(select(products, withView(state, "")).items.length)} ürünün hepsini göster`)]
    : [HEAD[state.view][1]]));
  $("offs").replaceChildren(...(state.view === "indirim" ? OFFS.map((n) =>
    pick(`off:${n}`, state.off === n, `%${n} ve üstü`, counts[n] ?? 0, () => change({ ...state, off: state.off === n ? null : n })))
    : shoes() && (multi || state.multi) ? [pick("multi", state.multi, "Birden çok mağazada", multi, () => change({ ...state, multi: !state.multi, sort: state.multi && state.sort === "fark" ? defaultSort(state.view) : state.sort }))] : []));
}

// Ana sayfadaki kombin. Her parça kendi başına değiştirilebilir.
let pool, worn;
const ICON = "M16.5 6.5A7 7 0 1 0 17 12M17 3v4h-4";
function icon(d) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 20 20");
  svg.setAttribute("aria-hidden", "true");
  svg.append(document.createElementNS(svg.namespaceURI, "path"));
  svg.firstChild.setAttribute("d", d);
  return svg;
}

function piece(zone) {
  const { product: p, color: c } = worn[zone];
  const url = c.url || p.url;
  return h("figure", { class: isDress(worn[zone]) ? "piece long" : "piece", "data-zone": zone, "data-from": p.brand },
    h("a", { href: url.startsWith("https://") ? url : null, target: "_blank", rel: "noopener", "aria-label": `${p.name}, ${p.brand_name}, ${money(c.price)}` },
      h("img", { alt: "", src: c.image, width: 2, height: 3, decoding: "async", fetchpriority: "high" })),
    h("figcaption", {}, h("strong", {}, money(c.price)), h("span", {}, p.brand_name),
      h("button", { type: "button", "aria-label": `${zone}: başka parça seç`, title: "Başka parça", onclick: () => swap(zone) }, icon(ICON))));
}

function renderSum() {
  const total = Object.values(worn).reduce((sum, r) => sum + (r?.color.price ?? 0), 0);
  $("sum").replaceChildren("Baştan ayağa ", h("span", {}, whole(total)));
}

function swap(zone) {
  worn[zone] = choose(pool, worn, zone);
  const old = $("pieces").querySelector(`[data-zone="${zone}"]`);
  const next = piece(zone);
  old.replaceWith(next);
  next.querySelector("button").focus({ preventScroll: true });
  renderSum();
}

function dress() {
  pool ??= pieces(products, state.who);
  const next = outfit(pool);
  if (!Object.values(next).every(Boolean)) return false;
  worn = next;
  $("pieces").replaceChildren(...Object.keys(worn).map(piece));
  renderSum();
  return true;
}

const light = (zone) => {
  const shown = zone === "Alt" && isDress(worn?.["Üst"]) ? "Üst" : zone;
  for (const f of $("pieces").children) f.classList.toggle("dim", zone != null && f.dataset.zone !== shown);
};

function renderHome() {
  const home = toQuery({ ...state, sort: defaultSort(state.view) }) === toQuery(blank());
  document.body.classList.toggle("home", home);
  $("outfit").hidden = shoes() || !home || !(worn || dress());
  $("same").hidden = !shoes() || !home || !($("same").hasChildNodes() || compare());
  renderShelves(home);
}

// Ana sayfanın rafları. Bir filtre seçilince yerlerini sonuçlara bırakır.
let shelves;
function renderShelves(home) {
  $("shelves").hidden = !home;
  if (!home || shelves) return;
  shelves = (shoes() ? ["fark", "yeni"] : ["yeni", "indirim"]).map((view) => {
    const to = view === "fark" ? { ...blank(), multi: true, sort: "fark" } : withView(blank(), view);
    const { items } = select(products, to);
    if (!items.length) return null;
    const row = h("ul", { class: "row", tabindex: "0", "aria-label": HEAD[view][0] }, ...(view === "fark" ? items : mix(items)).slice(0, SHELF).map((r) => card(r, STEP)));
    const go = (way) => () => row.scrollBy({ left: way * row.clientWidth * 0.8, behavior: calm.matches ? "auto" : "smooth" });
    const back = h("button", { type: "button", class: "step back", "aria-label": "Geri kaydır", onclick: go(-1) });
    const next = h("button", { type: "button", class: "step", "aria-label": "İleri kaydır", onclick: go(1) });
    const ends = () => {
      back.disabled = row.scrollLeft < 2;
      next.disabled = row.scrollLeft + row.clientWidth > row.scrollWidth - 2;
    };
    row.addEventListener("scroll", ends, { passive: true });
    new ResizeObserver(ends).observe(row);
    return h("section", { class: `shelf ${view}` },
      h("div", { class: "shelf-head" }, h("h2", {}, HEAD[view][0]),
        h("a", { href: toQuery(to), "data-go": true }, `${number.format(items.length)} ürünün hepsi`), back, next), row);
  }).filter(Boolean);
  $("shelves").replaceChildren(...shelves);
}
const calm = matchMedia("(prefers-reduced-motion: reduce)");

// Lod Blan fotoğraflarında logo var, varsa temiz zeminli mağazanınki gösterilir
const CLEAN = ["lntstep", "sneakerlife"];
const portrait = (list, first) => list.find((c) => CLEAN.includes(c.shop)) ?? first;
const fits = (c) => !state.sizes.length || c.sizes.some((z) => z.stock && state.sizes.includes(z.norm));
const bare = (norm) => norm.replace(" numara", "").replace(".", ",");
const secure = (url) => (url.startsWith("https://") ? url : null);

// Mağazaların fiyatları, ucuzdan pahalıya. Her satır o mağazadaki ayakkabıya gider.
function ladder(list, img, main) {
  const best = list.find(fits) ?? list[0];
  const peek = (c) => () => { img.src = secure(c.image) ?? main; };
  return h("ul", { class: "ladder", onpointerleave: peek({ image: main }) }, ...list.map((c) => h("li", {},
    h("a", { href: secure(c.url), target: "_blank", rel: "noopener", class: c === best ? "best" : !fits(c) && c.sizes.length ? "out" : null,
      onpointerenter: (e) => e.pointerType === "mouse" && peek(c)(), onfocus: peek(c), onblur: peek({ image: main }) },
      h("span", { class: "shop" }, brandName(c.shop)), h("strong", {}, money(c.price)), h("span", { class: "fits" }, ...numbers(c))))));
}

function numbers(c) {
  if (!c.sizes.length) return ["Numaraları mağazada yazıyor"];
  if (!fits(c)) return [`${state.sizes.map(bare).join(", ")} yok`];
  return c.sizes.filter((z) => z.stock).flatMap((z) => [h(state.sizes.includes(z.norm) ? "b" : "span", {}, bare(z.norm)), " "]);
}

const difference = (p, count) => [h("strong", {}, gap(p) ? `${whole(gap(p))} fark` : "Aynı fiyat"), h("span", {}, `${count} mağazada`)];

function pairCard(p, first, list, index) {
  const main = secure(portrait(list, first).image) ?? "";
  const img = h("img", { alt: "", src: main, width: 1, height: 1, decoding: "async", loading: index < 6 ? null : "lazy" });
  return h("li", { class: "pair" }, h("div", { class: "inside" },
    h("a", { href: secure(first.url), target: "_blank", rel: "noopener" }, h("div", { class: "photo" }, img, p.new && h("span", { class: "fresh" }, "Yeni")), h("h3", {}, p.name)),
    h("p", { class: "gap" }, ...difference(p, list.length)),
    ladder(list, img, main)));
}

function card({ product: p, color: first }, index) {
  const list = offers(p);
  if (list.length > 1) return pairCard(p, first, list, index);
  const img = h("img", { alt: "", width: 2, height: 3, decoding: "async", loading: index < 6 ? null : "lazy", fetchpriority: index === 0 ? "high" : null,
    onerror: () => { img.hidden = true; }, onload: () => { img.hidden = false; } });
  const tag = h("span", { class: "tag" });
  const price = h("p", { class: "price" }), sizes = h("p", { class: "fits" }), shop = h("p", { class: "brand" });
  const show = (c) => {
    const url = c.url || p.url;
    if (url.startsWith("https://")) link.href = url;
    if (c.image.startsWith("https://")) img.src = c.image; else img.hidden = true;
    price.replaceChildren(...(c.old_price
      ? [h("strong", {}, money(c.price)), " ", h("s", {}, money(c.old_price))]
      : [h("strong", {}, money(c.price))]));
    tag.hidden = !percent(c);
    tag.replaceChildren(h("span", { class: "sr" }, "İndirim "), `%${percent(c)}`);
    price.append(" ", tag);
    if (c.shop) sizes.replaceChildren(...numbers(c)); else sizes.textContent = stocked(c);
    shop.textContent = brandName(shopOf(p, c));
  };
  const colors = p.colors.filter((c) => c.in_stock);
  const dots = colors.length > 1 && h("div", { class: "dots", role: "group", "aria-label": "Renkler" }, ...colors.map((c) => {
    const dot = h("button", { type: "button", title: c.name, "aria-label": c.name, "aria-pressed": String(c === first), onclick: () => {
      for (const d of dots.children) d.setAttribute("aria-pressed", String(d === dot));
      show(c);
    } }, h("i", { class: SWATCH[c.group] ? "dot" : c.group === "Çok renkli" ? "dot many" : "dot none" }));
    if (SWATCH[c.group]) dot.firstChild.style.background = SWATCH[c.group];
    return dot;
  }));
  const link = h("a", { target: "_blank", rel: "noopener" }, h("div", { class: "photo" }, img, p.new && h("span", { class: "fresh" }, "Yeni")), price, h("h3", {}, p.name));
  show(first);
  return h("li", {}, link, shop, dots, sizes);
}

// Ayakkabı bölümünün açılışı: tek ayakkabı, onu satan mağazalar
let compared;
function compare() {
  const good = products.filter((p) => p !== compared && gap(p) > 0 && offers(p).length > 2 && offers(p).some((c) => CLEAN.includes(c.shop)));
  const p = good[Math.floor(Math.random() * good.length)];
  if (!p) return false;
  compared = p;
  const list = offers(p), main = secure(portrait(list, list[0]).image) ?? "";
  const img = h("img", { alt: "", src: main, width: 1, height: 1, decoding: "async", fetchpriority: "high" });
  $("same").replaceChildren(h("h1", { id: "same-title" }, "Aynı ayakkabı ", h("span", {}, `${whole(gap(p))} fark`)),
    h("div", { class: "stand" }, img),
    h("div", { class: "say" },
      h("p", {}, p.name), ladder(list, img, main),
      h("button", { type: "button", "data-key": "again", onclick: () => { compare(); $("same").querySelector("button").focus({ preventScroll: true }); } }, "Başka ayakkabı göster")));
  return true;
}

function more() {
  const next = results.slice(shown, shown + STEP);
  $("list").append(...next.map((r, i) => card(r, shown + i)));
  shown += next.length;
  $("more").hidden = shown >= results.length;
}

function render() {
  failed = false;
  const focus = document.activeElement?.dataset?.key;
  const { items, counts, hiddenNoSize } = apply(products, state);
  results = items;
  shown = 0;
  renderHead(counts.off, counts.multi, items.length);
  renderHome();
  renderBody(counts.cats);
  renderFilters(counts);
  renderChosen();
  renderNotes(hiddenNoSize);
  $("close").textContent = `${number.format(items.length)} ürünü göster`;
  $("list").replaceChildren();
  more();
  if (focus) document.querySelector(`[data-key="${CSS.escape(focus)}"]`)?.focus({ preventScroll: true });
}

function wire() {
  let timer;
  const later = (fn) => { clearTimeout(timer); timer = setTimeout(fn, 200); };
  $("q").addEventListener("input", () => later(() => change({ ...state, q: $("q").value }, false)));
  for (const key of ["min", "max"]) $(key).addEventListener("input", () => later(() => {
    const digits = $(key).value.replace(/\D/g, "");
    change({ ...state, [key]: digits ? Number(digits) : null }, false);
  }));
  $("filters").addEventListener("submit", (e) => e.preventDefault());
  $("sale").addEventListener("change", () => change({ ...state, sale: $("sale").checked }));
  $("sort").addEventListener("change", () => change({ ...state, sort: $("sort").value }));
  $("more").addEventListener("click", more);
  new IntersectionObserver(([e]) => { if (e.isIntersecting && !$("more").hidden) more(); }, { rootMargin: "1200px" }).observe($("more"));

  document.addEventListener("click", (e) => {
    const link = e.target.closest("a[data-view], a[data-go]");
    if (!link || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return; // yeni sekmede açma çalışsın
    e.preventDefault();
    clearTimeout(timer);
    if ("go" in link.dataset) return go(fromQuery(link.search, {}));
    if (waiting && !("home" in link.dataset)) renderNav(waiting = toggleView({ ...waiting, q: $("q").value }, link.dataset.view));
    else change("home" in link.dataset ? blank() : toggleView({ ...state, q: $("q").value }, link.dataset.view));
    scrollTo({ top: 0 });
  });

  // Parmak ya da fare bölüm adına değer değmez veri inmeye başlar, basınca bekleme kısalır
  $("who").addEventListener("pointerover", (e) => { const link = e.target.closest("a"); if (link) load(link.dataset.who).catch(() => {}); });
  $("who").addEventListener("click", (e) => {
    const link = e.target.closest("a");
    if (!link || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    clearTimeout(timer);
    if (failed || link.dataset.who !== (waiting ?? state).who) go(moveTo({ ...state, q: $("q").value }, link.dataset.who));
  });

  const sheet = $("sheet");
  $("shuffle").addEventListener("click", dress);
  $("reset").addEventListener("click", () => change({ ...state, colors: [], min: null, max: null, sale: false, ...(!shoes() && { sizes: [], nosize: false }) }));
  $("open").addEventListener("click", () => sheet.showModal());
  $("close").addEventListener("click", () => sheet.close());
  if (!("closedBy" in HTMLDialogElement.prototype)) sheet.addEventListener("click", (e) => {
    const r = sheet.getBoundingClientRect();
    if (e.target === sheet && (e.clientY < r.top || e.clientY > r.bottom || e.clientX < r.left || e.clientX > r.right)) sheet.close();
  });
  addEventListener("popstate", () => {
    clearTimeout(timer);
    if (document.activeElement?.matches("input")) document.activeElement.blur(); // yazılan eski metin kutuda kalmasın
    go(fromQuery(location.search, {}), false);
  });
}

// Bölümün verisi ilk açılışında bir kez indirilir.
const files = {};
function load(who) {
  return files[who] ??= fetch(`data/${who}.json`).then((reply) => {
    if (!reply.ok) throw new Error(`HTTP ${reply.status}`);
    return reply.json();
  }).catch((error) => { delete files[who]; throw error; });
}

function use(data) {
  products = data.products;
  brands = data.brands;
  tree = data.zones ?? BODY;
  const makers = Object.entries(data.zones ?? {});
  for (const p of products) {
    p.brand_name = [...new Set(p.colors.map((c) => brandName(shopOf(p, c))))].join(" "); // aramada bütün mağazalar bulunur
    p.maker = makers.find(([, models]) => models.includes(p.category))?.[0];
  }
  known = {
    brands: brands.map((b) => b.id),
    cats: Object.values(tree).flat().filter((c) => products.some((p) => p.category === c)),
    colors: [...Object.keys(SWATCH), "Çok renkli", "Belirtilmemiş"],
  };
  pool = worn = shelves = null;
  $("same").replaceChildren();
  $("sort").replaceChildren(...Object.entries(SORTS).filter(([key]) => key !== (data.zones ? "indirim" : "fark")).map(([value, label]) => h("option", { value }, label)));
  const when = new Date(data.generated);
  $("updated").textContent = `${day(when)} ${when.toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit", timeZone: "Europe/Istanbul" })} güncellendi`;
}

function fail(error) {
  console.error(error);
  failed = true;
  results = [];
  $("more").hidden = true;
  $("title").textContent = "Ürün listesi yüklenemedi";
  $("list").replaceChildren();
  $("notes").replaceChildren(h("p", {}, "Bağlantını kontrol edip sayfayı yenile."));
}

// Bölüm adına basılınca eski ürünler hemen kalkar. Ağır iş, tarayıcı bunu ekrana çizdikten sonra başlar.
function showLoading() {
  renderNav(waiting);
  $("title").textContent = `${WHO[waiting.who]} yükleniyor`;
  $("list").replaceChildren(...Array.from({ length: 6 }, () => h("li", { class: "ghost", "aria-hidden": "true" })));
  scrollTo({ top: 0, behavior: "instant" });
  return new Promise((done) => { requestAnimationFrame(() => setTimeout(done)); setTimeout(done, 100); }); // arka plandaki sekmede kare çizilmez
}

// Bölüm değiştirebilen geçiş. Öteki bölümde olmayan marka ve kategoriler düşer, gerisi kalır.
async function go(next, push = true) {
  const mine = ++turn;
  waiting = next.who === state.who ? null : next;
  document.body.classList.toggle("loading", waiting != null);
  if (waiting) {
    const carried = next.q;
    let data, error;
    if (push) await showLoading();
    try { data = await load(next.who); } catch (e) { error = e; }
    if (mine !== turn) return; // beklerken başka yere geçildi
    next = waiting;
    waiting = null;
    document.body.classList.remove("loading");
    if (error) return fail(error);
    use(data);
    // Eski bölümden gelen arama burada hiçbir şey bulmuyorsa boş sayfa açmasın
    if (push && next.q && next.q === carried && !select(products, { ...EMPTY, who: next.who, q: next.q }).items.length) next = { ...next, q: "" };
  }
  state = fromQuery(toQuery(next), known);
  if (push) history.pushState(null, "", toQuery(state) || location.pathname);
  render();
  if (push) scrollTo({ top: 0 });
}

try {
  state = fromQuery(location.search, {});
  use(await load(state.who));
  state = fromQuery(location.search, known);
  document.body.classList.remove("wait");
  wire();
  render();
} catch (error) {
  fail(error);
}
