"""Independent, real-pack checks of the card, traces, loop and surface spikes."""

import ast
import importlib
import inspect
import json
from pathlib import Path
from unittest import TestCase

import numpy as np

from examine import spikes
from gait import cycle, recording
from perform import KEYS, Capture
from pose import pose

ROOT = Path(__file__).resolve().parent


class CaptureTest(TestCase):
    def test_card(self):
        card = json.loads((ROOT / "motion-people-v4.part.json").read_text())
        self.assertEqual(card["kind"], "act")
        # An action has neither furniture nor camera or walls of its own.
        self.assertFalse(set(card) & {"seat", "stand", "views", "ground"})
        expr = ast.parse(card["call"], mode="eval").body
        factory = getattr(importlib.import_module(Path(card["module"]).stem), expr.func.id)
        args = {k.arg: ast.literal_eval(k.value) for k in expr.keywords}
        self.assertEqual(
            args, {k: v.default for k, v in inspect.signature(factory).parameters.items()}
        )
        take = factory(**args)
        self.assertEqual(take.w.height, 1.7)
        self.assertEqual(take.frames, 24 * args["seconds"])
        for (f,) in take:
            for ix in take.w.soles.values():
                self.assertLess(abs(f.body[ix, 1].min()), 0.01)

    def test_traces(self):
        ids = json.loads((ROOT / "recordings.json").read_text())
        self.assertEqual(set(ids), {j for lst in KEYS.values() for j in lst})
        for key, meta in ids.items():
            a, b = meta["frames"]
            m = recording(key)
            self.assertEqual(m.shape, (b - a, 29))
            self.assertTrue(np.isfinite(m).all())
            for k in (9, 12, 19, 22):
                np.testing.assert_allclose(
                    np.linalg.norm(m[:, k : k + 3], axis=1), 1.0, atol=1.0e-5
                )
            if not key.endswith("_ID"):
                for derivative in [0, 1]:
                    np.testing.assert_allclose(
                        cycle(key)(0, derivative), cycle(key)(1, derivative), atol=1.0e-7
                    )

    def test_data_drives_pose(self):
        t = Capture("run", 3.0)
        s = t.a
        walk = s.clips[0].walk
        a = pose(s, s.clips[0], 3)
        prev = walk.signal

        def changed(t):
            data = prev(t).copy()
            data[4] += 0.13
            data[9:15] = [0.0, -1.0, 0.0, 0.0, 0.0, 1.0]
            return data

        walk.signal = changed
        b = pose(s, s.clips[0], 3)
        self.assertGreater(np.linalg.norm(b.joints[11] - a.joints[11]), 0.025)

    def test_clock(self):
        for seconds in (2.9, 20.01):
            with self.assertRaises(ValueError):
                Capture("run", seconds)
        self.assertEqual(Capture("wait2", 3.5).frames, 84)

    def test_true_return(self):
        v = np.zeros((37105, 3), "f")
        w = v.copy()
        w[-1, 2] = 0.004
        self.assertEqual(spikes(v, w, v, 1.0)[2], 1)
        self.assertEqual(spikes(v, w, 2 * w, 1.0)[2], 0)
        w[-1, 2] = 0.08
        np.testing.assert_array_equal(spikes(v, w, v, 1.0)[:3], [1, 1, 1])

    def test_offline_pairs(self):
        import re

        from movies import CASES, filename
        from package_preview import layout

        html, lookup = layout()
        self.assertNotIn("__ORDER__", html)
        self.assertNotIn("https://", html)
        sequence = json.loads(re.search(r"const records=(.*);", html)[1])
        self.assertEqual(len(sequence), len(CASES))
        rows = lookup.splitlines()[1:]
        for record, name, row in zip(sequence, CASES, rows, strict=True):
            label, gray, dress, left, right = row.split(",")
            self.assertEqual(label, record["title"])
            self.assertEqual({left, right}, {"左", "右"})
            for pair, g, x in zip(record["pairs"], [True, False], [gray, dress], strict=True):
                self.assertEqual(set(pair), {filename(name, g, False), filename(name, g, True)})
                self.assertEqual(x, filename(name, g, False))
                self.assertEqual(pair[int(left == "右")], x)
                self.assertEqual(pair[::-1][int(right == "右")], x)

    def test_slice(self):
        from check_legs import outside

        # A tapering square with edge midpoints at +/- 0.75 on the test plane.
        base = np.array([[-1.0, 0, -1.0], [1.0, 0, -1.0], [1.0, 0, 1.0], [-1.0, 0, 1.0]])
        rings = np.stack([base, base * 0.5 + [0, 1, 0]])
        points = np.array(
            [[0, 0.5, 0.01], [0.74, 0.5, 0.05], [0.76, 0.5, 0.05], [-0.15, 0.5, -0.9]]
        )
        self.assertEqual(outside(points, rings), 2)
        with self.assertRaises(ValueError):
            outside(points, rings[::-1])

    def test_vote_order(self):
        from votes import compare

        record = {"title": "P", "pairs": [["A", "B"], ["C", "D"]]}

        def choice(order):
            return {
                f"0/{g}/{order}/{s}": dict(
                    title="P",
                    left=record["pairs"][g][order ^ s],
                    pick="左" if g or (order ^ s) == 0 else "右",
                )
                for g in range(2)
                for s in range(2)
            }

        one, two = choice(0), choice(1)
        a, b = list(compare([record], one, two))
        self.assertEqual(a[2:], ["A", "A", "A"])
        self.assertEqual(b[2:], ["同じ側", "同じ側", ""])
        with self.assertRaises(ValueError):
            list(compare([record], one, one))
        two["0/0/1/1"]["left"] = "B"
        with self.assertRaises(ValueError):
            list(compare([record], one, two))
