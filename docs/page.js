// The land under changing rain. The model is not solved here: land.json holds where it settles at
// every rainfall, once while rain rises and once while it falls, and the shapes to draw it with.
// The two sweeps differ only inside two windows of rain, and there the land's past decides.

const SVG = "http://www.w3.org/2000/svg";
const PACE = 600; // steps of rainfall per second while the land catches up with the slider
const SHOW_PACE = 150; // the same while the page itself moves the slider
const SETTLE = 0.3; // seconds in which the drawing closes most of a jump
const PAUSE = 900; // milliseconds the page waits at each rain it shows
const SKY = 340; // height of the picture above the ground, in the land's units
const JUMP = 10; // least change of tree cover (percent) in one step that is a jump

const ROLE = {
  desert: "soil",
  "open woodland": "grass",
  grassland: "grass",
  savanna: "fire",
  forest: "trees",
};
const WHY = {
  desert: "Bare ground sheds its rain, so nothing takes hold.",
  "open woodland": "The grass is too thin to carry fire, so trees stand in it.",
  grassland: "Thick grass carries fire, and fire kills every young tree.",
  savanna: "Grass feeds fire, and fire keeps the trees apart.",
  forest: "Deep shade keeps the grass too thin to burn.",
};
const ALSO = {
  desert: "Plants already here would have lived on.",
  "open woodland": "Bare ground would have stayed bare.",
  savanna: "A forest here would have lasted too.",
  forest: "A savanna here would have lasted too.",
};

const find = (id) => document.getElementById(id);
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const page = await (await fetch("land.json")).json();
const { first, step } = page.rain;
const count = page.rising.cover.length;
const rainAt = (i) => first + step * i;
const indexOf = (rain) => Math.min(count - 1, Math.max(0, Math.round((rain - first) / step)));
const windowAt = (i) => page.windows.find(([low, high]) => rainAt(i) > low && rainAt(i) <= high);
const written = (rain) => rain.toLocaleString("en-US");

function make(parent, tag, attributes = {}) {
  const node = document.createElementNS(SVG, tag);
  for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
  return parent.appendChild(node);
}

// The land, drawn once; afterwards only sizes change.
function drawLand(svg, land) {
  svg.setAttribute("viewBox", `0 ${-SKY} ${land.width} ${SKY + land.soil}`);
  svg.setAttribute("preserveAspectRatio", "xMidYMax slice");
  const group = (name) => make(svg, "g", { class: name });
  const fall = group("rain");
  const drops = land.drops.map(([x, y], i) => {
    const drop = make(fall, "path", { class: "drop", d: `M${x} ${y - SKY + 36}l-5 19` });
    drop.style.animationDelay = `${-((i * 0.618) % 1) * 1.5}s`; // spread evenly over the fall
    return drop;
  });
  const tufts = (name, shift) => {
    const row = group(name);
    const places = [];
    for (let x = land.tuft * shift; x < land.width; x += land.tuft) places.push(x);
    return places.map((x, i) => {
      const shape = land.tufts[(i * 5 + (name === "haze" ? 3 : 0)) % land.tufts.length];
      return { x, node: make(row, "path", { d: shape }) };
    });
  };
  const crowns = (name, trees) => {
    const stand = group(name);
    return trees.map((tree) => ({ ...tree, node: make(stand, "path", { d: tree.crown }) }));
  };
  const haze = tufts("haze", 0.9);
  const behind = crowns("back", land.behind);
  const savanna = crowns("front", land.savanna);
  const forest = crowns("front", land.forest);
  make(svg, "rect", { class: "ground", width: land.width, height: land.soil });
  const under = group("front");
  for (const tree of [...savanna, ...forest]) tree.below = make(under, "path", { d: tree.roots });
  const grass = tufts("tufts", 0.5);
  const fire = group("fire");
  const flames = land.flames.map(([x, tall], i) => {
    const node = make(fire, "g");
    for (const [name, size] of [["glow", 1.3], ["flame", 0.92]]) {
      const lick = make(make(node, "g", { transform: `scale(${size})` }), "path", {
        class: `${name} lick`,
        d: land.flame,
      });
      lick.style.animationDelay = `${-0.37 * i}s`;
    }
    return { x, tall, node };
  });
  make(svg, "path", { class: "surface", d: `M0 0H${land.width}` });

  return ({ wet, grass: high, fire: spread, open, closed }) => {
    const shown = Math.round(drops.length * wet);
    drops.forEach((drop, i) => drop.classList.toggle("dry", i >= shown));
    const stand = (node, x, across, up = across) =>
      node.setAttribute("transform", `translate(${x.toFixed(1)}) scale(${across.toFixed(3)} ${up.toFixed(3)})`);
    for (const { x, node } of grass) stand(node, x, Math.sqrt(high), high);
    for (const { x, node } of haze) stand(node, x, Math.sqrt(1.25 * high), 1.25 * high);
    for (const { x, tall, node } of flames) stand(node, x, tall * land.flameHeight * spread);
    for (const [trees, size] of [[savanna, open], [forest, closed], [behind, closed]]) {
      for (const tree of trees) {
        const crown = Math.max(0, size - tree.wait) * tree.share;
        stand(tree.node, tree.x, crown);
        if (tree.below) stand(tree.below, tree.x, Math.min(1, crown / land.fullRoots));
      }
    }
  };
}

