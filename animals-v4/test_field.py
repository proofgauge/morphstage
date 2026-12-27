import csv
import json
from pathlib import Path
import unittest
from field import solo, schedule, subject, frame, pose_view, FPS
from measure import rebounds
from cards import check
import numpy as np


def table(stem):
    with Path(stem + ".csv").open() as inp:
        return list(csv.DictReader(inp))


class Audit(unittest.TestCase):
    def test_return(self):
        data = np.array(
            [[0.2, 0, 0], [0, 0.007, 0], [0, 0, 0.002], [0.031, 0, 0], [0.01, 0, 0]]
        )
        after = np.array(
            [[0.2, 0, 0], [0, -0.007, 0], [0, 0, -0.002], [-0.028, 0, 0], [0, 0.01, 0]]
        )
        self.assertEqual(
            rebounds(data, after).tolist(), [False, True, False, True, False]
        )

    def test_views(self):
        cards = list(Path(".").glob("*.part.json"))
        self.assertEqual(len(cards), 4)
        for path in cards:
            check(path)

    def test_all_samples(self):
        data = table("frames")
        self.assertEqual(len(data), 1395)
        walks = {k: solo(k) for k in ["sheep", "donkey", "pack"]}
        walks.update({f"group{n}": w for n, w in enumerate(schedule())})
        walks.update({k + "_first": solo(k) for k in ["sheep", "donkey", "pack"]})
        for label, w in walks.items():
            rows = [r for r in data if r["case"] == label]
            self.assertEqual(
                list(map(int, [r["frame"] for r in rows])),
                list(range(49 if label.endswith("_first") else 96)),
            )
            for r in rows:
                self.assertLessEqual(float(r["slide_mm"]), 3)
                self.assertLessEqual(float(r["floor_mm"]), 3)
                self.assertLessEqual(float(r["shadow_mm"]), 2)
                self.assertEqual(int(r["flips"]) + int(r["returns"]), 0)
                self.assertLessEqual(int(r["triangles"]), 60000)
                self.assertLessEqual(float(r["root_mm"]), 0.01)
                self.assertLessEqual(float(r["max_step_mm"]), 6600 * w.speed / FPS)
                if w.kind == "sheep":
                    self.assertGreaterEqual(
                        min(float(r[c]) for c in ["carpus", "hock", "fetlock"]), 1.3
                    )

    def test_herd(self):
        data = table("clearance")
        self.assertEqual(len(data), 96)
        self.assertTrue(
            all(
                int(r["pair_count"]) == 45 and float(r["minimum_axis_gap_mm"]) > 0
                for r in data
            )
        )
        animals = schedule()
        self.assertEqual(sum(t.gait != "walk" for t in animals), 2)
        self.assertEqual(len({t.start for t in animals if t.gait == "walk"}), 8)
        self.assertEqual(len({t.speed for t in animals if t.gait == "walk"}), 8)

    def test_reproducible(self):
        for w in [solo("pack"), solo("sheep")]:
            a, f, _ = frame(w, 0.5)
            frame(w, 0.173)
            b, g, _ = frame(w, 0.5)
            self.assertTrue(np.array_equal(a, b) and np.array_equal(f, g))

    def test_taper(self):
        rows = table("limbs")
        self.assertEqual(len(rows), 768)
        for row in rows:
            d = [float(row[f"width_{i}_mm"]) for i in range(0, 201, 50)]
            self.assertTrue(np.all(np.diff(d) < 0))


if __name__ == "__main__":
    unittest.main()
