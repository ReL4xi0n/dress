import { BODY, EMPTY, OFFS, WHO, ZONE, apply, choose, defaultSort, fromQuery, gap, isDress, moveTo, offers, outfit, percent, phrases, pickCat, pieces, select, shopOf, sizeGroups, suggest, toQuery, toggle, toggleView, withCats, withView, without } from "./catalog.js";

const STEP = 60;
const CAPS = [500, 1000, 2000, 5000];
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
let products = [], brands = [], tree = BODY, known = {}, state = EMPTY, results = [], counts = {}, shown = 0;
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

const brandName = (id) => brands.find((b) => b.id === id)?.name ?? id;
const bare = (norm) => norm.replace(" numara", "").replace(".", ",");
const secure = (url) => (url.startsWith("https://") ? url : null);

const shoes = () => state.who === "ayakkabi";
const upper = (text) => text && text[0].toLocaleUpperCase("tr") + text.slice(1);
const wide = matchMedia("(min-width: 64rem)"); // style.css ile aynı: filtreler burada hep açık

// push: geri tuşu bu adıma döner. Yazarken adım biriktirmemek için replace.
function change(next, push = true) {
  // Öteki bölümün verisi inerken yapılan seçim kaybolmasın, beklenen görünüme eklenir
  if (waiting) {
    waiting = { ...waiting, ...Object.fromEntries(Object.entries(next).filter(([key, value]) => value !== state[key])) };
    renderStrip(waiting);
    return;
  }
  state = next;
  history[push ? "pushState" : "replaceState"](null, "", toQuery(state) || location.pathname);
  render();
  if (push) toStart();
}

// Liste başı, seçimler satırının hemen altı
function toStart() {
  const start = $("head").offsetTop + $("head").offsetHeight - (wide.matches ? $("top").offsetHeight : 0);
  if (scrollY > start) scrollTo({ top: start, behavior: "instant" });
}

// Listeyi belirleyen her şey bu satırda yazar ve satır hep ekrandadır. Seçili olan turkuaz, basınca kalkar.
function renderStrip(s) {
  for (const a of document.querySelectorAll("#who [data-who]")) {
    if (a.dataset.who === s.who) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  }
  document.querySelector("[data-home]").href = toQuery({ ...EMPTY, who: s.who }) || "./";
  document.body.dataset.who = s.who;
  if (document.activeElement !== $("q")) $("q").value = s.q;

  const flip = (key, on, label, next) => h("button", { type: "button", class: "pill", "data-key": key, "aria-pressed": String(on), onclick: next }, label);
  const drop = (key, label, next) => label && h("button", { type: "button", class: "pill in", "data-key": `drop:${key}`, "aria-label": `${label}, kaldır`, onclick: () => change(next()) }, label, svg("M6 6l8 8M14 6l-8 8"));
  const view = (name) => () => (waiting ? renderStrip(waiting = toggleView(waiting, name)) : change(toggleView(state, name)));
  const sneakers = s.who === "ayakkabi";
  const set = chosen(s).map(([key, label]) => drop(key, label, () => (key === "cats" ? withCats(products, state, []) : without(state, key))));
  $("pills").replaceChildren(...[
    flip("yeni", s.view === "yeni", "Yeni", view("yeni")),
    !sneakers && flip("indirim", s.view === "indirim", "İndirimde", view("indirim")),
    ...(s.view === "indirim" ? OFFS.map((n) => flip(`off:${n}`, s.off === n, `%${n} üstü`, () => change({ ...state, off: state.off === n ? null : n }))) : []),
    sneakers && (s.multi || counts.multi > 0) && flip("multi", s.multi, "Birden çok mağazada", () =>
      change({ ...state, multi: !state.multi, sort: state.multi && state.sort === "fark" ? defaultSort(state.view) : state.sort })),
    ...set,
    set.length > 1 && h("button", { type: "button", class: "link", "data-key": "clear", onclick: () => change(blank()) }, "Temizle"),
  ].filter(Boolean));
  $("open").replaceChildren("Süz", ...(set.length ? [h("span", { class: "tag in" }, String(set.length))] : []));
}

