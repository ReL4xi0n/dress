import { BODY, EMPTY, OFFS, WHO, ZONE, apply, choose, defaultSort, fromQuery, gap, isDress, moveTo, offers, outfit, percent, phrases, pieces, select, shopOf, sizeGroups, suggest, toQuery, toggleView, withCats, withView, without } from "./catalog.js";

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
const calm = matchMedia("(prefers-reduced-motion: reduce)");

const blank = () => ({ ...EMPTY, who: state.who });
const stocked = (c) => c.sizes.filter((z) => z.stock).map((z) => z.name).join("  ");
let products = [], brands = [], tree = BODY, known = {}, state = EMPTY, results = [], counts = {}, shown = 0;
let waiting = null, turn = 0, failed = false; // verisi inmekte olan görünüm, geçiş sırası, son yükleme hatası
let open = null; // açık olan sözcük: { slot, at: "words" ya da "bar-words" }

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
const shoes = () => state.who === "ayakkabi";
const brandName = (id) => brands.find((b) => b.id === id)?.name ?? id;
const bare = (norm) => norm.replace(" numara", "").replace(".", ",");
const secure = (url) => (url.startsWith("https://") ? url : null);

// push: geri tuşu bu adıma döner. Yazarken adım biriktirmemek için replace.
function change(next, push = true) {
  // Öteki bölümün verisi inerken yapılan seçim kaybolmasın, beklenen görünüme eklenir
  if (waiting) {
    waiting = { ...waiting, ...Object.fromEntries(Object.entries(next).filter(([key, value]) => value !== state[key])) };
    renderSentence(waiting);
    return;
  }
  state = next;
  history[push ? "pushState" : "replaceState"](null, "", toQuery(state) || location.pathname);
  render();
  // Üstteki satırdan seçilince liste başa döner ama satır yerinde kalır
  if (push && scrollY > 0) scrollTo({ top: $("bar").hidden ? 0 : $("results").offsetTop - $("bar-words").offsetHeight, behavior: "instant" });
}

// Cümle. Seçili sözcük kalın yazılır, çarpısı onu çıkarır. Seçilmemiş sözcük seçeneklerini açar.
const SLOTS = { off: "yüzde kaç", colors: "renk", cats: "kategori", sizes: "beden", price: "fiyat", brands: "mağaza" };
const asked = (slot, s) => (s.who !== "ayakkabi" ? SLOTS[slot] : { cats: "model", sizes: "numara" }[slot] ?? SLOTS[slot]);

