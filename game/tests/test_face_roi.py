import unittest
from types import SimpleNamespace as NS
from rdk.court_vision import Vision

def roi(x, track):
    return NS(track_id=track, points=[], rois=[NS(type="face", rect=NS(x_offset=x,y_offset=30,width=120,height=130))])

class FaceROI(unittest.TestCase):
    def test_presence_without_landmarks(self):
        v=Vision(width=640)
        v.update("face", NS(targets=[roi(90,1),roi(430,2)]), 10)
        s=v.snapshot(10)
        self.assertEqual(s["faces"], 2)
        self.assertEqual(s["visible"], [True,True])
        self.assertEqual(s["landmarks"],0)
        self.assertEqual(s["mouths"],["unknown","unknown"])
        self.assertEqual(s["frown"],[False,False])
        self.assertEqual(v.snapshot(11)["visible"],[False,False])

    def test_center_ambiguous(self):
        v=Vision(width=640)
        v.update("face",NS(targets=[roi(260,1)]), 10)
        self.assertEqual(v.snapshot(10)["faces"],1)
        self.assertEqual(v.snapshot(10)["visible"],[False,False])
