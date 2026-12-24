// One viewer for every building: ?b=<building-id>. Everything shown comes from that building's data.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { cutGlb } from "./glb.js";
import { loadLandscape } from "./landscape.js";

// Auto-rotate runs by default and a click or drag STOPS it. Set to false to make a click start it instead.
const CLICK_STOPS_ROTATION = true;
const RESUME_AFTER_MS = 8000;
const FADE_MS = 300;
const GHOST_OPACITY = 0.55;
const FLOOR_SCALE = 1.8; // display floor size relative to the footprint
const LEVELS = ["documented", "bracketed", "inferred", "guessed"]; // strongest first
const THIS_YEAR = new Date().getFullYear();
const SCHEMA = 1; // the data format this page reads: keep equal to SCHEMA_VERSION in src/bldg/data.py
const OUT = window.BLDG_OUT ?? "../out"; // viewer/config.js sets it when the models are served from a bucket
// Picture quality, chosen in Settings (kept in localStorage) or with ?q=low|medium|high. None of them traces rays.
//   low: as cheap as it gets: one pixel per CSS pixel, a small shadow map with little softening, a studio
//   environment light.
//   medium: a sky environment light (blue from above, a darker ground bounce), a larger, softer shadow map, up to 1.5
//   pixels per CSS pixel.
//   high: medium plus ambient occlusion (GTAO: corners, joints and the ground under the walls darken as they do in
//   daylight) and multisampled anti-aliasing, through a post-processing pass, at up to 2 pixels per CSS pixel.
// Every quality draws a frame only when something changed, and redraws the shadow map only when the parts, the cut or
// the light changed: an idle page costs next to nothing.
const QUALITIES = ["low", "medium", "high"];
const QUALITY = {
  low: { pixels: 1, shadow: 1024, radius: 1, env: "room", ao: false, light: { sky: 0.7, skyIn: 0.55, env: 0.32, envIn: 0.22 } },
  medium: { pixels: 1.5, shadow: 4096, radius: 9, env: "sky", ao: false, light: { sky: 0.45, skyIn: 0.4, env: 0.62, envIn: 0.36 } },
  high: { pixels: 2, shadow: 4096, radius: 9, env: "sky", ao: true, light: { sky: 0.45, skyIn: 0.4, env: 0.72, envIn: 0.42 } },
};

const $ = (id) => document.getElementById(id);
const id = new URLSearchParams(location.search).get("b"); // index.html only loads this file when it is a valid id
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
const narrow = matchMedia("(max-width: 760px)");
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

/** The one lifespan rule, the same as the build's --date: valid_from <= year < valid_to, null = still standing. */
const alive = (c, year) => c.valid_from <= year && (c.valid_to == null || year < c.valid_to);

/** Make an element. Text is always set as text, never as HTML. */
function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children.filter((c) => c != null && c !== ""));
  return node;
}
const mark = (level) => el("span", { className: `mark ${level}`, title: level, role: "img", ariaLabel: level });
const getJson = async (url) => {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
  return r.json();
};
const getFile = async (url) => {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
  return r.arrayBuffer();
};
const say = (text) => { $("message").textContent = text; $("message").hidden = !text; };

open(id).catch((e) => {
  console.error(e);
  say(`Could not load "${id}": ${e.message}. If it is not built yet, run: bldg build --timeline --building ${id}`);
});

async function open(id) {
  say("Loading");
  const [{ building, sources, claims, components }, manifest, glb] = await Promise.all([
    getJson(`${OUT}/${id}/data.json`), // written by `bldg build`: all of the building's data in one file
    getJson(`${OUT}/${id}/manifest.json`),
    getFile(`${OUT}/${id}/timeline.glb`),
  ]);
  if (building.schema_version !== SCHEMA || (manifest.schema_version != null && manifest.schema_version !== SCHEMA)) { // a manifest from before the field existed is accepted
    throw new Error(`the data is format ${building.schema_version ?? "unknown"} and the model was built from format ${manifest.schema_version ?? "unknown"}, but this page reads format ${SCHEMA}. Rebuild with the latest code`);
  }
  const gltf = await new GLTFLoader().parseAsync(glb, "");
  say("");
  $("name").textContent = building.name;
  document.title = `${building.name} | BLDG`;

  const level = Object.fromEntries(manifest.components.map((c) => [c.component, c.level]));
  const parts = components.filter((c) => c.id in level).map((c) => ({ ...c, level: level[c.id] }));
  const gone = parts.every((p) => p.valid_to != null);
  $("address").append(building.address, gone ? el("br") : "", gone ? "No longer standing" : "");
  const at = building.location; // where the model's origin is on Earth; the link lets anyone check the pin on a map
  if (at) {
    $("address").append(el("br"), el("a", { href: `https://www.openstreetmap.org/?mlat=${at.lat}&mlon=${at.lon}#map=20/${at.lat}/${at.lon}`, target: "_blank", rel: "noopener",
      title: `The model's origin: ${at.origin}. Accurate to about ${at.accuracy_m} m; the model's +Y axis points ${at.bearing_deg} degrees clockwise from north.` }, `${at.lat}, ${at.lon}`),
      ...(at.elevation ? [el("span", { title: `The model's height 0 above sea level, ${at.elevation.level}, to about ${at.elevation.accuracy_m} m. ${at.elevation.datum}` }, `, ${at.elevation.height_m} m above sea level`)] : []));
  }
  const data = { building, parts, sources, claims: new Map(claims.map((c) => [c.id, c])), sourceById: new Map(sources.map((s) => [s.id, s])) };

  // The real ground, when the data says how high the building stands (docs/viewer-spec.md, "Landscape"). It comes in behind
  // the building when it is ready; without it, or with ?land=0 (photo overlays), the building stands on the plain floor.
  const asked = new URLSearchParams(location.search), wantLand = Boolean(at?.elevation) && asked.get("land") !== "0";
  const scene = createScene(gltf.scene, building, wantLand);
  if (wantLand) {
    scene.addLandscape(`${OUT}/${id}/landscape.glb`, asked.has("cover")).then((land) => {
      $("land-row").hidden = !land;
      document.body.classList.toggle("land", Boolean(land)); // text over daylight: style.css darkens behind it
      if (land) $("about").append(el("p", { className: "credit" }, "Ground: ", ...land.info.credits.flatMap((c, i) => [i ? ", " : "", el("a", { href: c.url, target: "_blank", rel: "noopener", textContent: c.name })]), ". Its color is not evidence."));
    });
  }
  $("timeline").hidden = $("panel").hidden = false;
  const panel = createPanel(data, (part, row) => select(part, row));
  panel.onDownload = (ids) => download(glb, building, ids, year, parts);
  let year = null, selected = null;

  function select(partId, row) { // `row` is the panel row that was clicked, if any; clicking an open one closes it
    selected = row?.open ? null : partId;
    scene.select(selected);
    const shown = panel.select(selected, row);
    if (selected && !narrow.matches) panel.toggle(true);
    if (!row) panel.reveal(shown);
  }
  scene.onPick = (partId) => select(partId);

  const timeline = createTimeline(parts, building.history ?? [], (y) => {
    year = y;
    if (selected && !alive(parts.find((p) => p.id === selected), y)) { selected = null; scene.select(null); }
    scene.showYear(y);
    panel.showYear(y, selected);
  });

  panel.onYear = timeline.go;
  const askedYear = Number(new URLSearchParams(location.search).get("y")); // ?y=1930 opens that year (bldg shot uses it)
  if (askedYear) timeline.go(askedYear);
  bindSettings(scene);
  $("open-settings").addEventListener("click", () => { // Settings from the 3D view: open the panel at it
    panel.toggle(true);
    $("settings-box").open = true;
    requestAnimationFrame(() => $("settings-box").scrollIntoView({ block: "start", behavior: reducedMotion ? "auto" : "smooth" }));
  });
  bindViews(scene, building.interior);
  const inset = () => { // the panel covers the right side, or the bottom on a phone
    if (document.body.classList.contains("cover")) return scene.setInset(0, 0); // only the model: a resize must not slide it (bldg overlays resizes between photos)
    const open = $("panel").classList.contains("open"), low = narrow.matches;
    scene.setInset(open && !low ? $("panel").offsetWidth : 0, $("timeline").offsetHeight + (open && low ? innerHeight * 0.52 : 0)); // 52vh in style.css
  };
  panel.onToggle = inset;
  narrow.addEventListener("change", inset);
  panel.toggle(!narrow.matches && innerHeight > 500);
  if (new URLSearchParams(location.search).has("cover")) { // only the model, to take the homepage picture
    document.body.classList.add("cover");
    scene.spin.wanted = false;
    panel.onToggle = () => {};
    scene.setInset(0, 0);
  }

  let last = performance.now();
  (function frame(now) {
    const dt = clamp((now - last) / 1000, 0, 0.1);
    last = now;
    timeline.tick(dt);
    scene.tick(dt);
    requestAnimationFrame(frame);
  })(last);
}

/** Save parts as one GLB. `ids` null means the whole building as it stood in that year. */
function download(glb, building, ids, year, parts) {
  const alike = new Set(ids ?? parts.filter((p) => alive(p, year)).map((p) => p.id));
  const what = ids == null ? "" : ids.length === 1 ? `-${ids[0]}` : `-${ids.length}-parts`;
  const file = cutGlb(glb, (extras) => alike.has(extras.component_id), { building: building.name, address: building.address, year });
  const url = URL.createObjectURL(new Blob([file], { type: "model/gltf-binary" }));
  el("a", { href: url, download: `${building.id}-${year}${what}.glb` }).click();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
}

