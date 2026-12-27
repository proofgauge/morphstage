import unittest
from pathlib import Path

import numpy as np

from audit import inspect
from export import ACTIONS, scene, values
from kin import B, mag, parents


class Checks(unittest.TestCase):
    def test_cloth(self):
        for k, field, size in [
            ("drape", "cloak_points", (120, 53, 47, 3)),
            ("mend", "net_points", (120, 25, 17, 3)),
        ]:
            q = values(scene(k))
            self.assertEqual(q[field].shape, size)
            self.assertGreater(abs(q[field][0] - q[field][-1]).max(), 0.01)
            if k == "drape":
                np.testing.assert_allclose(
                    np.ptp(q["cloak_cut_m"].reshape(-1, 2), axis=0), [1.4, 1.4]
                )

    def test_clock(self):
        for key in ACTIONS:
            with np.load(Path("motion") / (key + ".npz"), allow_pickle=False) as z:
                p = z["p"]
                self.assertEqual(p.shape, (120, 64, 3))
                self.assertTrue(np.isfinite(p).all())
                np.testing.assert_allclose(np.diff(z["time"]), 1 / 24)
                r = z["r"]
                base = z["rest"]
                delta = np.einsum(
                    "tkij,kj->tki", r[:, parents[1:]], base[1:] - base[parents[1:]]
                )
                np.testing.assert_allclose(
                    p[:, parents[1:]] + delta, p[:, 1:], rtol=0, atol=4e-7
                )

    def test_anthropometry(self):
        lens = mag(B - B[parents])
        lens[10] *= 1.017
        lens[34] *= 1.017
        a = scene("read", bones=lens)
        inspect(a)
        np.testing.assert_allclose(mag(a.p[:, 10] - a.p[:, 9]), lens[10], atol=1.0e-9)
        with self.assertRaises(ValueError):
            scene("read", bones=lens[:18])

    def test_fail_if_grip_drifts(self):
        a = scene("rise")
        a.centres[-1][0][42, 0] += 0.006
        with self.assertRaises(AssertionError):
            inspect(a)

    def test_lift(self):
        a = scene("read")
        a.p[40:, 58, 1] += 0.004
        with self.assertRaises(AssertionError):
            inspect(a)

    def test_finger(self):
        a = scene("underline")
        a.curl[-1][15, 1, 1] = -6
        with self.assertRaises(AssertionError):
            inspect(a)

    def test_pen(self):
        for key in ("write", "dip", "underline"):
            q = scene(key)
            c, w = q.centres[-1]
            from digits import axis

            actual = c - 0.052 * w @ axis(-1, "pen")
            self.assertLess(np.max(mag(actual - q.pen_tip)), 0.001)

    def test_archive_profile(self):
        for k in ("bow", "mend", "wake"):
            a = scene(k, "woman", 8)
            inspect(a)


if __name__ == "__main__":
    unittest.main()
