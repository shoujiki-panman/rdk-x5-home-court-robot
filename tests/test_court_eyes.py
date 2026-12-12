import json
import time
import threading
import unittest
from types import SimpleNamespace as NS
from unittest.mock import Mock
from http.client import HTTPConnection
from court_eyes import handler, ThreadingHTTPServer, Gaze
from court_vision import Vision, Hand, raised


def group(kind, pts):
    return NS(type=kind+"_kps", point=[NS(x=x,y=y) for x,y in pts], confidence=[.9]*len(pts))


def body(x, up):
    pts = [(x,100)]*17
    pts[5:11] = [(x-40,140),(x+40,140),(x-50,130),(x+50,165),
                 (x-62,65 if up else 180),(x+60,188)]
    return NS(points=[group("body",pts)])


def face(x, gap=4, dy=0, track=1):
    pts = [(x,130+dy)]*96 + [(x+i,175+dy+sign*gap) for i in range(5) for sign in (-1,1)]
    rect = NS(x_offset=x-50,y_offset=100+dy,width=100,height=100)
    return NS(points=[group("face",pts)],rois=[NS(type="face",rect=rect)],track_id=track)


class Tests(unittest.TestCase):
    def test_raised_only_when_reliable(self):
        g = body(100,True).points[0]
        self.assertTrue(raised(g))
        g.confidence[9] = .1
        self.assertFalse(raised(g))
        self.assertIsNone(raised(group("body",[])))

    def test_raise_release_raise(self):
        h = Hand()
        for i in range(35):
            h.feed(True,i*.05)
        self.assertEqual(h.seq,1)
        self.assertEqual(h.read(1.7),0)
        h.feed(None,1.8)
        for i in range(10):
            h.feed(True,1.9+i*.05)
        self.assertEqual(h.seq,1)
        for i in range(10):
            h.feed(False,2.5+i*.05)
        for i in range(10):
            h.feed(True,3+i*.05)
        self.assertEqual(h.read(3.46),2)

    def test_brief_raise_multiple_and_flip(self):
        v = Vision(flip=True)
        for i in range(12):
            v.update("body",NS(targets=[body(100,True),body(460,i<4)]),i*.04)
        self.assertEqual(v.snapshot(.45)["hands"],[0,1])
        v.update("body",NS(targets=[body(100,True),body(130,True)]),.46)
        self.assertEqual(v.snapshot(.47)["hands"],[0,0])

    def test_lips_reopen_after_rest_only(self):
        v = Vision()
        for i in range(16):
            v.update("face",NS(targets=[face(130,dy=i),face(450)]),i*.05)
        self.assertEqual(v.snapshot(.78)["mouths"],["still","still"])
        v.update("face",NS(targets=[face(130,dy=25),face(450,gap=9)]),.8)
        self.assertEqual(v.snapshot(.81)["mouths"],["still","open"])
        v.update("face",NS(targets=[face(130,track=8)]),.9)
        self.assertEqual(v.snapshot(.91)["mouths"],["unknown","unknown"])

    def test_loss_and_simultaneous_faces(self):
        v = Vision()
        for i in range(12):
            v.update("face",NS(targets=[face(120),face(160),face(560)]),i*.05)
        self.assertEqual(v.snapshot(.56)["mouths"],["unknown","still"])
        self.assertFalse(v.snapshot(1)["fresh"]["face"])
        self.assertEqual(v.snapshot(1)["mouths"],["unknown","unknown"])

    def test_usb_limits_and_fault(self):
        port = Mock()
        gaze = Gaze(port,True)
        gaze.send("right",10)
        gaze.send("left",10.05)
        port.write.assert_called_once_with(b"L\n")
        port.write.side_effect = OSError("gone")
        gaze.send("left",11)
        self.assertEqual(gaze.status,"fault")
        gaze.send("right",13)
        self.assertEqual(port.write.call_count,2)

    def test_paired_loopback(self):
        origin = "http://localhost:8787"
        port = Mock()
        with ThreadingHTTPServer(("127.0.0.1",0),handler(origin,"local",Vision(),Gaze(port))) as server:
            threading.Thread(target=server.serve_forever,daemon=True).start()
            def post(obj,key="local",site=origin,method="POST"):
                c = HTTPConnection(*server.server_address,timeout=2)
                c.request(method,"/eyes",json.dumps(obj),{"Origin":site,"X-Court-Key":key})
                r=c.getresponse()
                content=r.read()
                c.close()
                return r.status,json.loads(content) if content else {}
            try:
                self.assertEqual(post({},method="OPTIONS")[0],204)
                self.assertEqual(post({"look":"left"},key="wrong")[0],403)
                self.assertEqual(post({"look":"left"},site="https://example.org")[0],403)
                self.assertEqual(post({"look":"up"})[0],400)
                self.assertEqual(post({"look":"left","image":1})[0],400)
                status,data=post({"look":"left"})
                self.assertEqual(status,200)
                self.assertEqual(set(data),{"hands","mouths","output","fresh"})
                port.write.assert_called_once_with(b"C\n")
            finally:
                server.shutdown()

if __name__ == "__main__":
    unittest.main()