/* ---------- 3D ---------- */

function createScene(model, { orientation, seen_from, interior }, wantLand) {
  const canvas = $("scene");
  // An ordinary depth buffer: faces that would flicker are kept out of the model by `bldg check --overlaps` at build
  // time, and the near and far planes are fitted to each view (clip below), which keeps the depth precise.
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  renderer.setClearColor(0x0a0a0a);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.autoUpdate = false; // redrawn only when something that casts or cuts changed (reshadow)
  renderer.localClippingEnabled = true; // for the cutaway
  renderer.shadowMap.type = THREE.PCFShadowMap;
  // Light that reads as daylight without costing much: a soft environment for the shade (made once, not per frame),
  // one sun that casts shadows, filmic tone mapping so bright walls and dark arches both keep detail.
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0a0a0a); // as well as the clear color: post-processing targets get it in their own colour space
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envs = { room: pmrem.fromScene(new RoomEnvironment(), 0.04).texture, sky: pmrem.fromScene(skyDome(), 0).texture };
  scene.environment = envs.room;
  scene.environmentIntensity = 0.32;
  pmrem.dispose();
  const camera = new THREE.PerspectiveCamera(32, 1, 0.5, 1000); // near and far are set to fit the building and the view below
  const controls = new OrbitControls(camera, canvas);

  // The GLB puts each component in one node; nodes with several materials become groups.
  const items = new Map();
  model.traverse((node) => {
    if (!node.userData.component_id) return;
    const item = { node, data: node.userData, materials: [], edges: [], lines: [], opacity: 0, target: 0 };
    const meshes = [];
    node.traverse((m) => m.isMesh && meshes.push(m));
    for (const mesh of meshes) {
      mesh.material = mesh.material.clone(); // each part fades on its own
      mesh.castShadow = mesh.receiveShadow = true;
      const line = new THREE.LineSegments(new THREE.EdgesGeometry(mesh.geometry, 30), new THREE.LineBasicMaterial({ transparent: true }));
      line.raycast = () => {};
      line.visible = false; // outlines only on the selected part: everywhere, they make the model look drawn
      mesh.add(line);
      mesh.material.userData.glow = mesh.material.emissive.clone(); // lamps and lit windows
      item.materials.push(mesh.material);
      item.edges.push(line.material);
      item.lines.push(line);
    }
    items.set(item.data.component_id, item);
  });
  scene.add(model);

  const box = new THREE.Box3().setFromObject(model);
  const size = box.getSize(new THREE.Vector3()), center = box.getCenter(new THREE.Vector3());
  model.position.set(-center.x, 0, -center.z);
  const reach = Math.hypot(size.x, size.z), radius = (Math.max(size.x, size.z) * FLOOR_SCALE) / 2;
  let floor = null, land = null, cutStale = true; // land: the real ground around it (landscape.js), or null
  const showFloor = () => { floor ??= addFloor(scene, radius, model, box.min.y); floor.visible = !land?.group.visible; };
  if (!wantLand) showFloor();

  const sky = new THREE.HemisphereLight(0xdfe8f5, 0x5e5247, 0.7); // cool sky above, warm ground bounce below
  scene.add(sky);
  // The first view is a corner view: mostly the front, partly one side. The light comes from the same corner.
  const facing = /faces\D*?\b(north|south|east|west)/i.exec(orientation)?.[1].toLowerCase(); // same rule as build_scene.py
  const compass = { north: [0, -1], south: [0, 1], east: [1, 0], west: [-1, 0] };
  const front = compass[facing] ?? compass.north;
  const side = (seen_from ?? "").split("-").map((w) => compass[w]).find((v) => v && v[0] * front[0] + v[1] * front[1] === 0) ?? [front[1], -front[0]];
  const corner = (f, s, up) => new THREE.Vector3(front[0] * f + side[0] * s, up, front[1] * f + side[1] * s);

  const key = new THREE.DirectionalLight(0xfff1de, 3.2); // the sun, a little warm
  key.position.copy(corner(0.65, 0.5, 0.9)).multiplyScalar(reach);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  key.shadow.radius = 6;
  key.shadow.normalBias = 0.12; // enough to stop speckle on the roof slopes
  key.shadow.bias = -0.0008;
  const cast = reach * 0.8 + size.y; // tall parts throw long shadows
  Object.assign(key.shadow.camera, { left: -cast, right: cast, top: cast, bottom: -cast, near: 0.1, far: reach * 3 });
  const fill = new THREE.DirectionalLight(0xdfe8f5, 0.35);
  fill.position.copy(corner(-1, -1, 0.5)).multiplyScalar(reach);
  scene.add(key, fill);

  controls.enableDamping = true;
  controls.dampingFactor = 0.06;
  controls.enablePan = false;
  controls.minPolarAngle = 0.15;
  controls.maxPolarAngle = Math.PI / 2 - 0.04; // stay above the floor
  controls.minDistance = reach * 0.6;
  const farthest = wantLand ? Math.min(1200, reach * 8) : reach * 4; // the ground near the building reaches 1.6 km
  controls.maxDistance = farthest;
  controls.target.set(0, size.y * 0.42, 0);
  // The depth range: the near plane as far out as the view allows (close up when you walk, further out when you orbit),
  // the far plane just past what can be seen from there (the floor's edge from the furthest the orbit may go).
  const clip = (near, far = reach * 10 + radius * 2) => {
    camera.near = near;
    camera.far = land ? Math.max(far, 5000) : far; // beyond that the landscape has its own depth range
    camera.updateProjectionMatrix();
    invalidate();
  };
  // Draw only when needed: a frame is drawn when the camera moved, a part faded, a setting changed or the window
  // resized, and the shadow map is redrawn only when what casts shadows changed.
  let dirty = true;
  const invalidate = () => { dirty = true; };
  const reshadow = () => { renderer.shadowMap.needsUpdate = cutStale = dirty = true; }; // the ground is cut by the same parts that cast shadows
  clip(Math.max(0.2, reach * 0.02));

  let inset = { x: 0, y: 0 }, insetTarget = { x: 0, y: 0 };
  let width = 1, height = 1;
  function resetView() {
    if (api.fixed) return; // a camera put exactly for a photo stays where it is
    const free = (width - insetTarget.x) / Math.max(1, height - insetTarget.y);
    const distance = (reach * 0.56 + Math.max(0, size.y - reach * 0.3) * 0.35) / Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) / Math.min(1, free * 0.8);
    controls.maxDistance = Math.max(farthest, distance * 1.5);
    camera.position.copy(corner(0.9, 0.62, 0.42)).normalize().multiplyScalar(distance).add(controls.target);
    controls.update();
  }
  let framed = false;
  const fit = () => { // the canvas's size and pixel density for this window and quality
    renderer.setPixelRatio(Math.min(devicePixelRatio, QUALITY[api.quality].pixels));
    renderer.setSize(width, height, false);
    post?.composer.setPixelRatio(renderer.getPixelRatio());
    post?.composer.setSize(width, height);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
  };
  new ResizeObserver(() => {
    width = canvas.clientWidth;
    height = canvas.clientHeight;
    fit();
    if (!framed) { framed = true; resetView(); }
    draw(); // resizing clears the canvas
    dirty = false;
  }).observe(canvas);

  // Picture quality: what low, medium and high change (QUALITY at the top). The post-processing for high is loaded
  // the first time it is asked for, so low and medium never download it.
  let post = null; // { composer, ao } while high is on
  const draw = () => {
    if (land?.group.visible) {
      if (cutStale) land.cut(model, api.clipping);
      cutStale = false;
      land.aim();
    }
    if (!post) return renderer.render(scene, camera);
    post.ao.normalMaterial.clippingPlanes = api.clipping; // the cutaway: occlusion only from what is drawn
    post.composer.render();
  };
  const setShadow = (size, soft) => {
    if (key.shadow.mapSize.x !== size) {
      key.shadow.mapSize.set(size, size);
      key.shadow.map?.dispose();
      key.shadow.map = null; // made again at the new size on the next frame
    }
    key.shadow.radius = soft;
  };
  async function setQuality(name) {
    const q = QUALITY[name] ?? QUALITY.high;
    api.quality = QUALITY[name] ? name : "high";
    setShadow(q.shadow, q.radius);
    land?.detail(api.quality === "low" ? 2 : 1);
    scene.environment = envs[q.env];
    api.light();
    if (!q.ao && post) {
      post.composer.dispose();
      post = null;
    }
    fit();
    reshadow();
    if (q.ao && !post) {
      const made = await highPass(renderer, scene, camera, width, height, () => land);
      if (api.quality === "high" && made && !post) {
        post = made;
        fit(); // the window may have changed size while it loaded
        reshadow();
      } else made?.composer.dispose();
    }
  }

  // Whether the camera moved since the last frame: position, direction, lens, depth range or the panel's offset.
  const seen = [];
  const moved = () => {
    const now = [...camera.position.toArray(), ...camera.quaternion.toArray(), camera.fov, camera.near, camera.far, camera.aspect, inset.x, inset.y];
    const changed = now.some((v, i) => seen[i] === undefined || Math.abs(v - seen[i]) > 1e-4); // 0.1 mm: the tail of the damping is invisible
    if (changed) now.forEach((v, i) => { seen[i] = v; });
    return changed;
  };

  // Auto-rotate: on by default, pauses while the user is in control.
  const spin = { wanted: !reducedMotion, pausedUntil: 0, started: CLICK_STOPS_ROTATION };
  const touched = () => { spin.started = true; if (CLICK_STOPS_ROTATION) spin.pausedUntil = performance.now() + RESUME_AFTER_MS; };
  let down = null, held = false;
  canvas.addEventListener("pointerdown", (e) => { down = e.isPrimary ? [e.clientX, e.clientY] : null; held = true; touched(); });
  canvas.addEventListener("wheel", touched, { passive: true });
  addEventListener("pointerup", () => { if (held) touched(); held = false; });
  addEventListener("pointercancel", () => { held = false; down = null; });

  const api = {
    onPick: () => {}, controls, spin, resetView, clip, showEvidence: true, fadeGuessed: false, showSite: true, selected: null, year: null, view: "outside", withLand: wantLand,
    quality: "low", clipping: null, invalidate, reshadow,
    setQuality: (name) => setQuality(name),
    light(inside = api.view === "inside") { // the sky and environment light for this quality, less of it indoors
      const l = QUALITY[api.quality].light;
      sky.intensity = inside ? l.skyIn : l.sky;
      scene.environmentIntensity = inside ? l.envIn : l.env; // the soft environment light knows no walls
      invalidate();
    },
    setInset(x, y) { insetTarget = { x, y }; },
    select(partId) { api.selected = partId; invalidate(); },
    showYear(year) { api.year = year; land?.showYear(year); api.refresh(); },
    /** The lowest an eye may be at a point of the scene: a person's height over the ground, or over the plain floor. */
    eyeLevel: (x, z) => (land?.group.visible ? land.heightAt(x, z) : 0) + 1.7,
    async addLandscape(url, still) {
      try {
        const made = await loadLandscape(url, { renderer, scene, camera, origin: model.position, reach, box: box.clone().translate(model.position), sun: key.position.clone().sub(key.target.position), invalidate, still: still || reducedMotion });
        if (made) {
          land = made;
          land.detail(api.quality === "low" ? 2 : 1);
          if (api.year != null) land.showYear(api.year);
          clip(camera.near, camera.far);
          cutStale = true;
        }
      } catch (error) {
        console.warn("bldg: no landscape here, showing the plain floor:", error);
      }
      if (!land) showFloor();
      if (window.bldg) window.bldg.settled = true; // what bldg shot waits for
      return land;
    },
    showLand(on) {
      if (!land) return;
      land.show(on);
      showFloor();
      reshadow();
    },
    refresh() {
      for (const item of items.values()) {
        const shown = alive(item.data, api.year) && (item.data.feature === "building" || api.showSite);
        item.target = !shown ? 0 : api.fadeGuessed && item.data.level === "guessed" ? GHOST_OPACITY : 1; // guesses are drawn solid unless asked
      }
    },
    tick(dt) {
      controls.autoRotate = api.view === "outside" && !mover.active && spin.wanted && spin.started && !held && performance.now() > spin.pausedUntil;
      for (const k of ["x", "y"]) { // the model slides over when the panel opens
        const gap = insetTarget[k] - inset[k];
        inset[k] = Math.abs(gap) < 0.5 ? insetTarget[k] : inset[k] + gap * Math.min(1, dt * 7);
      }
      if (mover.active) mover.tick(dt); else if (!api.fixed) {
        controls.update(dt);
        const lowest = api.eyeLevel(camera.position.x, camera.position.z);
        if (land && camera.position.y < lowest) { // a hill in the way: go over it
          camera.position.y = lowest;
          camera.lookAt(controls.target);
        }
      }
      land?.tick(dt);
      if (moved()) dirty = true;
      const step = reducedMotion ? 1 : (dt * 1000) / FADE_MS;
      for (const [partId, item] of items) {
        const on = partId === api.selected;
        if (item.opacity === item.target && item.on === on) continue; // nothing to change on this part
        const was = item.node.visible;
        item.opacity += clamp(item.target - item.opacity, -step, step);
        item.on = on;
        item.node.visible = item.opacity > 0.01;
        if (item.node.visible !== was || item.opacity === item.target) reshadow(); // a part came or went: its shadow too
        dirty = true;
        const solid = item.opacity > 0.99;
        for (const m of item.materials) {
          if (m.transparent === solid) { m.transparent = !solid; m.needsUpdate = true; }
          m.opacity = item.opacity;
          m.emissive.copy(m.userData.glow);
          if (on) m.emissive.addScalar(0.16);
        }
        for (const m of item.edges) {
          m.color.set(0xffffff);
          m.opacity = item.opacity;
        }
        for (const line of item.lines) line.visible = on;
      }
      if (!dirty) return;
      dirty = false;
      camera.setViewOffset(width, height, inset.x / 2, inset.y / 2, width, height); // center the model in the free area
      draw();
    },
  };

  const mover = api.mover = createMover({ camera, canvas, api });
  const views = createViews({ interior, model, box, size, reach, scene, sky, camera, controls, items, spin, api, mover });

  const ray = new THREE.Raycaster();
  canvas.addEventListener("pointerup", (e) => {
    if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 5) return;
    const [x, y] = mover.isLocked() ? [(width - inset.x) / 2, (height - inset.y) / 2] : [e.clientX, e.clientY]; // locked: what the dot points at
    ray.setFromCamera(new THREE.Vector2((x / width) * 2 - 1, 1 - (y / height) * 2), camera);
    const hit = ray.intersectObject(model).find((h) => partOf(h.object)?.target > 0 && !views.hidden(h.point));
    api.onPick(hit ? partOf(hit.object).data.component_id : null);
  });
  const partOf = (node) => { while (node && !node.userData.component_id) node = node.parent; return node && items.get(node.userData.component_id); };
  // Put the camera at a point of the model (meters, Z up, as in the data) looking at another: how bldg shot matches a photo.
  api.look = (from, at, inside = false, fov = null) => {
    const point = ([x, y, z]) => new THREE.Vector3(x, z, -y).add(model.position);
    const eye = point(from), target = point(at);
    const lens = () => { if (fov) { camera.fov = fov; camera.updateProjectionMatrix(); } };
    if (inside) {
      api.setView("inside", true);
      mover.start(eye, target.clone().sub(eye), { slowest: 0.5, usual: 3, fastest: 9, level: false, keep() {} });
      lens();
      return;
    }
    lens();
    clip(0.2);
    invalidate();
    spin.wanted = false;
    api.fixed = true; // an exact camera for comparing with a photo: the orbit controls would lift a camera that looks up
    controls.enabled = false;
    controls.target.copy(target);
    camera.position.copy(eye);
    camera.lookAt(target);
  };
  if (/[?&](debug|cover)\b/.test(location.search)) window.bldg = { api, items, land: () => land, settled: !wantLand,  camera, scene, size, renderer, post: () => post, frames: () => renderer.info.render.frame }; // for tests and the console
  return api;
}

