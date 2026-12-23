"""Storing repeated data once must not change what a GLB holds."""
import json
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bldg import glb


def pack(gltf, binary):
    text = json.dumps(gltf).encode()
    text += b" " * (-len(text) % 4)
    return (struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(binary)) + struct.pack("<I4s", len(text), b"JSON") + text
            + struct.pack("<I4s", len(binary), b"BIN\0") + binary)


def blocks(raw):
    size = struct.unpack("<I", raw[12:16])[0]
    gltf, binary = json.loads(raw[20:20 + size]), raw[28 + size:]
    views = [gltf["bufferViews"][a["bufferView"]] for a in gltf["accessors"]]
    return gltf, [binary[v["byteOffset"]:v["byteOffset"] + v["byteLength"]] for v in views]


class ShareData(unittest.TestCase):
    def test_repeats_are_stored_once_and_nothing_else_changes(self):
        a, b, c = b"A" * 400, b"B" * 6, b"A" * 400
        views = [{"buffer": 0, "byteOffset": 0, "byteLength": 400}, {"buffer": 0, "byteOffset": 400, "byteLength": 6},
                 {"buffer": 0, "byteOffset": 408, "byteLength": 400}, {"buffer": 0, "byteOffset": 408, "byteLength": 400, "target": 34962}]
        raw = pack({"buffers": [{"byteLength": 808}], "bufferViews": views, "accessors": [{"bufferView": i} for i in range(4)]},
                   a + b + b"\0\0" + c)
        small = glb.share_data(raw)
        gltf, after = blocks(small)
        self.assertEqual(blocks(raw)[1], after)
        self.assertEqual(3, len(gltf["bufferViews"]))  # a different target keeps its own block
        self.assertEqual(len(small), struct.unpack("<I", small[8:12])[0])
        self.assertEqual(small, glb.share_data(small))


if __name__ == "__main__":
    unittest.main()
