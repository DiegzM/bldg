// The ground around the building: real heights within 100 km, read from out/<id>/landscape.glb (made by `bldg landscape`).
// docs/viewer-spec.md, "Landscape", says what it shows and why. Nothing here is part of the model or of its evidence.
import * as THREE from "three";

const FORMAT = 1; // of landscape.glb: keep equal to FORMAT in src/bldg/landscape.py
const CHUNK = 96; // cells along one drawn piece; pieces outside the view are skipped
const NEAR_GRIDS = 4; // the finest grids share the building's depth range (out to 1.6 km); the others have their own
const HAZE = new THREE.Color(0.105, 0.125, 0.142); // where the sky meets the ground
const ZENITH = new THREE.Color(0.02, 0.03, 0.045);
const DARK = new THREE.Color(0x0a0a0a);
const RIM = 1e5; // meters: the haze is complete here
const NONE = 1000; // in the building's map: no part in this column
const CHANGE_MS = 350, ARRIVE_MS = 1100;

const ease = (t) => { t = Math.min(1, Math.max(0, t)); return t * t * (3 - 2 * t); };
const pause = () => new Promise((done) => setTimeout(done));

/** Reads the file: { info, heights(state) } with one Float32Array of heights (model z, meters) per grid. */
async function readFile(buffer) {
  const view = new DataView(buffer), length = view.getUint32(12, true);
  const gltf = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 20, length))), info = gltf.asset.extras;
  if (info.format !== FORMAT) throw new Error(`landscape.glb is format ${info.format}, this page reads ${FORMAT}: run bldg landscape again`);
  const inflate = async (i) => {
    const v = gltf.bufferViews[i];
    const bytes = new Uint8Array(buffer, 28 + length + v.byteOffset, v.byteLength);
    return new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate"))).arrayBuffer());
  };
  const heights = async (i, rows, cols, step) => { // each number was stored as its difference from what its neighbors foretell
    const raw = await inflate(i), half = rows * cols, q = new Int32Array(half), z = new Float32Array(half);
    for (let r = 0, n = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++, n++) {
        const d = raw[n] | (raw[half + n] << 8);
        const guess = r && c ? q[n - 1] + q[n - cols] - q[n - cols - 1] : c ? q[n - 1] : r ? q[n - cols] : 0;
        q[n] = guess + (d & 1 ? -(d + 1) / 2 : d / 2);
        z[n] = q[n] * step;
      }
    }
    return z;
  };
  const n = info.cells + 1 + 2 * info.apron, first = [], water = [];
  for (const g of info.grids) {
    first.push(await heights(g.z, n, n, g.step));
    water.push(g.water == null ? null : await inflate(g.water));
  }
  return { info, n, first, water, async state(s) {
    const out = [...first];
    for (const w of s.windows) {
      const part = await heights(w.z, w.rows, w.cols, info.grids[w.grid].step), whole = out[w.grid] === first[w.grid] ? first[w.grid].slice() : out[w.grid];
      for (let r = 0; r < w.rows; r++) whole.set(part.subarray(r * w.cols, (r + 1) * w.cols), (w.row + r) * n + w.col);
      out[w.grid] = whole;
    }
    return out;
  } };
}

/** What the sun reaches: `top` is the height below which a point lies in the land's own shadow, passed on from row to row
 * away from the sun. `sun` is its direction in the model's axes. */