/**
 * The second way to get around: move with the keys instead of turning around the middle.
 * W A S D or the arrow keys move, Space goes up and Shift down, dragging looks around, the wheel sets the speed. Both the area and the speed have limits.
 * Escape locks the mouse: the cursor disappears and moving the mouse alone looks around. Escape again frees it.
 */
function createMover({ camera, canvas, api }) {
  const KEYS = { KeyW: "forward", ArrowUp: "forward", KeyS: "back", ArrowDown: "back", KeyA: "left", ArrowLeft: "left", KeyD: "right", ArrowRight: "right",
    Space: "up", ShiftLeft: "down", ShiftRight: "down" };
  const eye = new THREE.Vector3(), velocity = new THREE.Vector3(), wish = new THREE.Vector3();
  const held = new Map(); // what is pressed, a key or a button on the screen -> its direction
  let yaw = 0, tilt = 0, drag = null, area = null, share = 0.5; // share: where the speed is between the slowest and the fastest
  const speed = () => area.slowest * (area.fastest / area.slowest) ** share;

  const mover = {
    active: false,
    onSpeed: () => {}, onLock: () => {}, // onLock gets "free", "waiting" or "locked"
    /** `area`: keep(eye) holds the eye inside the limits, `level` keeps your height when you look up or down. */
    start(from, look, limits) {
      area = limits;
      eye.copy(from);
      area.keep(eye);
      yaw = Math.atan2(look.x, look.z);
      tilt = clamp(Math.atan2(look.y, Math.hypot(look.x, look.z)), -1.4, 1.4);
      mover.stop();
      mover.active = true;
      mover.setSpeed(Math.log(area.usual / area.slowest) / Math.log(area.fastest / area.slowest));
    },
    end() { mover.active = false; mover.stop(); waiting = false; if (locked()) document.exitPointerLock(); else mover.onLock("free"); },
    stop() { held.clear(); velocity.set(0, 0, 0); drag = null; },
    press(what, direction) { if (mover.active) held.set(what, direction); },
    release(what) { held.delete(what); },
    setSpeed(value) { share = clamp(value, 0, 1); mover.onSpeed(share, speed()); },
    tick(dt) {
      const on = (direction) => [...held.values()].includes(direction) ? 1 : 0;
      const ahead = on("forward") - on("back"), aside = on("right") - on("left"), rise = on("up") - on("down");
      const lift = area.level ? 0 : tilt;
      wish.set(Math.sin(yaw) * Math.cos(lift) * ahead - Math.cos(yaw) * aside, Math.sin(lift) * ahead + rise, Math.cos(yaw) * Math.cos(lift) * ahead + Math.sin(yaw) * aside);
      if (wish.lengthSq()) wish.normalize().multiplyScalar(speed()); // a diagonal is not faster
      velocity.lerp(wish, reducedMotion ? 1 : 1 - Math.exp(-dt * 10));
      eye.addScaledVector(velocity, dt);
      area.keep(eye);
      camera.position.copy(eye);
      camera.lookAt(eye.x + Math.sin(yaw) * Math.cos(tilt), eye.y + Math.sin(tilt), eye.z + Math.cos(yaw) * Math.cos(tilt));
    },
  };

  // A browser refuses to lock the mouse when Escape is all that was pressed for a while, or right after Escape freed it.
  // Then we wait for the next click or key and lock it there.
  let waiting = false, freedAt = -Infinity;
  const locked = () => document.pointerLockElement === canvas;
  const refused = () => { if (mover.active && !locked()) { waiting = true; mover.onLock("waiting"); } };
  const lock = () => {
    if (canvas.requestPointerLock) Promise.resolve(canvas.requestPointerLock()).catch(refused);
  };
  document.addEventListener("pointerlockerror", refused);
  document.addEventListener("pointerlockchange", () => {
    if (locked() && !mover.active) return document.exitPointerLock(); // the mode ended while the browser was still locking
    if (!locked()) freedAt = performance.now();
    waiting = false;
    drag = null;
    mover.onLock(locked() ? "locked" : "free");
  });
  mover.isLocked = locked;
  addEventListener("keydown", (e) => {
    if (!mover.active || e.repeat) return;
    if (e.key === "Escape") {
      if (locked()) document.exitPointerLock();
      else if (performance.now() - freedAt > 250) lock(); // sooner, it is the same press that just freed the mouse
    } else if (waiting && !e.metaKey && !e.ctrlKey && !e.altKey) lock();
  });
  canvas.addEventListener("click", () => { if (mover.active && waiting) lock(); });

  const look = (dx, dy, turn) => { // right looks right, up looks up
    yaw -= dx * turn;
    tilt = clamp(tilt - dy * turn, -1.4, 1.4);
  };
  document.addEventListener("mousemove", (e) => { // now and then a browser reports one huge jump while locked
    if (mover.active && locked()) look(clamp(e.movementX, -150, 150), clamp(e.movementY, -150, 150), 0.0022);
  });

  addEventListener("keydown", (e) => {
    const direction = KEYS[e.code];
    if (!mover.active || !direction || e.metaKey || e.ctrlKey || e.altKey) return;
    if (/^(Arrow|Shift)/.test(e.code) && e.target.matches?.("#ruler, input[type=range]")) return; // these use the keys themselves
    e.preventDefault(); // for Space: no press on the button that was clicked last; Enter still works there
    mover.press(e.code, direction);
  });
  addEventListener("keyup", (e) => {
    if (mover.active && e.code === "Space") e.preventDefault(); // Firefox presses buttons on keyup
    if (e.key === "Meta") held.clear(); else mover.release(e.code);
  }); // a Mac sends no keyup while cmd is down
  addEventListener("blur", () => held.clear());
  document.addEventListener("visibilitychange", () => held.clear());

  canvas.addEventListener("pointerdown", (e) => { if (mover.active && !drag && !locked()) drag = { id: e.pointerId, x: e.clientX, y: e.clientY }; });
  canvas.addEventListener("pointermove", (e) => {
    if (drag?.id !== e.pointerId) return;
    if (!e.buttons) return void (drag = null); // let go outside the window
    look(e.clientX - drag.x, e.clientY - drag.y, THREE.MathUtils.degToRad(camera.fov) / canvas.clientHeight);
    Object.assign(drag, { x: e.clientX, y: e.clientY });
  });
  for (const type of ["pointerup", "pointercancel"]) addEventListener(type, (e) => { if (drag?.id === e.pointerId) drag = null; });
  addEventListener("wheel", (e) => { // also over the buttons, where the pointer still is after turning this on
    if (!mover.active || e.target.closest?.("#panel, #timeline")) return;
    e.preventDefault();
    mover.setSpeed(share - clamp((e.deltaY || e.deltaX) * (e.deltaMode ? 16 : 1), -120, 120) * 0.0006); // deltaX: what some browsers send while shift is down
  }, { passive: false });
  // A slider or the ruler keeps the focus after a click, and would then eat the arrow keys.
  addEventListener("pointerup", () => { if (mover.active && document.activeElement?.matches("#ruler, input[type=range]")) document.activeElement.blur(); });
  addEventListener("click", (e) => { if (mover.active && e.detail) document.activeElement?.closest("#ways button")?.blur(); }); // no focus box after a mouse click
  return mover;
}

