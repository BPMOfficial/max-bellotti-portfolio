"""Animates and renders the lathe: one take from the running machine to the finished, threaded steel rod.

  blender -b blender/lathe/lathe_film.blend -P blender/lathe/film.py -- <out dir> <d|m|poster> [t t t ...] [scale=.5] [spp=64]

Time runs from 0 to 95 for both cuts. Every frame is worked out from t alone: the bar's shape, the tool, the spindle,
the chips and the camera. The bar is a fresh mesh each frame, so metal really is missing where the tool has been.
"""
import math, os, random, sys
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

OUT, CUT, *REST = sys.argv[sys.argv.index("--") + 1:]
OPT = dict(a.split("=") for a in REST if "=" in a)
S, O = bpy.context.scene, bpy.data.objects
AX, TAU = 1.05, 2 * math.pi
N = {"d": 191, "m": 190, "poster": 1}[CUT]
RES = {"d": (1600, 900), "m": (720, 1080), "poster": (2400, 1350)}[CUT]

# ------------------------------------------------------------------ the job, in metres
END, SHO = -.070, -.145                    # free end of the bar and the shoulder
R0, R1, R2, R3 = .0250, .0222, .0193, .0162
CH = .0024                                  # chamfer
P, DEPTH = .0035, .0021                     # thread pitch and depth
RUN = -.1215                                # the thread stops here, short of the shoulder

SPIN = .075 if CUT != "m" else .1290 / (95 / 63)      # turns per unit of t that the eye sees
FEED = 2.075 * P                                      # thread feed per unit of t (whole extra turns fall between frames)
STOP0, STOP1 = 82., 90.


def smooth(x, a=0., b=1.):
    x = min(max((x - a) / (b - a), 0), 1)
    return x * x * (3 - 2 * x)


def angle(t):
    """Spindle angle in turns."""
    if t <= STOP0:
        return SPIN * t
    u = min((t - STOP0) / (STOP1 - STOP0), 1)
    return SPIN * STOP0 + SPIN * (STOP1 - STOP0) * (u - u * u / 2)


# tool path: (t, x of the tip, radius of the tip, post turned by)
off = .0075
PATH = [(0, -.0800, R1, 0), (14, SHO, R1, 0), (15, SHO, R0 + .006, 0), (18, END + .010, R0 + .006, 0), (19, END + .005, R2, 0),
        (31, SHO, R2, 0), (32, SHO, R0 + .006, 0), (34.5, END + .010, R0 + .006, 0), (35.5, END + .005, R3, 0),
        (47, SHO, R3, 0), (48.3, SHO, R0 + .003, 0), (50.5, END + .004, R0 + .001, 0), (51.3, END + .0010, R3 - CH - .001, 0),
        (53.8, END - CH - .0004, R3 + .0004, 0), (54.6, END - .001, R3 + .010, 0), (57.0, -.035, .105, 0), (60.5, -.035, .105, 90), (62.8, END + .012, R3 + .006, 90)]
TH = [(63.3, .60), (75.0, 1.0)]             # thread passes: start time, share of the full depth
X0 = END + .0065
TLEN = (X0 - RUN) / FEED


def frames():
    return [0.0 if N == 1 else i * 95 / (N - 1) for i in range(N)]


def groove(t, want):
    """x of the groove nearest to `want` where it passes the tool (front of the bar) at time t."""
    a = -.5 - angle(t) + 0.0                # the tool stands at local turn (front = -Y, turned back by the spindle)
    k = round((want / P) - a)
    return P * (a + k)


SHIFT = []
for t0, _ in TH:
    f = next((f for f in frames() if f >= t0), t0)
    SHIFT.append(groove(f, X0 - FEED * (f - t0)) - (X0 - FEED * (f - t0)))


def thread_x(t, i):
    return X0 - FEED * (t - TH[i][0]) + SHIFT[i]