// Tree cover along rainfall, redrawn to fit its width so that its words never shrink.
function drawChart(svg, slider) {
  const [left, right, top, bottom, foot] = [46, 14, 14, 180, 274];
  const track = bottom + 30; // height of the slider: its handle clears the point at no trees
  let x, y, here, other, thread;

  function layout() {
    const width = svg.clientWidth;
    svg.setAttribute("viewBox", `0 0 ${width} ${foot}`);
    svg.replaceChildren();
    x = (rain) => left + ((width - left - right) * rain) / 2000;
    y = (cover) => bottom - ((bottom - top) * cover) / 100;
    make(svg, "path", { class: "axis", d: `M${left - 8} ${top}V${bottom}` });
    for (const cover of [0, 50, 100]) {
      make(svg, "path", { class: "axis", d: `M${left - 8} ${y(cover)}h-4` });
      make(svg, "text", { x: left - 16, y: y(cover) + 5, "text-anchor": "end" }).textContent = cover;
    }
    make(svg, "text", { x: 0, y: top - 13 }).textContent = "Tree cover (%)";
    for (const rain of [0, 500, 1000, 1500, 2000]) {
      const label = make(svg, "text", { x: x(rain), y: foot - 28, "text-anchor": "middle" });
      label.textContent = written(rain);
    }
    const name = make(svg, "text", { x: x(1000), y: foot - 3, "text-anchor": "middle" });
    name.textContent = "Rainfall (mm a year)";
    curves();
    thread = make(svg, "path", { class: "thread" });
    other = make(svg, "circle", { class: "other", r: 6 });
    here = make(svg, "circle", { class: "here", r: 9 });
    // The handle's center travels from half a handle inside one end to half inside the other.
    const thumb = parseFloat(getComputedStyle(slider).getPropertyValue("--thumb"));
    slider.style.left = `${x(rainAt(0)) - thumb / 2}px`;
    slider.style.width = `${x(rainAt(count - 1)) - x(rainAt(0)) + thumb}px`;
    slider.style.top = `${track - slider.offsetHeight / 2}px`;
  }

  function curves() {
    for (const sweep of [page.rising.cover, page.falling.cover]) {
      let d = "";
      sweep.forEach((cover, i) => {
        const jumped = i === 0 || Math.abs(cover - sweep[i - 1]) > JUMP;
        d += `${jumped ? "M" : "L"}${x(rainAt(i)).toFixed(1)} ${y(cover).toFixed(1)}`;
        if (jumped && i > 0) {
          const [from, to] = sweep === page.rising.cover ? [i - 1, i] : [i, i - 1];
          arrow(x(rainAt(to)), y(sweep[from]), y(sweep[to]));
        }
      });
      make(svg, "path", { class: "curve", d });
    }
  }

  function arrow(at, from, to) {
    const way = Math.sign(to - from);
    const tip = to - 5 * way;
    make(svg, "path", { class: "jump", d: `M${at} ${from + 5 * way}V${tip - 8 * way}` });
    const half = Math.min(4.5, svg.clientWidth / 130); // slimmer where two jumps stand close
    make(svg, "path", { class: "head", d: `M${at} ${tip}l${-half} ${-10 * way}h${2 * half}Z` });
  }

  return {
    layout,
    point(rain, cover, elsewhere) {
      here.setAttribute("cx", x(rain));
      here.setAttribute("cy", y(cover));
      thread.setAttribute("d", `M${x(rain)} ${y(cover)}V${track}`);
      other.style.display = elsewhere === null ? "none" : "";
      if (elsewhere !== null) {
        other.setAttribute("cx", x(rain));
        other.setAttribute("cy", y(elsewhere));
      }
    },
  };
}

