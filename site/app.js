"use strict";

const ADV = new Set(["Ваншоты", "Кампании"]);
const CAT_ORDER = ["Ваншоты", "Кампании", "Хоумбрю механики", "Хоумбрю контент", "Хоумбрю системы", "Другие НРИ",
  "Списки и генераторы", "Мастерская литература", "Раздатки", "Сервисы и инструменты"];
const PAGE = 60;

const $ = (id) => document.getElementById(id);
const state = { cat: "Ваншоты", sub: "", tags: new Set(), shown: PAGE };
let catalog = [];

// ---- личные отметки (только в этом браузере) ----
const store = {
  get(key) { try { return new Set(JSON.parse(localStorage.getItem(key) || "[]")); } catch { return new Set(); } },
  set(key, set) { try { localStorage.setItem(key, JSON.stringify([...set])); } catch { /* приватный режим */ } },
};
const fav = store.get("fav");
const played = store.get("played");

// локально (./serve.sh) файлы открываются из экспорта; на GitHub Pages (scripts/build_pages.py) — ссылки на Telegram
const STATIC = !location.pathname.includes("/site/");
const asset = (path) => (STATIC ? "" : "../") + path.split("/").map(encodeURIComponent).join("/");
const fileHref = (f) => f.path ? asset(f.path) : f.tg;
const ext = (name) => (name.split(".").pop() || "").toLowerCase();
const humanSize = (b) => b > 2 ** 20 ? `${(b / 2 ** 20).toFixed(1)} МБ` : `${Math.max(1, Math.round(b / 1024))} КБ`;

function haystack(c) {
  return [c.title, c.summary, c.source, c.sub, c.system, (c.tags || []).join(" "),
    c.file_info.map((f) => f.name).join(" ")].join(" ").toLowerCase();
}

function matches(c, { skipCat = false, skipSub = false, skipTags = false } = {}) {
  if (!skipCat && c.cat !== state.cat) return false;
  if (!skipSub && state.sub && (c.sub || "—") !== state.sub) return false;
  const q = $("q").value.trim().toLowerCase();
  if (q && !q.split(/\s+/).every((w) => c._hay.includes(w))) return false;
  if (!skipTags) for (const t of state.tags) if (!(c.tags || []).includes(t)) return false;
  if ($("system").value && c.system !== $("system").value) return false;
  if ($("lang").value && (c.lang || "ru") !== $("lang").value) return false;
  if ($("fav-only").checked && !fav.has(c.id)) return false;
  if ($("hide-played").checked && played.has(c.id)) return false;
  if (ADV.has(c.cat)) {
    const lvl = parseInt($("level").value, 10);
    if (lvl) {
      if (c.level_min == null) { if ($("known-level").checked) return false; }
      else if (lvl < c.level_min || lvl > c.level_max) return false;
    } else if ($("known-level").checked && c.level_min == null) return false;
    const pl = parseInt($("players").value, 10);
    if (pl && c.players_min != null && (pl < c.players_min || pl > c.players_max)) return false;
  }
  return true;
}

function renderCats() {
  const counts = {};
  for (const c of catalog) if (matches(c, { skipCat: true, skipSub: true, skipTags: true })) counts[c.cat] = (counts[c.cat] || 0) + 1;
  $("cats").replaceChildren(...CAT_ORDER.filter((k) => catalog.some((c) => c.cat === k)).map((k) => {
    const b = document.createElement("button");
    b.className = k === state.cat ? "on" : "";
    b.innerHTML = `<span>${k}</span><span class="n">${counts[k] || 0}</span>`;
    b.onclick = () => { state.cat = k; state.sub = ""; state.tags.clear(); update(); };
    return b;
  }));
}

function renderSubs() {
  const counts = {};
  for (const c of catalog) if (matches(c, { skipSub: true })) counts[c.sub || "—"] = (counts[c.sub || "—"] || 0) + 1;
  const keys = Object.keys(counts).sort((a, b) => counts[b] - counts[a]);
  $("sub-section").hidden = ADV.has(state.cat) || (keys.length < 2 && !state.sub);
  const all = document.createElement("button");
  all.className = state.sub ? "" : "on";
  all.innerHTML = `<span>Все</span>`;
  all.onclick = () => { state.sub = ""; update(); };
  $("subs").replaceChildren(all, ...keys.map((k) => {
    const b = document.createElement("button");
    b.className = k === state.sub ? "on" : "";
    b.innerHTML = `<span>${k === "—" ? "Без подкатегории" : k}</span><span class="n">${counts[k]}</span>`;
    b.onclick = () => { state.sub = state.sub === k ? "" : k; update(); };
    return b;
  }));
}

function renderTags() {
  const counts = {};
  for (const c of catalog) if (matches(c, { skipTags: true })) for (const t of c.tags || []) counts[t] = (counts[t] || 0) + 1;
  for (const t of state.tags) counts[t] = counts[t] || 0;
  const keys = Object.keys(counts).sort((a, b) => counts[b] - counts[a]);
  $("tags").replaceChildren(...keys.map((t) => {
    const b = document.createElement("button");
    b.className = state.tags.has(t) ? "on" : "";
    b.textContent = `${t} ${counts[t]}`;
    b.onclick = () => { state.tags.has(t) ? state.tags.delete(t) : state.tags.add(t); update(); };
    return b;
  }));
}

