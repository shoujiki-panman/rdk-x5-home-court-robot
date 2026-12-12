"""Two seats, no identity tracking. Inputs are ROS 2 ai_msgs landmark arrays."""
from collections import deque
import math
import statistics
import time
from threading import Lock


def raised(group):
    """Shoulders 5/6, elbows 7/8, wrists 9/10 in the 17 point body layout."""
    p, confidence = group.point, getattr(group, "confidence", [])
    def reliable(i):
        return (i < len(p) and math.isfinite(p[i].x) and math.isfinite(p[i].y)
                and min(p[i].x, p[i].y) > 0
                and (not confidence or (i < len(confidence) and confidence[i] >= .35)))
    if not (reliable(5) and reliable(6)):
        return None
    span = abs(p[5].x - p[6].x)
    if span < 24:
        return None
    seen = 0
    for shoulder in (5, 6):
        if reliable(shoulder+2) and reliable(shoulder+4):
            seen += 1
            wrist, elbow = p[shoulder+4], p[shoulder+2]
            if wrist.y < p[shoulder].y - .45*span and wrist.y < elbow.y - .22*span:
                return True
    return False if seen else None


def lip_change(previous, points):
    """Compare the same central lower-face landmarks across frames, normalized to face size.
    A change in vertical spread rejects uniform translation. No fixed 106-point ordering.
    """
    if previous is None or len(points) != 106 or len(previous) != 106:
        return None
    ids = [i for i, (x, y) in enumerate(previous) if .31 < x < .69 and .60 < y < .89]
    if len(ids) < 5:
        return None
    shift = [points[i][1]-previous[i][1] for i in ids]
    if max(map(abs, shift)) > .16:
        return None
    def spread(data):
        return statistics.pstdev(data[i][1] for i in ids)
    return spread(points) - spread(previous)


class Mouth:
    def __init__(self):
        self.history = deque()
        self.moving_until = self.open_until = self.quiet_since = None
        self.track = None

    def feed(self, item, now):
        if item is None:
            self.__init__()
            return
        track, pts = item
        if self.track != track or (self.history and now-self.history[-1][0] > .25):
            self.__init__()
        self.track = track
        while self.history and now-self.history[0][0] > .21:
            self.history.popleft()
        old = self.history[0][1] if self.history else None
        self.history.append((now, pts))
        delta = lip_change(old, pts)
        if delta is None:
            self.quiet_since = self.open_until = self.moving_until = None
            return
        if abs(delta) >= .010:
            if delta > 0 and self.quiet_since is not None and now-self.quiet_since >= .45:
                self.open_until = now+.23
            self.moving_until = now+.18
            self.quiet_since = None
        elif self.quiet_since is None:
            self.quiet_since = now

    def read(self, now):
        if not self.history or now-self.history[-1][0] > .32:
            return "unknown"
        if self.open_until and now < self.open_until:
            return "open"
        if self.moving_until and now < self.moving_until:
            return "moving"
        return "still" if self.quiet_since is not None else "unknown"


class Hand:
    def __init__(self):
        self.since = self.last = self.fired = None
        self.up = None
        self.armed = True
        self.seq = 0

    def feed(self, up, now):
        if up is None or self.last is None or now-self.last > .24 or self.up != up:
            self.since = now
        self.up, self.last = up, now
        if up is False and now-self.since >= .40:
            self.armed = True
        if up is True and self.armed and now-self.since >= .32:
            self.fired = now
            self.armed = False
            self.seq += 1

    def read(self, now):
        if self.fired is None or now-self.fired > .45 or now-self.last > .30 or self.up is not True:
            return 0
        return self.seq


class Vision:
    def __init__(self, width=640, flip=False):
        self.width, self.flip = width, flip
        self.mouths = [Mouth(), Mouth()]
        self.hands = [Hand(), Hand()]
        self.lock = Lock()
        self.last = {"body": None, "face": None}
        self.count = {"body": 0, "face": 0}

    def update(self, kind, msg, now=None):
        now = time.monotonic() if now is None else now
        seats = [[], []]
        for target in msg.targets:
            groups = [g for g in target.points if g.type == kind+"_kps"]
            if len(groups) != 1:
                continue
            g = groups[0]
            if kind == "body":
                value = raised(g)
                if value is None:
                    continue
                x = (g.point[5].x+g.point[6].x)/2
            else:
                rects = [r.rect for r in target.rois if r.type == "face"]
                if len(rects) != 1 or len(g.point) != 106:
                    continue
                r = rects[0]
                if min(r.width, r.height) < 48:
                    continue
                x = r.x_offset + r.width/2
                pts = [((p.x-r.x_offset)/r.width, (p.y-r.y_offset)/r.height) for p in g.point]
                if any(not math.isfinite(a+b) for a,b in pts):
                    continue
                value = (target.track_id, pts)
            if not 0 < x < self.width or abs(x/self.width-.5) < .035:
                continue
            seats[int(x > self.width/2) ^ int(self.flip)].append(value)
        with self.lock:
            self.last[kind] = now
            self.count[kind] += 1
            trackers = self.hands if kind == "body" else self.mouths
            for tracker, values in zip(trackers, seats):
                tracker.feed(values[0] if len(values) == 1 else None, now)

    def snapshot(self, now=None):
        now = time.monotonic() if now is None else now
        with self.lock:
            return {"mouths": [m.read(now) for m in self.mouths],
                    "hands": [h.read(now) for h in self.hands],
                    "fresh": {k: t is not None and now-t < .35 for k,t in self.last.items()}}
