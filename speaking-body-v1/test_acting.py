from acting import *
from audit import *
import unittest


class Test(unittest.TestCase):
    def test_basic(self):
        for k in KINDS:
            a = make(k)
            assert len(a.t) == 240 and len(a.marks) == 2
            assert len(a.turns) == 2 and a.turns[1] == (8.43, 1)
            assert (a.state[a.t < 8.39, 1, 18] == 0).all()
            assert a.state[a.t > 8.43, 1, 18].max() > 0.6
            assert a.state[:190, 1, 26].max() > 0.75
            assert max(a.state[:, 0, 5]) > 0.008 and max(a.state[:, 1, 5]) > 0.008
            assert max(a.state[:, 0, 22]) - min(a.state[:, 0, 22]) > 0.14

    def test_change(self):
        a = make()
        x, fs = readvoice("examples/tell.wav")
        first = next(w for w in a.words if w["word"] == "wind")
        x[round(fs * first["start"]) : round(fs * first["end"])] = 0
        changed = analyze(x, fs, a.spec)
        assert schedule(changed, "tell", 10)[0][0]["word"] != "wind"
        assert not schedule(analyze(x * 0, fs, a.spec), "tell", 10)[0]
        with self.assertRaises(ValueError):
            analyze(x, fs, dict(a.spec, words=a.words[::-1]))
        with self.assertRaises(ValueError):
            analyze(x, fs, dict(a.spec, intent="other"))

    def test_side(self):
        for k in KINDS:
            a = make(k)
            with np.load("points/" + k + ".npz") as z:
                assert np.array_equal(z["points"], a.points)
            assert len(list(timing(a))) == 2
            frame_tests(a)

    def test_clock(self):
        for k in KINDS:
            q = make(k)
            p = make(k, 4124 + KINDS.index(k))
            assert np.array_equal(q.state[:, :, :28], p.state[:, :, :28])
            assert not np.array_equal(q.state[:, :, 28:], p.state[:, :, 28:])
            assert all(abs(m["start"] - n["start"]) > 0.10 for m, n in zip(q.marks, p.marks))

    def test_injected(self):
        regression()
        a = make("scold")
        a.points[12, 0, 54, 1] += 0.286
        with self.assertRaises(AssertionError):
            frame_tests(a)
        a = make("teach")
        a.points[32:, 0, 14, 0] += 0.004
        with self.assertRaises(AssertionError):
            frame_tests(a)


if __name__ == "__main__":
    unittest.main()
