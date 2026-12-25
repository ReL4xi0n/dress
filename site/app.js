import { BODY, EMPTY, OFFS, PIECES, apply, choose, defaultSort, fromQuery, isDress, mix, outfit, percent, pieces, shopOf, sizeGroups, suggest, toQuery, withCats, withView, without } from "./catalog.js";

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
const day = (date) => new Date(date).toLocaleDateString("tr-TR", { day: "numeric", month: "long", timeZone: "Europe/Istanbul" });

const blank = () => ({ ...EMPTY, who: state.who });
const stocked = (c) => c.sizes.filter((z) => z.stock).map((z) => z.name).join("  ");
let products = [], brands = [], known = {}, state = EMPTY, results = [], shown = 0;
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
const brandName = (id) => brands.find((b) => b.id === id)?.name ?? id;

// push: geri tuşu bu adıma döner. Yazarken adım biriktirmemek için replace.
function change(next, push = true) {
  // Öteki bölümün verisi inerken yapılan seçim kaybolmasın, beklenen görünüme eklenir
  if (waiting) {
    waiting = { ...waiting, ...Object.fromEntries(Object.entries(next).filter(([key, value]) => value !== state[key])) };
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
  $("body").replaceChildren(h("ul", {}, ...Object.entries(BODY).map(([zone, cats]) => {
    const all = cats.filter((c) => known.cats.includes(c));
    const whole = all.length > 0 && same(all, state.cats);
    const open = all.some((c) => state.cats.includes(c));
    return h("li", { class: open && "open" },
      h("button", { type: "button", class: "zone", "data-key": `zone:${zone}`, "aria-pressed": String(whole), "aria-expanded": String(open),
        onpointerenter: () => light(zone), onpointerleave: () => light(null), onfocus: () => light(zone), onblur: () => light(null),
        onclick: () => change(withCats(products, state, whole ? [] : all)) }, zone),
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

  $("sizes").hidden = !Object.keys(sizes).length;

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
  $("only-sale").hidden = state.view === "indirim";
  $("sale").checked = state.sale;
  $("sort").value = state.sort;
  if (document.activeElement !== $("q")) $("q").value = state.q;
}
const openGroups = new Set(["Harf"]);

// Paneldeki seçimlerin sayısı
const count = () => state.sizes.length + state.colors.length + (state.min != null || state.max != null ? 1 : 0) + (state.sale ? 1 : 0);

const LABEL = { brands: "Marka", cats: "Kategori", sizes: "Beden", colors: "Renk", price: "Fiyat", sale: "İndirim", off: "İndirim oranı", q: "Arama", view: "Bölüm" };

function renderChosen() {
  const chip = (label, next) => h("button", { type: "button", "data-key": `chip:${label}`, "aria-label": `${label}, kaldır`, onclick: () => change(next) },
    label, h("span", { "aria-hidden": "true" }, "×"));
  const range = state.min != null && state.max != null ? `${number.format(state.min)} – ${number.format(state.max)} TL`
    : state.min != null ? `En az ${number.format(state.min)} TL`
    : state.max != null ? `En çok ${number.format(state.max)} TL` : null;
  const chips = [
    ...state.sizes.map((s) => chip(`Beden ${s}`, { ...state, sizes: toggle(state.sizes, s) })),
    ...state.colors.map((c) => chip(c, { ...state, colors: toggle(state.colors, c) })),
    range && chip(range, without(state, "price")),
    state.sale && chip("İndirimdekiler", without(state, "sale")),
    state.q.trim() && chip(`“${state.q.trim()}”`, without(state, "q")),
  ].filter(Boolean);
  const any = chips.length || state.off != null || state.brands.length || state.cats.length;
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
      state.nosize ? "Beden bilgisi olmayan ürünler de listede. " : `${number.format(total)} üründe beden bilgisi yok, gizlendi (${who}). `,
      h("button", { type: "button", "data-key": "nosize", onclick: () => change({ ...state, nosize: !state.nosize }) }, state.nosize ? "Gizle" : "Yine de göster")));
  }
  if (!results.length) {
    const s = suggest(products, state);
    notes.push(h("p", { class: "empty" }, "Bu seçimlere uyan ürün yok. ", s
      ? h("button", { type: "button", "data-key": "suggest", onclick: () => change(without(state, s.key)) }, `${LABEL[s.key]} seçimini kaldır, ${number.format(s.count)} ürün gör`)
      : h("button", { type: "button", "data-key": "suggest", onclick: () => change(blank()) }, "Hepsini temizle")));
  }
  $("notes").replaceChildren(...notes);
}

const HEAD = {
  "": ["Bütün ürünler", ""],
  yeni: ["Yeni gelenler", "Markaların yeni diye sunduğu ve listeye yeni eklenen ürünler."],
  indirim: ["İndirim", "En çok ucuzlayan en üstte."],
};

// Listenin adı: seçilen kategori, bölge ya da mağaza. Hiçbiri yoksa bölümün adı.
function heading() {
  const zone = Object.entries(BODY).find(([, cats]) => state.cats.length > 1 && state.cats.every((c) => cats.includes(c)));
  if (state.cats.length === 1) return state.cats[0];
  if (zone) return zone[0];
  if (state.brands.length === 1) return brandName(state.brands[0]);
  if (state.q.trim()) return `“${state.q.trim()}”`;
  return HEAD[state.view][0];
}

function renderHead(counts, total) {
  const mark = (a, on) => (on ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  for (const a of $("views").children) {
    mark(a, a.dataset.view === state.view);
    a.href = toQuery(withView(blank(), a.dataset.view));
  }
  for (const a of $("who").children) mark(a, a.dataset.who === state.who);
  document.querySelector("[data-home]").href = toQuery(blank()) || "./";
  const title = heading();
  const section = state.who === "kadin" ? "Kadın" : "Erkek";
  document.title = title === HEAD[""][0] ? `${section}, Baştan ayağa` : `${title}, ${section}, Baştan ayağa`;
  document.body.dataset.view = state.view;
  document.body.dataset.who = state.who;
  $("title").replaceChildren(title, " ", h("small", { role: "status" }, h("span", { class: "sr" }, "Ürün sayısı "), number.format(total)));
  $("lead").textContent = title === HEAD[state.view][0] ? HEAD[state.view][1] : state.view ? HEAD[state.view][0] : "";
  $("offs").replaceChildren(...(state.view === "indirim" ? OFFS.map((n) =>
    pick(`off:${n}`, state.off === n, `%${n} ve üstü`, counts[n] ?? 0, () => change({ ...state, off: state.off === n ? null : n }))) : []));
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
  $("sum").replaceChildren("Baştan ayağa ", h("span", {}, money(Math.round(total / 100) * 100)));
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
  $("outfit").hidden = !home || !(worn || dress());
  renderShelves(home);
}

// Ana sayfanın rafları. Bir filtre seçilince yerlerini sonuçlara bırakır.
let shelves;
function renderShelves(home) {
  $("shelves").hidden = !home;
  if (!home || shelves) return;
  shelves = ["yeni", "indirim"].map((view) => {
    const { items } = apply(products, withView(blank(), view));
    if (!items.length) return null;
    const row = h("ul", { class: "row", tabindex: "0", "aria-label": HEAD[view][0] }, ...mix(items).slice(0, SHELF).map((r) => card(r, STEP)));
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
        h("a", { href: toQuery(withView(blank(), view)), "data-view": view }, `${number.format(items.length)} ürünün hepsi`), back, next), row);
  }).filter(Boolean);
  $("shelves").replaceChildren(...shelves);
}
const calm = matchMedia("(prefers-reduced-motion: reduce)");

function card({ product: p, color: first }, index) {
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
    sizes.textContent = stocked(c);
    shop.textContent = p.replica ? `${brandName(shopOf(p, c))}, replika` : p.brand_name;
  };
  const colors = p.colors.filter((c) => c.in_stock);
  const dots = !p.replica && colors.length > 1 && h("div", { class: "dots", role: "group", "aria-label": "Renkler" }, ...colors.map((c) => {
    const dot = h("button", { type: "button", title: c.name, "aria-label": c.name, "aria-pressed": String(c === first), onclick: () => {
      for (const d of dots.children) d.setAttribute("aria-pressed", String(d === dot));
      show(c);
    } }, h("i", { class: SWATCH[c.group] ? "dot" : c.group === "Çok renkli" ? "dot many" : "dot none" }));
    if (SWATCH[c.group]) dot.firstChild.style.background = SWATCH[c.group];
    return dot;
  }));
  const link = h("a", { target: "_blank", rel: "noopener" }, h("div", { class: "photo" }, img, p.new && h("span", { class: "fresh" }, "Yeni")), price, h("h3", {}, p.name));
  show(first);
  const compare = p.replica && colors.length > 1 && h("button", { type: "button", class: "compare", "aria-haspopup": "dialog",
    onclick: () => openOffers(p, colors) }, `${colors.length} mağazada fiyatı gör`, h("span", { class: "sr" }, `: ${p.name}`));
  return h("li", { class: p.replica && "whole" }, link, shop, compare, dots, sizes);
}

// Aynı replika ayakkabıyı satan mağazalar, ucuzdan pahalıya
function openOffers(p, offers) {
  const sorted = offers.toSorted((a, b) => a.price - b.price);
  $("offers-title").textContent = p.name;
  const gap = sorted.at(-1).price - sorted[0].price;
  $("offers-note").textContent = gap ? `Replika. En ucuzu ile en pahalısı arasında ${money(gap)} var.` : "Replika. Bütün mağazalarda aynı fiyat.";
  $("offers-list").replaceChildren(...sorted.map((c) => h("li", {},
    h("a", { href: c.url.startsWith("https://") ? c.url : null, target: "_blank", rel: "noopener" },
      h("img", { alt: "", src: c.image.startsWith("https://") ? c.image : null, width: 1, height: 1, loading: "lazy", decoding: "async" }),
      h("span", { class: "shop" }, brandName(c.shop)), h("strong", {}, money(c.price)),
      h("span", { class: "fits" }, stocked(c) || "Numaraları mağazada yazıyor")))));
  $("offers").showModal();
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
  renderHead(counts.off, items.length);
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
    const link = e.target.closest("a[data-view]");
    if (!link || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return; // yeni sekmede açma çalışsın
    e.preventDefault();
    clearTimeout(timer);
    change("home" in link.dataset ? blank() : withView({ ...state, q: $("q").value }, link.dataset.view));
    scrollTo({ top: 0 });
  });

  $("who").addEventListener("click", (e) => {
    const link = e.target.closest("a");
    if (!link || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    clearTimeout(timer);
    if (failed || link.dataset.who !== (waiting ?? state).who) go({ ...state, q: $("q").value, who: link.dataset.who });
  });

  const sheet = $("sheet");
  $("shuffle").addEventListener("click", dress);
  $("reset").addEventListener("click", () => change({ ...state, sizes: [], colors: [], min: null, max: null, sale: false, nosize: false }));
  $("open").addEventListener("click", () => sheet.showModal());
  $("close").addEventListener("click", () => sheet.close());
  $("offers-close").addEventListener("click", () => $("offers").close());
  if (!("closedBy" in HTMLDialogElement.prototype)) for (const box of [sheet, $("offers")]) box.addEventListener("click", (e) => {
    const r = box.getBoundingClientRect();
    if (e.target === box && (e.clientY < r.top || e.clientY > r.bottom || e.clientX < r.left || e.clientX > r.right)) box.close();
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
  for (const p of products) p.brand_name = brandName(p.brand);
  known = {
    brands: brands.map((b) => b.id),
    cats: Object.values(BODY).flat().filter((c) => products.some((p) => p.category === c)),
    colors: [...Object.keys(SWATCH), "Çok renkli", "Belirtilmemiş"],
  };
  pool = worn = shelves = null;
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

// Bölüm değiştirebilen geçiş. Öteki bölümde olmayan marka ve kategoriler düşer, gerisi kalır.
async function go(next, push = true) {
  const mine = ++turn;
  waiting = next.who === state.who ? null : next;
  document.body.classList.toggle("loading", waiting != null);
  if (waiting) {
    let data, error;
    try { data = await load(next.who); } catch (e) { error = e; }
    if (mine !== turn) return; // beklerken başka yere geçildi
    next = waiting;
    waiting = null;
    document.body.classList.remove("loading");
    if (error) return fail(error);
    use(data);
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