function sentence(s, at) {
  const say = phrases(s, Object.fromEntries(Object.entries(tree).map(([zone, cats]) => [zone, cats.filter((c) => known.cats?.includes(c))])), brandName);
  const bar = at === "bar-words";
  const drop = (label, next) => h("button", { type: "button", class: "drop", "data-key": `${at}:drop:${label}`, "aria-label": `${label}, kaldır`, onclick: () => change(next()) },
    svg("M5 5l10 10M15 5L5 15"));
  const slot = (key, text) => h("span", { class: text ? "word set" : "word" },
    h("button", { type: "button", "data-key": `${at}:${key}`, "aria-expanded": String(open?.slot === key && open.at === at), "aria-controls": "panel", onclick: () => ask(key, at) }, text || asked(key, s)),
    text && drop(text, () => (key === "cats" ? withCats(products, state, []) : without(state, key))));
  const flip = (key, on, text, next) => h("span", { class: on ? "word set" : "word" },
    h("button", { type: "button", "data-key": `${at}:${key}`, "aria-pressed": String(on), onclick: next }, text));
  const view = (name) => () => (waiting ? renderSentence(waiting = toggleView(waiting, name)) : change(toggleView(state, name)));
  const sneakers = s.who === "ayakkabi";
  const multi = sneakers && (s.multi || counts.multi > 0);
  return [
    bar && h("span", { class: "word set" }, h("button", { type: "button", "data-key": "bar:who", onclick: () => { scrollTo({ top: 0 }); } }, WHO[s.who])),
    bar && s.q.trim() && h("span", { class: "word set" }, h("button", { type: "button", "data-key": "bar:q", onclick: () => { scrollTo({ top: 0 }); $("q").focus({ preventScroll: true }); } }, `“${s.q.trim()}”`), drop(s.q.trim(), () => without(state, "q"))),
    flip("yeni", s.view === "yeni", "yeni", view("yeni")),
    !sneakers && flip("indirim", s.view === "indirim", "indirimli", view("indirim")),
    s.view === "indirim" && slot("off", s.off && `en az %${s.off}`),
    slot("colors", say.colors), slot("cats", say.cats), slot("sizes", say.sizes), slot("price", say.price), slot("brands", say.brands),
    multi && flip("multi", s.multi, "birden çok mağazada", () => change({ ...state, multi: !state.multi, sort: state.multi && state.sort === "fark" ? defaultSort(state.view) : state.sort })),
    // Bunlar yalnızca açıkken yazar
    s.sale && h("span", { class: "word set" }, h("span", {}, "indirimdekiler"), drop("indirimdekiler", () => without(state, "sale"))),
    s.nosize && h("span", { class: "word set" }, h("span", {}, `${sneakers ? "numarası" : "bedeni"} bilinmeyenler de`), drop("bilinmeyenler", () => without(state, "nosize"))),
  ];
}

function renderSentence(s) {
  for (const a of document.querySelectorAll("#who [data-who]")) {
    if (a.dataset.who === s.who) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  }
  document.querySelector("[data-home]").href = toQuery({ ...EMPTY, who: s.who }) || "./";
  document.body.dataset.who = s.who;
  document.querySelector("[name=theme-color]").content = getComputedStyle($("field")).backgroundColor;
  for (const at of ["words", "bar-words"]) $(at).replaceChildren(...sentence(s, at).filter(Boolean));
  if (document.activeElement !== $("q")) $("q").value = s.q;
  fitSearch();
}
// Arama kutusu yazılan kadar yer kaplar
const fitSearch = () => { $("q").style.width = `${Math.max($("q").value.length + 1, 4)}ch`; $("q").classList.toggle("set", $("q").value.trim() !== ""); };

function ask(slot, at) {
  if (open?.slot === slot && open.at === at) return close();
  open = { slot, at };
  (at === "words" ? $("field") : $("bar")).append($("panel"));
  renderSentence(state);
  renderPanel();
  document.querySelector(`[data-key="${at}:${slot}"]`).focus({ preventScroll: true });
}
function close(focus) {
  if (!open) return;
  const key = `${open.at}:${open.slot}`;
  open = null;
  renderPanel();
  renderSentence(waiting ?? state);
  if (focus) document.querySelector(`[data-key="${key}"]`)?.focus({ preventScroll: true });
}

const pick = (key, on, label, count, next, ...before) =>
  h("button", { type: "button", class: "pick", "data-key": key, "aria-pressed": String(on), onclick: () => change(next()) }, ...before,
    h("span", {}, label), count != null && h("small", {}, number.format(count)));

