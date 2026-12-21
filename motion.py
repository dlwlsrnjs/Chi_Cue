import math
import time

PATH_HZ = 30

# Keys physically adjacent on a QWERTY board, for plausible typos.
_NEIGH = {
    "q": "wa", "w": "qes", "e": "wrd", "r": "etf", "t": "ryg", "y": "tuh", "u": "yij",
    "i": "uok", "o": "ipl", "p": "o", "a": "qsz", "s": "awdz", "d": "sefc", "f": "drgv",
    "g": "fthb", "h": "gyjn", "j": "hukm", "k": "jil", "l": "kop", "z": "asx", "x": "zsdc",
    "c": "xdfv", "v": "cfgb", "b": "vghn", "n": "bhjm", "m": "njk",
    "1": "2q", "2": "13w", "3": "24e", "4": "35r", "5": "46t", "6": "57y", "7": "68u",
    "8": "79i", "9": "80o", "0": "9p",
}


def _bezier(p0, p1, p2, p3, t):
    u = 1 - t
    return (u**3 * p0[0] + 3 * u**2 * t * p1[0] + 3 * u * t**2 * p2[0] + t**3 * p3[0],
            u**3 * p0[1] + 3 * u**2 * t * p1[1] + 3 * u * t**2 * p2[1] + t**3 * p3[1])


def _ease(t):
    return 10 * t**3 - 15 * t**4 + 6 * t**5


class HumanMotion:
    """Pointer motion in *screen* coordinates through the X pointer."""

    def __init__(self, rng, env=None, hz=PATH_HZ, curved=True,
                 micro_adjust=True, jitter_px=0.35, bow_min=0.03,
                 bow_max=0.12, undershoot_prob=0.12, duration_scale=1.0):
        self.rng = rng
        self.hz = hz
        self.curved = curved
        self.micro_adjust = micro_adjust
        self.jitter_px = jitter_px
        self.bow_min = bow_min
        self.bow_max = bow_max
        self.undershoot_prob = undershoot_prob
        self.duration_scale = duration_scale
        self.ptr = env
        try:
            self.x, self.y = self.ptr.where()
        except Exception:
            self.x, self.y = 640, 400

    def _segment(self, sx, sy, tx, ty, dur_s):
        n = max(3, int(dur_s * self.hz))
        dist = math.hypot(tx - sx, ty - sy)
        ang = math.atan2(ty - sy, tx - sx)
        px, py = -math.sin(ang), math.cos(ang)
        # More bow than the C2 normaliser: this is a *performance*, and straight
        # lines are what read as machine.
        # Magnitude bounded away from zero: a bow drawn uniformly around 0 is
        # near-straight half the time, and near-straight is the machine tell.
        bow = self.rng.choice((-1, 1)) * self.rng.uniform(self.bow_min, self.bow_max) * dist
        c1 = (sx + (tx - sx) * self.rng.uniform(0.2, 0.4) + px * bow,
              sy + (ty - sy) * self.rng.uniform(0.2, 0.4) + py * bow)
        c2 = (sx + (tx - sx) * self.rng.uniform(0.6, 0.8) + px * bow * self.rng.uniform(0.3, 0.8),
              sy + (ty - sy) * self.rng.uniform(0.6, 0.8) + py * bow * self.rng.uniform(0.3, 0.8))
        pts, delays = [], []
        for i in range(1, n + 1):
            x, y = _bezier((sx, sy), c1, c2, (tx, ty), _ease(i / n))
            if i < n:
                x += self.rng.gauss(0, self.jitter_px)
                y += self.rng.gauss(0, self.jitter_px)
            pts.append((x, y))
            delays.append(dur_s / n)
        delays[0] = 0.0
        return pts, delays

    def move(self, tx, ty, speed=1.0):
        sx, sy = self.x, self.y
        dist = math.hypot(tx - sx, ty - sy)
        if dist < 1.5:
            return
        dur = (max(0.18, min(1.45, 0.11 * dist ** 0.55 / speed))
               * self.rng.uniform(0.9, 1.25) * self.duration_scale)
        undershoot = self.micro_adjust and dist > 60 and self.rng.random() < self.undershoot_prob
        if undershoot:
            f = self.rng.uniform(0.03, 0.08)
            ax, ay = tx - (tx - sx) * f, ty - (ty - sy) * f
        else:
            ax, ay = tx, ty
        if self.curved:
            pts, delays = self._segment(sx, sy, ax, ay, dur)
        else:
            pts = [(ax, ay)]
            delays = [0.0]
        self.ptr.path(pts, delays=delays)
        if undershoot:
            time.sleep(self.rng.uniform(0.05, 0.14))
            pts, delays = self._segment(ax, ay, tx, ty, self.rng.uniform(0.09, 0.18))
            self.ptr.path(pts, delays=delays)
        self.x, self.y = tx, ty

    def nudge(self, dx, dy):
        """Tiny quick displacement — the hand wobble of a wheel roll or a rest.
        A few samples, no bezier ceremony."""
        tx, ty = self.x + dx, self.y + dy
        n = self.rng.randint(2, 4)
        dur = self.rng.uniform(0.05, 0.12)
        pts = [(self.x + (tx - self.x) * i / n + self.rng.gauss(0, 0.4),
                self.y + (ty - self.y) * i / n + self.rng.gauss(0, 0.4))
               for i in range(1, n + 1)]
        self.ptr.path(pts, delays=[0.0] + [dur / n] * (n - 1))
        self.x, self.y = tx, ty

    def sync(self):
        try:
            self.x, self.y = self.ptr.where()
        except Exception:
            pass


