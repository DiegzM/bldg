// Cuts parts out of a built GLB without touching their data: the same meshes, textures and extras, only fewer of them.

const JSON_CHUNK = 0x4e4f534a, BIN_CHUNK = 0x004e4942;

/**
 * `buffer` is a GLB (ArrayBuffer), `keep(extras)` says which top-level nodes stay, `about` goes into asset.extras.
 * Returns a new GLB as an ArrayBuffer. Parts stay where they stand in the building, so several downloads fit together.
 */
export function cutGlb(buffer, keep, about = {}) {
  const view = new DataView(buffer), jsonLength = view.getUint32(12, true);
  const gltf = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 20, jsonLength)));
  const bin = new Uint8Array(buffer, 20 + jsonLength + 8, view.getUint32(20 + jsonLength, true));

  // Each list is copied as it is used: ask for an old index, get the new one.
  const out = {};
  const taker = (key, copy) => {
    const moved = new Map();
    return (i) => {
      if (!moved.has(i)) {
        const list = (out[key] ??= []);
        moved.set(i, list.push(null) - 1);
        list[moved.get(i)] = copy(structuredClone(gltf[key][i]));
      }
      return moved.get(i);
    };
  };
  const bytes = [];
  let size = 0;
  const bufferView = taker("bufferViews", (v) => {
    bytes.push([size, bin.subarray(v.byteOffset ?? 0, (v.byteOffset ?? 0) + v.byteLength)]);
    v.byteOffset = size;
    v.buffer = 0;
    size += Math.ceil(v.byteLength / 4) * 4;
    return v;
  });
  const accessor = taker("accessors", (a) => { if (a.bufferView != null) a.bufferView = bufferView(a.bufferView); return a; });
  const sampler = taker("samplers", (s) => s);
  const image = taker("images", (i) => { if (i.bufferView != null) i.bufferView = bufferView(i.bufferView); return i; });
  const texture = taker("textures", (t) => {
    if (t.source != null) t.source = image(t.source);
    if (t.sampler != null) t.sampler = sampler(t.sampler);
    return t;
  });
  const material = taker("materials", (m) => {
    (function walk(o) { // baseColorTexture, emissiveTexture and so on, at any depth
      for (const [k, v] of Object.entries(o)) {
        if (!v || typeof v !== "object") continue;
        if (k.endsWith("Texture") && v.index != null) v.index = texture(v.index); else walk(v);
      }
    })(m);
    return m;
  });
  const mesh = taker("meshes", (m) => {
    for (const p of m.primitives) {
      for (const k in p.attributes) p.attributes[k] = accessor(p.attributes[k]);
      if (p.indices != null) p.indices = accessor(p.indices);
      if (p.material != null) p.material = material(p.material);
    }
    return m;
  });
  const node = taker("nodes", (n) => {
    if (n.mesh != null) n.mesh = mesh(n.mesh);
    if (n.children) n.children = n.children.map(node);
    return n;
  });

  const scene = gltf.scenes[gltf.scene ?? 0];
  const nodes = scene.nodes.filter((i) => keep(gltf.nodes[i].extras ?? {})).map(node);
  if (!nodes.length) throw new Error("there is nothing to download");
  const result = { ...gltf, ...out, scene: 0, scenes: [{ ...scene, nodes }], buffers: [{ byteLength: size }], asset: { ...gltf.asset, extras: about } };
  for (const key of ["nodes", "meshes", "accessors", "bufferViews", "materials", "textures", "images", "samplers"]) if (!out[key]) delete result[key];

  const text = new TextEncoder().encode(JSON.stringify(result)), textSize = Math.ceil(text.length / 4) * 4;
  const glb = new Uint8Array(12 + 8 + textSize + 8 + size), head = new DataView(glb.buffer);
  [0x46546c67, 2, glb.length, textSize, JSON_CHUNK].forEach((v, i) => head.setUint32(i * 4, v, true));
  glb.fill(0x20, 20, 20 + textSize); // JSON is padded with spaces
  glb.set(text, 20);
  head.setUint32(20 + textSize, size, true);
  head.setUint32(24 + textSize, BIN_CHUNK, true);
  for (const [at, data] of bytes) glb.set(data, 28 + textSize + at);
  return glb.buffer;
}
