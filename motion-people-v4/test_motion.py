"""Regression tests, including deliberately invalid meshes and motion."""

from types import SimpleNamespace
from unittest import TestCase

import numpy as np

from audit import Audit, problems
from motion import program
from rig import Body
from score import Score
from surface import Contact


class Geometry(TestCase):
    def test_refit(self):
        points = np.array(
            [
                [0, 0, 0],
                [1, 0, 0],
                [0, 1, 0],
                [0.16, 0.34, -1],
                [0.14, 0.36, 1],
                [0.8, 0.9, 1],
            ],
            "f",
        )
        query = Contact(points, [[0, 1, 2], [3, 4, 5]])
        self.assertEqual(query(points).tolist(), [[0, 1]])
        points[3:, 0] += 2
        self.assertFalse(len(query(points)))
        with self.assertRaises(ValueError):
            query(points[:-1])

    def test_gates(self):
        v = np.ones((37105, 3), "f")
        v[:3] = [[0, 0, 0], [1, 0, 0], [0, 1, 0]]
        w = SimpleNamespace(
            v=v,
            skin=np.array([[0, 1, 2]]),
            labels=np.zeros(len(v)),
            soles={1: np.arange(2)},
            scale=1,
        )
        audit = Audit(w)

        def run(frames, seat=()):
            score = SimpleNamespace(frames=len(frames), furniture=seat)
            return audit.check(
                score, (SimpleNamespace(body=row, name="test") for row in frames)
            )

        altered = v.copy()
        altered[0, 0] = 0.08
        rows = run([v, altered, v])
        self.assertEqual(rows[1]["jump"], 1)
        self.assertGreater(rows[1]["slip_mm"], 79)
        self.assertTrue(list(problems(rows)))
        self.assertEqual(len(list(problems(run([v] * 50)))), 1)
        altered[0, 1] = -0.00001
        self.assertTrue(list(problems(run([altered]))))
        self.assertGreater(run([v], [(np.array([0, 0, 0.4]), 0, 0.44)])[0]["seat"], 0)


class Motion(TestCase):
    def test_clock_and_seed(self):
        w = Body()
        a = Score(w, program("joined", 4))
        self.assertEqual(a.frames, 480)
        self.assertEqual([c.first for c in a.clips], [0, 132, 204, 288])
        with self.assertRaises(ValueError):
            Score(w, program("walk:3,write:4", 4))

        def sample(seed):
            return next(iter(Score(Body(seed=seed), [("wait", 2)]))).body

        self.assertTrue(np.array_equal(sample(4), sample(4)))
        self.assertFalse(np.array_equal(sample(4), sample(5)))


class Movement(TestCase):
    def test_profiles(self):
        from human import Profile

        people = [Body(profile=Profile(n)) for n in [4, 8, 12, 25]]
        self.assertTrue(
            all(a.profile.head > b.profile.head for a, b in zip(people, people[1:]))
        )
        self.assertTrue(
            all(a.b[56, 1] < b.b[56, 1] for a, b in zip(people, people[1:]))
        )
        with self.assertRaises(ValueError):
            Profile(3)
        with self.assertRaises(ValueError):
            Profile(25, height=0.1)

    def test_footprint_and_clock(self):
        from partners import Take

        for duration in (3, 7, 20):
            take = Take("walk", duration, speed=1.2)
            self.assertEqual(take.frames, 24 * duration)
            tr = take.a.clips[0].walk
            self.assertTrue(0.65 < tr.step * take.w.scale < 0.72)
            self.assertLess(tr.sample(0)[2][1][2], 0.0)
            self.assertGreater(tr.sample(1.077 * tr.dt)[2][1][2], 0.0)

    def test_pen_and_phrases(self):
        from cues import ink, phrase

        tip, active = zip(*(ink(t / 24.0) for t in range(14 * 24)))
        self.assertEqual(np.count_nonzero(np.diff(np.asarray(active, int)) > 0), 15)
        self.assertLess(np.array(tip)[:, 0].min(), -0.29)
        self.assertLess(abs(phrase(7.75) - phrase(7.75 - 1.0e-6)), 0.001)

    def test_pair_and_export(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from motion import export
        from partners import Take

        with TemporaryDirectory() as d:
            dest = Path(d) / "take.npz"
            take = Take("handshake", 3)
            rows, _ = export(take, dest)
            with np.load(dest, allow_pickle=False) as packet:
                self.assertEqual(packet["body"].shape, (72, 37105, 3))
                self.assertEqual(packet["body_b"].shape, (72, 37105, 3))
                self.assertTrue(np.isfinite(packet["joints_b"]).all())
                self.assertTrue(packet["contacts"].all())
            self.assertGreater(rows[0]["contact_samples"], 0)
            self.assertLessEqual(rows[0]["gap_mm"], 5)
            self.assertEqual(rows[0]["cross_frames"], 0)
            with self.assertRaises(FileExistsError):
                export(take, dest)


class Changes(TestCase):
    def test_all_four_pairs_of_limb_traces(self):
        from matrix import take_case
        from measures import inspect

        for activity in ["walk", "jar", "run", "lead"]:
            t = take_case(activity, "woman", 3)
            for score, fs in zip(t.tracks, zip(*t)):
                m, bad = {}, []
                inspect(t, score, fs, m, bad)
                self.assertLess(m["corr_a"], -0.6)
                self.assertLess(m["corr_b"], -0.6)
                self.assertFalse(bad)
                # Swapping the ankle traces must be detected.
                for f in fs:
                    f.joints[[58, 62]] = f.joints[[62, 58]]
                inspect(t, score, fs, m, bad)
                self.assertTrue(any(d.get("criterion") == "corr_a" for d in bad))

    def test_tempo_and_stride(self):
        from partners import Take

        tracks = [
            Take("walk", 3, speed=v).a.clips[0].walk
            for v in (0.3, 0.5, 0.7, 0.9, 1.2, 1.4)
        ]
        for slower, faster in zip(tracks, tracks[1:]):
            self.assertLess(slower.step, faster.step)
            self.assertGreater(slower.dt, faster.dt)

    def test_parameters(self):
        from partners import Take

        for kw in (
            dict(stoop=1.1),
            dict(wait=6),
            dict(stoop=-0.01),
            dict(stair=0.16),
            dict(path=[(0, 0), (0, 1)], slope=11),
            dict(path=[(0, 0), (0, 1)], stair=0.22),
        ):
            with self.assertRaises(ValueError):
                Take("walk", 3, **kw)
        self.assertEqual(
            [Take("wait", 3, seed=i).a.wait for i in range(4, 10)], list(range(6))
        )

    def test_paired_hands_after_bending(self):
        from partners import Take, Profile
        from pose import pose

        for amount in (0.0, 0.5, 1.0):
            t = Take("lead", 3, Profile(80), Profile(6), stoop=amount)
            for i in [0, 18, 31, 47, 71]:
                frames = tuple(pose(s, s.clips[0], i) for s in t.tracks)
                t.connect(frames)
                (gap,) = t.connect(frames, True)
                self.assertLessEqual(abs(gap), 0.005)

    def test_terrain_extrema(self):
        from partners import Take
        from pose import pose

        for d in [0.15, 0.165, 0.18, -0.15, -0.165, -0.18]:
            t = Take("walk", 3, path=[(0.0, 0.0), (0.0, 1.36)], stair=d)
            clip = t.a.clips[0]
            for i in range(t.frames):
                v = pose(t.a, clip, i).body
                h = (v[:, 1] - clip.walk.terrain(v)).min()
                self.assertTrue(0 <= h <= 0.003, (d, i, h))