/**
 * Puts the camera in one of the views and one of the two ways to get around.
 * Views: "outside" for every building; "cutaway" and "inside" when building.json has an `interior`, which gives
 * the eye, the point it looks at and the floor area you can walk, in model meters.
 */
function createViews({ interior, model, box, size, reach, scene, sky, camera, controls, items, spin, api, mover }) {
  const at = ([x, y, z = 0]) => new THREE.Vector3(x, z, -y).add(model.position);
  const south = box.max.z + model.position.z, north = box.min.z + model.position.z;
  const cut = new THREE.Plane(new THREE.Vector3(0, 0, -1), 0); // keeps what lies north of it
  const fov = camera.fov, near = controls.minDistance, middle = controls.target.y;
  const [low, high] = (interior?.walk ?? []).map((p) => at(p));
  // Two warm lamps in the room, a third of the way up to the ceiling, dimmer under a low ceiling so it does not wash out
  const lampHeight = interior && interior.eye[2] + 0.35 * ((interior.ceiling ?? interior.eye[2] + 17) - interior.eye[2]);
  const lampPower = interior && Math.min(26, 26 * (((interior.ceiling ?? lampHeight + 9) - lampHeight) / 9) ** 2);
  const lamps = !interior ? [] : [0.25, 0.75].map((f) => {
    const lamp = new THREE.PointLight(0xffe2b8, 0, 0, 1.4);
    lamp.position.lerpVectors(low, high, f).setComponent(2, at(interior.eye).z).setComponent(1, lampHeight);
    scene.add(lamp);
    return lamp;
  });

  // Outside you can go as far as the edge of the dark and as high as you need to look down on the roof.
  const range = Math.max(reach * 1.6, api.withLand ? Math.min(1000, reach * 5) : 0), ceiling = Math.max(size.y * 1.4, reach * 0.9) * (api.withLand ? 2 : 1);
  const outdoors = {
    slowest: 1, usual: Math.max(2, reach * 0.12), fastest: Math.max(6, reach * 0.5), level: false,
    keep(eye) {
      const far = Math.hypot(eye.x, eye.z) / range;
      if (far > 1) { eye.x /= far; eye.z /= far; }
      eye.y = clamp(eye.y, api.eyeLevel(eye.x, eye.z), ceiling);
    },
  };
  const indoors = interior && {
    slowest: 0.5, usual: 3, fastest: 9, level: true,
    keep(eye) {
      eye.x = clamp(eye.x, Math.min(low.x, high.x), Math.max(low.x, high.x));
      eye.z = clamp(eye.z, Math.min(low.z, high.z), Math.max(low.z, high.z));
      eye.y = clamp(eye.y, interior.eye[2], interior.ceiling ?? interior.eye[2]);
    },
  };

  api.firstCut = interior && (south - (interior.cut == null ? low.z + 0.3 : at([0, interior.cut]).z)) / (south - north); // opens the near side of the main room, or at the line `cut` gives
  api.setCut = (share) => { cut.constant = south + (north - south) * share; api.reshadow(); };
  api.setView = (view, moving) => {
    const before = api.view, inside = view === "inside", open = view === "cutaway";
    api.view = view;
    mover.end();
    controls.enabled = !moving;
    controls.minDistance = open ? reach * 0.2 : near;
    controls.target.set(0, open ? interior.target[2] + 3 : middle, 0); // look at the rooms, not at the middle of a tower
    document.body.classList.toggle("moving", moving);
    camera.fov = fov;
    api.light(inside);
    for (const lamp of lamps) lamp.intensity = inside ? lampPower : 0;
    api.clipping = open ? [cut] : null;
    if (moving && inside) api.clip(0.05, reach * 2); // a room and what shows through its windows
    else if (moving) api.clip(0.1, reach * 4);       // walking round outside: as far as the walk may go, and the floor
    else api.clip(Math.max(0.2, reach * (open ? 0.01 : 0.02)));
    api.reshadow(); // the cut also cuts shadows
    if (open !== (before === "cutaway")) {
      for (const item of items.values()) {
        for (const m of [...item.materials, ...item.edges]) {
          m.clippingPlanes = open ? [cut] : null;
          m.clipShadows = open;
          m.needsUpdate = true;
        }
      }
    }
    api.resetView(); // the distance that fits this window
    if (open) {
      const fits = camera.position.distanceTo(controls.target);
      camera.position.set(0.12, 0.16, 1).normalize().multiplyScalar(fits * 0.62).add(controls.target);
      controls.update();
    }
    if (moving) {
      camera.fov = 62;
      if (inside) mover.start(at(interior.eye), at(interior.target).sub(at(interior.eye)), indoors);
      else { // a wider lens from closer by, so the building keeps its size on the screen
        const away = camera.position.clone().sub(controls.target);
        const closer = Math.tan(THREE.MathUtils.degToRad(fov / 2)) / Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
        const from = away.clone().multiplyScalar(closer).add(controls.target);
        mover.start(from, away.negate(), outdoors);
      }
    }
    camera.updateProjectionMatrix();
    spin.pausedUntil = 0;
  };
  return { hidden: (point) => api.view === "cutaway" && cut.distanceToPoint(point) < 0 };
}