def tool(t):
    """x, radius, post angle (degrees), what it is doing: turn / chamfer / thread / None."""
    for i, (t0, d) in enumerate(TH):
        r = R3 - DEPTH * d
        if t0 <= t <= t0 + TLEN:
            return thread_x(t, i), r, 90, "thread"
    a, b = TH[0][0] + TLEN, TH[1][0]
    xa, xb = thread_x(a, 0), thread_x(b, 1)
    keys = PATH + [(TH[0][0], thread_x(TH[0][0], 0), R3 - DEPTH * TH[0][1], 90), (a, xa, R3 - DEPTH * TH[0][1], 90), (a + .6, xa - .001, R3 + .006, 90),
                   (b - .8, xb + .002, R3 + .006, 90), (b, xb, R3 - DEPTH, 90)]
    c = b + TLEN
    keys += [(c, thread_x(c, 1), R3 - DEPTH, 90), (c + .6, thread_x(c, 1) - .001, R3 + .007, 90), (c + 6.5, .15, .150, 90), (200, .15, .150, 90)]
    for k0, k1 in zip(keys, keys[1:]):
        if k0[0] <= t <= k1[0]:
            u = (t - k0[0]) / (k1[0] - k0[0])
            did = None
            cutting = abs(k0[2] - k1[2]) < 1e-9 and k1[1] == SHO and k0[1] != SHO
            if cutting and k0[1] + u * (k1[1] - k0[1]) < END + .0005:
                did = "turn"
            elif k1[0] == 53.8 and u > .30:
                did = "chamfer"
            elif not cutting and k1[0] != 53.8:
                u = u * u * (3 - 2 * u)
            return tuple(p + u * (q - p) for p, q in zip(k0[1:], k1[1:])) + (did,)


# ------------------------------------------------------------------ the bar
def passes(t):
    """[(radius, how far the pass has got)] for the turning done so far."""
    out = []
    for (t0, t1, r) in ((0, 14, R1), (19, 31, R2), (35.5, 47, R3)):
        if t >= t0:
            out.append((r, SHO if t >= t1 else tool(t)[0]))
    return out


def outline(t):
    """Outside of the bar as [(x, radius, is it freshly cut)] from the chuck to the free end."""
    p = [(-.40, R0, 0)]
    r = R0
    levels = sorted(passes(t), key=lambda q: q[1])         # nearest the chuck first
    best = {}
    for rad, x in passes(t):
        best[x] = min(rad, best.get(x, 9))
    for x in sorted(best):
        if best[x] < r and x < END:
            p += [(x, r, p[-1][2]), (x, best[x], 1)]
            r = best[x]
    c = 0.
    if t > 51.3:
        x, rr, _, did = tool(t)
        c = CH if t >= 53.8 else max(0, min(CH, (R3 - CH) - rr + CH if False else (END - x + .0002)))
    if c > 1e-5:
        # the tip comes in on a 45 degree line, so the flat grows from the face outward
        p += [(END - c, r, 1), (END, r - CH if t >= 53.8 else r - c, 1)] if t >= 53.8 else [(END - c, r, 1), (END, r - c, 1)]
    else:
        e = .0004
        p += [(END - e, r, p[-1][2]), (END, r - e, 1)]
    return p


