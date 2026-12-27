"""Geometry and time tests. Run without GNM after make -C seventh."""
import unittest
import numpy as np
from wardrobe import temporal
from .check import Surface, Audit, triangles
from .cut import pattern, folds, A


class Intersection(unittest.TestCase):
    face = np.array([[0, 1, 2]])
    flat = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], np.float32)
    through = np.array([[.15, .15, -1], [.15, .15, 1], [.2, .2, .3]])

    def test_refit_and_cap(self):
        # Exercise both sides of a BVH split, including its cross-subtree path.
        v = np.vstack([self.flat + [2*i, 0, 0] for i in range(8)])
        w = np.vstack([self.through + [2*i, 0, 0] for i in range(8)])
        a = Surface(np.arange(24).reshape(-1, 3)).update(v)
        b = Surface(a.faces).update(w)
        count, ids = a.hits(b, 3)
        self.assertEqual(count, 8)
        self.assertEqual(len(ids), 3)
        self.assertTrue(np.array_equal(ids[:, 0], ids[:, 1]))
        b.update(w+[0, 0, 5])
        self.assertEqual(a.hits(b)[0], 0)
        b.update(w)
        self.assertEqual(b.hits(a)[0], 8)
        both = Surface(np.arange(48).reshape(-1, 3)).update(np.vstack((v, w)))
        self.assertEqual(both.hits(both)[0], 8)

    def test_coplanar_and_seams(self):
        a = Surface(self.face).update(self.flat)
        b = Surface(self.face).update(self.flat+[.33, .33, 0])
        self.assertEqual(a.hits(b)[0], 1)
        # The bounding boxes still overlap.
        b.update(self.flat+[.66, .66, 0])
        self.assertEqual(a.hits(b)[0], 0)
        q = np.array([[0, 1, 3, 2]])
        np.testing.assert_array_equal(triangles(q), [[0, 1, 3], [0, 3, 2]])
        plane = Surface(q).update(np.vstack((self.flat, [1, 1, 0])))
        self.assertEqual(plane.hits(plane)[0], 0)

    def test_guard_native_calls(self):
        for q in ([], [[0, 1]], [[0, 1, -1]], [[0, 1, 2**33]], [[0., 1., 2.]]):
            with self.assertRaises(ValueError):
                Surface(q)
        a = Surface(self.face)
        with self.assertRaises(ValueError):
            a.hits(a)
        for v in (self.flat[:2], self.flat[:, :2], self.flat+np.inf):
            with self.assertRaises(ValueError):
                a.update(v)

    def test_hand_cloth_and_changed_indices(self):
        v = np.vstack((self.through+[0, 0, 5], self.through))
        parts = dict(body=(v, self.face, None), robe=(self.flat, self.face, None))
        audit = Audit()
        self.assertEqual(audit.frame(parts)['robe_body_pairs'], 0)
        parts['body'] = v, self.face+3, None
        self.assertEqual(audit.frame(parts)['robe_body_pairs'], 1)


class Pattern(unittest.TestCase):
    def test_sleeve_seams(self):
        _, keep, f, uv = pattern()
        self.assertEqual(uv.shape, (*f.shape, 2))
        self.assertTrue(np.array_equal(np.unique(f), np.arange(len(keep))))
        edges = np.stack([f, np.roll(f, 1, axis=1)], axis=2).reshape(-1, 2)
        unique, count = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
        self.assertEqual(count.max(), 2)
        # Neckline, lower hem and two cuffs. No open seams at either gusset.
        from .cut import N, CIRC
        self.assertEqual(len(unique[count == 1]), 2*N+2*CIRC)

    def test_individual_folds(self):
        self.assertGreater(np.std(folds(A, .62, 0)-folds(A, .62, 2.38)), .005)

    def test_single_sample_jump(self):
        v = np.zeros((5, 3, 3))
        v[2, 1, 0] = .035
        np.testing.assert_allclose(temporal(v, False)[2], [.035, .035])
        v[:, 1, 0] = np.arange(len(v))*.035
        np.testing.assert_allclose(temporal(v, False), 0, atol=1e-15)


if __name__ == '__main__':
    unittest.main()