/** The daylight the medium and high qualities light with: a sky dome, blue overhead, pale at the horizon, a darker
 *  warm ground below, so tops and sunny sides get sky light and undersides only the ground's bounce. The background
 *  stays the page's dark; this only lights. */
function skyDome() {
  const scene = new THREE.Scene();
  const material = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    vertexShader: "varying vec3 vDir; void main() { vDir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
    fragmentShader: `varying vec3 vDir;
      void main() {
        float h = normalize(vDir).y;
        vec3 zenith = vec3(0.32, 0.47, 0.8), horizon = vec3(0.86, 0.87, 0.88), ground = vec3(0.25, 0.22, 0.19);
        vec3 c = h > 0.0 ? mix(horizon, zenith, pow(h, 0.55)) : mix(horizon * 0.5, ground, pow(-h, 0.35));
        gl_FragColor = vec4(c, 1.0);
      }`,
  });
  scene.add(new THREE.Mesh(new THREE.SphereGeometry(10, 48, 24), material));
  return scene;
}

/**
 * The high quality's post-processing: the scene drawn multisampled into a half-float target, ambient occlusion
 * (three's GTAOPass, denoised), then tone mapping and colour (OutputPass). Returns null, and the page stays on the
 * medium look, if a part fails to load or cannot be fitted.
 */
async function highPass(renderer, scene, camera, width, height, getLand) {
  try {
    const base = "three/addons/postprocessing/";
    const [{ EffectComposer }, { RenderPass }, { GTAOPass }, { OutputPass }] = await Promise.all(
      ["EffectComposer", "RenderPass", "GTAOPass", "OutputPass"].map((name) => import(`${base}${name}.js`)));
    const ratio = renderer.getPixelRatio();
    const target = new THREE.WebGLRenderTarget(width * ratio, height * ratio, { type: THREE.HalfFloatType, samples: ratio >= 1.5 ? 2 : 4 });
    const composer = new EffectComposer(renderer, target);
    composer.setPixelRatio(ratio);
    composer.setSize(width, height);
    composer.addPass(new RenderPass(scene, camera));
    const ao = new GTAOPass(scene, camera, width * ratio, height * ratio);
    // Meters: a reach of nearly two metres darkens the inside of corners, under cornices and along the foot of the walls.
    ao.updateGtaoMaterial({ radius: 1.8, distanceExponent: 1.6, thickness: 3, scale: 1.9, samples: 16, distanceFallOff: 1, screenSpaceRadius: false });
    // Far off, where that reach is only a few pixels, the pass would gray flat ground evenly and stop short at the far grids: it fades out.
    ao.gtaoMaterial.fragmentShader = ao.gtaoMaterial.fragmentShader.replace("ao = pow(ao, scale);",
      "ao = mix(1.0, pow(ao, scale), smoothstep(3.0, 14.0, radius * cameraProjectionMatrix[1][1] * resolution.y * 0.5 / max(-viewPos.z, 0.1)));");
    ao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 6, rings: 2, samples: 16 });
    ao.blendIntensity = 1;
    ao.normalMaterial.side = THREE.DoubleSide; // as the model's materials are: a cut must show the same faces to the AO as to the eye
    composer.addPass(ao);
    const plain = ao._renderOverride.bind(ao); // the ground takes part in the occlusion with the building's cut in it
    ao._renderOverride = (gl, material, buffer, ...rest) => {
      const land = getLand()?.group.visible ? getLand() : null;
      const own = land ? land.parts.filter((o) => o.visible) : [];
      for (const o of own) o.visible = false;
      plain(gl, material, buffer, ...rest);
      for (const o of own) o.visible = true;
      if (!land) return;
      const auto = gl.autoClear;
      gl.autoClear = false;
      gl.setRenderTarget(buffer);
      gl.render(land.normals, camera);
      gl.autoClear = auto;
    };
    composer.addPass(new OutputPass());
    const dispose = composer.dispose.bind(composer);
    composer.dispose = () => { ao.dispose(); dispose(); };
    return { composer, ao };
  } catch (error) {
    console.warn("bldg: high quality is not available here, staying on medium:", error);
    return null;
  }
}

/** The museum plinth: a soft pool of light that spreads out and melts into the background. Drawn here, never part
 *  of the model. The fade follows a bell curve and reaches the background's own #0a0a0a just inside the disc's edge,
 *  the disc skips tone mapping so that tone matches the clear color exactly (no rim), and a little noise hides the
 *  banding a dark 8-bit gradient would show. */
/** The display floor, at street level (y 0) in every view. Where the model goes below the street it is cut open, with a
 * second floor at the model's foot, so it never runs through a sunken room. */
function addFloor(scene, radius, model, lowest) {
  const n = 1024, c = el("canvas", { width: n, height: n }), g = c.getContext("2d");
  const img = g.createImageData(n, n), px = img.data, bg = [10, 10, 10], top = [196, 196, 193];
  for (let y = 0; y < n; y++) {
    for (let x = 0; x < n; x++) {
      const t = Math.hypot(x - n / 2 + 0.5, y - n / 2 + 0.5) / (n / 2);   // 0 at the middle, 1 at the edge
      const f = t >= 0.96 ? 0 : Math.exp(-1.7 * (t / 0.96) ** 2) * (1 - (t / 0.96) ** 4);
      const noise = (Math.random() - 0.5) * 2.2 * Math.min(1, f * 8);
      const i = (y * n + x) * 4;
      for (let k = 0; k < 3; k++) px[i + k] = Math.round(bg[k] + (top[k] - bg[k]) * f + noise);
      px[i + 3] = 255;
    }
  }
  g.putImageData(img, 0, 0);
  const map = new THREE.CanvasTexture(c);
  map.colorSpace = THREE.SRGBColorSpace;
  const disc = new THREE.Mesh(new THREE.CircleGeometry(radius, 128), new THREE.MeshBasicMaterial({ map, toneMapped: false }));
  const shadow = new THREE.Mesh(disc.geometry, new THREE.ShadowMaterial({ opacity: 0.42 }));
  disc.rotation.x = shadow.rotation.x = -Math.PI / 2;
  disc.position.y = -0.04;
  shadow.position.y = -0.02;
  shadow.receiveShadow = true;
  const floor = new THREE.Group();
  floor.add(disc, shadow);
  scene.add(floor);
  if (lowest > -0.3) return floor; // nothing below the street
  const hole = buriedMask(model, radius);
  for (const mesh of [disc, shadow]) {
    const foot = mesh.clone(); // keeps the uncut material
    foot.position.y += lowest;
    floor.add(foot);
  }
  disc.material = disc.material.clone();
  disc.material.alphaMap = hole;
  disc.material.alphaTest = 0.5;
  shadow.material = holedShadow(shadow.material, hole);
  return floor;
}

/** A shadow material that skips the opening (three's ShadowMaterial takes no alpha map). */
function holedShadow(material, hole) {
  const m = material.clone();
  m.onBeforeCompile = (shader) => {
    shader.uniforms.hole = { value: hole };
    shader.vertexShader = shader.vertexShader.replace("void main() {", "varying vec2 vHole;\nvoid main() {\n  vHole = uv;");
    shader.fragmentShader = shader.fragmentShader.replace("void main() {", "uniform sampler2D hole;\nvarying vec2 vHole;\nvoid main() {\n  if (texture2D(hole, vHole).g < 0.5) discard;");
  };
  return m;
}

/** The floor's mask: white, with everything the model has below the street drawn black, seen from above. */
function buriedMask(model, radius) {
  const n = 2048, c = el("canvas", { width: n, height: n }), g = c.getContext("2d"), v = new THREE.Vector3();
  g.fillStyle = "#fff";
  g.fillRect(0, 0, n, n);
  g.fillStyle = "#000";
  const px = (a) => (a / radius + 1) * n / 2;
  model.updateMatrixWorld(true);
  model.traverse((mesh) => {
    const pos = mesh.isMesh && mesh.geometry.attributes.position, index = pos && mesh.geometry.index;
    if (!pos) return;
    for (let i = 0, count = index ? index.count : pos.count; i < count; i += 3) {
      const t = [0, 1, 2].map((k) => { v.fromBufferAttribute(pos, index ? index.getX(i + k) : i + k).applyMatrix4(mesh.matrixWorld); return [v.x, v.y, v.z]; });
      if (t.some((p) => p[1] > -0.1)) continue;
      if (Math.abs((t[1][0] - t[0][0]) * (t[2][2] - t[0][2]) - (t[2][0] - t[0][0]) * (t[1][2] - t[0][2])) < 1e-4) continue; // upright
      g.beginPath();
      for (const p of t) g.lineTo(px(p[0]), px(p[2]));
      g.fill();
    }
  });
  return new THREE.CanvasTexture(c);
}

