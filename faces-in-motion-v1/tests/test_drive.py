from pathlib import Path
import unittest,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from targets import *

class Signals(unittest.TestCase):
    def test_blinks(self):
        for age in (20,35,70,90):
            for seed in (26,31,172):
                a=Track(age=age,seed=seed)
                values=np.array([a(t/FPS).blink for t in range(60*FPS)])
                peaks=np.where(np.diff((values>.99).astype(int))>0)[0]
                self.assertEqual(len(peaks),15)
                self.assertTrue(np.any(np.diff(peaks)<FPS*.65))
                self.assertLess(a(1.17).yaw,1.)
                self.assertGreater(a(1.17).eye_x,10.)
                self.assertGreater(a(1.98).yaw,6.)
    def test_tempo(self):
        y=Track('sad',age=20);old=Track('sad',age=70)
        self.assertLess(old(.97).sad,y(.97).sad)
        self.assertLess(old(2.1).sad,y(2.1).sad)
        self.assertLess(Track('read')(.13).eye_x,Track('read')(1.58).eye_x)
        self.assertGreater(Track('read')(.13).eye_y,Track('read')(6.13).eye_y)
        self.assertEqual(Track('pray')(2).blink,1.)
    def test_ranges(self):
        for tag in MOODS:
            with self.assertRaises(ValueError):Track(tag,strength=1.1)
            for n in range(0,100):
                p=Track(tag,strength=0)(n/24)
                for name in ('sad','surprise','smile','prayer','press','pinch','squint'):
                    self.assertEqual(p.row()[name],0.)
        for b in ['after','cold','tired','rest']:
            p=Track(breath=b)
            self.assertGreater(np.ptp([p(n/FPS).chest for n in range(192)]),.01)
    def test_speech(self):
        phones=load_phones(ROOT/'example.csv')
        for a,b,k in phones:
            s=Track('speak',phones=phones)((a+b)/2)
            self.assertAlmostEqual(sum(s.mouth),1.)
            self.assertEqual(list(VOWELS)[np.argmax(s.mouth)],VISES[k])
        self.assertEqual(lips(.83,phones)[1],1)
    def test_outlier(self):
        if not (ROOT/'src/stage.so').exists():self.skipTest('compile stage for geometry tests')
        from clips import test_point
        p=np.zeros((1,3))
        self.assertEqual(test_point(p,p+.014,p,1.)[1],1)
        self.assertEqual(test_point(p,p+.014,p+.028,1.)[1],0)
if __name__=='__main__':unittest.main()