function chosen(s) {
  const say = phrases(s, Object.fromEntries(Object.entries(tree).map(([zone, cats]) => [zone, cats.filter((c) => known.cats?.includes(c))])), brandName);
  return [
    ["q", s.q.trim() && `“${s.q.trim()}”`], ["cats", say.cats], ["sizes", say.sizes], ["colors", say.colors], ["price", say.price], ["brands", say.brands],
    ["sale", s.sale && "İndirimdekiler"], ["nosize", s.nosize && `${s.who === "ayakkabi" ? "Numarası" : "Bedeni"} bilinmeyenler de`],
  ].filter(([, label]) => label).map(([key, label]) => [key, key === "brands" || key === "q" ? label : upper(label)]);
}

const opt = (key, on, label, count, next, ...before) =>
  h("button", { type: "button", class: "opt", "data-key": key, "aria-pressed": String(on), onclick: () => change(next()) }, ...before,
    h("span", {}, label), count != null && h("small", {}, number.format(count)));

function dotOf(group) {
  const dot = h("i", { class: SWATCH[group] ? "dot" : group === "Çok renkli" ? "dot many" : "dot none" });
  if (SWATCH[group]) dot.style.background = SWATCH[group];
  return dot;
}

const GROUPS = {
  // Bölgeye basınca hem süzer hem türlerini açar
  cats: () => Object.entries(tree).flatMap(([zone, list]) => {
    const all = list.filter((c) => known.cats.includes(c));
    const cats = all.filter((c) => counts.cats[c] || state.cats.includes(c));
    if (!cats.length) return [];
    const whole = all.every((c) => state.cats.includes(c)), some = all.some((c) => state.cats.includes(c));
    const rest = state.cats.filter((c) => !all.includes(c));
    const total = cats.reduce((sum, c) => sum + (counts.cats[c] ?? 0), 0);
    return [
      opt(`zone:${zone}`, whole, upper(ZONE[zone] ?? zone), total, () => withCats(products, state, whole ? rest : [...rest, ...all])),
      some && all.length > 1 && h("div", { class: "kids" }, ...cats.map((c) =>
        opt(`cat:${c}`, !whole && state.cats.includes(c), c, counts.cats[c] ?? 0, () => withCats(products, state, pickCat(state.cats, all, c))))),
    ].filter(Boolean);
  }),
  sizes: () => {
    const shown = { ...counts.sizes };
    for (const s of state.sizes) shown[s] ??= 0;
    const groups = sizeGroups(shown);
    return groups.flatMap(([group, sizes]) => {
      const list = h("div", { class: "sizes" }, ...sizes.map((s) => {
        const button = opt(`size:${s}`, state.sizes.includes(s), bare(s), null, () => ({ ...state, sizes: toggle(state.sizes, s) }));
        if (bare(s).length > 5) button.classList.add("long");
        return button;
      }));
      return groups.length > 1 ? [h("p", { class: "group" }, group), list] : [list];
    });
  },
  colors: () => [h("div", { class: "two" }, ...known.colors.filter((c) => counts.colors[c] || state.colors.includes(c)).map((c) =>
    opt(`color:${c}`, state.colors.includes(c), c, null, () => ({ ...state, colors: toggle(state.colors, c) }), dotOf(c))))],
  price: () => {
    const box = (key, label) => h("label", {}, label, h("input", { id: key, "data-key": key, inputmode: "numeric", autocomplete: "off", value: state[key] ?? "", oninput: () => later(() => {
      const digits = $(key).value.replace(/\D/g, "");
      change({ ...state, [key]: digits ? Number(digits) : null }, false);
    }) }));
    return [...CAPS.map((n) => opt(`cap:${n}`, state.max === n && state.min == null, `${number.format(n)} TL altı`, null, () => ({ ...state, min: null, max: state.max === n && state.min == null ? null : n }))),
      h("div", { class: "range" }, box("min", "En az TL"), box("max", "En çok TL"))];
  },
  brands: () => brands.filter((b) => counts.brands[b.id] || state.brands.includes(b.id)).map((b) =>
    opt(`brand:${b.id}`, state.brands.includes(b.id), b.name, counts.brands[b.id] ?? 0, () => ({ ...state, brands: toggle(state.brands, b.id) }))),
};
let timer;
const later = (fn) => { clearTimeout(timer); timer = setTimeout(fn, 200); };