function shade(z, wide, n, a, N, cell, sun) {
  const top = new Float32Array(n * n), lit = new Uint8Array(n * n).fill(255), flat = Math.max(Math.abs(sun.x), Math.abs(sun.y));
  if (flat < 1e-3 || sun.z <= 0) return { top, lit };
  const dx = sun.x / flat, dy = sun.y / flat, drop = (sun.z / flat) * cell, tall = Math.abs(dy) > Math.abs(dx);
  const step = tall ? n : 1, over = tall ? 1 : n, lean = tall ? dx : dy, forward = (tall ? dy : dx) > 0; // the sun side comes first
  const outside = (r, c) => { // the coarser grid's own answer, at a point of this grid
    if (!wide) return -1e9;
    const cc = (c - a) / 2 + N / 4 + a, rr = (r - a) / 2 + N / 4 + a;
    return wide.top[Math.min(n - 1, Math.max(0, Math.round(rr))) * n + Math.min(n - 1, Math.max(0, Math.round(cc)))];
  };
  for (let u = 0; u < n; u++) {
    const line = forward ? n - 1 - u : u, before = forward ? line + 1 : line - 1;
    for (let v = 0; v < n; v++) {
      const i = line * step + v * over, w = v + lean, v0 = Math.floor(w), f = w - v0;
      const high = u && v0 >= 0 && v0 + 1 < n ? top[before * step + v0 * over] * (1 - f) + top[before * step + (v0 + 1) * over] * f
        : tall ? outside(before, w) : outside(w, before);
      const shadow = high - drop;
      top[i] = Math.max(z[i], shadow);
      if (shadow > z[i]) lit[i] = 255 * (1 - Math.min(1, (shadow - z[i]) / (0.4 + 0.6 * cell)));
    }
  }
  return { top, lit };
}

/** Heights and slopes as drawn: over its outer third each grid turns into the next coarser one, so no ring shows. */
function surfaces(file, raw, sun) {
  const { info, n } = file, N = info.cells, a = info.apron, drawn = [];
  for (let k = raw.length - 1; k >= 0; k--) {
    const cell = info.grids[k].cell, z = raw[k].slice(), sx = new Float32Array(n * n), sy = new Float32Array(n * n), wide = drawn[k + 1];
    for (let r = 1, i = n + 1; r < n - 1; r++, i += 2) {
      for (let c = 1; c < n - 1; c++, i++) {
        sx[i] = (z[i + 1] - z[i - 1]) / (2 * cell);
        sy[i] = (z[i + n] - z[i - n]) / (2 * cell);
      }
    }
    if (wide) {
      for (let r = a; r < n - a; r++) {
        for (let c = a; c < n - a; c++) {
          const t = Math.max(Math.abs(c - a - N / 2), Math.abs(r - a - N / 2)) / (N / 2);
          if (t < 0.68) { if (Math.abs(r - a - N / 2) / (N / 2) < 0.68) c = a + Math.ceil(N / 2 + 0.68 * N / 2) - 1; continue; }
          const w = ease((t - 0.68) / 0.32), i = r * n + c;
          const cc = (c - a) / 2 + N / 4 + a, rr = (r - a) / 2 + N / 4 + a, c0 = Math.floor(cc), r0 = Math.floor(rr), fc = cc - c0, fr = rr - r0, j = r0 * n + c0;
          const mix = (f) => (f[j] * (1 - fc) + f[j + 1] * fc) * (1 - fr) + (f[j + n] * (1 - fc) + f[j + n + 1] * fc) * fr;
          z[i] += (mix(wide.z) - z[i]) * w;
          sx[i] += (mix(wide.sx) - sx[i]) * w;
          sy[i] += (mix(wide.sy) - sy[i]) * w;
        }
      }
    }
    drawn[k] = { z, sx, sy, cell, ...shade(z, wide, n, a, N, cell, sun) };
  }
  return drawn;
}

/** The triangles of one piece. `rim` says which sides lie on the grid's edge: there every second point is left out, so
 * the edge is exactly the coarser grid's. */