// Açık sözcüğün seçenekleri
const OPTIONS = {
  colors: () => [h("div", { class: "swatches" }, ...known.colors.filter((c) => counts.colors[c] || state.colors.includes(c)).map((c) => {
    const chip = h("i", { class: SWATCH[c] ? null : c === "Çok renkli" ? "many" : "none" });
    if (SWATCH[c]) chip.style.background = SWATCH[c];
    return pick(`color:${c}`, state.colors.includes(c), c, counts.colors[c] ?? 0, () => ({ ...state, colors: toggle(state.colors, c) }), chip);
  }))],
  cats: () => [h("div", { class: "zones" }, ...Object.entries(tree).map(([zone, list]) => {
    const cats = list.filter((c) => known.cats.includes(c) && (counts.cats[c] || state.cats.includes(c)));
    if (!cats.length) return null;
    const all = list.filter((c) => known.cats.includes(c));
    const whole = all.every((c) => state.cats.includes(c));
    const name = ZONE[zone] ?? zone;
    return h("div", { class: "zone" },
      h("button", { type: "button", class: "whole", "data-key": `zone:${zone}`, "aria-pressed": String(whole), onclick: () =>
        change(withCats(products, state, whole ? state.cats.filter((c) => !all.includes(c)) : [...new Set([...state.cats, ...all])])) }, name[0].toLocaleUpperCase("tr") + name.slice(1)),
      cats.length > 1 && h("div", { class: "picks" }, ...cats.map((c) => pick(`cat:${c}`, state.cats.includes(c), c, counts.cats[c] ?? 0, () => withCats(products, state, toggle(state.cats, c))))));
  }).filter(Boolean))],
  sizes: () => {
    const shown = { ...counts.sizes };
    for (const s of state.sizes) shown[s] ??= 0;
    const groups = sizeGroups(shown);
    return groups.map(([group, sizes]) => {
      const list = h("div", { class: "picks numbers" }, ...sizes.map((s) => pick(`size:${s}`, state.sizes.includes(s), bare(s), shoes() ? null : shown[s], () => ({ ...state, sizes: toggle(state.sizes, s) }))));
      if (group !== "Diğer" || groups.length === 1) return h("div", { class: "group" }, groups.length > 1 && h("h3", {}, group), list);
      return h("details", { open: rest, ontoggle: (e) => { rest = e.target.open; } }, h("summary", { "data-key": "rest" }, "Diğer bedenler"), list);
    });
  },
  price: () => {
    const box = (key, label) => h("label", {}, label, " ", h("input", { id: key, "data-key": key, inputmode: "numeric", autocomplete: "off", value: state[key] ?? "", oninput: () => later(() => {
      const digits = $(key)?.value.replace(/\D/g, "");
      change({ ...state, [key]: digits ? Number(digits) : null }, false);
    }) }), " TL");
    return [h("div", { class: "picks" }, ...CAPS.map((n) => pick(`cap:${n}`, state.max === n && state.min == null, `${number.format(n)} TL altı`, null, () => ({ ...state, min: null, max: state.max === n ? null : n })))),
      h("div", { class: "range" }, box("min", "En az"), box("max", "En çok"))];
  },
  brands: () => [h("div", { class: "picks" }, ...brands.filter((b) => counts.brands[b.id] || state.brands.includes(b.id)).map((b) =>
    pick(`brand:${b.id}`, state.brands.includes(b.id), b.name, counts.brands[b.id] ?? 0, () => ({ ...state, brands: toggle(state.brands, b.id) }))))],
  off: () => [h("div", { class: "picks" }, ...OFFS.map((n) => pick(`off:${n}`, state.off === n, `%${n} ve üstü`, counts.off[n] ?? 0, () => ({ ...state, off: state.off === n ? null : n }))))],
};
let rest = false;
let timer;
const later = (fn) => { clearTimeout(timer); timer = setTimeout(fn, 200); };

