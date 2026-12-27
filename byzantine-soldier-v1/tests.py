"""Negative controls, three real motion samples and interchange integrity."""

import json, struct, unittest
from pathlib import Path
import numpy as np
from cards import call, description, verify
from check import crossing, measure, surface
from guard import soldier, travel, HINGE, PUSH
from kit import make
from mesh import V, X, Y, Z
from yard import leaf


class Checks(unittest.TestCase):
    def test_blocked(self):
        a = make("first")
        b = make("second")
        a.box(X * 0, [0.24, 0.18, 0.109], "steel")
        b.box(X * 0.201, [0.24, 0.081, 0.119], "sea")
        self.assertGreater(crossing(surface(a, ["first"]), surface(b, ["second"])), 0)
        for v in b.parts:
            v.p += 0.043 * X
        self.assertEqual(crossing(surface(a, ["first"]), surface(b, ["second"])), 0)

    def test_missing(self):
        import tempfile
        from model import load_gnm_asset

        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(FileNotFoundError):
                load_gnm_asset(folder)

    def test_card_rejects_calls(self):
        spec = description("line")
        spec["call"] = "soldier(other())"
        with self.assertRaises(ValueError):
            call(spec)

    def test_cards(self):
        cards = list(Path(".").glob("*.part.json"))
        self.assertEqual(len(cards), 9)
        for f in cards:
            verify(f)

    def test_import(self):
        files = list(Path("assets").glob("*.glb"))
        self.assertEqual(len(files), 5)
        for path in files:
            data = path.read_bytes()
            tag, ver, total, n, kind = struct.unpack_from("<4s4I", data)
            self.assertEqual(
                (tag, ver, total, kind), (b"glTF", 2, len(data), 0x4E4F534A)
            )
            self.assertLessEqual(total, 30000000)
            doc = json.loads(data[20 : 20 + n])
            self.assertTrue(doc["nodes"])
            for key in ["images", "buffers"]:
                self.assertTrue(all("uri" not in part for part in doc[key]))

    def test_gate(self):
        model = leaf()
        v = surface(model, ["leaf"])[0]
        self.assertLess(np.min(np.linalg.norm(v - (PUSH + 0.115 * Z), axis=1)), 1.0e-6)
        for t in [0.0, 1.97, 3.8]:
            g = soldier("line", "open", t)
            c, r = travel("open", t)
            self.assertLess(np.linalg.norm(c + r @ HINGE - HINGE), 1.0e-6)
            self.assertLess(np.linalg.norm(c + r @ PUSH - g.grips[0]), 1.0e-6)
            # Test the shield against the wood in door coordinates.
            p, f = surface(g, ["shield"])
            self.assertLess(crossing(((p - c) @ r, f), surface(model, ["leaf"])), 1)

    def test_cross(self):
        for rank, action, i in [
            ("line", "watch", 37),
            ("palace", "escort", 58),
            ("command", "open", 77),
        ]:
            self.assertEqual(sum(measure(rank, action, i)[3:7]), 0)


if __name__ == "__main__":
    unittest.main()
