import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "rdk"))
from court_vision import Mouth

def face(brow_y):
    pts=[]
    for i in range(10): pts.append((.25+i*.05, brow_y))      # 眉
    for i in range(12): pts.append((.25+i*.045, .42))        # 目
    for i in range(84): pts.append((.3+(i%12)*.035, .6+(i//12)*.04))  # 鼻と口
    return pts

class Frown(unittest.TestCase):
    def run_faces(self, ys):
        m=Mouth(); t=0
        for y in ys:
            t+=.066; m.feed((1, face(y)), t)
        return m.frown
    def test_lowered_brows(self):
        self.assertGreaterEqual(self.run_faces([.25]*10+[.30]*6), 4)
    def test_neutral(self):
        self.assertEqual(self.run_faces([.25]*16), 0)
    def test_raised(self):
        self.assertEqual(self.run_faces([.25]*10+[.22]*6), 0)

if __name__=="__main__": unittest.main()
