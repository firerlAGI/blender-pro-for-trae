"""Run with the isolated python-fcl interpreter."""
from pathlib import Path
import sys
import unittest
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from check_assembly import inspect


def plane(x):
    return (np.array([[x,0.,0.],[x,1.,0.],[x,1.,1.],[x,0.,1.]],dtype='f8'),
            np.array([[0,1,2],[2,3,0]],dtype='i4'))


class AssemblyTests(unittest.TestCase):
    def test_gap_and_tolerance(self):
        parts = dict(a=plane(0),b=plane(.0004))
        self.assertEqual(len(inspect(parts,.0005)['groups']),1)
        r = inspect(parts,.0001)
        self.assertEqual(r['isolated'],['a','b'])
        self.assertAlmostEqual(r['gaps_to_largest'][0]['gap'],.0004,places=8)

    def test_disconnected_subassembly(self):
        parts = {k:plane(x) for k,x in zip('abcde',[0.,0.,0.,.1,.1])}
        r = inspect(parts,.0005)
        self.assertEqual(r['groups'],[['a','b','c'],['d','e']])
        self.assertEqual(r['isolated'],[])
        self.assertAlmostEqual(r['gaps_to_largest'][0]['gap'],.1,places=7)

    def test_intersection(self):
        v,f = plane(0)
        v[:,0] = v[:,1]-.5
        v[:,1] = .5
        r = inspect(dict(a=plane(0),b=(v,f)),0.)
        self.assertEqual(r['groups'],[['a','b']])


if __name__ == '__main__':
    unittest.main()
