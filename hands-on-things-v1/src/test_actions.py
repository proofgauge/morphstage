import unittest
from audit_actions import *
class Actions(unittest.TestCase):
    def test_reference(self):verify_base()
    def test_exchange(self):
        for k in ('take','offer'):
            a=Motion(Action(k))
            on=a.grasps[0][-1];other=a.partner.grasps[0][-1]
            self.assertTrue(np.all(on|other) and np.any(on&other))
            inspect(a)
    def test_wrong_contact(self):
        a=Motion(Action('read'))
        a.p[len(a.p)//2,11:32,2]+=.006
        with self.assertRaises(ValueError):contact(a,a.grasps[0])
    def test_contact_offset(self):
        a=Motion(Action('read'))
        a.p[:,11:32,2]+=.006
        with self.assertRaises(ValueError):contact(a,a.grasps[0])
    def test_foot(self):
        a=Motion(Action('read'))
        a.p[30,58,0]+=.0001
        with self.assertRaises(ValueError):inspect(a)
    def test_compatibility(self):
        with self.assertRaises(ValueError):Action('read',prop='coin')
    def test_speed(self):
        for speed in [.65,1.,1.38]:
            inspect(Motion(Action('welcome',speed=speed,mood='quick')))
if __name__=='__main__':unittest.main()