/* ---------- Timeline ---------- */

function createTimeline(parts, history, onYear) {
  const canvas = $("ruler"), g = canvas.getContext("2d"), tip = $("tip");
  const events = new Map(); // year -> [{part, starts}]
  for (const part of parts) {
    for (const [year, starts] of [[part.valid_from, true], [part.valid_to, false]]) {
      if (year == null) continue;
      if (!events.has(year)) events.set(year, []);
      events.get(year).push({ part, starts });
    }
  }
  const told = new Map(history.map((h) => [h.year, h.text])); // years with a story but not always a change in the model
  const years = [...new Set([...events.keys(), ...told.keys()])].sort((a, b) => a - b);
  const min = years[0] - 8, gone = parts.every((p) => p.valid_to != null);
  const max = gone ? Math.min(years.at(-1), THIS_YEAR) : THIS_YEAR; // the ruler ends when the building does
  let pos = gone ? max - 1 : max, velocity = 0, target = null, scale = max - min > 600 ? 4 : 9; // scale: pixels per year
  let width = 0, height = 0, shown = null, playing = null, drag = null, wheeled = 0, drawn = "";
  const touches = new Map();

  new ResizeObserver(() => {
    const ratio = Math.min(devicePixelRatio, 2);
    width = canvas.clientWidth;
    height = canvas.clientHeight;
    canvas.width = width * ratio;
    canvas.height = height * ratio;
    g.setTransform(ratio, 0, 0, ratio, 0, 0);
    draw(); // resizing clears the canvas
  }).observe(canvas);

  const go = (year) => { target = clamp(year, min, max); velocity = 0; };
  const stop = () => { playing = null; $("play").textContent = "Play"; };
  const xOf = (year) => width / 2 + (year - pos) * scale;
  const zoom = (factor) => { scale = clamp(scale * factor, Math.min(2.5, (0.9 * width) / (max - min)), 60); }; // out far enough to see all of a long history
  const marksOf = (year) => LEVELS.filter((l) => events.get(year)?.some((e) => e.part.level === l));

  function eventAt(x) {
    const near = years.filter((y) => Math.abs(xOf(y) - x) < 4 + marksOf(y).length * 3);
    return near.sort((a, b) => Math.abs(xOf(a) - x) - Math.abs(xOf(b) - x))[0];
  }
  function showTip(year) {
    tip.hidden = year == null;
    if (year == null) return;
    const list = events.get(year) ?? [], lines = list.slice(0, 5).map((e) => el("div", {}, `${e.starts ? "+" : "−"} ${e.part.name}`));
    if (list.length > 5) lines.push(el("div", {}, `and ${list.length - 5} more`));
    tip.replaceChildren(el("b", {}, yearText(year)), ...(told.has(year) ? [el("div", {}, told.get(year))] : lines));
    tip.style.left = `${clamp(xOf(year), 140, width - 140)}px`;
    tip.classList.toggle("high", Math.abs(xOf(year) - width / 2) < 340); // clear of the year readout
  }

  canvas.addEventListener("pointerdown", (e) => {
    canvas.setPointerCapture(e.pointerId);
    touches.set(e.pointerId, e.clientX);
    stop();
    target = null;
    velocity = 0;
    drag = { x: e.clientX, start: e.clientX, time: e.timeStamp, pinch: touches.size > 1 };
  });
  canvas.addEventListener("pointermove", (e) => {
    if (!drag) return showTip(eventAt(e.offsetX));
    if (!touches.has(e.pointerId)) return;
    const spread = () => Math.abs([...touches.values()][0] - [...touches.values()][1]);
    const before = touches.size > 1 ? spread() : 0;
    touches.set(e.pointerId, e.clientX);
    if (touches.size > 1) { drag.pinch = true; return before > 10 && zoom(spread() / before); }
    if (drag.pinch) return; // the finger left over from a pinch
    const moved = (drag.x - e.clientX) / scale, dt = Math.max(1, e.timeStamp - drag.time) / 1000;
    pos = clamp(pos + moved, min, max);
    velocity = 0.7 * (moved / dt) + 0.3 * velocity;
    Object.assign(drag, { x: e.clientX, time: e.timeStamp });
    if (Math.abs(e.clientX - drag.start) > 4) showTip(null);
  });
  const release = (e) => {
    touches.delete(e.pointerId);
    if (!drag || touches.size) return;
    const tapped = Math.abs(e.clientX - drag.start) < 5 && !drag.pinch;
    if (e.timeStamp - drag.time > 80 || drag.pinch) velocity = 0; // held still before letting go
    drag = null;
    if (!tapped || e.type === "pointercancel") return;
    const hit = eventAt(e.offsetX);
    go(hit ?? Math.round(pos + (e.offsetX - width / 2) / scale));
    showTip(hit);
  };
  canvas.addEventListener("pointerup", release);
  canvas.addEventListener("pointercancel", release);
  canvas.addEventListener("pointerleave", (e) => { if (e.pointerType === "mouse") showTip(null); }); // a tap keeps its label
  canvas.addEventListener("wheel", (e) => {
    e.preventDefault();
    stop();
    if (e.ctrlKey) return zoom(Math.exp(-e.deltaY * 0.01));
    target = null;
    const delta = (Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY) * (e.deltaMode ? 16 : 1);
    velocity = clamp(velocity + (delta * 4) / scale, -400, 400);
    wheeled = performance.now();
    showTip(null);
  }, { passive: false });
  addEventListener("keydown", (e) => {
    const step = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
    if (document.body.classList.contains("moving") && e.target !== canvas) return; // the arrows move the camera then
    if (!step || e.target.matches("input") || e.metaKey || e.altKey || e.ctrlKey) return;
    e.preventDefault();
    stop();
    go(Math.round(target ?? pos) + step * (e.shiftKey ? 10 : 1));
  });
  $("play").addEventListener("click", () => {
    showTip(null);
    if (playing) { stop(); return go(Math.round(pos)); }
    const ahead = years.filter((y) => y > Math.round(pos) && y <= max);
    playing = { queue: ahead.length ? ahead : [...years], wait: 0 };
    $("play").textContent = "Pause";
  });

  function draw() {
    g.clearRect(0, 0, width, height);
    const base = 46, every = scale > 26 ? 1 : scale > 7 ? 10 : scale > 2.4 ? 25 : scale > 0.7 ? 100 : 500, minor = scale > 5 ? 1 : scale > 2.4 ? 5 : every / 4;
    const a = Math.max(min, Math.floor(pos - width / 2 / scale)), b = Math.min(max, Math.ceil(pos + width / 2 / scale));
    const line = (x, y0, y1, color, dash = [], w = 1) => {
      g.strokeStyle = color; g.lineWidth = w; g.setLineDash(dash);
      g.beginPath(); g.moveTo(x, y0); g.lineTo(x, y1); g.stroke();
    };
    g.font = "400 11px 'Libre Franklin', sans-serif";
    g.textAlign = "center";
    for (let y = a; y <= b; y++) {
      const x = Math.round(xOf(y)) + 0.5, major = y % every === 0;
      if (!major && y % minor) continue;
      line(x, base, base + (major ? 14 : y % 5 ? 5 : 8), major ? "rgba(255,255,255,.5)" : "rgba(255,255,255,.2)");
      if (major) { g.fillStyle = "#8d8d8a"; g.fillText(yearText(y), x, base + 30); }
    }
    g.fillStyle = "rgba(255,255,255,.16)";
    g.fillRect(xOf(min), base, (max - min) * scale, 1);
    const style = { documented: ["#f2f2f0", []], bracketed: ["#8d8d8a", []], inferred: ["#f2f2f0", [5, 3]], guessed: ["#f2f2f0", [1.5, 2.5]] };
    for (const y of years) {
      if (!events.has(y)) { line(xOf(y), base - 10, base - 2, "#8d8d8a", [], 1.5); continue; }
      const levels = $("evidence").checked ? marksOf(y) : ["documented"];
      levels.forEach((l, i) => line(xOf(y) + (i - (levels.length - 1) / 2) * 5, base - 26, base - 2, style[l][0], style[l][1], 1.5));
    }
    line(Math.round(width / 2) + 0.5, 4, base + 16, "#f2f2f0");
  }

  return {
    go(year) { stop(); go(year); },
    tick(dt) {
      if (playing && target === null && (playing.wait -= dt) <= 0) {
        if (playing.queue.length) { go(playing.queue.shift()); playing.wait = 1.4; } else stop();
      }
      if (target !== null) {
        pos += (target - pos) * (reducedMotion ? 1 : 1 - Math.exp(-dt * 5));
        if (Math.abs(target - pos) < 0.01) { pos = target; target = null; }
      } else if (!drag) {
        pos = clamp(pos + velocity * dt, min, max);
        velocity *= Math.exp(-dt * 4);
        if (Math.abs(velocity) < 1.5 && performance.now() - wheeled > 150) { // slow scrolling is still scrolling
          velocity = 0;
          if (pos % 1) go(Math.round(pos));
        }
      }
      const year = Math.round(pos);
      if (year !== shown) {
        shown = year;
        $("year").textContent = yearText(year);
        canvas.setAttribute("aria-valuemin", min);
        canvas.setAttribute("aria-valuemax", max);
        canvas.setAttribute("aria-valuenow", year);
        onYear(year);
      }
      const look = `${pos} ${scale} ${width} ${height} ${$("evidence").checked}`;
      if (look !== drawn) { drawn = look; draw(); } // the ruler is redrawn only when it changed
    },
  };
}

