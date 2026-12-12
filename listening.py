"""Local two-seat camera hints and opt-in Strider nods. No image endpoint."""
import argparse
import hmac
import ipaddress
import json
import os
from pathlib import Path
import secrets
import threading
import time
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit


def choose_face(boxes, width, height):
    # Never guess who owns the floor if tracking is ambiguous.
    if len(boxes) != 1:
        return None
    x, y, w, h = map(int, boxes[0])
    if min(w, h) < 52 or min(x, y) < 2 or x+w >= width-2 or y+h >= height-2:
        return None
    return x, y, w, h


def compare(old, current, gap):
    if not old or not current or not 0 < gap < 0.55:
        return "unknown"
    (x, y, w, h), mouth, cheek = current
    (a, b, c, d), prev, ref = old
    if max(abs(x-a), abs(y-b), abs(w-c), abs(h-d)) > 0.12*w:
        return "unknown"
    def diff(p, q):
        return sum(abs(i-j) for i, j in zip(p, q)) / len(p)
    noise = diff(cheek, ref)
    if noise > 18:
        return "unknown"
    delta = diff(mouth, prev)
    if delta > max(9, noise*1.4):
        return "moving"
    return "still" if delta < 7 else "unknown"


def sample(cv, detector, gray):
    h, w = gray.shape
    face = choose_face(detector.detectMultiScale(gray, 1.15, 5, minSize=(52, 52)), w, h)
    if not face:
        return None
    x, y, fw, fh = face
    crop = cv.resize(gray[y:y+fh, x:x+fw], (64, 64))
    return face, crop[40:55, 16:48].tobytes(), crop[23:37, 10:54].tobytes()


class Hints:
    def __init__(self):
        self.latest = (0.0, ("unknown", "unknown"))

    def read(self, now):
        stamp, seats = self.latest
        if not stamp or not 0 <= now-stamp <= 0.7:
            return {"seats": ["unknown", "unknown"], "fresh": False}
        return {"seats": list(seats), "fresh": True}


def camera(cv, cap, detector, hints, flip, stop):
    old, stamp = [None, None], 0.0
    while not stop.is_set():
        ok, frame = cap.read()
        now = time.monotonic()
        if not ok:
            old = [None, None]
            hints.latest = (0.0, ("unknown", "unknown"))
            stop.wait(.1)
            continue
        if now-stamp < .095:
            continue  # keep draining UVC between samples
        gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
        mid = gray.shape[1] // 2
        seats = [sample(cv, detector, part) for part in (gray[:, :mid], gray[:, mid:])]
        if flip:
            seats.reverse()
        hints.latest = (now, tuple(compare(a, b, now-stamp) for a, b in zip(old, seats)))
        stamp, old = now, seats


class Pitch:
    """Only /api/look. The pinned Strider uses yaw for locomotion."""
    def __init__(self, address=None):
        self.address = address
        self.last = -float("inf")
        self.lock = threading.Lock()
        self.status = "ready" if address else "off"

    def send(self, angle):
        conn = HTTPConnection(self.address, timeout=.6)
        try:
            conn.request("GET", "/api/look?pitch=" + str(angle))
            if conn.getresponse().status != 200:
                raise OSError("pitch rejected")
        finally:
            conn.close()

    def request(self, gesture):
        if not self.address or gesture not in ("nod", "wait"):
            return
        if not self.lock.acquire(blocking=False):
            return
        if time.monotonic()-self.last < 3:
            self.lock.release()
            return
        self.last = time.monotonic()
        threading.Thread(target=self.pulse, args=(gesture,), daemon=True).start()

    def pulse(self, gesture):
        success = False
        try:
            self.send(9 if gesture == "nod" else 5)
            time.sleep(.32 if gesture == "nod" else .65)
            success = True
        except Exception:
            pass
        finally:
            try:
                self.send(0)
            except Exception:
                success = False
            self.status = "ok" if success else "error"
            self.lock.release()


def handler(origin, key, hints, pitch):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def allowed(self):
            return self.path == "/listen" and self.headers.get("Origin") == origin

        def respond(self, code, body=b""):
            self.send_response(code)
            if self.allowed():
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Access-Control-Allow-Methods", "POST")
                self.send_header("Access-Control-Allow-Headers", "content-type,x-court-key")
                self.send_header("Access-Control-Allow-Private-Network", "true")
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if body:
                self.wfile.write(body)

        def do_OPTIONS(self):
            self.respond(204 if self.allowed() else 403)

        def do_POST(self):
            if not self.allowed() or not hmac.compare_digest(
                    self.headers.get("X-Court-Key", "").encode(), key.encode()):
                return self.respond(403)
            try:
                n = int(self.headers.get("Content-Length", "0"))
                if not 0 < n <= 128:
                    return self.respond(400)
                data = json.loads(self.rfile.read(n))
                if not isinstance(data, dict) or set(data) != {"gesture"} or data["gesture"] not in ("idle", "nod", "wait"):
                    return self.respond(400)
            except (ValueError, UnicodeError):
                return self.respond(400)
            snapshot = hints.read(time.monotonic())
            if snapshot["fresh"]:
                pitch.request(data["gesture"])
            self.respond(200, json.dumps(dict(snapshot, pitch=pitch.status)).encode())
    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--origin", default="http://localhost:8787")
    parser.add_argument("--cascade", help="path to haarcascade_frontalface_default.xml")
    parser.add_argument("--flip", action="store_true", help="first seat on image right")
    parser.add_argument("--strider", type=ipaddress.IPv4Address, help="optional LAN address for nods")
    args = parser.parse_args()
    origin = args.origin.rstrip("/")
    url = urlsplit(origin)
    if not url.hostname or url.username or url.path or url.fragment or url.query or not (
            url.scheme == "https" or (url.scheme == "http" and url.hostname in ("localhost", "127.0.0.1"))):
        parser.error("Use a single HTTPS or local development origin")
    if args.strider and not any(args.strider in ipaddress.ip_network(net) for net in
                                ("192.168.0.0/16", "172.16.0.0/12", "10.0.0.0/8")):
        parser.error("Strider must use a private LAN IPv4 address")
    import cv2 as cv
    candidates = [Path(args.cascade)] if args.cascade else [
        Path(base) / "haarcascade_frontalface_default.xml" for base in
        (getattr(getattr(cv, "data", None), "haarcascades", ""), "/usr/share/opencv4/haarcascades") if base]
    path = next((p for p in candidates if p.is_file()), None)
    if not path:
        parser.error("Install opencv-data or set --cascade")
    detector = cv.CascadeClassifier(os.fspath(path))
    if detector.empty():
        parser.error("Cannot load the face cascade")
    hints, key, stop = Hints(), secrets.token_urlsafe(24), threading.Event()
    pitch = Pitch(str(args.strider) if args.strider else None)
    with ThreadingHTTPServer(("127.0.0.1", 8765), handler(origin, key, hints, pitch)) as server:
        cap = cv.VideoCapture(args.camera)
        try:
            if not cap.isOpened():
                parser.error("Cannot open camera")
            cap.set(cv.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv.CAP_PROP_FRAME_HEIGHT, 480)
            cap.set(cv.CAP_PROP_BUFFERSIZE, 1)
            thread = threading.Thread(target=camera, args=(cv, cap, detector, hints, args.flip, stop), daemon=True)
            thread.start()
            print(f"Open privately on the connected computer: {origin}/#rdk={key}", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
            finally:
                stop.set()
                thread.join(timeout=2)
        finally:
            cap.release()
