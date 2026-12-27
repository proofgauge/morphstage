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