const patterns = new Map();
function pattern(rim, stride) {
  const key = rim.join() + stride;
  if (!patterns.has(key)) {
    const w = CHUNK + 1, index = [], [west, east, south, north] = rim, two = 2 * stride;
    const at = (c, r) => {
      if ((west && c === 0) || (east && c === CHUNK)) r -= r % two;
      if ((south && r === 0) || (north && r === CHUNK)) c -= c % two;
      return r * w + c;
    };
    const add = (p, q, s) => { if (p !== q && q !== s && p !== s) index.push(p, q, s); };
    for (let r = 0; r < CHUNK; r += stride) {
      for (let c = 0; c < CHUNK; c += stride) {
        const p = at(c, r), q = at(c + stride, r), s = at(c, r + stride), t = at(c + stride, r + stride);
        add(p, q, s);
        add(q, t, s);
      }
    }
    patterns.set(key, new THREE.BufferAttribute(new Uint16Array(index), 1));
  }
  return patterns.get(key);
}

const NOISE = `
  float lsHash(vec2 p) { p = fract(p * vec2(0.1031, 0.1130)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
  float lsNoise(vec2 p) {
    vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(lsHash(i), lsHash(i + vec2(1, 0)), f.x), mix(lsHash(i + vec2(0, 1)), lsHash(i + vec2(1, 1)), f.x), f.y);
  }
  float lsGrain(vec2 p, float px) { // earth and short grass, from clods to grit; every size goes before it gets smaller than a pixel
    float sum = 0.0, size = 1.35, much = 0.34;
    for (int i = 0; i < 5; i++) { sum += much * (lsNoise(p * size + float(i) * 11.3) - 0.5) * smoothstep(0.75, 0.2, px * size); p = mat2(0.8, 0.6, -0.6, 0.8) * p; size *= 2.9; much *= 0.86; }
    return sum;
  }`;
const CUT = `
  uniform sampler2D lsLow;
  uniform vec4 lsArea; // west, north, 1 / size, texel
  float lsLowest(vec2 uv) { return any(greaterThan(abs(uv - 0.5), vec2(0.499))) ? ${NONE}.0 : texture2D(lsLow, uv).r; }
  bool lsCut(vec3 p) { // a part lies at or under the ground here and all round here: the edge stays in the wall
    vec2 uv = (p.xz - lsArea.xy) * lsArea.z;
    float top = p.y + 0.03, t = lsArea.w;
    return lsLowest(uv) <= top && lsLowest(uv + vec2(t, t)) <= top && lsLowest(uv + vec2(-t, t)) <= top && lsLowest(uv + vec2(t, -t)) <= top && lsLowest(uv - vec2(t, t)) <= top;
  }`;