function renderPanel() {
  const panel = $("panel");
  panel.hidden = !open;
  if (!open) return panel.replaceChildren();
  const done = h("button", { type: "button", class: "act", "data-key": "done", onclick: () => {
    close();
    scrollTo({ top: $("results").offsetTop - ($("bar").hidden ? 0 : $("bar-words").offsetHeight), behavior: "instant" });
  } }, results.length ? `${number.format(results.length)} ürünü göster` : "Kapat");
  // Yazılan kutu yeniden kurulursa imleç kaybolur
  if (panel.dataset.slot === open.slot && panel.contains(document.activeElement) && document.activeElement.matches("input")) return panel.lastChild.replaceWith(done);
  const top = panel.scrollTop;
  panel.dataset.slot = open.slot;
  panel.setAttribute("aria-label", `${asked(open.slot, state)} seçenekleri`);
  const options = OPTIONS[open.slot]();
  panel.replaceChildren(...options, done);
  panel.scrollTop = top;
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

const SORTS = { yeni: "Önce yeniler", artan: "Önce ucuzlar", azalan: "Önce pahalılar", indirim: "Önce en çok inenler", fark: "Önce fiyat farkı büyükler" };

// Ana sayfadaki kombin. Her parça kendi başına değiştirilebilir.
let pool, worn;
const ICON = "M16.5 6.5A7 7 0 1 0 17 12M17 3v4h-4";
function svg(d) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  node.setAttribute("viewBox", "0 0 20 20");
  node.setAttribute("aria-hidden", "true");
  node.append(document.createElementNS(node.namespaceURI, "path"));
  node.firstChild.setAttribute("d", d);
  return node;
}

function piece(zone) {
  const { product: p, color: c } = worn[zone];
  const url = c.url || p.url;
  return h("figure", { class: isDress(worn[zone]) ? "piece long" : "piece", "data-zone": zone, "data-from": p.brand },
    h("a", { href: url.startsWith("https://") ? url : null, target: "_blank", rel: "noopener", "aria-label": `${p.name}, ${p.brand_name}, ${money(c.price)}` },
      h("img", { alt: "", src: c.image, width: 2, height: 3, decoding: "async", fetchpriority: "high" })),
    h("figcaption", {}, h("strong", {}, money(c.price)), h("span", {}, p.brand_name),
      h("button", { type: "button", "aria-label": `${zone}: başka parça seç`, title: "Başka parça", onclick: () => swap(zone) }, svg(ICON))));
}

function renderSum() {
  const total = Object.values(worn).reduce((sum, r) => sum + (r?.color.price ?? 0), 0);
  $("sum").replaceChildren("Baştan ayağa ", h("strong", {}, whole(total)));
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
  $("same").replaceChildren(
    h("div", { class: "lead" }, h("h2", { id: "same-title" }, "Aynı ayakkabı ", h("strong", {}, `${whole(gap(p))} fark`)), h("p", {}, p.name),
      h("button", { type: "button", class: "act", "data-key": "again", onclick: () => { compare(); $("same").querySelector("button").focus({ preventScroll: true }); } }, "Başka ayakkabı göster")),
    h("div", { class: "stand" }, img),
    ladder(list, img, main));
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
  renderSentence(state);
  renderPanel();
  renderHome();
  renderNotes(found.hiddenNoSize);
  const words = $("words").cloneNode(true);
  words.querySelectorAll(".word:not(.set)").forEach((w) => w.remove());
  const what = [WHO[state.who], state.q.trim() && `“${state.q.trim()}”`, ...[...words.children].filter((w) => w.matches(".set")).map((w) => w.textContent)].filter(Boolean).join(", ");
  document.title = `${what}, Baştan ayağa`;
  $("what").textContent = what;
  $("count").textContent = `${number.format(results.length)} ürün`;
  $("sort").value = state.sort;
  $("list").dataset.sort = state.sort;
  $("clear").hidden = toQuery({ ...state, sort: EMPTY.sort }) === toQuery(blank());
  $("list").replaceChildren();
  more();
  if (focus) document.querySelector(`[data-key="${CSS.escape(focus)}"]`)?.focus({ preventScroll: true });
}

