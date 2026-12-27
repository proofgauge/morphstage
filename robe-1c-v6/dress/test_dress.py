"""Run without weights: python -m unittest dress.test_dress"""
import unittest
import numpy as np
from .check import Audit,Surface,seat,triangles
from .run import verify,audit_motion,chatter
from .cut import panel,pattern


class Checks(unittest.TestCase):
    def test_intersection(self):
        triangle=np.array([[0,1,2]],int)
        here=np.array([[0,1,0],[1,1,0],[.5,1,1.]])
        cross=np.array([[.5,.5,.5],[.5,1.5,.5],[.55,1.5,.5]])
        for v in (cross,here+.05*np.array([1,0,0])):
            with self.assertRaisesRegex(ValueError,'robe_body'):
                verify({'body':(here,triangle,None),'robe':(v,triangle,None)},Audit())
        verify({'body':(here,triangle,None),'robe':(here+[0,.001,0],triangle,None)},Audit())
        with self.assertRaisesRegex(ValueError,'robe_robe'):
            verify({'robe':(np.vstack((here,cross)),np.vstack((triangle,triangle+3)),None)},Audit())
        with self.assertRaisesRegex(ValueError,'belt_robe'):
            verify({'robe':(here,triangle,None),'belt':(cross,triangle,None)},Audit())

    def test_floor(self):
        v,q,t=seat(.44)
        self.assertAlmostEqual(v[:,1].max(),.44)
        with self.assertRaisesRegex(ValueError,'hem_floor'):
            verify({'hem':(v-[0,.41,0],q,t)},Audit())

    def test_single_step(self):
        trace=np.zeros((8,9,3),'f')
        trace[3,4,1]=.013
        with self.assertRaises(ValueError):
            audit_motion(trace,1.)
        trace[::2,2,0]=.0007
        self.assertGreater(chatter(trace).sum(),0)
        trace[2,0,0]=np.nan
        with self.assertRaises(ValueError):
            audit_motion(trace,1.)

    def test_open_sheet_and_seams(self):
        _,q,uv=panel(np.zeros((81,209,3)),False)
        self.assertEqual(len(q),80*208)
        self.assertEqual(uv.shape,(*q.shape,2))
        self.assertTrue(np.all(np.ptp(q%209,axis=1)==1))
        _,keep,q,uv=pattern()
        self.assertEqual(len(keep),len(np.unique(q)))
        self.assertEqual(len(triangles(q)),len(q)*2)
        self.assertTrue(np.isfinite(uv).all())

if __name__=='__main__':
    unittest.main()
