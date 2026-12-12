import http.client
import json
import threading
import time
import unittest
from unittest.mock import Mock, patch

from listening import choose_face, compare, Hints, Pitch, handler, ThreadingHTTPServer


class CameraTest(unittest.TestCase):
    def test_faces(self):
        face = (10, 10, 80, 80)
        self.assertEqual(choose_face([face], 320, 480), face)
        for group in ([], [face, face], [(0, 4, 60, 60)], [(10, 20, 10, 10)]):
            self.assertIsNone(choose_face(group, 320, 480))

    def test_motion(self):
        box = (10, 10, 100, 100)
        old = (box, bytes(40), bytes(40))
        self.assertEqual(compare(old, old, .2), "still")
        change = bytes([25]*40)
        self.assertEqual(compare(old, (box, change, bytes(40)), .2), "moving")
        for new in (None, ((40, 30, 100, 100), change, bytes(40)), (box, change, change)):
            self.assertEqual(compare(old, new, .2), "unknown")
        self.assertEqual(compare(old, old, 1), "unknown")

    def test_stale(self):
        hints = Hints()
        hints.latest = (12, ("moving", "still"))
        self.assertEqual(hints.read(12.4)["seats"], ["moving", "still"])
        self.assertFalse(hints.read(13)["fresh"])
        self.assertEqual(hints.read(13)["seats"], ["unknown", "unknown"])

    @patch("listening.HTTPConnection")
    @patch("listening.time.sleep")
    def test_pitch_only(self, sleep, http):
        pitch = Pitch("192.168.0.8")
        conn = http.return_value
        conn.getresponse.return_value.status = 200
        pitch.lock.acquire()
        pitch.pulse("nod")
        self.assertEqual([c.args for c in conn.request.call_args_list], [
            ("GET", "/api/look?pitch=9"), ("GET", "/api/look?pitch=0")])
        self.assertEqual(pitch.status, "ok")
        pitch.lock.acquire()
        conn.request.side_effect = OSError()
        pitch.pulse("wait")
        self.assertEqual(conn.request.call_args.args, ("GET", "/api/look?pitch=0"))
        self.assertEqual(pitch.status, "error")
        self.assertFalse(pitch.lock.locked())

    def test_http(self):
        origin = "http://localhost:8787"
        hints, pitch = Hints(), Mock(status="off")
        with ThreadingHTTPServer(("127.0.0.1", 0), handler(origin, "abc", hints, pitch)) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            def post(data, key="abc", site=origin, method="POST"):
                c = http.client.HTTPConnection(*server.server_address, timeout=2)
                c.request(method, "/listen", json.dumps(data),
                          {"Origin": site, "X-Court-Key": key})
                response = c.getresponse()
                body = response.read()
                c.close()
                return response.status, json.loads(body) if body else None
            try:
                self.assertEqual(post({}, method="OPTIONS")[0], 204)
                self.assertEqual(post({"gesture": "nod"}, key="bad")[0], 403)
                self.assertEqual(post({"gesture": "nod"}, site="https://example.org")[0], 403)
                self.assertEqual(post({"gesture": "walk"})[0], 400)
                self.assertEqual(post({"gesture": "nod", "text": "x"})[0], 400)
                self.assertFalse(post({"gesture": "nod"})[1]["fresh"])
                pitch.request.assert_not_called()
                hints.latest = (time.monotonic(), ("moving", "still"))
                self.assertEqual(post({"gesture": "nod"}), (200, {
                    "seats": ["moving", "still"], "fresh": True, "pitch": "off"}))
                pitch.request.assert_called_once_with("nod")
            finally:
                server.shutdown()


if __name__ == "__main__":
    unittest.main()
