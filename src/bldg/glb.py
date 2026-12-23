"""Make a GLB smaller without changing it: identical blocks of data (the same wall in two eras) are stored once."""
import json
import struct


def share_data(raw):
    """Return the GLB's bytes with every repeated buffer view stored once. Shapes, names and pictures stay the same."""
    size = struct.unpack("<I", raw[12:16])[0]
    gltf, binary = json.loads(raw[20:20 + size]), raw[28 + size:]
    if len(gltf.get("buffers", [])) != 1:
        return raw
    views, seen, moved, out = [], {}, [], bytearray()
    for view in gltf["bufferViews"]:
        start = view.get("byteOffset", 0)
        block = binary[start:start + view["byteLength"]]
        rest = {k: v for k, v in view.items() if k != "byteOffset"}
        key = (block, json.dumps(rest, sort_keys=True))
        if key not in seen:
            seen[key] = len(views)
            views.append({**rest, "byteOffset": len(out)})
            out += block + b"\0" * (-len(block) % 4)
        moved.append(seen[key])
    for item in gltf.get("accessors", []) + gltf.get("images", []):
        if "bufferView" in item:
            item["bufferView"] = moved[item["bufferView"]]
        if "sparse" in item:
            return raw  # Blender does not write these; leave such a file alone
    gltf["bufferViews"], gltf["buffers"] = views, [{**gltf["buffers"][0], "byteLength": len(out)}]
    text = json.dumps(gltf, separators=(",", ":"), ensure_ascii=False).encode()
    text += b" " * (-len(text) % 4)
    return (struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(out)) + struct.pack("<I4s", len(text), b"JSON") + text
            + struct.pack("<I4s", len(out), b"BIN\0") + bytes(out))