/** Years before Christ are negative in the data: -447 reads "447 BC". Early years get "AD" so they read as years. */
function yearText(year) {
  return year <= 0 ? `${-year || 1} BC` : year < 1000 ? `AD ${year}` : String(year);
}

/* ---------- Panel ---------- */

const MEANING = { documented: "a source says so", bracketed: "between two dates", inferred: "reasoned from facts", guessed: "a rule of thumb" };
const LINK_STATUS = { suspect: "link failed its last check", dead: "link is dead", blocked: "blocks automated checks", needs_browser: "needs a real browser", unchecked: "link not checked yet" };

const capital = (s) => s.charAt(0).toUpperCase() + s.slice(1);
const sentence = (s) => capital(s.trim()) + (/[.!?]$/.test(s.trim()) ? "" : ".");
const count = (n, what) => `${n} ${what}${n === 1 ? "" : "s"}`;

/** "dressing_addition.windows" reads "Windows" inside the dressing addition, and "Dressing addition windows" elsewhere. */
function labelOf(claim, part) {
  const keys = claim.attribute.replace(/_(m|deg)$/, "").split(".").map((k) => k.replaceAll("_", " "));
  const stems = (s) => s.toLowerCase().match(/[a-z0-9]+/g).map((w) => w.replace(/s$/, ""));
  const own = keys.length > 1 && stems(keys[0]).every((w) => stems(part.name).includes(w));
  return capital(keys.slice(own ? 1 : 0).join(" "));
}

