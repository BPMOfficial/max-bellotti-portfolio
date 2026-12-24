"""Turns the simulated throws and the machine's timing into one looping set of
trajectories. Every pin keeps moving through the whole circuit:

deck -> pit -> elevator pocket -> distributor -> cup -> deck

A pin's life is cut at the loop point, and the state at the end equals the
state at the start with the pins renumbered, so the clip can be replayed.
"""
import json, math
from common import *
from mathutils import Quaternion, Vector, Matrix

LAG = 1.7                      # shortest trip from elevator to cup
RIDE = POCKETS // 2 * DT       # half a turn of the wheel
Q0 = Quaternion((1, 0, 0), -math.pi / 2)     # lying, base towards the player
ZP = Vector((0, 0, 1))


def job(n):
    k, c = n % 10, n // 10
    return FEED_T[k] + c * T, FEED_CUP[k], c + (1 if k >= 8 else 0)


def cup_xy(i):
    x, y = SPOTS[i]
    return x, y - (CUP_A - PIN_COM)


def polar(i):
    x, y = cup_xy(i)
    return math.atan2(x, ARM_Y - y), math.hypot(x, ARM_Y - y)


def arm(t):
    """(yaw, reach) of the distributor. Yaw 0 points straight at the player."""
    n = math.floor(t / T) * 10 - 2
    while job(n + 1)[0] <= t:
        n += 1
    ta, a, _ = job(n)
    tb, b, _ = job(n + 1)
    pa, da = polar(a)
    pb, db = polar(b)
    s = ta + .36
    d = min(1.15, tb - .12 - s)
    e = ease(t, s, s + d)
    return pa + (pb - pa) * e, da + (db - da) * e


def flap(t):
    """0 closed, 1 open."""
    v = 0
    n = math.floor(t / T) * 10
    for m in range(n - 2, n + 11):
        tau = job(m)[0]
        v = max(v, ease(t, tau, tau + .09) - ease(t, tau + .36, tau + .52))
    return v


def w_time(n):
    return math.floor((job(n)[0] - LAG) / DT) * DT


def c_time(n):
    return w_time(n) - RIDE


# places under the cushion where pins wait for the elevator
SLOTS = [(.30, 1.085, .211), (-.12, 1.085, .211), (-.53, 1.085, .211), (.09, 1.13, .31), (-.32, 1.13, .31)]


