// The homepage: one box per built building. Text comes from building.json, numbers from out/index.json, the picture from cover.jpg.
const el = (tag, props = {}, ...children) => {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children.filter((c) => c != null && c !== ""));
  return node;
};
const getJson = async (url) => {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
  return r.json();
};

const home = document.getElementById("home"), boxes = document.getElementById("boxes");
home.hidden = false;
const list = await getJson(`${window.BLDG_OUT ?? "../out"}/index.json`).catch(() => []);
const details = await Promise.all(list.map((b) => getJson(`../data/buildings/${b.id}/building.json`).catch(() => ({}))));
boxes.replaceChildren(...(list.length ? list.map((b, i) => box(b, details[i], i)) : [el("p", {}, "Nothing is built yet. Run: bldg build --timeline --building <id>")]));

function box(b, about, i) {
  const dir = `../data/buildings/${b.id}`;
  const cover = el("img", { src: `${dir}/cover.jpg`, alt: `3D model of ${b.name}`, width: 1200, height: 750 });
  const picture = el("div", { className: "picture" }, cover);
  const link = el("a", { className: "box", href: `?b=${encodeURIComponent(b.id)}`, style: `--i:${i}` },
    picture,
    el("div", { className: "words" },
      el("h2", {}, b.name),
      el("p", { className: "where" }, about.address ?? ""),
      el("p", { className: "summary" }, about.summary ?? about.notes ?? ""),
      el("p", { className: "facts" }, `${yearText(b.from)}–${b.to == null ? "today" : `gone by ${yearText(b.to)}`}`.replace("–gone", ", gone"), el("span", {}, `${b.parts} parts`), el("span", {}, `${b.sources} sources`), el("i", { ariaHidden: "true" }, "→"))));
  cover.addEventListener("error", () => picture.classList.add("empty")); // no picture yet: the box still works

  return link;
}

// "490 BC", "AD 415", 1776: the same words as in the viewer
function yearText(year) {
  return year <= 0 ? `${-year || 1} BC` : year < 1000 ? `AD ${year}` : String(year);
}