/** kind: "near" (cut by the building), "under" (the earth below what is cut) or "far" (its own depth range). */
function groundMaterial(kind, shared) {
  const material = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0, envMapIntensity: 0.45 });
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, shared);
    shader.vertexShader = shader.vertexShader
      .replace("#include <common>", `#include <common>
        attribute float wet; attribute float lit; varying float vLit; varying vec3 vLand; varying vec3 vUp; varying float vWet; varying float vDip;
        uniform mat4 lsFar; uniform sampler2D lsUnder; uniform vec4 lsArea;`)
      .replace("#include <begin_vertex>", `#include <begin_vertex>
        vDip = 0.0;
        vec3 here = (modelMatrix * vec4(position, 1.0)).xyz;
        ${kind === "under" ? `vec2 uvUnder = (here.xz - lsArea.xy) * lsArea.z;
        float under = any(greaterThan(abs(uvUnder - 0.5), vec2(0.499))) ? ${NONE}.0 : texture2D(lsUnder, uvUnder).r;
        if (under <= here.y + 0.03) { vDip = here.y - under + 0.3; transformed.y -= vDip; }` : ""}
        vLand = here - vec3(0.0, vDip, 0.0); vUp = normal; vWet = wet; vLit = lit;`)
      .replace("#include <project_vertex>", `#include <project_vertex>
        ${kind === "far" ? "gl_Position = lsFar * mvPosition;" : ""}`);
    shader.fragmentShader = shader.fragmentShader
      .replace("#include <common>", `#include <common>
        varying float vLit; varying vec3 vLand; varying vec3 vUp; varying float vWet; varying float vDip;
        uniform vec3 lsHaze, lsDark; uniform float lsShown, lsDry, lsReach, lsSea; ${NOISE} ${kind === "near" ? CUT : ""}`)
      .replace("#include <clipping_planes_fragment>", `#include <clipping_planes_fragment>
        ${kind === "near" ? "if (lsCut(vLand)) discard;" : kind === "under" ? "if (vDip < 0.02) discard;" : ""}`)
      .replace("#include <color_fragment>", `#include <color_fragment>
        float away = length(vLand.xz);
        float steep = 1.0 - normalize(vUp).y;
        float patchy = lsNoise(vLand.xz / 37.0) * 0.5 + lsNoise(vLand.xz / 260.0 + 7.0) * 0.5;
        ${kind === "far" ? "float grain = 0.0;" : `vec3 pxX = dFdx(vLand), pxY = dFdy(vLand), facing = pow(abs(normalize(vUp)), vec3(4.0));
        facing /= facing.x + facing.y + facing.z;
        float px = sqrt(length(pxX) * length(pxY)); // between the near and the far side of a pixel seen at a low angle
        float grain = lsGrain(vLand.xz, px) * facing.y;
        if (facing.y < 0.98) grain += lsGrain(vLand.zy + 31.0, px) * facing.x + lsGrain(vLand.xy + 57.0, px) * facing.z; // on a cliff, seen from the side`}
        vec3 grass = mix(vec3(0.115, 0.135, 0.062), vec3(0.265, 0.215, 0.125), clamp(lsDry + (patchy - 0.5) * 0.35, 0.0, 1.0));
        vec3 rock = mix(vec3(0.18, 0.165, 0.135), vec3(0.31, 0.25, 0.18), lsDry);
        vec3 land = mix(grass, rock, smoothstep(0.05, 0.3, steep + (patchy - 0.5) * 0.06));
        land = mix(land, vec3(0.42), 0.55 * smoothstep(1900.0, 3000.0, vLand.y + lsSea + away * away / 1.2742e7)); // bare high ground
        land *= 0.61 * (1.0 + 1.15 * grain) * (0.93 + 0.14 * lsNoise(vLand.xz / 5.3));
        ${kind === "under" ? "land = rock * 0.8;" : ""}
        diffuseColor.rgb = mix(land, vec3(0.035, 0.055, 0.07), smoothstep(0.4, 0.6, vWet));`)
      .replace("#include <lights_fragment_end>", `#include <lights_fragment_end>
        reflectedLight.directDiffuse *= mix(0.1, 1.0, vLit); // the land's own shadow`)
      .replace("#include <normal_fragment_maps>", kind !== "near" ? "" : `
        vec3 lsX = dFdx(-vViewPosition), lsY = dFdy(-vViewPosition), lsA = cross(lsY, normal), lsB = cross(normal, lsX);
        float lsDet = dot(lsX, lsA), lsBump = grain * 0.07;
        normal = normalize(abs(lsDet) * normal - sign(lsDet) * (dFdx(lsBump) * lsA + dFdy(lsBump) * lsB));`)
      .replace("#include <tonemapping_fragment>", `
        gl_FragColor.rgb *= vec3(1.04, 1.0, 0.93);
        float pool = 1.0 - smoothstep(0.45, 2.6, length(vLand.xz) / lsReach); // the building's light, spreading out and thinning
        gl_FragColor.rgb *= mix(0.5, 1.05, pool);
        float far = length(vLand - cameraPosition);
        float haze = 1.0 - exp(-pow(far / 42000.0, 1.35));
        haze = max(haze, smoothstep(0.78, 0.985, length(vLand.xz) / ${RIM.toFixed(1)}));
        gl_FragColor.rgb = mix(lsDark, mix(gl_FragColor.rgb, lsHaze, haze), lsShown);
        #include <tonemapping_fragment>`);
  };
  material.customProgramCacheKey = () => `landscape-${kind}`;
  return material;
}