// Fotoğraf boyu. 1 en büyük, 4 en küçük. Ekranda duran ürünler yeni yerlerine kayar.
let size, moving;
function setSize(next) {
  size = next;
  $("bigger").disabled = next === 1;
  $("smaller").disabled = next === 4;
}
function resize(next) {
  if (next < 1 || next > 4) return;
  setSize(next); // geçişi beklemez, yoksa art arda basışın ikincisi kaybolur
  try { localStorage.size = next; } catch { /* depo kapalıysa yalnızca bu ziyarette geçerli */ }
  const seen = [...$("list").children].filter((li) => { const r = li.getBoundingClientRect(); return r.bottom > 0 && r.top < innerHeight; }).slice(0, 40);
  const first = seen[0], before = first?.getBoundingClientRect().top;
  const set = () => {
    document.documentElement.dataset.size = next;
    if (first && scrollY > 0) scrollBy({ top: first.getBoundingClientRect().top - before, behavior: "instant" });
  };
  if (!document.startViewTransition || calm.matches || !seen.length) return set();
  for (const li of $("list").children) li.style.viewTransitionName = "";
  seen.forEach((li, i) => { li.style.viewTransitionName = `urun-${i}`; });
  const mine = moving = document.startViewTransition(set);
  mine.ready.catch(() => {}); // yeni basış öncekini keser, hata değildir
  mine.finished.finally(() => { if (mine === moving) seen.forEach((li) => { li.style.viewTransitionName = ""; }); });
}

function wire() {
  $("q").addEventListener("input", () => { fitSearch(); later(() => change({ ...state, q: $("q").value }, false)); });
  $("q").addEventListener("keydown", (e) => { if (e.key === "Enter") $("q").blur(); });
  $("sort").addEventListener("change", () => change({ ...state, sort: $("sort").value }));
  $("smaller").addEventListener("click", () => resize(size + 1));
  $("bigger").addEventListener("click", () => resize(size - 1));
  $("more").addEventListener("click", more);
  new IntersectionObserver(([e]) => { if (e.isIntersecting && !$("more").hidden) more(); }, { rootMargin: "1200px" }).observe($("more"));
  // Cümle ekrandan çıkınca tek satır hali üstte kalır
  new IntersectionObserver(([e]) => {
    if (e.isIntersecting && open?.at === "bar-words") close();
    $("bar").hidden = e.isIntersecting;
  }, { rootMargin: "-60px 0px 0px" }).observe($("field")); // satırın altında kalan parça görünür sayılmaz
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") close(true); });
  document.addEventListener("pointerdown", (e) => { if (open?.at === "bar-words" && !$("bar").contains(e.target)) close(); });

  const plain = (e) => e.ctrlKey || e.metaKey || e.shiftKey || e.altKey; // yeni sekmede açma çalışsın
  document.addEventListener("click", (e) => {
    const link = e.target.closest("a[data-home], a[data-go]");
    if (!link || plain(e)) return;
    e.preventDefault();
    clearTimeout(timer);
    close();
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
    close();
    if (failed || link.dataset.who !== (waiting ?? state).who) go(moveTo({ ...state, q: $("q").value }, link.dataset.who));
  });
  $("clear").addEventListener("click", () => { close(); change(blank()); });
  $("shuffle").addEventListener("click", dress);
  addEventListener("popstate", () => {
    clearTimeout(timer);
    if (document.activeElement?.matches("input")) document.activeElement.blur(); // yazılan eski metin kutuda kalmasın
    close();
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
  $("count").textContent = "Ürün listesi yüklenemedi";
  $("list").replaceChildren();
  $("notes").replaceChildren(h("p", {}, "Bağlantını kontrol edip sayfayı yenile."));
}

const ghosts = () => $("list").replaceChildren(...Array.from({ length: 12 }, () => h("li", { class: "ghost", "aria-hidden": "true" })));

// Bölüm adına basılınca eski ürünler hemen kalkar. Ağır iş, tarayıcı bunu ekrana çizdikten sonra başlar.
function showLoading() {
  renderSentence(waiting);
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
resize(/^[1-4]$/.test(saved) ? Number(saved) : matchMedia("(min-width: 44rem)").matches ? 3 : 2);
ghosts();
try {
  state = fromQuery(location.search, {});
  renderSentence(state);
  use(await load(state.who));
  state = fromQuery(location.search, known);
  document.body.classList.remove("wait");
  wire();
  render();
} catch (error) {
  fail(error);
}
