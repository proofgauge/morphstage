import ast
import csv
import importlib
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

from audit import PROFILES, GROUNDS, angle
from examples import CASES, take
from ground import Map, Line, Course
from model import load_gnm_asset
from points import sample, generate
from rig import SIDES, Z, UP, unit
from walk import Walk, walk, Person
from example_map import create

ROOT = Path(__file__).parent


def table(name):
    with (ROOT / name).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


class Recorded(unittest.TestCase):
    def test_saved(self):
        self.assertEqual(len(sample()["points"]), 20)
        cane = sample("cane", 65)
        self.assertIn("grip", cane["points"])
        self.assertAlmostEqual(cane["time"], 65 / 24)
        self.assertRaises(IndexError, sample, "cane", 65, 1)
        rows = table("tracks.csv")
        measurements = table("checks.csv")
        self.assertEqual({r["case"] for r in measurements}, set(CASES))
        for row in measurements:
            for actor in range(2 if row["case"] in ("help", "trace") else 1):
                track = [
                    r
                    for r in rows
                    if r["case"] == row["case"] and int(r["actor"]) == actor
                ]
                self.assertEqual(
                    [int(r["frame"]) for r in track], list(range(int(row["frames"])))
                )
                self.assertTrue(
                    all(r["lockL"] == "1" or r["lockR"] == "1" for r in track)
                )

    def test_arm_phase(self):
        rows = table("tracks.csv")
        for name, actor in sorted({(x["case"], x["actor"]) for x in rows}):
            d = [x for x in rows if (x["case"], x["actor"]) == (name, actor)]

            def z(point):
                return np.array([float(x[point + "_z"]) for x in d])

            for side, other in [("L", "R"), ("R", "L")]:
                if (name, actor, side) in (
                    ("cane", "0", "L"),
                    ("help", "0", "R"),
                    ("help", "1", "L"),
                ):
                    continue
                free = np.ones(len(d), bool)
                if name == "rock" and side == "R":
                    free = (np.arange(len(d)) < 40) | (np.arange(len(d)) > 103)
                leg = z("ankle" + side) - z("ankle" + other)
                arm = z("wrist" + side) - z("shoulder" + side)
                corr = np.corrcoef(leg[free], arm[free])[0, 1]
                self.assertLess(corr, -0.75, (name, actor, side, corr))

    def test_matrix(self):
        rows = table("matrix.csv")
        self.assertEqual(
            {r["case"] for r in rows},
            {f"{g}-{i+1}" for i in range(len(PROFILES)) for g in GROUNDS},
        )
        for r in rows + table("checks.csv"):
            self.assertEqual(r["pass"], "1")
            self.assertLessEqual(float(r["slip_mm"]), 3.0)
            self.assertLessEqual(float(r["plane_mm"]), 5.0)
            self.assertLessEqual(float(r["through_mm"]), 5.0)
            self.assertLessEqual(float(r["cane_mm"]), 3.0)
            self.assertLessEqual(float(r["palm_mm"]), 3.0)
            self.assertGreaterEqual(float(r["knee_min"]), 5.0)
            self.assertLessEqual(float(r["knee_max"]), 15.0)
            self.assertEqual(int(r["pops"]), 0)

    def test_image(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "plane.png"
            Image.fromarray(np.array([[0, 10], [20, 30]], dtype="uint8")).save(path)
            m = Map.png(path, (0.5, 0.5), (0.0, 0.0), 0.01)
            self.assertAlmostEqual(m(0.25, 0.25), 0.15)
            self.assertAlmostEqual(m(0.5, 0.5), 0.30)
            with self.assertRaisesRegex(ValueError, "地図の外"):
                m(-0.01, 0.0)
            with self.assertRaises(FileNotFoundError):
                load_gnm_asset(Path(temp))
        with self.assertRaises(ValueError):
            Line([(1, 1), (1, 1)])


class Model(unittest.TestCase):
    def test_card(self):
        part = json.loads(
            (ROOT / "uneven-ground-walk-v1.part.json").read_text(encoding="utf-8")
        )
        self.assertEqual(part["kind"], "act")
        module = importlib.import_module(Path(part["module"]).stem)
        call = ast.parse(part["call"], mode="eval").body
        planned = getattr(module, call.func.id)(
            **{k.arg: ast.literal_eval(k.value) for k in call.keywords}
        )
        ground = getattr(module, part["ground"].split("(")[0])
        self.assertEqual(planned.person.height, 1.70)
        self.assertFalse(part.get("views") or part.get("seat"))
        self.assertTrue(part["stand"])
        for x, z, yaw in part["stand"]:
            self.assertEqual(yaw, 0)
            self.assertEqual((x, z), tuple(planned.line.at(0)[0][::2]))
            f = planned.sample(0, True)
            for s, j, a in SIDES:
                sole = planned.sole[s]
                for vx, vy, vz in f.skin[sole.ids[sole.low]]:
                    self.assertLessEqual(abs(vy - ground(vx, vz)), 0.01)

    def test_map_and_points(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "hill"
            create(path)
            metrics = generate(path / "run.json", path / "steps.csv")
            self.assertEqual(metrics["pass"], 1)
            last = sample("custom", metrics["frames"] - 1, source=path / "steps.csv")
            self.assertAlmostEqual(
                last["points"]["ankleR"][1], 0.46 + 0.079, delta=0.005
            )
            self.assertTrue(last["left"] and last["right"])

    def test_rejection(self):
        for high in (0.54, -0.54):
            with self.assertRaisesRegex(ValueError, "登れない"):
                Walk(Course("up", rise=high), [(0, 0), (0, 0.816)])
        with self.assertRaisesRegex(ValueError, "登れない"):
            Walk(Map(np.zeros((4, 4)), (0.01, 0.01), (0.0, 0.0)), [(0, 0), (0, 1.5)])

    def test_feet_and_eyes(self):
        a = walk("up", 4)
        b = walk("up", 4, Person(77, 1.57, 56, "woman", 0, True))
        self.assertEqual(len(a.moving), 5)
        self.assertEqual(len(b.moving), 8)
        self.assertLess(a.frames, b.frames)
        for i, s in enumerate(a.moving):
            f = a.pose((a.ends[i] + a.ends[i + 1]) // 2)
            for eye in [6, 7]:
                self.assertGreater(
                    (f.r[eye] @ Z) @ unit(a.states[i + 1][s].aim - f.p[eye]), 0.9999
                )
        slope = walk("slope", 4)
        for i in range(slope.frames):
            frame = slope.pose(i)
            for s, j, _ in SIDES:
                if s not in frame.contacts:
                    continue
                self.assertGreater(
                    (frame.r[j + 2] @ UP) @ unit(np.array([-0.067, 1.0, -0.14])), 0.9999
                )
                self.assertTrue(5 <= angle(frame.p, j) <= 15)

    def test_soft_ground_and_following(self):
        a = walk("level", 7)
        for name, sink in [("sand", 0.016), ("mud", 0.009)]:
            soft = walk(name, 7)
            self.assertGreater(len(soft.marks), len(a.marks))
            self.assertEqual(soft.sink, sink)
        trace = take("trace")
        self.assertGreater(trace.offsets[0], 0)
        a, b = trace.actors
        self.assertEqual(a.marks, b.marks)
        for f, g in zip(a.states, b.states):
            for s in (-1, 1):
                np.testing.assert_allclose(f[s].aim, g[s].aim, atol=1e-8)

    def test_shared_hand_and_rest(self):
        t = take("help")
        frames = t.sample(t.count // 2, True)
        left, right = [
            f.skin[a.w.hands[s].dst] for a, f, s in zip(t.actors, frames, (1, -1))
        ]
        self.assertLess(cKDTree(left).query(right)[0].min(), 0.003)
        self.assertLess(left[:, 0].max(), right[:, 0].min())
        w = take("rock").actors[0]
        shelf, lo, hi = w.brace
        self.assertGreater(hi - lo, 12)
        np.testing.assert_allclose(w.pose(lo).p[[0, 58, 62]], w.pose(hi).p[[0, 58, 62]])
        f = w.sample(lo + 1, True)
        ids = w.w.hands[1].dst
        near = f.skin[ids] - shelf
        self.assertGreater(
            (
                (abs(near[:, 0]) < 0.14)
                & (abs(near[:, 2]) < 0.14)
                & (abs(near[:, 1]) < 0.003)
            ).sum(),
            15,
        )

    def test_door_including_pack(self):
        from view import Scene, actor

        w = take("climb").actors[0]
        mid, axis, high = w.gate
        gaps = []
        for f in range(w.frames):
            scene = Scene()
            actor(scene, w, w.sample(f, True), 0)
            for v, _, _ in scene.parts:
                q = v[abs((v - mid) @ axis) < 0.06]
                if len(q):
                    gaps.append(high - q[:, 1].max())
        self.assertGreater(min(gaps), 0)


if __name__ == "__main__":
    unittest.main()