/** The sky: half dark, so the building stays the brightest thing; the haze's color at the horizon. */
function sky(shared) {
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, depthTest: false, uniforms: { ...shared, lsZenith: { value: ZENITH } },
    vertexShader: `varying vec3 vDir; void main() { vDir = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0); gl_Position = p.xyww; }`,
    fragmentShader: `varying vec3 vDir; uniform vec3 lsHaze, lsZenith, lsDark; uniform float lsShown;
      float grain(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
      void main() {
        float h = max(0.0, normalize(vDir).y);
        vec3 c = mix(lsHaze, lsZenith, 1.0 - exp(-h * 3.4));
        gl_FragColor = vec4(mix(lsDark, c, lsShown) * (1.0 + (grain(gl_FragCoord.xy) - 0.5) * 0.05), 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  }));
  mesh.frustumCulled = false;
  mesh.renderOrder = -30;
  mesh.raycast = () => {};
  return mesh;
}

/**
 * Puts the landscape round a model whose origin sits at `origin` in the scene. Returns null when there is no file.
 * `sun`: the direction to it; `reach`: how wide the building is, for the pool of light; `box`: the model's box in the scene.
 */
export async function loadLandscape(url, { renderer, scene, camera, origin, reach, box, sun, invalidate, still }) {
  const answer = await fetch(url);
  if (!answer.ok) {
    await answer.text(); // read to the end, or the browser counts the request as open and `bldg shot` waits for it
    return null;
  }
  const file = await readFile(await answer.arrayBuffer()), { info, n } = file, N = info.cells, a = info.apron;
  await pause();

  // The building's lowest surface, column by column, drawn from below: what cuts the ground in any year.
  const margin = 4, side = Math.max(box.max.x - box.min.x, box.max.z - box.min.z) + 2 * margin;
  const west = (box.min.x + box.max.x) / 2 - side / 2, north = (box.min.z + box.max.z) / 2 - side / 2, SIZE = 2048;
  const target = (size) => new THREE.WebGLRenderTarget(size, size, { type: THREE.HalfFloatType, format: THREE.RedFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false });
  const low = target(SIZE), under = target(512);
  const shared = {
    lsLow: { value: low.texture }, lsUnder: { value: under.texture }, lsArea: { value: new THREE.Vector4(west, north, 1 / side, 1 / SIZE) },
    lsFar: { value: new THREE.Matrix4() }, lsHaze: { value: HAZE }, lsDark: { value: DARK }, lsShown: { value: still ? 1 : 0 },
    lsDry: { value: info.dry ?? 0.5 }, lsReach: { value: reach }, lsSea: { value: info.height_m ?? 0 },
  };
  const below = new THREE.OrthographicCamera(-side / 2, side / 2, side / 2, -side / 2, 0, 2000); // looks up from under the model
  below.up.set(0, 0, 1);
  below.position.set(west + side / 2, box.min.y - 10, north + side / 2);
  below.lookAt(west + side / 2, box.min.y + 100, north + side / 2);
  const depth = new THREE.ShaderMaterial({
    side: THREE.DoubleSide, clipping: true,
    vertexShader: `varying float vY; #include <clipping_planes_pars_vertex>
      void main() { vec4 w = modelMatrix * vec4(position, 1.0); vY = w.y; vec4 mvPosition = viewMatrix * w; gl_Position = projectionMatrix * mvPosition; #include <clipping_planes_vertex>
      }`.replaceAll("#include", "\n#include"),
    fragmentShader: `varying float vY; #include <clipping_planes_pars_fragment>
      void main() { #include <clipping_planes_fragment>
      gl_FragColor = vec4(vY, 0.0, 0.0, 1.0); }`.replaceAll("#include", "\n#include"),
  });
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
    depthTest: false, uniforms: { map: { value: low.texture }, spread: { value: (1.7 * info.grids[0].cell) / side } },
    vertexShader: "varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }",
    fragmentShader: `varying vec2 vUv; uniform sampler2D map; uniform float spread;
      void main() { float m = ${NONE}.0; for (int i = -6; i <= 6; i++) for (int j = -6; j <= 6; j++) m = min(m, texture2D(map, vUv + vec2(i, j) / 6.0 * spread).r); gl_FragColor = vec4(m, 0.0, 0.0, 1.0); }`,
  }));
  quad.frustumCulled = false;
  const flat = new THREE.Camera(), clear = new THREE.Color(), empty = new THREE.Color(NONE, NONE, NONE);

  // The meshes: pieces of each grid, the model's axes turned to the scene's (x east of the model, z = -y).
  const materials = { near: groundMaterial("near", shared), under: groundMaterial("under", shared), far: groundMaterial("far", shared) };
  const group = new THREE.Group(), normals = new THREE.Scene(), pieces = [];
  group.position.copy(origin);
  const normalMaterial = new THREE.ShaderMaterial({
    uniforms: shared,
    vertexShader: "varying vec3 vN, vLand; void main() { vN = normalMatrix * normal; vec4 w = modelMatrix * vec4(position, 1.0); vLand = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }",
    fragmentShader: `varying vec3 vN, vLand; ${CUT} void main() { if (lsCut(vLand)) discard; gl_FragColor = vec4(normalize(vN) * 0.5 + 0.5, 1.0); }`,
  });
  const toSun = { x: sun.x, y: -sun.z, z: sun.y };
  const fill = (piece, drawn, y, normal, light) => {
    const { z, sx, sy, lit } = drawn[piece.grid];
    for (let r = 0, i = 0; r <= CHUNK; r++) {
      for (let c = 0, j = (piece.row + r + a) * n + piece.col + a; c <= CHUNK; c++, i++, j++) {
        light[i] = lit[j];
        const l = 32767 / Math.hypot(sx[j], sy[j], 1);
        y[i] = z[j];
        normal[i * 4] = -sx[j] * l;
        normal[i * 4 + 1] = l;
        normal[i * 4 + 2] = sy[j] * l;
      }
    }
  };
  const base = surfaces(file, file.first, toSun);
  const count = (CHUNK + 1) ** 2;
  for (let k = 0; k < info.grids.length; k++) {
    const cell = info.grids[k].cell, wet = file.water[k];
    for (let row = 0; row < N; row += CHUNK) {
      for (let col = 0; col < N; col += CHUNK) {
        if (k && row >= N / 4 && row < (3 * N) / 4 && col >= N / 4 && col < (3 * N) / 4) continue; // the finer grid is here
        const piece = { grid: k, row, col, y: new Float32Array(count), normal: new Int16Array(count * 4), light: new Uint8Array(count), states: new Map() };
        fill(piece, base, piece.y, piece.normal, piece.light);
        const position = new Float32Array(count * 3), water = new Uint8Array(count);
        for (let r = 0, i = 0; r <= CHUNK; r++) {
          for (let c = 0; c <= CHUNK; c++, i++) {
            position[i * 3] = (col + c - N / 2) * cell;
            position[i * 3 + 1] = piece.y[i];
            position[i * 3 + 2] = -(row + r - N / 2) * cell;
            if (wet) water[i] = wet[(row + r + a) * n + col + c + a];
          }
        }
        const last = k === info.grids.length - 1, geometry = new THREE.BufferGeometry();
        geometry.setAttribute("position", new THREE.BufferAttribute(position, 3));
        geometry.setAttribute("normal", new THREE.BufferAttribute(piece.normal.slice(), 4, true));
        geometry.setAttribute("lit", new THREE.BufferAttribute(piece.light.slice(), 1, true));
        geometry.setAttribute("wet", new THREE.BufferAttribute(water, 1, true));
        piece.rim = [!last && col === 0, !last && col + CHUNK === N, !last && row === 0, !last && row + CHUNK === N];
        geometry.setIndex(pattern(piece.rim, 1));
        geometry.computeBoundingSphere();
        geometry.boundingSphere.radius += 40; // the ground may move a little with the years
        const near = k < NEAR_GRIDS, mesh = new THREE.Mesh(geometry, near ? materials.near : materials.far);
        mesh.receiveShadow = near;
        mesh.renderOrder = near ? 0 : -20;
        mesh.frustumCulled = near;
        mesh.raycast = () => {};
        Object.assign(piece, { mesh, near });
        group.add(mesh);
        if (near) {
          const twin = new THREE.Mesh(geometry, normalMaterial);
          normals.add(twin);
          twin.position.copy(origin);
        }
        if (k === 0) {
          const deep = piece.deep = new THREE.Mesh(geometry, materials.under);
          deep.receiveShadow = true;
          deep.raycast = () => {};
          deep.frustumCulled = false;
          group.add(deep);
        }
        pieces.push(piece);
      }
    }
    if (k % 2) await pause();
  }
  // Between the far ground and the rest: forget the depth, so near things have the whole depth range to themselves.
  const reset = new THREE.Mesh(new THREE.BufferGeometry().setAttribute("position", new THREE.BufferAttribute(new Float32Array(9), 3)), new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false }));
  reset.frustumCulled = false;
  reset.renderOrder = -10;
  reset.raycast = () => {};
  reset.onBeforeRender = () => { renderer.state.buffers.depth.setMask(true); renderer.clearDepth(); };
  const dome = sky(shared);
  scene.add(dome, group, reset);

  let state = 0, moving = null, arriving = still ? null : 0, current = base;
  const states = [base];
  const change = (to) => { // slide every piece that differs to its new shape
    moving = { t: still ? 1 : 0, list: [] };
    for (const piece of pieces) {
      const goal = to ? piece.states.get(to) : piece;
      const now = piece.now ?? piece, next = goal ?? piece;
      if (now === next) continue;
      moving.list.push({ piece, from: { y: Float32Array.from({ length: count }, (_, i) => piece.mesh.geometry.attributes.position.array[i * 3 + 1]), normal: piece.mesh.geometry.attributes.normal.array.slice(), light: piece.mesh.geometry.attributes.lit.array.slice() }, next });
      piece.now = next;
    }
    current = states[to];
  };
  const slide = (t) => {
    for (const { piece, from, next } of moving.list) {
      const { position, normal, lit } = piece.mesh.geometry.attributes, e = ease(t);
      for (let i = 0; i < count; i++) position.array[i * 3 + 1] = from.y[i] + (next.y[i] - from.y[i]) * e;
      for (let i = 0; i < count * 4; i++) normal.array[i] = from.normal[i] + (next.normal[i] - from.normal[i]) * e;
      for (let i = 0; i < count; i++) lit.array[i] = from.light[i] + (next.light[i] - from.light[i]) * e;
      position.needsUpdate = normal.needsUpdate = lit.needsUpdate = true;
    }
  };
  const ready = (async () => { // the other years' ground, made ahead while the page is idle
    for (let s = 1; s < info.states.length; s++) {
      const drawn = states[s] = surfaces(file, await file.state(info.states[s]), toSun);
      for (const piece of pieces) {
        const y = new Float32Array(count), normal = new Int16Array(count * 4), light = new Uint8Array(count);
        fill(piece, drawn, y, normal, light);
        if (y.some((v, i) => Math.abs(v - piece.y[i]) > 0.004) || light.some((v, i) => Math.abs(v - piece.light[i]) > 8)) piece.states.set(s, { y, normal, light });
      }
      await pause();
    }
  })();
  await ready;

  const frustum = new THREE.Frustum(), matrix = new THREE.Matrix4(), sphere = new THREE.Sphere();
  const api = {
    info, group, normals, parts: [dome, group, reset],
    show(on) { dome.visible = group.visible = reset.visible = on; },
    /** The ground's height in the scene under a point of the scene. */
    heightAt(x, z) {
      const mx = x - origin.x, my = origin.z - z;
      for (const g of current) {
        const c = mx / g.cell + N / 2, r = my / g.cell + N / 2;
        if (c < 0 || r < 0 || c >= N || r >= N) continue;
        const c0 = Math.floor(c), r0 = Math.floor(r), fc = c - c0, fr = r - r0, i = (r0 + a) * n + c0 + a;
        return origin.y + (g.z[i] * (1 - fc) + g.z[i + 1] * fc) * (1 - fr) + (g.z[i + n] * (1 - fc) + g.z[i + n + 1] * fc) * fr;
      }
      return 0;
    },
    showYear(year) {
      let to = 0;
      info.states.forEach((s, i) => { if (i && s.from <= year) to = i; });
      if (to !== state) { state = to; change(to); invalidate(); }
    },
    /** Draw the building's lowest surface again: call it whenever parts come, go or are cut. */
    cut(model, planes) {
      const was = { target: renderer.getRenderTarget(), alpha: renderer.getClearAlpha(), auto: renderer.autoClear, shadow: renderer.shadowMap.needsUpdate, tone: renderer.toneMapping, over: scene.overrideMaterial };
      renderer.getClearColor(clear);
      renderer.shadowMap.needsUpdate = false;
      renderer.toneMapping = THREE.NoToneMapping;
      const hidden = scene.children.filter((c) => c !== model && c.visible);
      for (const c of hidden) c.visible = false;
      depth.clippingPlanes = planes;
      scene.overrideMaterial = depth;
      const background = scene.background, light = scene.environment;
      scene.background = scene.environment = null;
      renderer.setClearColor(empty, 1);
      renderer.autoClear = true;
      renderer.setRenderTarget(low);
      renderer.render(scene, below);
      scene.overrideMaterial = was.over;
      scene.background = background;
      scene.environment = light;
      for (const c of hidden) c.visible = true;
      renderer.setRenderTarget(under);
      renderer.render(quad, flat);
      renderer.setRenderTarget(was.target);
      renderer.setClearColor(clear, was.alpha);
      Object.assign(renderer, { autoClear: was.auto, toneMapping: was.tone });
      renderer.shadowMap.needsUpdate = was.shadow;
      invalidate();
    },
    /** Fewer triangles on the low quality. */
    detail(stride) { for (const p of pieces) p.mesh.geometry.setIndex(pattern(p.rim, stride)); invalidate(); },
    tick(dt) {
      if (arriving != null) {
        arriving = Math.min(1, arriving + (dt * 1000) / ARRIVE_MS);
        shared.lsShown.value = ease(arriving);
        if (arriving === 1) arriving = null;
        invalidate();
      }
      if (moving) {
        moving.t = Math.min(1, moving.t + (dt * 1000) / CHANGE_MS);
        slide(moving.t);
        if (moving.t === 1) moving = null;
        invalidate();
      }
    },
    /** Before each frame: the far ground's own depth range, and which of its pieces are in view. */
    aim() {
      const p = shared.lsFar.value.copy(camera.projectionMatrix), from = 60, to = 3e5;
      p.elements[10] = -(to + from) / (to - from);
      p.elements[14] = (-2 * to * from) / (to - from);
      camera.updateMatrixWorld();
      frustum.setFromProjectionMatrix(matrix.multiplyMatrices(p, camera.matrixWorldInverse));
      for (const piece of pieces) {
        if (piece.near) continue;
        sphere.copy(piece.mesh.geometry.boundingSphere).translate(origin);
        piece.mesh.visible = frustum.intersectsSphere(sphere);
      }
    },
  };
  return api;
}