function card(c) {
  const el = $("card-tpl").content.firstElementChild.cloneNode(true);
  const main = c.file_info[0];
  const thumb = el.querySelector(".thumb");
  thumb.href = fileHref(main);
  const withThumb = c.file_info.find((f) => f.thumb);
  if (withThumb) {
    const img = document.createElement("img");
    img.loading = "lazy";
    img.alt = "";
    img.src = asset(withThumb.thumb);
    thumb.append(img);
  } else if (main.path && ["jpg", "jpeg", "png", "gif"].includes(ext(main.name))) {
    const img = document.createElement("img");
    img.loading = "lazy";
    img.alt = "";
    img.src = asset(main.path);
    thumb.append(img);
  } else {
    thumb.textContent = ext(main.name);
  }

  el.querySelector(".title").textContent = c.title;
  const meta = [];
  if (ADV.has(c.cat)) {
    if (c.level) meta.push(`ур. <b>${c.level}</b>${c.level_source === "оценка по монстрам" ? " ≈" : ""}`);
    if (c.players) meta.push(`игроков <b>${c.players}</b>`);
    if (c.duration) meta.push(c.duration);
  } else if (c.sub) meta.push(c.sub);
  if (c.system) meta.push(c.system);
  if (c.lang && c.lang !== "ru") meta.push(c.lang.toUpperCase());
  if (c.source) meta.push(c.source);
  meta.push(c.date);
  el.querySelector(".meta").innerHTML = meta.join(" · ");
  el.querySelector(".tags").replaceChildren(...(c.tags || []).map((t) => Object.assign(document.createElement("span"), { textContent: t })));
  el.querySelector(".summary").textContent = c.summary || "";
  el.querySelector(".note").textContent = [c.note, ...(c.note_dup || [])].filter(Boolean).join(" · ");

  const files = el.querySelector(".files");
  files.querySelector("summary").textContent = `Файлы (${c.file_info.length})`;
  files.querySelector("ul").replaceChildren(...c.file_info.map((f) => {
    const li = document.createElement("li");
    const a = Object.assign(document.createElement("a"), { href: fileHref(f), target: "_blank", rel: "noopener", textContent: f.name });
    li.append(a, ` — ${humanSize(f.size)}`);
    return li;
  }));
  if (c.file_info.length === 1) files.open = false;
  el.querySelector(".tg").href = c.url;

  const favBtn = el.querySelector(".fav");
  const playedBtn = el.querySelector(".played");
  const paint = () => {
    favBtn.classList.toggle("on", fav.has(c.id));
    favBtn.textContent = fav.has(c.id) ? "★" : "☆";
    playedBtn.classList.toggle("on", played.has(c.id));
    el.classList.toggle("played", played.has(c.id));
  };
  favBtn.onclick = () => { fav.has(c.id) ? fav.delete(c.id) : fav.add(c.id); store.set("fav", fav); paint(); };
  playedBtn.onclick = () => { played.has(c.id) ? played.delete(c.id) : played.add(c.id); store.set("played", played); paint(); };
  paint();
  return el;
}

function sorted(list) {
  const how = $("sort").value;
  if (how === "title") return list.sort((a, b) => a.title.localeCompare(b.title, "ru"));
  if (how === "level") return list.sort((a, b) => (a.level_min ?? 99) - (b.level_min ?? 99) || (a.level_max ?? 99) - (b.level_max ?? 99));
  return list.sort((a, b) => b.date.localeCompare(a.date));
}

function renderCards() {
  const list = sorted(catalog.filter((c) => matches(c)));
  $("count").textContent = `${list.length} ${plural(list.length, "материал", "материала", "материалов")}`;
  $("cards").replaceChildren(...list.slice(0, state.shown).map(card));
  $("more-wrap").hidden = list.length <= state.shown;
}

function plural(n, one, few, many) {
  const m10 = n % 10, m100 = n % 100;
  if (m10 === 1 && m100 !== 11) return one;
  if (m10 >= 2 && m10 <= 4 && (m100 < 12 || m100 > 14)) return few;
  return many;
}

function update({ keepPage = false } = {}) {
  if (!keepPage) state.shown = PAGE;
  $("party-section").hidden = !ADV.has(state.cat);
  renderCats();
  renderSubs();
  renderTags();
  renderCards();
}

async function init() {
  const res = await fetch(STATIC ? "catalog.json" : "../data/catalog.json");
  catalog = await res.json();
  for (const c of catalog) c._hay = haystack(c);
  const systems = [...new Set(catalog.map((c) => c.system).filter(Boolean))].sort((a, b) => a.localeCompare(b, "ru"));
  $("system").append(...systems.map((s) => Object.assign(document.createElement("option"), { value: s, textContent: s })));

  let t;
  $("q").addEventListener("input", () => { clearTimeout(t); t = setTimeout(update, 150); });
  for (const id of ["sort", "system", "lang", "level", "players", "known-level", "fav-only", "hide-played"]) {
    $(id).addEventListener(id === "level" || id === "players" ? "input" : "change", () => update());
  }
  $("more").onclick = () => { state.shown += PAGE; update({ keepPage: true }); };
  $("reset").onclick = () => {
    for (const id of ["q", "level", "players", "system", "lang"]) $(id).value = "";
    for (const id of ["known-level", "fav-only", "hide-played"]) $(id).checked = false;
    state.sub = ""; state.tags.clear();
    update();
  };
  update();
}

init().catch((e) => {
  $("count").textContent = "Не удалось загрузить data/catalog.json. Запустите ./serve.sh из корня проекта. " + e;
});
