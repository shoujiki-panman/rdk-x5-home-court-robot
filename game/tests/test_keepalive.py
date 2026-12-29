import os, sys, types, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "rdk"))
import court_eyes

class FakeGaze:
    shows = True
    def __init__(self): self.calls = []
    def send(self, side, now, face=None, show=None): self.calls.append((side, face, show))

class KeepAlive(unittest.TestCase):
    def test_keeps_sending_while_the_game_is_slow(self):
        g = FakeGaze()
        court_eyes.last.update(side="left", face=None, show="j", at=10.0)
        self.assertTrue(court_eyes.keep_alive(g, 10.5))
        self.assertTrue(court_eyes.keep_alive(g, 12.0))
        self.assertEqual(g.calls, [("left", None, "j"), ("left", None, None)])
    def test_stops_when_the_game_stops(self):
        g = FakeGaze()
        court_eyes.last.update(side="right", face=None, show=None, at=10.0)
        self.assertFalse(court_eyes.keep_alive(g, 13.5))
        self.assertEqual(g.calls, [])

if __name__ == "__main__": unittest.main()