class Motion:
    def __init__(self, path):
        d = json.load(open(path))
        self.d = d
        ex = []
        for i in range(10):
            tr, f0 = (d['B'][str(i)], d['B0']) if i in d['standing'] else (d['A'][str(i)], 0)
            k = next(k for k, s in enumerate(tr) if s[1] > 1.08)
            ex.append(((f0 + k) / FPS, i))
        ex.sort()
        self.exit = {i: (t, r) for r, (t, i) in enumerate(ex)}
        self.shift = next(s for s in range(-20, 40)
                          if all(c_time(r + s) >= t + .7 for r, (t, i) in enumerate(ex)))
        print("exits", ex, "shift", self.shift)
        # first free waiting place, looking round the loop twice
        iv = [(t + c * T, c_time(r + c * 10 + self.shift), i) for c in (0, 1) for r, (t, i) in enumerate(ex)]
        self.slot, busy = {}, [-9] * len(SLOTS)
        for a, b, i in iv:
            k = next((k for k in range(len(SLOTS)) if busy[k] <= a), 0)
            if busy[k] > a:
                print("waiting places full", i)
            busy[k] = b - .3
            if i in self.slot and a >= T:
                if self.slot[i] != k:
                    print("slot differs on second lap", i)
                continue
            self.slot[i] = k
        print("slots", self.slot, [(round(a, 1), round(b, 1)) for a, b, i in iv[:10]])
        # ball
        self.ball_track()

    # -- pins ---------------------------------------------------------------
    def next_job(self, n):
        _, cup, cyc = job(n)
        t, r = self.exit[cup]
        return (cyc + 1) * 10 + r + self.shift

    def sim(self, i, tc):
        """pose of rack pin i at tc seconds into the cycle it is struck in."""
        d = self.d
        f = int(round(tc * FPS))
        st = i in d['standing']
        if st and f >= d['B0']:
            s = d['B'][str(i)][f - d['B0']]
        elif f < len(d['A'][str(i)]):
            s = d['A'][str(i)][f]
        else:
            s = [*SPOTS[i], LANE + PIN_COM, 1, 0, 0, 0]
        p, q = Vector(s[:3]), Quaternion(s[3:])
        if st and GRIP <= tc < d['B0'] / FPS:
            s0 = d['A'][str(i)][int(GRIP * FPS)]
            u = ease(tc, GRIP, LIFT1)
            x, y = SPOTS[i]
            lift = table_z(tc) - TBL_GRIP if LIFT1 - .1 < tc < RELEASE else 0
            p = Vector((s0[0] + (x - s0[0]) * u, s0[1] + (y - s0[1]) * u, LANE + PIN_COM + max(0, lift)))
            q = Quaternion((1, 0, 0, 0)).slerp(Quaternion(s0[3:]), 1 - u)
        return p, q

    def pose(self, n, t):
        tau, cup, cyc = job(n)
        c, w = c_time(n), w_time(n)
        if t < w:                                   # riding the wheel
            a = math.pi * (1 - (t - c) / RIDE)
            return Vector((WH_C[0] + WH_R * math.sin(a), PIN_WY, WH_C[2] + WH_R * math.cos(a))), Q0
        top = WH_C[2] + WH_R
        b1, b2 = BELT1 + .061, BELT2 + .061
        if t < tau + .05:                           # along the arm
            z = max(b1, top - 4.9 * (t - w) ** 2)
            yaw, D = arm(t)
            x = clamp((t - w - .10) / (tau - .30 - w - .10))
            u = x * x * (3 - 2 * x) * .5 + x * .5
            pre = PIN_WY - ARM_Y
            s = u * (pre + D) - pre
            y = yaw * ease(s, -.12, .16)
            pos = Vector((math.sin(yaw) * max(0, s), ARM_Y - (math.cos(yaw) * s if s > 0 else s), z))
            z2 = b1 + (b2 - b1) * ease(s, .50, .62)
            if s > .3:
                pos.z = z2
            y *= 1 - ease(s, D - .26, D - .01)
            return pos, Quaternion((0, 0, 1), y) @ Q0
        x, yc = cup_xy(cup)
        tset = cyc * T
        if t < tset + SET:                          # dropping into, then lying in the cup
            tc = t - tset
            z = b2 - 4.9 * (t - tau - .05) ** 2
            zc = TBL_UP + CUP_H
            if z > zc:
                return Vector((x, yc, z)), Q0
            b = t - tau - .05 - math.sqrt((b2 - zc) / 4.9)
            hop = max(0, .55 * b - 4.9 * b * b)     # one small bounce
            ph = cup_angle(tc)
            tz = table_z(tc) + CUP_H
            k = CUP_A - PIN_COM
            px, py = SPOTS[cup]
            return (Vector((px, py - k * math.cos(ph), tz - k * math.sin(ph) + hop)),
                    Quaternion((1, 0, 0), ph) @ Q0)
        if t < tset + T:                            # freshly set
            z0 = TBL_SET + CUP_H - (CUP_A - PIN_COM)
            z = LANE + PIN_COM
            return Vector((*SPOTS[cup], z + (z0 - z) * (1 - ease(t - tset, SET, SET + .12)))), Quaternion()
        tc = t - tset - T
        te, r = self.exit[cup]
        if tc <= te:
            return self.sim(cup, tc)
        # under the cushion: lie across the end of the carpet, wait for a pocket
        m = self.next_job(n)
        p0, q0 = self.sim(cup, te)
        cm = c_time(m)
        u = ease(tc, te - .20, te + .50)
        u0 = ease(0, -.20, .50)
        u = clamp((u - u0) / (1 - u0))
        p = p0.lerp(Vector(SLOTS[self.slot[cup]]), u)
        ax = q0 @ ZP
        q1 = ax.rotation_difference(Vector((1 if ax.x >= 0 else -1, 0, 0))) @ q0
        q = q0.slerp(q1, u)
        v = ease(t, cm - .55, cm)
        bot = Vector((0, PIN_WY, WH_C[2] - WH_R))
        q2 = (q1 @ ZP).rotation_difference(Vector((0, 1, 0))) @ q1
        return p.lerp(bot, v), q.slerp(q2, v)

    def objects(self):
        """list of [(loc, quat) per frame] for every pin in the machine."""
        act = [n for n in range(-60, 30) if c_time(n) <= 1e-6 < c_time(self.next_job(n))]
        res = []
        for n0 in act:
            n, tr, last = n0, [], None
            for f in range(FRAMES + 1):
                t = f / FPS
                while t >= c_time(self.next_job(n)) - 1e-9:
                    n = self.next_job(n)
                p, q = self.pose(n, min(t, T - 1e-6) if f == FRAMES else t)
                q = q.copy()
                if last and last.dot(q) < 0:
                    q.negate()
                last = q
                tr.append((p, q))
            res.append(tr)
        # the multiset of poses must match across the loop
        for tr in res:
            p = tr[-1][0]
            e = min((o[0][0] - p).length for o in res)
            if e > .02:
                print("LOOP GAP", round(e, 3), [round(v, 2) for v in p])
        return res

    # -- ball ---------------------------------------------------------------
    def ball_track(self):
        d = self.d
        start = Vector(d['A']['ball'][0][:3])
        pos, sc = [], []
        v = 1.45
        for f in range(FRAMES + 1):
            if f < d['B0']:
                seg, f0, cut = d['A']['ball'], 0, d['cutA']
            else:
                seg, f0, cut = d['B']['ball'], d['B0'], d['cutB']
            k = (f - cut) / FPS - 1.30           # time since the ball left the pit
            if k <= 0:
                pos.append(Vector(seg[f - f0][:3])); sc.append(1); continue
            y = .90 - (v * k * k / .8 if k < .4 else v * (k - .2))
            since = k - (.90 + 2.42) / v - .2     # time since it reached the end of the track
            if since < .15:
                pos.append(Vector((-.98, max(y, -2.42), PIT_Z + BALL_R)))
                sc.append(clamp((y + 2.42) / .12))
            else:                                 # moved while it has no size
                pos.append(Vector(d['B']['ball'][0][:3]) if f < d['B0'] else start)
                sc.append(clamp((since - .5) / .25))
        q = Quaternion()
        rot = [q.copy()]
        for f in range(1, FRAMES + 1):
            dv = pos[f] - pos[f - 1]
            if sc[f] == 0 or dv.length > .5:
                q = Quaternion()
            else:
                dv.z = 0
                if dv.length > 1e-6:
                    q = Quaternion(ZP.cross(dv), dv.length / BALL_R) @ q
            rot.append(q.copy())
        for a, b in zip(rot, rot[1:]):
            if a.dot(b) < 0:
                b.negate()
        self.ball = list(zip(pos, rot, sc))