function renderFilters() {
  const names = { cats: shoes() ? "Marka ve model" : "Kategori", sizes: shoes() ? "Numara" : "Beden", colors: "Renk", price: "Fiyat", brands: "Mağaza" };
  for (const box of $("filters").querySelectorAll("details")) {
    const key = box.dataset.group, body = box.lastElementChild;
    const n = key === "price" ? Number(state.min != null || state.max != null) : state[key].length;
    box.firstElementChild.replaceChildren(names[key], ...(n ? [h("span", { class: "tag in" }, h("span", { class: "sr" }, "seçili "), String(n))] : []));
    // Yazılan kutu yeniden kurulursa imleç kaybolur
    if (!(body.contains(document.activeElement) && document.activeElement.matches("input"))) body.replaceChildren(...GROUPS[key]());
  }
  $("done").textContent = results.length ? `${number.format(results.length)} ürünü göster` : "Kapat";
}

// Telefonda filtreler ekranı kaplar, arkası o sırada devre dışıdır
function sheet(on) {
  if (document.body.classList.contains("filtering") === on) return;
  document.body.classList.toggle("filtering", on);
  for (const part of [$("top"), document.querySelector("main"), document.querySelector("footer")]) part.inert = on;
  $("open").setAttribute("aria-expanded", String(on));
  if (on) $("filters").querySelector("summary").focus();
  else $("open").focus({ preventScroll: true });
}

const LABEL = { brands: "Mağaza", cats: "Kategori", sizes: "Beden", colors: "Renk", price: "Fiyat", sale: "İndirim", multi: "Birden çok mağazada", off: "İndirim oranı", q: "Arama", view: "Yeni ya da indirimli" };

