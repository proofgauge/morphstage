"""Run with python -m unittest. Set GNM_DIR for the integration cases."""

import tempfile
import unittest
from pathlib import Path

import numpy as np

from anatomy import Hand
from hands import export
from sequence import FPS, KNOB, PAPER, Sequence
from surface import Contact
from verify import PROFILES, Audit


class GeometryTests(unittest.TestCase):
    def setUp(self):
        self.p = np.array(
            [[-3, -1, 0], [3, -1, 0], [0, 2, 0], [0, 0, -1], [0, 0, 1], [0, 3, 0]],
            float,
        )
        self.f = np.array([[0, 1, 2], [3, 4, 5]])
        self.query = Contact(self.p, self.f)

    def test_refit_and_two_surfaces(self):
        self.assertEqual(len(self.query(self.p)), 1)
        p = self.p.copy()
        p[3:, 0] += 8
        self.assertEqual(len(self.query(p)), 0)
        hit = self.query.against(p, self.p[3:], self.f[:1])
        self.assertEqual(hit.tolist(), [[0, 0]])
        self.assertEqual(len(self.query(self.p)), 1)

    def test_distance_to_face_edge_vertex(self):
        for pt, d in [([0, 0, 1], 1.0), ([0, -3, 0], 2.0), ([0, 5, 4], 5.0)]:
            self.assertAlmostEqual(self.query.gap(pt, self.p, self.f[:1]), d)

    def test_corrupt_geometry(self):
        with self.assertRaises(ValueError):
            self.query(self.p * np.nan)
        with self.assertRaises(ValueError):
            self.query.against(self.p, self.p[:2], self.f)


class RigTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = Hand(*PROFILES[2])

    def test_dimensions_and_reproducibility(self):
        h = self.h
        self.assertEqual(len(h.nail_ranges), 5)
        np.testing.assert_array_equal(h.v, Hand(*PROFILES[2]).v)
        self.assertTrue(np.all(h.length != Hand(*PROFILES[2][:-1], seed=17).length))
        with self.assertRaises(ValueError):
            Hand(work=1.01)
        with self.assertRaises(ValueError):
            Sequence(h, seconds=0.2)

    def test_tip_and_independent_flexion(self):
        s = Sequence(self.h, "write")
        a = []
        w = []
        for i in [0, 4, 10, 16, 24, 33, 42, 52]:
            f = s.pose(i)
            a.append(f.angles[0, :, 3])
            w.append(f.props[0][1][:, 1])
            c, R = f.props[0]
            nib = c + R[:, 1] * s.s * 64
            home = s.prop.center + s.prop.R[:, 1] * s.s * 64
            np.testing.assert_allclose(nib - home, s.stroke(i / FPS), atol=1e-7)
            self.assertLessEqual((nib - home) @ PAPER, 1e-7)
        self.assertGreater(np.ptp(np.array(w), axis=0).max(), 0.01)
        self.assertLess(abs(np.corrcoef(np.asarray(a).T[:2])[0, 1]), 0.92)

    def test_injected_errors_fail(self):
        s = Sequence(self.h, "write")
        audit = Audit(s)
        self.assertTrue(audit.check(s.pose(0))["pass"])
        f = s.pose(1)
        f.hands[0][:, 0] += 25
        self.assertFalse(audit.check(f)["pass"])
        row = audit.check(s.pose(2))
        self.assertTrue(row["jumps"] and row["shakes"])
        f = s.pose(3)
        f.squash = 2.001
        self.assertFalse(Audit(s).check(f)["pass"])
        f = s.pose(4)
        f.nail = -0.001
        self.assertTrue(Audit(s).check(f)["penetration_frames"])

    def test_invalid_export_never_published(self):
        with tempfile.TemporaryDirectory() as dest:
            path = Path(dest) / "broken.npz"
            s = Sequence(self.h, "cane", 1)
            bad = s.pose(0)
            bad.squash = 2.5
            s.pose = lambda index: bad
            with self.assertRaises(ValueError):
                export(s, path)
            self.assertFalse(path.exists())
            path.write_bytes(b"original")
            with self.assertRaises(ValueError):
                export(s, path)
            self.assertEqual(path.read_bytes(), b"original")

    def test_carry_exchange(self):
        s = Sequence(self.h, "lamp")
        a = Audit(s)
        for i in [0, 61, 69, 90]:
            f = s.pose(i)
            row = Audit(s).check(f)
            self.assertTrue(row["pass"])
            center, R = f.props[0]
            self.assertTrue(np.isfinite(center + R @ KNOB * s.s).all())
        self.assertEqual(a.summary["hands"], 2)

    def test_lag(self):
        s = Sequence(self.h, "relax")
        a = s.pose(0).angles[0]
        b = s.pose(21).angles[0]
        self.assertGreater(a[0, 2] - b[0, 2], 0.5)
        self.assertAlmostEqual(a[4, 2], b[4, 2])


if __name__ == "__main__":
    unittest.main()