/** Keys end in _m or _deg when the value is a number with a unit. Old houses were built in feet, so show both. */
function valueOf({ attribute, value }) {
  if (typeof value === "number" && attribute.endsWith("_m")) {
    const inches = Math.round(value / 0.0254), rest = inches % 12;
    return `${Math.floor(inches / 12)} ft${rest ? ` ${rest} in` : ""} (${value.toFixed(2)} m)`;
  }
  if (typeof value === "number" && attribute.endsWith("_deg")) return `${value}°`;
  if (typeof value === "object") return JSON.stringify(value);
  if (/^#[0-9a-f]{6}$/i.test(value)) return el("span", { className: "swatch", title: value, style: `background:${value}` });
  return capital(String(value).replace(/^(\d{4})-(\d{4})$/, "$1–$2"));
}

/** Titles are written "Short name: what it is". */
const shortName = (source) => source.title.split(":")[0];

/** "HABS sheet 4", "HABS sheet 5", "HABS sheet 6" become one entry, "HABS sheets 4–6". */
function groupSources(list) {
  const groups = new Map();
  for (const source of list) {
    const [, stem, number] = shortName(source).match(/^(.*?)(\d*)$/);
    const key = number ? stem : source.id;
    if (!groups.has(key)) groups.set(key, { stem, items: [] });
    groups.get(key).items.push({ source, number: Number(number) });
  }
  return [...groups.values()].map(({ stem, items }) => {
    const sources = items.map((i) => i.source);
    if (items.length === 1) return { name: shortName(sources[0]), sources };
    const runs = [];
    for (const { number } of items.sort((a, b) => a.number - b.number)) {
      const run = runs.at(-1);
      if (run && number === run.at(-1) + 1) run.push(number); else runs.push([number]);
    }
    const numbers = runs.flatMap((r) => (r.length > 2 ? [`${r[0]}–${r.at(-1)}`] : r)).join(", ");
    return { name: `${stem.trimEnd()}s ${numbers}`, sources };
  });
}

function createPanel({ building, parts, sources, claims, sourceById }, onSelect) {
  const panel = $("panel"), sections = $("sections");
  const link = (s, text) => el("a", { href: /^https?:/.test(s.url) ? s.url.replace(/\?fo=json$/, "") : "#", target: "_blank", rel: "noopener noreferrer", textContent: `${text} ↗` });
  const questions = building.open_questions ?? [], history = building.history ?? [];
  const years = [...new Set(parts.flatMap((p) => [p.valid_from, p.valid_to]).filter((y) => y != null))].sort((a, b) => a - b);

  $("key").append(...LEVELS.map((l) => el("div", {}, mark(l), el("span", {}, el("b", {}, capital(l)), el("small", {}, MEANING[l])))));
  $("about").append(
    el("p", {}, building.name, el("br"), building.address),
    building.notes ? el("p", {}, building.notes) : "",
    building.ended ? el("p", {}, building.ended) : "",
    ...(questions.length ? [el("h3", {}, "Unresolved"), el("ul", {}, ...questions.map((q) => el("li", {}, q)))] : []));

  $("source-count").textContent = sources.length;
  const sourceRows = new Map(sources.map((s) => [s.id, el("div", { className: `source ${s.status}` },
    el("div", {}, link(s, shortName(s))),
    el("small", {}, [s.title.split(":").slice(1).join(":").trim() || capital(s.kind), LINK_STATUS[s.status]].filter(Boolean).map(sentence).join(" ")))]));
  $("references").append(...sourceRows.values());

  function showReferences(list) {
    $("sources").open = true;
    for (const [id, row] of sourceRows) row.classList.toggle("lit", list.some((s) => s.id === id));
    const first = $("references").querySelector(".lit");
    first.scrollIntoView({ block: "start" });
    first.querySelector("a").focus({ preventScroll: true });
  }

  /** One link per group. A group has several addresses, so its link leads to those rows in References. */
  function sourceLine(intro, ids) {
    const line = el("p", { className: "from" }, intro);
    groupSources(ids.map((i) => sourceById.get(i)).filter(Boolean)).forEach((g, i) => {
      const item = g.sources.length === 1 ? link(g.sources[0], g.name) : el("button", { type: "button", className: "link", textContent: g.name });
      if (g.sources.length > 1) item.addEventListener("click", () => showReferences(g.sources));
      line.append(i ? " \u00b7 " : "", item);
    });
    return line;
  }

  $("story").hidden = !history.length;
  $("history").append(...history.map((h) => {
    const go = el("button", { type: "button", className: "link", textContent: yearText(h.year) });
    go.addEventListener("click", () => api.onYear(h.year));
    return el("div", { className: "event" }, go, el("div", {}, el("p", {}, h.text), sourceLine("Source: ", h.sources)));
  }));

  const parentsOf = (c) => (c.derived_from ?? []).map((i) => claims.get(i)).filter(Boolean);
  function sourcesBehind(c, seen = new Set()) {
    if (seen.has(c)) return [];
    seen.add(c);
    return [...new Set([...(c.sources ?? []), ...parentsOf(c).flatMap((p) => sourcesBehind(p, seen))])];
  }

  function claimView(c, part) {
    const why = [c.method, c.note].filter(Boolean).map(sentence).join(" "), behind = sourcesBehind(c), parents = parentsOf(c);
    return el("div", { className: "claim" },
      el("p", {}, el("b", {}, `${labelOf(c, part)}: `), valueOf(c)),
      el("span", { className: "level" }, capital(c.level)),
      why ? el("p", { className: "why" }, why) : "",
      c.sources?.length ? sourceLine("Source: ", c.sources) : behind.length ? sourceLine("Reasoned from: ", behind) : el("p", { className: "from" }, "No source."),
      el("p", { className: "raw" }, el("code", {}, `${c.attribute} = ${JSON.stringify(c.value)}`), el("br"), el("code", {}, c.id),
        c.locator ? el("span", {}, el("br"), `Where in the source: ${c.locator}`) : "",
        parents.length ? el("span", {}, el("br"), `Rests on: ${parents.map((p) => `${labelOf(p, part)}: ${/^#/.test(p.value) ? p.value : valueOf(p)} (${p.level})`).join("; ")}`) : ""));
  }

  function partBody(p) {
    const facts = p.claims.map((i) => claims.get(i));
    const tally = LEVELS.map((l) => [facts.filter((c) => c.level === l).length, l]).filter(([n]) => n).map(([n, l]) => `${n} ${l}`).join(", ");
    const details = el("button", { type: "button", className: "link", textContent: "Details", title: "Show the raw data keys" });
    const sync = () => details.setAttribute("aria-pressed", sections.classList.contains("show-raw"));
    details.addEventListener("click", () => { sections.classList.toggle("show-raw"); sync(); });
    sync();
    return el("div", { className: "body" },
      el("p", { className: "tally" }, el("span", {}, tally), details),
      p.valid_to != null ? el("p", {}, `In the model from ${p.valid_from} to ${p.valid_to}.`) : "",
      p.note ? el("p", {}, p.note) : "",
      ...facts.map((c) => claimView(c, p)),
      button("Download this part", () => api.onDownload([p.id])));
  }

  function button(text, act, className = "") {
    const b = el("button", { type: "button", className, textContent: text });
    b.addEventListener("click", act);
    return b;
  }

  /** Whole building or a choice of parts, always as they are in the selected year. */
  const picked = new Set();
  function downloads(year, list) {
    const some = button("", () => api.onDownload([...picked].filter((i) => list.some((p) => p.id === i))));
    const boxes = list.map((p) => {
      const box = el("input", { type: "checkbox", checked: picked.has(p.id) });
      box.addEventListener("change", () => { picked[box.checked ? "add" : "delete"](p.id); count(); });
      return [p, box];
    });
    const count = () => {
      const n = boxes.filter(([, b]) => b.checked).length;
      some.textContent = n ? `Download ${n} part${n === 1 ? "" : "s"}` : "No parts chosen";
      some.disabled = !n;
    };
    const all = (on) => () => { for (const [p, b] of boxes) { b.checked = on; picked[on ? "add" : "delete"](p.id); } count(); };
    count();
    const open = $("choose")?.open ?? false;
    $("downloads").replaceChildren(...(!list.length ? [el("p", {}, `Nothing is standing in ${yearText(year)}.`)] : [
      el("p", {}, "GLB files open in Blender and most 3D programs. Parts keep their place in the building."),
      button(`Whole building in ${yearText(year)}`, () => api.onDownload(null)),
      el("details", { id: "choose", open }, el("summary", { className: "link" }, "Choose parts"),
        el("div", { className: "choice" }, ...boxes.map(([p, b]) => el("label", {}, b, el("span", {}, p.name)))),
        el("p", { className: "actions" }, some, button("All", all(true), "link"), button("None", all(false), "link"))),
    ]));
  }

  /** One line per part. Its evidence is only built when it opens. */
  function row(p) {
    const view = el("details", { className: "part" }, el("summary", {},
      el("span", { className: "name", title: p.name }, p.name), el("span", { className: "since" }, String(p.valid_from)), el("span", { className: "level" }, capital(p.level))));
    view.dataset.part = p.id;
    view.firstChild.addEventListener("click", (e) => {
      e.preventDefault();
      const top = view.getBoundingClientRect().top;
      onSelect(p.id, view);
      sections.scrollTop += view.getBoundingClientRect().top - top; // the row stays under the pointer when another one closes
    });
    return view;
  }

  /** What happened in this year, or when something last did. */
  function changes(year) {
    const headline = (text) => el("h2", {}, text), say = (text) => el("p", {}, text);
    const added = parts.filter((p) => p.valid_from === year), removed = parts.filter((p) => p.valid_to === year);
    const last = years.findLast((y) => y <= year);
    const event = history.find((h) => h.year === year), told = event ? [say(event.text)] : [];
    if (last === undefined) return [headline(`${event ? "" : "Nothing is standing in "}${yearText(year)}`), ...told, say(`The first parts of the model date from ${yearText(years[0])}.`)];
    if (year === years[0]) return [headline(`New in ${yearText(year)}`), ...told, say(`The earliest state of the building. ${added.length > 1 ? `All ${added.length} parts are` : "Its one part is"} listed below.`)];
    if (!parts.some((p) => alive(p, year)) && year === years.at(-1)) return [headline(`Gone by ${yearText(year)}`), say(building.ended ?? "Nothing is standing after this year.")];
    if (added.length || removed.length) {
      if (added.length > 12) return [headline(`New in ${yearText(year)}`), ...told, say(`${added.length} parts are added. All of them are listed below.`)];
      return [...(added.length ? [headline(`New in ${yearText(year)}`), ...told, ...added.map(row)] : []), ...(removed.length ? [headline(`Removed in ${yearText(year)}`), ...removed.map(row)] : [])];
    }
    const before = [parts.filter((p) => p.valid_from === last).length, parts.filter((p) => p.valid_to === last).length];
    const standing = parts.some((p) => alive(p, year));
    return [headline(event ? yearText(year) : standing ? `Unchanged since ${yearText(last)}` : `Nothing is standing in ${yearText(year)}`), ...told,
      say(`In ${last}: ${[before[0] && `${count(before[0], "part")} added`, before[1] && `${count(before[1], "part")} removed`].filter(Boolean).join(", ")}.`)];
  }

  const api = {
    onToggle: () => {}, onYear: () => {}, onDownload: () => {},
    toggle(open = !panel.classList.contains("open")) {
      panel.classList.toggle("open", open);
      document.body.classList.toggle("with-panel", open); // the timeline makes room
      $("tab").setAttribute("aria-expanded", open);
      api.onToggle(open);
    },
    showYear(year, selected) {
      const list = parts.filter((p) => alive(p, year));
      const inList = $("parts").querySelector(".part[open]"); // keep reading in the same list when the year changes
      $("in-year").textContent = `All parts in ${yearText(year)}`;
      $("part-count").textContent = list.length;
      $("changes").replaceChildren(...changes(year));
      $("parts").replaceChildren(...list.map(row));
      downloads(year, list);
      api.select(selected, inList && $("parts").querySelector(`[data-part="${selected}"]`));
    },
    /** Highlight a part wherever it is listed and open it once: in `view` if given, else in the first place it appears. */
    select(partId, view) {
      const rows = [...sections.querySelectorAll(".part")];
      view ??= rows.find((r) => r.dataset.part === partId);
      for (const r of rows) {
        r.classList.toggle("selected", r.dataset.part === partId);
        r.open = r === view && partId != null;
        if (!r.open) r.querySelector(".body")?.remove();
        else if (!r.querySelector(".body")) r.append(partBody(parts.find((p) => p.id === partId)));
      }
      return view;
    },
    reveal(view) {
      if (!view) return;
      view.closest("#sections > details")?.setAttribute("open", "");
      view.scrollIntoView({ block: "start", behavior: reducedMotion ? "auto" : "smooth" });
    },
  };
  $("tab").addEventListener("click", () => api.toggle());
  return api;
}

/** The switch between turning around the building and moving with the keys, and the three views of a building with rooms. */
function bindViews(scene, interior) {
  const { mover } = scene, buttons = [...$("views").querySelectorAll("[data-view]")];
  let view = "outside", wanted = false; // wanted: what the switch says; inside you can only move
  const show = (next) => {
    view = next;
    const moving = wanted || view === "inside";
    scene.setView(view, moving);
    for (const b of buttons) b.setAttribute("aria-pressed", b.dataset.view === view);
    $("move").setAttribute("aria-checked", moving);
    $("cut-row").hidden = view !== "cutaway";
    $("move-row").hidden = $("pad").hidden = !moving;
  };
  for (const b of buttons) b.addEventListener("click", () => show(b.dataset.view));
  $("move").addEventListener("click", () => {
    wanted = !mover.active;
    show(view === "inside" ? "outside" : view);
  });
  const leave = () => { wanted = false; show("outside"); };
  $("reset").addEventListener("click", leave);

  mover.onSpeed = (share, speed) => {
    $("pace").value = share;
    $("pace-text").textContent = `${speed < 10 ? speed.toFixed(1) : Math.round(speed)} m/s`;
    $("pace").setAttribute("aria-valuetext", $("pace-text").textContent);
  };
  mover.onLock = (state) => {
    document.body.classList.toggle("locked", state === "locked");
    $("aim").hidden = state !== "locked";
    $("hint").replaceChildren(...{
      free: ["Drag to look, scroll to change speed", el("br"), "Esc to look without dragging"],
      waiting: [el("b", {}, "Click or press a key to lock the mouse")],
      locked: ["Move the mouse to look, scroll to change speed", el("br"), "Esc to get the cursor back"],
    }[state]);
  };
  $("pace").addEventListener("input", () => mover.setSpeed(Number($("pace").value)));
  for (const b of $("pad").children) { // for touch screens: hold to move
    b.addEventListener("pointerdown", (e) => { b.setPointerCapture(e.pointerId); mover.press(b, b.dataset.go); });
    for (const type of ["pointerup", "pointercancel", "lostpointercapture"]) b.addEventListener(type, () => mover.release(b));
    b.addEventListener("contextmenu", (e) => e.preventDefault());
  }
  if (interior) {
    $("cut").value = scene.firstCut;
    $("cut").addEventListener("input", () => scene.setCut(Number($("cut").value)));
    scene.setCut(scene.firstCut);
  }
  $("views").hidden = !interior;
  $("ways").hidden = false;
}

function bindSettings(scene) {
  const on = (id, event, fn) => { $(id).addEventListener(event, fn); fn(); };
  const asked = new URLSearchParams(location.search).get("q"); // ?q= for this visit only (bldg shot uses it)
  let saved = null;
  try { saved = localStorage.getItem("bldg.quality"); } catch { /* storage may be off */ }
  const quality = (name, keep) => {
    scene.setQuality(name);
    for (const b of $("quality").querySelectorAll("button")) b.setAttribute("aria-pressed", b.dataset.q === scene.quality);
    if (keep) try { localStorage.setItem("bldg.quality", name); } catch { /* storage may be off */ }
  };
  for (const b of $("quality").querySelectorAll("button")) b.addEventListener("click", () => quality(b.dataset.q, true));
  quality([asked, saved].find((q) => QUALITIES.includes(q)) ?? "high", false);
  $("rotate").checked = scene.spin.wanted;
  on("rotate", "change", () => { scene.spin.wanted = $("rotate").checked; scene.spin.pausedUntil = 0; });
  on("speed", "input", () => { scene.controls.autoRotateSpeed = Number($("speed").value); });
  on("evidence", "change", () => { scene.showEvidence = $("evidence").checked; document.body.classList.toggle("plain", !scene.showEvidence); scene.refresh(); });
  on("fade", "change", () => { scene.fadeGuessed = $("fade").checked; scene.refresh(); });
  on("land", "change", () => scene.showLand($("land").checked));
  on("gardens", "change", () => { scene.showSite = $("gardens").checked; scene.refresh(); });
}