const slider = find("rain");
const paint = drawLand(find("land"), page.land);
const chart = drawChart(find("chart"), slider);

let at = indexOf(Number(slider.value)); // the rain the land gets now, as a row of the sweeps
let goal = at; // the rain the slider asks for
let sweep = "rising"; // the sweep the land is on; it matters only inside a window
let lag = {}; // how far the picture still is from the settled state, after a jump
let tour = null; // rains still to visit, while the page shows the jump itself
let last = 0;
let running = false;

function settled() {
  const land = page[sweep];
  const closed = land.name[at] === "forest";
  return {
    wet: rainAt(at) / rainAt(count - 1),
    grass: land.grass[at],
    fire: land.fire[at],
    cover: land.cover[at],
    open: closed ? 0 : land.crowns[at],
    closed: closed ? land.crowns[at] : 0,
  };
}

// Rain changes one step at a time, so the land passes every state on the way and no jump is
// skipped. Where a window opens, the land stays on the side it came from. Across a jump the
// picture keeps its sizes for a moment, and the difference then fades.
function walk(steps) {
  for (let i = 0; i < steps && at !== goal; i += 1) {
    const before = settled();
    const next = at + Math.sign(goal - at);
    if (windowAt(next) && !windowAt(at)) sweep = next > at ? "rising" : "falling";
    at = next;
    const after = settled();
    if (Math.abs(after.cover - before.cover) < JUMP) continue;
    for (const key of Object.keys(after)) lag[key] = (lag[key] ?? 0) + before[key] - after[key];
  }
}

function describe() {
  const name = page[sweep].name[at];
  const tag = find("name");
  find("amount").textContent = written(rainAt(at));
  if (tag.textContent !== name) tag.textContent = name;
  tag.className = `pill ${ROLE[name]}`;
  const why = windowAt(at) ? `${WHY[name]} ${ALSO[name]}` : WHY[name];
  if (find("why").textContent !== why) find("why").textContent = why;
  slider.setAttribute("aria-valuetext", `${written(rainAt(goal))} millimeters a year`);
}

function draw() {
  const other = sweep === "rising" ? "falling" : "rising";
  const drawn = settled();
  for (const key of Object.keys(lag)) drawn[key] = Math.max(0, drawn[key] + lag[key]);
  paint(drawn);
  chart.point(rainAt(at), drawn.cover, windowAt(at) ? page[other].cover[at] : null);
  describe();
}

function frame(now) {
  const passed = Math.min(0.05, (now - last) / 1000);
  last = now;
  walk(calm.matches ? count : Math.ceil((tour ? SHOW_PACE : PACE) * passed));
  if (tour) slider.value = rainAt(at);
  for (const key of Object.keys(lag)) lag[key] *= calm.matches ? 0 : Math.exp(-passed / SETTLE);
  if (Math.abs(lag.cover ?? 0) < 0.1) lag = {};
  draw();
  running = at !== goal || lag.cover !== undefined;
  if (running) requestAnimationFrame(frame);
  else if (tour) nextStop();
}

function visit(rain) {
  goal = indexOf(rain);
  if (running) return;
  running = true;
  last = performance.now();
  requestAnimationFrame(frame);
}

function nextStop() {
  const stops = tour;
  if (stops.length === 0) tour = null;
  else setTimeout(() => tour === stops && visit(stops.shift()), PAUSE);
}

slider.addEventListener("input", () => {
  tour = null;
  visit(Number(slider.value));
});
find("play").addEventListener("click", () => {
  find("land").scrollIntoView({ behavior: calm.matches ? "auto" : "smooth", block: "center" });
  // Savanna first, then past the jump, and back. A forest has to dry out to savanna before.
  tour = page[sweep].name[at] === "forest" ? [1100, 1700, 1100] : [1700, 1100];
  visit(page[sweep].name[at] === "forest" ? 700 : 1100);
});

function fit() {
  chart.layout();
  draw();
}
fit();
new ResizeObserver(fit).observe(find("graph"));