def bar(t):
    seg = 160
    pts = outline(t)
    face = pts[-1][1]
    V, F, MATS, SHARP = [], [], [], []
    th = np.arange(seg) / seg * TAU
    cs = np.stack([np.cos(th), np.sin(th)], 1)

    def strip(profile, mat):
        """A lathe strip with vertices of its own, so its edges stay sharp."""
        b = sum(len(v) for v in V)
        for x, r in profile:
            V.append(np.column_stack([np.full(seg, x), cs * r]))
        i = np.arange(seg)
        j = (i + 1) % seg
        for k in range(len(profile) - 1):
            a, c = b + k * seg, b + (k + 1) * seg
            F.append(np.column_stack([a + i, a + j, c + j, c + i]))
            MATS.append(np.full(seg, mat))
    threaded = t >= TH[0][0]
    xa = RUN - .010
    for (x0, r0, m0), (x1, r1, m1) in zip(pts, pts[1:]):
        m = m1 if x0 == x1 else m0
        if threaded and x1 > xa and x0 != x1:
            if x0 < xa:
                strip([(x0, r0), (xa, r0)], 1)
            continue
        if abs(x1 - x0) + abs(r1 - r0) > 1e-7:
            strip([(x0, r0), (x1, r1)], 1 if m else 0)
    # end face with a centre-drilled hole
    strip([(END, face), (END, .0040)], 1)
    strip([(END, .0040), (END - .0036, .0018)], 1)
    strip([(END - .0036, .0018), (END - .0075, .0018)], 1)
    strip([(END - .0075, .0018), (END - .0085, 1e-5)], 1)
    if threaded:
        # grid sheared along the helix so its lines follow the thread
        sub = 20
        K = int((END - xa) / P * sub) + 2 * sub + 2
        k = np.arange(K)[:, None]
        q = np.arange(seg)[None, :] / seg
        lead = k / sub - 1 + q                             # turns along the helix, from xa
        # groove centres sit where x / P - turn is a whole number
        base = math.floor(xa / P)
        x = (base + lead) * P
        x = np.clip(x, xa, END)
        fr = (x / P - q) - np.round(x / P - q)             # distance to the groove centre, in pitches
        centre = x - fr * P
        d = np.zeros_like(x)
        for i, (t0, share) in enumerate(TH):
            if t >= t0:
                reach = max(thread_x(min(t, t0 + TLEN), i), RUN)
                fade = np.clip((centre - RUN) / (P * .6), 0, 1)
                on = (centre >= reach - 1e-5)
                d = np.maximum(d, on * share * DEPTH * fade)
        r = np.minimum(R3, R3 - d + np.maximum(np.abs(fr) * P - P * .07, 0) * 1.55)
        r = np.minimum(r, (R3 - CH) + (END - x))
        b = sum(len(v) for v in V)
        V.append(np.stack([x, r * np.cos(q * TAU), r * np.sin(q * TAU)], -1).reshape(-1, 3))
        kk, i = np.meshgrid(np.arange(K - 1), np.arange(seg), indexing="ij")
        nxt = np.where(i == seg - 1, sub, 0)
        a0 = kk * seg + i
        a1 = (kk + 1) * seg + i
        c1 = np.minimum(kk + 1 + nxt, K - 1) * seg + (i + 1) % seg
        c0 = np.minimum(kk + nxt, K - 1) * seg + (i + 1) % seg
        q4 = np.stack([a0, c0, c1, a1], -1).reshape(-1, 4)
        ok = np.ones(len(q4), bool)
        vv = V[-1]
        ok = np.linalg.norm(np.cross(vv[q4[:, 2]] - vv[q4[:, 0]], vv[q4[:, 3]] - vv[q4[:, 1]]), axis=1) > 1e-12
        F.append(b + q4[ok])
        MATS.append(np.where(((d > 0) .reshape(-1))[q4[ok]].any(1), 2, 1))
    V, F, MATS = np.concatenate(V), np.concatenate(F), np.concatenate(MATS)
    me = bpy.data.meshes.new("SteelRod")
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(len(F) * 4)
    me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(len(F), dtype=np.int32) * 4)
    me.polygons.foreach_set("material_index", MATS.astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    me.materials.append(bpy.data.materials["M_Stock"])
    me.materials.append(bpy.data.materials["M_Cut"])
    me.materials.append(bpy.data.materials["M_Thread"])
    me.update()
    me.validate()
    return me


# ------------------------------------------------------------------ chips
def ribbon(name, turns, phase, rad, width, rise, seed=0):
    """A curl of swarf that starts at the origin and winds away along +Z of its own frame."""
    n = max(6, int(turns * 26))
    rnd = random.Random(seed)
    j = [rnd.uniform(-1, 1) for _ in range(400)]
    V, F = [], []
    for i in range(n + 1):
        s = i / 26
        a = TAU * s + phase
        g = min(1, s * 1.1 + .22)
        r = rad * g * (1 + .05 * math.sin(s * 2.3 + seed))
        z = rise * s
        c = Vector((r * math.cos(a), r * math.sin(a), z))
        saw = width * (.5 + .06 * j[i % 400])
        for sgn, th in ((-1, 0), (1, 0), (1, .00022), (-1, .00022)):
            V.append((c.x * (1 + th / rad), c.y * (1 + th / rad), c.z + sgn * saw))
    for i in range(n):
        for k in range(4):
            a, b = i * 4 + k, i * 4 + (k + 1) % 4
            F.append((a, b, b + 4, a + 4))
    me = bpy.data.meshes.new(name)
    me.from_pydata(V, [], F)
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(bpy.data.materials["M_Chip"])
    return me


def cut_spans():
    """When the tool is in the metal: (start, end, kind)."""
    a = lambda t0: t0 + .6
    return [(-6, 14, "turn"), (20, 31, "turn"), (36.4, 47, "turn"), (52.0, 53.8, "chamfer"), (TH[0][0] + .9, TH[0][0] + TLEN, "thread"), (TH[1][0] + .9, TH[1][0] + TLEN, "thread")]


def kids(t):
    """Everything the cut throws off at time t: [(mesh args, matrix now, matrix a little later)]."""
    out = []
    LIFE = 6.
    for si, (a, b, kind) in enumerate(cut_spans()):
        big = {"turn": 1., "chamfer": .6, "thread": .55}[kind]
        n = int(math.ceil((b - a) / LIFE))
        for i in range(n):
            t0, t1 = a + i * LIFE, min(a + (i + 1) * LIFE, b)
            if t < t0:
                continue
            rnd = random.Random(si * 31 + i)
            ax = Vector((.62 + rnd.uniform(-.15, .15), -.42 + rnd.uniform(-.15, .1), .62 + rnd.uniform(-.1, .15))).normalized()
            grow = lambda q: (1.2 + 5.6 * (min(q, t1) - t0) / LIFE)
            args = lambda q: ("Chip", grow(q), -q * 2.1, .0052 * big, .0026 * big, .0042 * big, si * 31 + i)

            def place(q):
                x, r, _, _ = tool(max(min(q, t1 - 1e-3), 0))
                p = Vector((x + .0012, -r - .0012, AX + .0012 + .003 * big))
                m = Vector((0, 0, 1)).rotation_difference(ax).to_matrix().to_4x4()
                f = max(0, q - t1)
                if f:                                         # let go: tumbles off towards the operator
                    p += Vector((.012 * f, -.016 * f, .010 * f - .0060 * f * f))
                    m = Euler((f * .5, f * .8, f * .3)).to_matrix().to_4x4() @ m
                return Matrix.Translation(p) @ m
            if t < t1 + 7:
                out.append((args(t), place(t), place(t + .35)))
        # fine chips flicked off the edge
        rnd = random.Random(900 + si)
        t0 = a
        while t0 < b:
            t0 += rnd.uniform(.12, .34) / big ** .3
            v = Vector((rnd.uniform(-.006, .016), rnd.uniform(-.034, -.010), rnd.uniform(.010, .030)))
            sz, sp, ph = rnd.uniform(.5, 1.) * big, Vector([rnd.uniform(-2, 2) for _ in range(3)]), rnd.uniform(0, 6)
            f = t - t0
            if not 0 < f < 5 or t0 > b or tool(max(t0, 0))[3] is None:
                continue

            def fly(f):
                x, r, _, _ = tool(max(t0, 0))
                p = Vector((x, -r - .001, AX + .001)) + v * f * .9 + Vector((0, 0, -.0062 * f * f * .5))
                return Matrix.Translation(p) @ Euler(tuple(sp * f + Vector((ph, ph, 0)))).to_matrix().to_4x4()
            out.append((("Fleck", .55 + sz * .5, ph, .0013 * sz + .0004, .0009 * sz + .0002, .0006, 5), fly(f), fly(f + .22)))
    return out


# ------------------------------------------------------------------ camera
# t: camera position, point it looks at, lens, f-stop
CAM = {
    "d": [(0, (1.66, -2.10, 1.80), (-1.02, .02, .90), 38, 8.),
          (17, (1.42, -1.88, 1.73), (-.93, .01, .92), 39, 8.),
          (39, (.010, -.310, 1.335), (-.134, -.018, 1.043), 50, 5.6),
          (48, (-.010, -.275, 1.310), (-.122, -.018, 1.045), 50, 5.),
          (64, (.000, -.265, 1.290), (-.110, -.016, 1.046), 50, 5.),
          (79, (.030, -.260, 1.245), (-.110, -.012, 1.047), 50, 5.),
          (95, (.075, -.235, 1.120), (-.122, 0, 1.049), 50, 4.)],
    "m": [(0, (1.25, -2.25, 1.75), (-.20, .02, 1.17), 40, 8.),
          (17, (1.10, -2.02, 1.70), (-.19, .01, 1.16), 41, 8.),
          (39, (.030, -.390, 1.450), (-.125, .012, 1.062), 47, 5.6),
          (48, (.010, -.345, 1.415), (-.116, .010, 1.058), 47, 5.),
          (64, (.020, -.335, 1.395), (-.108, .010, 1.056), 47, 5.),
          (79, (.055, -.330, 1.310), (-.110, .006, 1.054), 47, 5.),
          (95, (.110, -.29, 1.140), (-.115, 0, 1.054), 46, 4.)],
}
CAM["poster"] = CAM["d"]


def hermite(keys, t, f):
    """Monotone cubic through the keys: eased, no overshoot."""
    T = [k[0] for k in keys]
    Y = [f(k) for k in keys]
    t = min(max(t, T[0]), T[-1])
    h = [b - a for a, b in zip(T, T[1:])]
    d = [(b - a) / q for a, b, q in zip(Y, Y[1:], h)]
    m = [0.] + [0. if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(d, d[1:])] + [0.]
    i = next(i for i in range(len(h)) if t <= T[i + 1])
    u = (t - T[i]) / h[i]
    return ((1 + 2 * u) * (1 - u) ** 2 * Y[i] + u * (1 - u) ** 2 * h[i] * m[i] + u * u * (3 - 2 * u) * Y[i + 1] + u * u * (u - 1) * h[i] * m[i + 1])


CUTAT = (-.122, -.012, 1.045)


def camera(t):
    k = CAM[CUT]
    # distance is eased in log space so the glide feels even
    rel = [hermite(k, t, lambda q: (Vector(q[1]) - Vector(q[2])).normalized()[i]) for i in range(3)]
    dist = math.exp(hermite(k, t, lambda q: math.log((Vector(q[1]) - Vector(q[2])).length)))
    # aim is eased as an offset from the cut measured in camera distances, so the cut never slides out of frame mid glide
    aim = [hermite(k, t, lambda q: (q[2][i] - CUTAT[i]) / (Vector(q[1]) - Vector(q[2])).length) for i in range(3)]
    look = Vector(CUTAT) + Vector(aim) * dist
    pos = look + Vector(rel).normalized() * dist
    cam.location = pos
    cam.rotation_euler = (look - pos).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = hermite(k, t, lambda q: q[3])
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = hermite(k, t, lambda q: q[4])
    near = Vector((END - .02, -R3, AX + .004)).lerp(Vector((END - .022, -.010, AX + .010)), smooth(t, 82, 94))
    tip = Vector((max(min(tool(t)[0], END), SHO), -R2, AX + .004))
    fp = tip.lerp(near, smooth(t, 78, 88))
    cam.data.dof.focus_distance = max(.05, (fp - pos).dot((look - pos).normalized()))


# ------------------------------------------------------------------ light
def area(name, loc, look, size, power, col, spread=180):
    l = bpy.data.lights.new(name, "AREA")
    l.shape, l.size, l.size_y, l.energy, l.color, l.spread = "RECTANGLE", size[0], size[1], power, col, math.radians(spread)
    o = O.new(name, l)
    S.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False
    return o


def light():
    area("Key", (.75, -.95, 2.55), (-.05, 0, 1.0), (1.5, .9), 46, (1, .97, .93), 130)
    area("Rim", (-.35, 1.65, 1.95), (0, 0, 1.0), (2.4, .35), 62, (.52, .72, 1.), 120)
    area("Strip", (.95, .75, 1.75), (-.1, 0, 1.05), (.25, 1.3), 13, (.70, .84, 1.), 120)
    area("Warm", (1.35, -.75, .85), (-.05, 0, .95), (.35, .5), 13, (1., .50, .20), 110)
    area("Fill", (.0, -2.6, 1.2), (.1, 0, .8), (2.2, 1.), 5, (.72, .84, 1.))
    area("FaceCard", (.85, .95, .86), (-.07, 0, 1.05), (.55, .75), .28, (.80, .90, 1.), 90)
    w = bpy.data.worlds.new("W")
    S.world = w
    w.use_nodes = True
    n = w.node_tree
    n.nodes.clear()
    o, m, b, k, lp = (n.nodes.new("ShaderNode" + q) for q in ("OutputWorld", "MixShader", "Background", "Background", "LightPath"))
    b.inputs[0].default_value, b.inputs[1].default_value = (.35, .45, .6, 1), .035
    k.inputs[0].default_value = (0, 0, 0, 1)
    n.links.new(lp.outputs["Is Camera Ray"], m.inputs[0])
    n.links.new(b.outputs[0], m.inputs[1]), n.links.new(k.outputs[0], m.inputs[2]), n.links.new(m.outputs[0], o.inputs[0])


# ------------------------------------------------------------------ putting a frame together
cam = O.new("Cam", bpy.data.cameras.new("Cam"))
S.collection.objects.link(cam)
S.camera = cam
cam.data.sensor_width = 36
if CUT == "m":
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 36
cam.data.clip_start = .01
light()
SP, CAR, SLIDE, POST = (O["Rig_" + n] for n in ("Spindle", "Carriage", "CrossSlide", "Post"))
rod_ob = O.new("SteelRod", bpy.data.meshes.new("x"))
S.collection.objects.link(rod_ob)
rod_ob.parent = SP
bpy.context.view_layer.update()
CAR0, SLIDE0, POST0 = CAR.location.copy(), SLIDE.location.copy(), POST.location.copy()
POSTW = POST.matrix_world.translation.copy()
OFF = Vector((-.0548, .112, 0))
chips = []


def key(o, a, b, path):
    """Moves o through a (this frame) towards b, for motion blur."""
    for f, v in ((1, a), (2, b)):
        setattr(o, path, v)
        o.keyframe_insert(path, frame=f)
    ad = o.animation_data.action
    for fc in ad.layers[0].strips[0].channelbags[0].fcurves:
        fc.extrapolation = "LINEAR"
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"


def pose(t):
    S.frame_set(1)
    da = SPIN * 1.0
    a, b = angle(t) * TAU, angle(t) * TAU + (angle(t + .5) - angle(t - .5)) * TAU
    key(SP, Euler((a, 0, 0)), Euler((b, 0, 0)), "rotation_euler")
    old = rod_ob.data
    rod_ob.data = bar(t)
    bpy.data.meshes.remove(old)
    x, r, deg, did = tool(t)
    c = Vector((x, -r, 0)) - OFF                            # post axis
    CAR.location = CAR0 + Vector((c.x - POSTW.x, 0, 0))
    SLIDE.location = SLIDE0 + Vector((0, c.y - POSTW.y, 0))
    POST.rotation_euler = (0, 0, math.radians(deg))
    for o in chips:
        me = o.data
        O.remove(o)
        bpy.data.meshes.remove(me)
    chips.clear()
    for args, m0, m1 in kids(t):
        o = O.new(args[0], ribbon(*args))
        S.collection.objects.link(o)
        o.rotation_mode = "XYZ"
        key(o, m0.translation, m1.translation, "location")
        e0 = m0.to_euler()
        key(o, e0, m1.to_euler("XYZ", e0), "rotation_euler")
        chips.append(o)
    camera(t)
    S.frame_set(1)


def setup():
    r = S.render
    r.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "METAL"
    p.get_devices()
    for d in p.devices:
        d.use = d.type == "METAL"
    c = S.cycles
    c.device = "GPU"
    c.samples, c.adaptive_threshold, c.use_adaptive_sampling = int(OPT.get("spp", 64)), .03, True
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    try:
        c.denoising_use_gpu = True
    except Exception:
        pass
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 5, 2, 4, 2
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 4
    r.use_motion_blur, r.motion_blur_shutter = True, .55
    r.motion_blur_position = "CENTER"
    r.use_persistent_data = True
    r.resolution_x, r.resolution_y = RES
    r.resolution_percentage = round(100 * float(OPT.get("scale", 1)))
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    S.view_settings.view_transform = "AgX"
    S.view_settings.look = "AgX - Medium High Contrast"
    S.view_settings.exposure = float(OPT.get("ev", 0))


if __name__ == "__main__":
    import time
    setup()
    ts = [float(a) for a in REST if "=" not in a]
    jobs = [(f"t{t:04.1f}", t) for t in ts] or [(f"{i + 1:04d}", t) for i, t in enumerate(frames())]
    os.makedirs(OUT, exist_ok=True)
    for name, t in jobs:
        path = os.path.join(OUT, name + ".png")
        if not ts and os.path.exists(path):
            continue
        q = time.time()
        pose(t)
        S.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print("FRAME", name, round(t, 2), tool(t)[3], round(time.time() - q, 1), "s", flush=True)