class HumanPyautogui:
    """Stand-in for the pyautogui module inside an exec'd Agent-S action."""

    def __init__(self, real, motion, rng, profile=None):
        profile = profile or {}
        self._real = real
        self._m = motion
        self._rng = rng
        self._pointer = profile.get("pointer", True)
        self._typing = profile.get("typing", True)
        self._scroll_human = profile.get("scroll", True)
        self._pause_rhythm = profile.get("pause_rhythm", False)
        self._force_one_correction = profile.get("force_one_correction", False)
        self._forced_correction_done = False
        self._typo_rate = float(profile.get("typo_rate", 0.025))
        self._typing_median_s = float(profile.get("typing_median_s", 0.105))
        self._typing_sigma = float(profile.get("typing_sigma", 0.34))
        self._field_start_pause = tuple(profile.get("field_start_pause_range", (0.25, 0.85)))
        self._word_pause = tuple(profile.get("word_pause_range", (0.04, 0.22)))
        self._burst_pause = tuple(profile.get("burst_pause_range", (0.10, 0.38)))
        self._sentence_pause = tuple(profile.get("sentence_pause_range", (0.24, 0.85)))
        self._think_pause = tuple(profile.get("typing_think_pause_range", (0.35, 1.05)))
        self._burst_len_range = tuple(profile.get("typing_burst_len_range", (3, 8)))
        self._max_key_gap_s = float(profile.get("max_key_gap_s", 1.15))
        self._think_pause_prob = float(profile.get("typing_think_pause_prob", 0.045))
        self.stats = {
            "pointer_moves": 0,
            "clicks": 0,
            "writes": 0,
            "chars_written": 0,
            "forced_corrections": 0,
            "random_corrections": 0,
            "scroll_calls": 0,
            "scroll_bursts": 0,
            "pause_count": 0,
            "typing_pauses": 0,
            "field_start_pauses": 0,
            "word_pauses": 0,
            "burst_pauses": 0,
            "sentence_pauses": 0,
            "think_pauses": 0,
        }

    def _maybe_pause(self, lo=0.12, hi=0.9):
        if self._pause_rhythm:
            self.stats["pause_count"] += 1
            time.sleep(self._rng.uniform(lo, hi))

    # ------------------------------------------------------------ pointer
    def moveTo(self, x=None, y=None, duration=None, *a, **k):
        if x is None or y is None:
            return
        if self._pointer:
            self.stats["pointer_moves"] += 1
            self._m.move(float(x), float(y))
        else:
            self._real.moveTo(x, y, duration=duration or 0)

    def move(self, dx=0, dy=0, *a, **k):
        if self._pointer:
            self.stats["pointer_moves"] += 1
            self._m.move(self._m.x + dx, self._m.y + dy)
        else:
            self._real.move(dx, dy)

    def click(self, x=None, y=None, clicks=1, interval=0.0, button="left", *a, **k):
        self._maybe_pause(0.08, 0.55)
        if x is not None and y is not None:
            if self._pointer:
                self.stats["pointer_moves"] += 1
                self._m.move(float(x), float(y))
                time.sleep(self._rng.uniform(0.10, 0.38))
            else:
                self._real.moveTo(x, y, duration=0)
        for i in range(int(clicks)):
            self.stats["clicks"] += 1
            self._real.click(button=button)
            if i + 1 < clicks:
                time.sleep(self._rng.uniform(0.07, 0.13))
        self._maybe_pause(0.06, 0.35)

    def doubleClick(self, x=None, y=None, *a, **k):
        self.click(x, y, clicks=2, **k)

    def rightClick(self, x=None, y=None, *a, **k):
        self.click(x, y, button="right")

    def mouseDown(self, x=None, y=None, button="left", *a, **k):
        if x is not None and y is not None:
            if self._pointer:
                self.stats["pointer_moves"] += 1
                self._m.move(float(x), float(y))
                time.sleep(self._rng.uniform(0.08, 0.2))
            else:
                self._real.moveTo(x, y, duration=0)
        self._real.mouseDown(button=button)

    def mouseUp(self, x=None, y=None, button="left", *a, **k):
        if x is not None and y is not None:
            if self._pointer:
                self.stats["pointer_moves"] += 1
                self._m.move(float(x), float(y))
            else:
                self._real.moveTo(x, y, duration=0)
        self._real.mouseUp(button=button)

    def dragTo(self, x, y, duration=None, button="left", *a, **k):
        if self._pointer:
            self.stats["pointer_moves"] += 1
            self._m.move(float(x), float(y), speed=0.7)
        else:
            self._real.dragTo(x, y, duration=duration or 0, button=button)
        self._real.mouseUp(button=button)

    # ------------------------------------------------------------ keyboard
    def write(self, message, interval=None, *a, **k):
        text = str(message)
        self.stats["writes"] += 1
        self.stats["chars_written"] += len(text)
        if not self._typing:
            self._maybe_pause(0.08, 0.45)
            self._real.write(message, interval=interval or 0)
            self._maybe_pause(0.05, 0.3)
            return
        force_at = None
        if self._force_one_correction and not self._forced_correction_done:
            for j, c in enumerate(text):
                if c.lower() in _NEIGH and c.isalnum():
                    force_at = j
                    break
        if text:
            self.stats["field_start_pauses"] += 1
            self.stats["typing_pauses"] += 1
            time.sleep(self._rng.uniform(*self._field_start_pause))
        lo, hi = self._burst_len_range
        next_burst_at = self._rng.randint(int(lo), int(hi))
        for i, ch in enumerate(text):
            low = ch.lower()
            should_force = force_at == i
            should_random = (
                not should_force
                and self._typo_rate > 0
                and self._rng.random() < self._typo_rate
                and low in _NEIGH
                and ch.isalnum()
            )
            if should_force or should_random:
                wrong = self._rng.choice(_NEIGH[low])
                self._real.write(wrong)
                time.sleep(self._rng.uniform(0.18, 0.45))
                self._real.press("backspace")
                time.sleep(self._rng.uniform(0.10, 0.25))
                if should_force:
                    self._forced_correction_done = True
                    self.stats["forced_corrections"] += 1
                else:
                    self.stats["random_corrections"] += 1
            self._real.write(ch)
            gap = math.exp(self._rng.gauss(math.log(self._typing_median_s), self._typing_sigma))
            if ch == " ":
                self.stats["word_pauses"] += 1
                self.stats["typing_pauses"] += 1
                gap += self._rng.uniform(*self._word_pause)
            if ch in ".!?;:":
                self.stats["sentence_pauses"] += 1
                self.stats["typing_pauses"] += 1
                gap += self._rng.uniform(*self._sentence_pause)
            if i + 1 == next_burst_at and i + 1 < len(text):
                self.stats["burst_pauses"] += 1
                self.stats["typing_pauses"] += 1
                gap += self._rng.uniform(*self._burst_pause)
                next_burst_at += self._rng.randint(int(lo), int(hi))
            if self._rng.random() < self._think_pause_prob:
                self.stats["think_pauses"] += 1
                self.stats["typing_pauses"] += 1
                gap += self._rng.uniform(*self._think_pause)
            time.sleep(min(gap, self._max_key_gap_s))

    typewrite = write

    def press(self, keys, presses=1, interval=0.0, *a, **k):
        self._maybe_pause(0.04, 0.25)
        for i in range(int(presses)):
            self._real.press(keys)
            if i + 1 < presses:
                time.sleep(self._rng.uniform(0.08, 0.16))
        time.sleep(self._rng.uniform(0.05, 0.15))

    def hotkey(self, *keys, **k):
        self._maybe_pause(0.04, 0.25)
        time.sleep(self._rng.uniform(0.05, 0.15))
        self._real.hotkey(*keys)
        time.sleep(self._rng.uniform(0.08, 0.2))
        self._maybe_pause(0.04, 0.25)

    def keyDown(self, key, *a, **k):
        self._real.keyDown(key)

    def keyUp(self, key, *a, **k):
        self._real.keyUp(key)

    # ------------------------------------------------------------ wheel
    def _scroll(self, fn, clicks):
        self.stats["scroll_calls"] += 1
        n = int(clicks)
        sign = 1 if n > 0 else -1
        left = abs(n)
        while left > 0:
            burst = min(left, self._rng.choice((1, 1, 2, 2, 3)))
            self.stats["scroll_bursts"] += 1
            fn(sign * burst)
            left -= burst
            # A frozen cursor over a moving page is its own machine tell — a
            # human hand rolling the wheel wobbles the mouse a few pixels, with
            # a slight bias along the reading direction.
            if self._rng.random() < 0.75:
                self._m.nudge(self._rng.gauss(0, 2.5),
                              self._rng.gauss(-sign * 1.5, 2.5))
            if left > 0:
                time.sleep(self._rng.uniform(0.05, 0.13))
                if self._rng.random() < 0.15:            # glance while scrolling
                    time.sleep(self._rng.uniform(0.3, 0.8))
                    if self._rng.random() < 0.5:
                        self._m.nudge(self._rng.gauss(0, 4), self._rng.gauss(0, 3))
        time.sleep(self._rng.uniform(0.1, 0.3))

    def scroll(self, clicks, x=None, y=None, *a, **k):
        if x is not None and y is not None:
            if self._pointer:
                self._m.move(float(x), float(y))
            else:
                self._real.moveTo(x, y, duration=0)
        if self._scroll_human:
            self._scroll(self._real.scroll, clicks)
        else:
            self._real.scroll(clicks)

    def vscroll(self, clicks, *a, **k):
        if self._scroll_human:
            self._scroll(getattr(self._real, "vscroll", self._real.scroll), clicks)
        else:
            getattr(self._real, "vscroll", self._real.scroll)(clicks)

    def hscroll(self, clicks, *a, **k):
        if self._scroll_human:
            self._scroll(getattr(self._real, "hscroll", self._real.scroll), clicks)
        else:
            getattr(self._real, "hscroll", self._real.scroll)(clicks)

    # ------------------------------------------------------------ misc