function renderNotes(hidden) {
  const late = Object.groupBy(brands.filter((b) => b.stale), (b) => b.updated ?? "");
  const notes = Object.entries(late).map(([date, list]) => {
    const names = new Intl.ListFormat("tr").format(list.map((b) => b.name));
    return h("p", {}, date ? `${names} bugün alınamadı. Gördüklerin ${day(date)} tarihli.` : `${names} henüz alınamadı.`);
  });
  const total = Object.values(hidden).reduce((a, b) => a + b, 0);
  if (total && !state.nosize) {
    const who = Object.entries(hidden).sort((a, b) => b[1] - a[1]).map(([b, n]) => `${brandName(b)} ${number.format(n)}`).join(", ");
    notes.push(h("p", {}, `${number.format(total)} üründe ${shoes() ? "numara" : "beden"} bilgisi yok, gizlendi (${who}). `,
      h("button", { type: "button", "data-key": "nosize", onclick: () => change({ ...state, nosize: true }) }, "Yine de göster")));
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

const SORTS = { yeni: "Önce yeniler", artan: "Önce ucuzlar", azalan: "Önce pahalılar", indirim: "Önce en çok inenler", fark: "Önce büyük fark" };

// Ana sayfadaki kombin: solda yere serili parçalar, sağda fişi. Her parça kendi başına değiştirilebilir.
let pool, worn;
function svg(d) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  node.setAttribute("viewBox", "0 0 20 20");
  node.setAttribute("aria-hidden", "true");
  node.append(document.createElementNS(node.namespaceURI, "path"));
  node.firstChild.setAttribute("d", d);
  return node;
}

const product = (r) => secure(r.color.url || r.product.url);
const laid = (zone) => h("a", { "data-zone": zone, href: product(worn[zone]), target: "_blank", rel: "noopener", tabindex: -1, "aria-hidden": "true" },
  h("img", { alt: "", src: secure(worn[zone].color.image), width: 2, height: 3, decoding: "async", fetchpriority: "high" }));
const line = (zone) => h("li", { "data-zone": zone },
  h("a", { href: product(worn[zone]), target: "_blank", rel: "noopener" }, worn[zone].product.name, h("span", {}, worn[zone].product.brand_name)),
  h("strong", {}, money(worn[zone].color.price)),
  h("button", { type: "button", class: "swap", "aria-label": `${zone}: başka parça seç`, title: "Başka parça", onclick: () => swap(zone) }, svg("M15.5 7A6.5 6.5 0 1 0 16.5 11.5M16.5 3.5V7.5h-4")));

function renderSum() {
  const total = Object.values(worn).reduce((sum, r) => sum + (r?.color.price ?? 0), 0);
  $("sum").replaceChildren("Toplam ", h("strong", {}, whole(total)));
}

function swap(zone) {
  worn[zone] = choose(pool, worn, zone);
  for (const [box, make] of [[$("lay"), laid], [$("lines"), line]]) box.querySelector(`[data-zone="${zone}"]`).replaceWith(make(zone));
  $("lines").querySelector(`[data-zone="${zone}"] button`).focus({ preventScroll: true });
  renderSum();
}

function dress() {
  pool ??= pieces(products, state.who);
  const next = outfit(pool);
  if (!Object.values(next).every(Boolean)) return false;
  worn = next;
  $("lay").className = isDress(worn["Üst"]) ? "long" : "";
  $("lay").replaceChildren(...Object.keys(worn).map(laid));
  $("lines").replaceChildren(...Object.keys(worn).map(line));
  renderSum();
  return true;
}

function renderHome() {
  const home = toQuery({ ...state, sort: defaultSort(state.view) }) === toQuery(blank());
  $("outfit").hidden = shoes() || !home || !(worn || dress());
  $("same").hidden = !shoes() || !home || !($("same").hasChildNodes() || compare());
}

// Lod Blan fotoğraflarında logo var, varsa temiz zeminli mağazanınki gösterilir
const CLEAN = ["lntstep", "sneakerlife"];
const portrait = (list, first) => list.find((c) => CLEAN.includes(c.shop)) ?? first;
const fits = (c) => !state.sizes.length || c.sizes.some((z) => z.stock && state.sizes.includes(z.norm));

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

const fresh = () => h("span", { class: "tag new" }, "Yeni");

function pairCard(p, first, list, index) {
  const main = secure(portrait(list, first).image) ?? "";
  const img = h("img", { alt: "", src: main, width: 1, height: 1, decoding: "async", loading: index < 6 ? null : "lazy" });
  return h("li", { class: "pair" }, h("div", { class: "inside" },
    h("a", { href: secure(first.url), target: "_blank", rel: "noopener" }, h("div", { class: "photo" }, img), h("h3", {}, p.name)),
    h("p", { class: "gap" }, ...difference(p, list.length), p.new && fresh()),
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
    price.append(" ", tag, " ", p.new ? fresh() : "");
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
  const link = h("a", { target: "_blank", rel: "noopener" }, h("div", { class: "photo" }, img), price, h("h3", {}, p.name));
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
  $("same").replaceChildren(
    h("div", { id: "stand" }, img),
    h("div", {}, h("h2", { id: "same-title" }, p.name), h("p", { class: "gap" }, ...difference(p, list.length)), ladder(list, img, main),
      h("button", { type: "button", class: "btn", "data-key": "again", onclick: () => { compare(); $("same").querySelector("button").focus({ preventScroll: true }); } }, "Başka ayakkabı göster")));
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
  const found = apply(products, state);
  ({ items: results, counts } = found);
  shown = 0;
  renderStrip(state);
  renderFilters();
  renderHome();
  renderNotes(found.hiddenNoSize);
  document.title = [WHO[state.who], state.view === "yeni" && "Yeni", state.view === "indirim" && "İndirimde", ...chosen(state).map(([, label]) => label), "Baştan ayağa"].filter(Boolean).join(", ");
  $("title").textContent = WHO[state.who];
  $("count").textContent = `${number.format(results.length)} ürün`;
  $("sort").value = state.sort;
  $("list").dataset.sort = state.sort;
  $("list").replaceChildren();
  more();
  // Kaldırılan seçimin düğmesi yok olur, klavye başlıktan sürer
  if (focus) (document.querySelector(`[data-key="${CSS.escape(focus)}"]`) ?? $("title")).focus({ preventScroll: true });
}

// Fotoğraf boyu. 1 en büyük, 4 en küçük. Ekrandaki ilk ürün yerinde kalır.
let size;
function resize(next) {
  const first = [...$("list").children].find((li) => li.getBoundingClientRect().bottom > 120), before = first?.getBoundingClientRect().top;
  size = next;
  document.documentElement.dataset.size = next;
  $("bigger").disabled = next === 1;
  $("smaller").disabled = next === 4;
  if (first && before < 0) scrollBy({ top: first.getBoundingClientRect().top - before, behavior: "instant" });
}
function pickSize(next) {
  resize(next);
  try { localStorage.size = next; } catch { /* depo kapalıysa yalnızca bu ziyarette geçerli */ }
}

function wire() {
  $("q").addEventListener("input", () => later(() => change({ ...state, q: $("q").value }, false)));
  $("q").addEventListener("keydown", (e) => { if (e.key === "Enter") { $("q").blur(); toStart(); } });
  $("sort").addEventListener("change", () => change({ ...state, sort: $("sort").value }));
  $("smaller").addEventListener("click", () => pickSize(size + 1));
  $("bigger").addEventListener("click", () => pickSize(size - 1));
  $("more").addEventListener("click", more);
  new IntersectionObserver(([e]) => { if (e.isIntersecting && !$("more").hidden) more(); }, { rootMargin: "1200px" }).observe($("more"));
  $("open").addEventListener("click", () => sheet(true));
  $("done").addEventListener("click", () => { sheet(false); toStart(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") sheet(false); });
  wide.addEventListener("change", () => sheet(false));

  const plain = (e) => e.ctrlKey || e.metaKey || e.shiftKey || e.altKey; // yeni sekmede açma çalışsın
  document.addEventListener("click", (e) => {
    const link = e.target.closest("a[data-home], a[data-go]");
    if (!link || plain(e)) return;
    e.preventDefault();
    clearTimeout(timer);
    if ("go" in link.dataset) return go(fromQuery(link.search, {}));
    change(blank());
    scrollTo({ top: 0 });
  });

  // Parmak ya da fare bölüm adına değer değmez veri inmeye başlar, basınca bekleme kısalır
  $("who").addEventListener("pointerover", (e) => { const link = e.target.closest("[data-who]"); if (link) load(link.dataset.who).catch(() => {}); });
  $("who").addEventListener("click", (e) => {
    const link = e.target.closest("[data-who]");
    if (!link || plain(e)) return;
    e.preventDefault();
    clearTimeout(timer);
    if (failed || link.dataset.who !== (waiting ?? state).who) go(moveTo({ ...state, q: $("q").value }, link.dataset.who));
  });
  $("shuffle").addEventListener("click", dress);
  addEventListener("popstate", () => {
    clearTimeout(timer);
    if (document.activeElement?.matches("input")) document.activeElement.blur(); // yazılan eski metin kutuda kalmasın
    sheet(false);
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
  pool = worn = null;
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
  $("title").textContent = WHO[state.who];
  $("count").textContent = "Ürün listesi yüklenemedi";
  $("list").replaceChildren();
  $("notes").replaceChildren(h("p", {}, "Bağlantını kontrol edip sayfayı yenile."));
}

const ghosts = () => $("list").replaceChildren(...Array.from({ length: 12 }, () => h("li", { class: "ghost", "aria-hidden": "true" })));

// Bölüm adına basılınca eski ürünler hemen kalkar. Ağır iş, tarayıcı bunu ekrana çizdikten sonra başlar.
function showLoading() {
  renderStrip(waiting);
  $("title").textContent = WHO[waiting.who];
  $("outfit").hidden = $("same").hidden = true;
  $("notes").replaceChildren();
  $("count").textContent = `${WHO[waiting.who]} yükleniyor`;
  ghosts();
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

let saved;
try { saved = localStorage.size; } catch { /* depo kapalı */ }
resize(/^[1-4]$/.test(saved) ? Number(saved) : wide.matches ? 3 : 2);
ghosts();
try {
  state = fromQuery(location.search, {});
  $("title").textContent = WHO[state.who];
  renderStrip(state);
  use(await load(state.who));
  state = fromQuery(location.search, known);
  document.body.classList.remove("wait");
  wire();
  render();
} catch (error) {
  fail(error);
}
