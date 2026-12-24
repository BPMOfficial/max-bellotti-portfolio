"""Models the machine, keys the cycle, bakes occlusion and exports a raw GLB.

blender -b --factory-startup -P build.py -- sim.json out_raw.glb [save.blend]
"""
import bpy, bmesh, sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from geo import *
from motion import *
from mathutils import Matrix, Vector, Quaternion
from mathutils.bvhtree import BVHTree

ARGS = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene
import time
T0 = time.time()
say = lambda *a: print(f'[{time.time() - T0:.0f}s]', *a, flush=True)
SC.name = "cycle"
SC.render.fps = FPS
SC.frame_start, SC.frame_end = 0, FRAMES
random.seed(3)
RX = lambda a: Matrix.Rotation(a, 4, 'X')
YZ = lambda x: Matrix(((0, 0, 1, x), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # (u,v,w) -> (Y,Z,X)
XZ = lambda y: Matrix(((1, 0, 0, 0), (0, 0, 1, y), (0, 1, 0, 0), (0, 0, 0, 1)))
MO = Motion(ARGS[0])

# ==========================================================================
# lane
# ==========================================================================
g = Geo("lane")
N = 39
bw = 2 * LANE_HW / N
for i in range(N):
    x0 = -LANE_HW + i * bw
    x1 = x0 + bw - .0007
    # boards are finger-jointed where maple turns to pine: two tints per strip
    for (a, b) in ((LANE_START, -.78 - .12 * (i % 2)), (-.78 - .12 * (i % 2), DECK_END)):
        tint = random.uniform(.80, 1.0) * (1.0 if b == DECK_END else .92)
        n = max(2, int((b - a) / .09))
        vs = [(x, a + (b - a) * k / n, LANE) for k in range(n + 1) for x in (x0, x1)]
        g.add(vs, [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(n)], 'maple', tint=tint)
        if a == LANE_START:
            g.add([(x0, a, LANE - .042), (x1, a, LANE - .042), (x1, a, LANE), (x0, a, LANE)], [(0, 1, 2, 3)], 'maple', tint=tint * .9)
g.box((0, (LANE_START + DECK_END) / 2, LANE - .0225), (2 * LANE_HW - .002, DECK_END - LANE_START - .002, .042), 'ply', 0)
g.box((0, (LANE_START + DECK_END) / 2, LANE - .058), (2 * LANE_HW - .02, DECK_END - LANE_START - .01, .026), 'ply', .002, tint=.7)
g.box((0, DECK_END + .004, LANE - .034), (2 * LANE_HW, .012, .068), 'steel', .003)       # tail plate
for k in range(7):
    y = LANE_START + .06 + k * .49
    g.box((0, y, .167), (2 * GUT - .004, .07, .060), 'ply', .004, tint=.8)
for x in (-.40, 0, .40):
    g.box((x, (LANE_START + DECK_END) / 2, .071), (.09, DECK_END - LANE_START - .02, .140), 'ply', .004, tint=.62)
for x, y in SPOTS:
    g.lathe([(0, .0285), (.0006, .0285)], 'dark', Matrix.Translation((x, y, LANE + .0002)), 20, False)
# gutters: coved channel
for s in (-1, 1):
    c, w = s * (LANE_HW + GUT) / 2, GUT - LANE_HW - .006
    prof = [(-w / 2, 0), (-w / 2, -.012), (-w / 2 + .012, -.055), (-w / 2 + .05, -.084), (0, -.09), (w / 2 - .05, -.084), (w / 2 - .012, -.055), (w / 2, -.012), (w / 2, 0)]
    prof += [(x + (.006 if x > 0 else -.006 if x < 0 else 0) * 0, z - .008) for x, z in prof[::-1]]
    n = 22
    ys = [LANE_START + (DECK_END - LANE_START) * k / n for k in range(n + 1)]
    P = len(prof)
    vs = [(c + x, y, LANE - .001 + z) for y in ys for x, z in prof]
    g.add(vs, [(k * P + i, (k + 1) * P + i, (k + 1) * P + (i + 1) % P, k * P + (i + 1) % P) for k in range(n) for i in range(P)], 'gutter', smooth=True)
    g.add(vs[:P], [tuple(range(P))], 'gutter')
    g.add(vs[-P:], [tuple(reversed(range(P)))], 'gutter')
    g.box((s * (GUT + .012), (LANE_START - .80) / 2, .21), (.024, -.80 - LANE_START, .19), 'kick', .003)
    g.box((s * (GUT + .012), (LANE_START - .80) / 2, .308), (.03, -.80 - LANE_START, .012), 'steel', .003)
g.obj("lane")

# ==========================================================================
# frame: kickbacks, posts, rails, motors
# ==========================================================================
frame = empty("frame")
g = Geo("frame_static")
# far kickback, whole, with the ball door
left = [(-.80, .0), (1.13, .0), (1.13, .93), (-.62, .93), (-.80, .74)]
g.plate(left, [[(.78, PIT_Z - .02), (1.03, PIT_Z - .02), (1.03, .40), (.98, .45), (.83, .45), (.78, .40)]], 0, .036, 'kick', YZ(-GUT - .038), .003)
g.box((-GUT - .0005 - .001, .10, .50), (.003, 1.30, .36), 'gutter', .001, div=.09)          # wear plate
for y in (-.50, -.2, .1, .4, .7):
    for z in (.345, .655):
        g.bolt((-GUT, y, z), (1, 0, 0), r=.006, h=.003)
# near kickback cut down so the pit and deck are open to view
right = [(-.80, 0), (1.13, 0), (1.13, .125), (.66, .125), (.56, .30), (-.80, .30)]
g.plate(right, [], 0, .036, 'kick', YZ(GUT + .002), .003)
for a, b in zip(right[2:5], right[3:6]):
    c = Vector((GUT + .020, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2))
    d = Vector((0, b[0] - a[0], b[1] - a[1]))
    g.box(c, (.030, .005, d.length), 'ply', .001, R=frame_of(d) @ Matrix.Rotation(math.pi / 2, 4, 'Z') if False else Matrix.Rotation(-math.atan2(d.y, d.z), 4, 'X'))
# floor skids and posts
for s in (-1, 1):
    x = s * .872
    g.box((x, 1.36, .03), (.075, .98, .06), 'dark', .006)
    for y in (1.05, 1.76):
        g.box((x, y, .90), (.056, .056, 1.76), 'dark', .005, div=.12)
        g.box((x, y, .008), (.13, .13, .016), 'steel', .003)
        for q in (-.045, .045):
            g.bolt((x + s * .045, y + q, .016), (0, 0, 1))
    g.box((x, 1.405, 1.76), (.056, .77, .056), 'dark', .005)
    g.box((x, 1.405, .60), (.030, .66, .040), 'dark', .004)
    # sweep rail: channel with a steel running face
    g.box((s * .800, -.10, 1.035), (.050, 1.86, .030), 'dark', .004, div=.12)
    g.box((s * .800, -.10, 1.016), (.040, 1.84, .008), 'steel', .002)
    g.box((s * .838, .86, 1.035), (.045, .42, .05), 'dark', .004)
    for y in (-.98, -.55, -.1, .35):
        g.bolt((s * .800, y, 1.05), (0, 0, 1))
    # brace from post to rail
    p0, p1 = Vector((s * .842, 1.03, .70)), Vector((s * .842, .42, 1.015))
    d = p1 - p0
    g.box((p0 + p1) / 2, (.012, .040, d.length), 'dark', .003, R=RX(-math.atan2(d.y, d.z)))
    # bearing plate for the table lift arm and guide rod
    pl = [(.68, .57), (1.08, .52), (1.08, .80), (.78, .74), (.68, .72)]
    g.plate(pl, [circle(.95, .66, .045, 16)], 0, .012, 'cast', YZ(s * .836 - .006), .002)
    g.cyl((s * .852, .72, .672), (s * .682, .72, .672), .016, 'chrome', 14)
    g.cyl((s * .815, .72, .672), (s * .833, .72, .672), .038, 'cast', 18)
    for y, z in ((1.05, .56), (1.05, .76)):
        g.bolt((s * .842, y, z), (s, 0, 0))
    g.cyl((s * .700, .625, .585), (s * .700, .625, 1.33), .011, 'chrome', 12)
    g.box((s * .755, .640, .585), (.150, .036, .022), 'cast', .003)
    g.box((s * .765, .84, 1.33), (.035, .46, .022), 'cast', .003)
    g.box((s * .735, .625, 1.33), (.10, .036, .022), 'cast', .003)
    g.box((s * .81, 1.05, 1.33), (.10, .04, .03), 'cast', .003)
# cross beams
g.box((0, 1.05, 1.285), (1.70, .070, .055), 'dark', .005, div=.12)
g.box((0, 1.05, 1.76), (1.70, .056, .056), 'dark', .005, div=.15)
g.box((0, 1.76, 1.76), (1.70, .056, .056), 'dark', .005, div=.15)
g.box((0, 1.76, .88), (1.70, .050, .070), 'dark', .005, div=.15)
for x in (-.70, -.45, -.2, .2, .45, .70):
    g.lathe([(0, .013), (.004, .013), (.004, .008), (.001, .008)], 'steel', Matrix.Translation((x, 1.015, 1.285)) @ RX(math.pi / 2), 12, False)


def motor(c, ax, L=.24, r=.075, box=(.13, .15, .16)):
    """gear motor: finned body, end bell, gearbox at the drive end"""
    c, ax = Vector(c), Vector(ax).normalized()
    F = Matrix.Translation(c) @ frame_of(ax)
    prof = [(0, r * .55), (.012, r * .9)]
    z = .03
    while z < L - .02:
        prof += [(z, r * .9), (z + .001, r), (z + .007, r), (z + .008, r * .9)]
        z += .018
    prof += [(L, r * .9)]
    g.lathe(prof, 'cast', F, 22, False)
    g.lathe([(L, r * .8), (L + .02, r * .8)], 'steel', F, 18, False)
    g.box(F @ Vector((0, 0, L + .02 + box[2] / 2)), box, 'cast', .012, R=frame_of(ax))
    for a in (-1, 1):
        for b in (-1, 1):
            g.bolt(F @ Vector((a * box[0] * .36, b * box[1] * .36, L + .02 + box[2])), ax, r=.007)


motor((-.62, 1.05, 1.875), (1, 0, 0))
motor((.62, 1.05, 1.875), (-1, 0, 0))
g.box((-.40, 1.05, 1.793), (.52, .12, .010), 'steel', .002)
g.box((.40, 1.05, 1.793), (.52, .12, .010), 'steel', .002)
# back-end drive on the near side
DX = .955
motor((.92, 1.40, .50), (0, 1, 0), .20, .066, (.12, .12, .10))
g.box((.905, 1.52, .425), (.10, .38, .010), 'steel', .002)
g.cyl((.90, 1.40, .50), (.93, 1.40, .50), .03, 'cast', 14)
# cable runs
g.tube([(-.62, 1.05, 1.80), (-.80, 1.02, 1.72), (-.84, 1.00, 1.4), (-.84, 1.00, .9), (-.84, .98, .5)], .009, 'rubber', 8)
g.tube([(.93, 1.44, .56), (.925, 1.6, .70), (.915, 1.72, .80), (.91, 1.72, 1.6)], .008, 'rubber', 8)
g.box((.905, 1.70, 1.25), (.04, .12, .20), 'gutter', .006)
g.cyl((.925, 1.68, 1.31), (.932, 1.68, 1.31), .012, 'red', 14, 0)
g.cyl((.925, 1.72, 1.31), (.932, 1.72, 1.31), .012, 'steel', 14, 0)
# return track and hood on the far side
for x in (-1.04, -.92):
    g.cyl((x, -2.52, PIT_Z + BALL_R - .1022), (x, 1.02, PIT_Z + BALL_R - .1022), .010, 'chrome', 10)
for k in range(8):
    y = -2.45 + k * .47
    g.box((-.98, y, .125), (.19, .035, .022), 'dark', .003)
    g.box((-.98, y, .058), (.05, .035, .116), 'dark', .003)
hood = [(.70, .0), (1.12, .0), (1.12, .46), (1.02, .56), (.80, .56), (.70, .46)]
g.plate(hood, [], 0, .008, 'gutter', YZ(-1.128), .002)
g.box((-.965, 1.118, .23), (.322, .008, .46), 'gutter', .002)
g.box((-.965, .91, .558), (.322, .22, .008), 'gutter', .002)
g.obj("frame_static", frame)

# drive sheaves
ROLL_R = .045
ROLL_Z = PIT_Z - .005 - ROLL_R
SHAFTS = []                                             # (object, turns per cycle, axis)


def sheave(name, parent, loc, r, w, holes, turns, extra=None):
    g = Geo(name)
    g.pulley((0, 0, 0), r, w, 'cast', holes, r * .24)
    g.bolt((w * .6, 0, 0), (1, 0, 0), r=.008)
    if extra:
        extra(g)
    o = g.obj(name, parent, loc)
    SHAFTS.append((o, turns))
    return o


g = Geo("drive_belts")
A, B, C = (1.40, .50), (1.10, ROLL_Z), (1.24, 1.40)
g.belt(A, .052, B, .085, DX - .013, .020, 'rubber')
g.belt(A, .052, C, .115, DX + .013, .020, 'rubber')
g.obj("drive_belts", frame)
sheave("sheave_motor", frame, (DX, *A), .052, .054, 0, 49)
sheave("sheave_line", frame, (DX + .013, *C), .115, .026, 5, 22)

# lift arms
g = Geo("table_lift")
for s in (-1, 1):
    x = s * .686
    arm_o = [(.03, .034), (-.62, .020), (-.66, .012), (-.66, -.012), (-.62, -.020), (.03, -.034), (.05, 0)]
    g.plate(arm_o, [circle(-.10 - k * .10, 0, .015 - k * .0015, 12) for k in range(5)], -.006, .006, 'cast', YZ(x), .002)
    g.cyl((x - s * .012, 0, 0), (x + s * .010, 0, 0), .036, 'cast', 20)
    g.cyl((x - s * .036, -.64, 0), (x + s * .008, -.64, 0), .013, 'chrome', 14)
    g.bolt((x + s * .008, -.64, 0), (s, 0, 0))
LIFT = g.obj("table_lift", frame, (0, .72, .672))
LIFT_OFF = .06

# ==========================================================================
# pit
# ==========================================================================
pit = empty("pit")
g = Geo("pit_static")
Y0, Y1 = .645, 1.10
for s in (-1, 1):
    g.box((s * .748, (Y0 + Y1) / 2, .10), (.012, .56, .15), 'dark', .003)
g.box((0, .88, .020), (1.50, .62, .025), 'dark', .004)
BH = .435
n = 6
cx = .728
vs = [(x, Y0 + (Y1 - Y0) * k / n, PIT_Z - .004) for k in range(n + 1) for x in [-cx + 2 * cx * j / 12 for j in range(13)]]
g.add(vs, [(k * 13 + j, k * 13 + j + 1, (k + 1) * 13 + j + 1, (k + 1) * 13 + j) for k in range(n) for j in range(12)], 'carpet')
for y, s in ((Y0, -1), (Y1, 1)):          # belt wrap over the rollers
    a = [math.pi / 2 + (-s) * math.pi * k / 10 for k in range(11)]
    vs = [(x, y + (ROLL_R + .001) * math.cos(t), ROLL_Z + (ROLL_R + .001) * math.sin(t)) for t in a for x in (-cx, cx)]
    fs = [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(10)]
    g.add(vs, [f if s > 0 else f[::-1] for f in fs], 'carpet', smooth=True)
g.box((0, (Y0 + Y1) / 2, ROLL_Z - ROLL_R), (2 * cx, Y1 - Y0, .003), 'carpet', 0)
g.cyl((-.80, CUSHION_Y + .02, .845), (.80, CUSHION_Y + .02, .845), .016, 'steel', 14)
g.obj("pit_static", pit)


def roller_extra(g):
    g.cyl((-1.69, 0, 0), (-.03, 0, 0), .014, 'steel', 12)


sheave("pit_roller", pit, (DX - .013, 1.10, ROLL_Z), .085, .026, 5, 30, roller_extra)
CLEATS = []
g = Geo("carpet_cleat")
g.box((0, 0, 0), (2 * cx - .02, .030, .005), 'cleat', .002)
cl = g.obj("carpet_cleat_0", pit)
NCL = 5
for k in range(NCL):
    o = cl if k == 0 else bpy.data.objects.new(f"carpet_cleat_{k}", cl.data)
    if k:
        SC.collection.objects.link(o)
        o.parent = pit
    CLEATS.append(o)
g = Geo("cushion")
g.box((0, .035, -.26), (1.47, .070, .50), 'rubber', .020, div=.10)
g.box((0, -.002, -.44), (1.44, .010, .10), 'cleat', .003)
for x in (-.66, -.33, 0, .33, .66):
    g.box((x, .030, -.02), (.05, .008, .09), 'steel', .002)
    g.ring((x, .02, 0), (1, 0, 0), .0165, .024, .05, 'steel', 14)
    g.bolt((x, .0, -.13), (0, -1, 0), r=.010)
CUSH = g.obj("pit_cushion", pit, (0, CUSHION_Y + .02 - .02, .845))

# ==========================================================================
# elevator
# ==========================================================================
elev = empty("elevator")
g = Geo("elevator_static")
gy = (1.225, 1.455)
for y in gy:
    pts = [(WH_C[0] + .642 * math.sin(a), y, WH_C[2] + .642 * math.cos(a)) for a in [math.radians(170 - 148 * k / 30) for k in range(31)]]
    g.tube(pts, .0065, 'chrome', 8)
for s in (-1, 1):                              # support rollers
    a = math.radians(180 - s * 38)
    p = Vector((.846 * math.sin(a), 0, WH_C[2] + .846 * math.cos(a)))
    for y in (1.20, 1.52):
        g.cyl((p.x, y - .02, p.z), (p.x, y + .02, p.z), .036, 'rubber', 18, .003)
        g.cyl((p.x, y - .026, p.z), (p.x, y + .026, p.z), .016, 'steel', 12)
    g.cyl((p.x, 1.14, p.z), (p.x, 1.60, p.z), .010, 'steel', 10)
    for y in (1.13, 1.61):
        g.box((p.x + s * .03, y, (p.z + .03) / 2), (.10, .014, p.z + .03), 'dark', .003)
# rear bearing and struts to the guide rails
g.cyl((0, 1.60, WH_C[2]), (0, 1.75, WH_C[2]), .055, 'cast', 24, .004)
g.box((0, 1.728, WH_C[2]), (.26, .02, .26), 'cast', .006)
for a in (150, 95, 40):
    t = math.radians(a)
    x, z = .628 * math.sin(t), WH_C[2] + .628 * math.cos(t)
    g.cyl((x, gy[0] - .012, z), (x, 1.60 - .02, z), .006, 'steel', 8)
g.obj("elevator_static", elev)

g = Geo("elevator_wheel")
W0, W1 = 1.16 - WH_C[1], 1.565 - WH_C[1]
F = RX(-math.pi / 2)                           # wheel axis -> +Y
rim = [(W0, .798), (W0, .815), (W0 + .012, .815), (W0 + .012, .806), (W1 - .012, .806), (W1 - .012, .815), (W1, .815), (W1, .798), (W0, .798)]
for a, b in zip(rim, rim[1:]):                  # band by band: round, with crisp edges
    g.lathe([a, b], 'steel', F, 84, True, cap=False)
for w in (W0 + .003, W1 - .003):
    g.ring((0, w, 0), (0, 1, 0), .765, .800, .006, 'cast', 84, .001)
step = 2 * math.pi / POCKETS
for k in range(POCKETS):
    a = k * step + .100                        # the shelf sits behind the pin as it climbs
    c, s = math.cos(a), math.sin(a)
    R0 = Matrix(((c, 0, s, 0), (0, 1, 0, 0), (-s, 0, c, 0), (0, 0, 0, 1)))
    g.box(R0 @ Vector((.002, (W0 + W1) / 2, .735)), (.006, W1 - W0 - .03, .124), 'cast', .001, R=R0)
    g.cyl(R0 @ Vector((-.004, W0 + .012, .672)), R0 @ Vector((-.004, W1 - .012, .672)), .008, 'chrome', 8, .001)
    for y in (W0 + .05, W1 - .05):
        g.box(R0 @ Vector((.014, y, .782)), (.022, .02, .030), 'steel', .002, R=R0)
for k in range(7):
    a = 2 * math.pi * k / 7
    R0 = Matrix.Rotation(a, 4, 'Y')
    g.box(R0 @ Vector((0, W1 + .004, .42)), (.045, .012, .72), 'cast', .003, R=R0)
    g.bolt(R0 @ Vector((0, W1 - .002, .76)), (0, -1, 0))
g.cyl((0, W1 - .012, 0), (0, W1 + .035, 0), .095, 'cast', 28, .006)
g.cyl((0, W1 - .024, 0), (0, W1 - .012, 0), .04, 'steel', 18, .003)
for k in range(6):
    a = 2 * math.pi * k / 6
    g.bolt((.07 * math.cos(a), W1 - .012, .07 * math.sin(a)), (0, -1, 0), r=.007)
WHEEL = g.obj("elevator_wheel", elev, WH_C)

# ==========================================================================
# distributor
# ==========================================================================
AM = 'amber'
dist = empty("distributor")
g = Geo("distributor_base")
g.cyl((0, ARM_Y, 1.31), (0, ARM_Y, 1.338), .085, 'steel', 28, .004)
g.cyl((0, ARM_Y, 1.338), (0, ARM_Y, 1.352), .060, 'chrome', 24, .002)
for k in range(6):
    a = 2 * math.pi * k / 6
    g.bolt((.072 * math.cos(a), ARM_Y + .072 * math.sin(a), 1.338), (0, 0, 1), r=.006, h=.004)
# receiving chute under the top of the wheel
g.box((0, 1.345, BELT1 - .004), (.13, .33, .006), AM, .002)
for s in (-1, 1):
    g.box((s * .076, 1.345, BELT1 + .020), (.008, .33, .055), AM, .003)
    g.cyl((s * .05, 1.33, 1.43), (s * .05, 1.33, 1.24), .007, 'steel', 8)
    g.box((s * .05, 1.20, 1.250), (.02, .30, .014), 'steel', .002)
g.obj("distributor_base", dist)

ARM = empty("distributor_arm", dist, (0, ARM_Y, 0))
g = Geo("distributor_arm_1")
g.cyl((0, 0, 1.353), (0, 0, 1.364), .075, AM, 28, .003)


def rail(x, y0, y1, z0, z1, th, n, mat=AM):
    """side rail with lightening holes"""
    zc = (z0 + z1) / 2
    r = (z1 - z0) * .27
    hs = [circle(y0 + (y1 - y0) * (k + .5) / n, zc, r, 10) for k in range(n)]
    g.plate([(y0 + .012, z0), (y1 - .012, z0), (y1, z0 + .012), (y1, z1 - .012), (y1 - .012, z1), (y0 + .012, z1), (y0, z1 - .012), (y0, z0 + .012)],
            hs, -th / 2, th / 2, mat, YZ(x), .0012)


for s in (-1, 1):
    rail(s * .078, -.57, .115, 1.402, 1.480, .007, 8)
g.box((0, -.2275, BELT1 - .004), (.112, .655, .008), 'rubber', .002)
for y in (-.555, .10):
    g.cyl((-.088, y, BELT1 - .0115), (.088, y, BELT1 - .0115), .0115, 'chrome', 12, .001)
for s in (-1, 1):                              # carrier under the rails
    g.box((s * .060, .0, 1.383), (.020, .16, .040), AM, .003)
g.box((0, 0, 1.369), (.13, .16, .012), AM, .003)
A1 = g.obj("distributor_arm_1", ARM)

D0 = 1.0
EXT = empty("distributor_ext", ARM)
g = Geo("distributor_arm_2")
a, b = -(D0 - .24), -(D0 - .24) + .92
for s in (-1, 1):
    rail(s * .096, a, b, 1.372, 1.432, .008, 12)
g.box((0, a + .31, BELT2 - .004), (.112, .60, .008), 'rubber', .002)
for y in (a + .012, a + .60):
    g.cyl((-.106, y, BELT2 - .0115), (.106, y, BELT2 - .0115), .0115, 'chrome', 12, .001)
g.box((0, a + .40, 1.378), (.19, .03, .010), AM, .002)
g.box((0, b - .03, 1.378), (.19, .03, .010), AM, .002)
# gooseneck to the head pivot
for s in (-1, 1):
    g.plate([(a + .015, 1.40), (a + .075, 1.40), (a + .060, 1.50), (a + .015, 1.585), (a - .02, 1.585), (a + .02, 1.50)], [], -.004, .004, AM, YZ(s * .104), .001)
    d = Vector((-s * .085, -.225, 0))
    p = Vector((s * .102, a + .000, 1.580))
    g.box(p + d / 2, (.022, d.length, .012), AM, .003, R=Matrix.Rotation(math.atan2(-d.x, d.y) + math.pi, 4, 'Z'))
g.box((0, a + .003, 1.580), (.21, .026, .012), AM, .003)
g.cyl((0, -D0, 1.572), (0, -D0, 1.594), .034, AM, 24, .003)
g.bolt((0, -D0, 1.594), (0, 0, 1), r=.012)
g.obj("distributor_arm_2", EXT)

HEAD = empty("distributor_head", EXT, (0, -D0, 0))
g = Geo("distributor_yoke")
g.cyl((0, 0, 1.560), (0, 0, 1.572), .030, 'steel', 20, .002)
g.box((0, 0, 1.553), (.172, .050, .012), AM, .003)
for s in (-1, 1):
    g.plate([(-.170, 1.418), (.200, 1.418), (.200, 1.452), (.06, 1.470), (.026, 1.557), (-.026, 1.557), (-.06, 1.470), (-.170, 1.470)], [], -.003, .003, AM, YZ(s * .083), .001)
    g.cyl((s * .078, -.165, 1.415), (s * .078, .195, 1.415), .0045, 'chrome', 8, .001)
g.box((0, -.168, 1.462), (.166, .006, .070), AM, .002)
g.box((0, -.162, 1.470), (.09, .008, .045), 'rubber', .002)
g.obj("distributor_yoke", HEAD)
FLAPS = []
for s, nm in ((-1, "L"), (1, "R")):
    g = Geo("distributor_flap_" + nm)
    g.box((-s * .036, .012, -.002), (.070, .335, .005), AM, .0015)
    for y in (-.10, .02, .14):
        g.box((-s * .030, y, -.007), (.05, .008, .008), AM, .001)
    FLAPS.append((g.obj("distributor_flap_" + nm, HEAD, (s * .078, 0, 1.418)), s))

# ==========================================================================
# table
# ==========================================================================
TABLE = empty("table")
g = Geo("table_frame")
OUT = hull_offset(SPOTS, .178, 8)
OUT = [p for i, p in enumerate(OUT) if math.dist(p, OUT[i - 1]) > 1e-4]
g.plate(OUT, [circle(x, y, .134, 28) for x, y in SPOTS], 0, FRAME_T, 'cast', None, .004)
o1, o0 = hull_offset(SPOTS, .186, 8), hull_offset(SPOTS, .176, 8)
o1 = [p for i, p in enumerate(o1) if math.dist(p, o1[i - 1]) > 1e-4]
o0 = [p for i, p in enumerate(o0) if math.dist(p, o0[i - 1]) > 1e-4]
g.plate(o1, [o0], .002, .062, 'steel', None, .002)
for x, y in SPOTS:
    g.ring((x, y, FRAME_T + .006), (0, 0, 1), .133, .144, .022, 'cast', 28, .003)
# posts between the rings carry the cup trunnions
for r in range(4):
    xs = [SPOTS[i][0] for i in range(10) if ROW_OF[i] == r]
    y = ROWS[r]
    for x in [xs[0] - S / 2] + [q + S / 2 for q in xs]:
        out = x < xs[0] or x > xs[-1]
        g.cyl((x, y, FRAME_T - .002), (x, y, FRAME_T + .016), .019, 'cast', 16, .003)
        g.bolt((x, y + .0, FRAME_T + .016), (0, 0, 1), r=.008, h=.004)
        for s in (-1, 1):
            if (out and x < xs[0] and s < 0) or (out and x > xs[-1] and s > 0):
                continue
            q = x + s * (S / 2 - .087)
            g.cyl((x + s * .006, y, FRAME_T + .01), (q, y, CUP_H - .012), .0075, 'steel', 10, .001)
            g.cyl((q - .008, y, CUP_H), (q + .008, y, CUP_H), .014, 'cast', 14, .002)
for s in (-1, 1):
    # side plate with the slot the lift arm rides in
    x = s * .655
    slot = [(.055, LIFT_OFF - .0145), (.185, LIFT_OFF - .0145), (.185, LIFT_OFF + .0145), (.055, LIFT_OFF + .0145)]
    g.plate([(.0, .004), (.66, .004), (.66, .13), (.56, .17), (.40, .11), (.0, .11)], [slot, circle(.30, .06, .022, 14), circle(.40, .06, .022, 14), circle(.50, .07, .028, 14)], -.006, .006, 'cast', YZ(x), .002)
    for y in (.02, .24, .35):
        g.bolt((x + s * .006, y, .03), (s, 0, 0), r=.007)
    # guide bushing on the rod
    g.ring((s * .700, .625, .145), (0, 0, 1), .0115, .024, .07, 'steel', 18)
    g.box((s * .672, .625, .145), (.030, .05, .05), 'cast', .004)
# rear channel with holes, as on the real machine
hx = [circle(x, .075, .017, 14) for x in (-.52, -.40, -.13, .13, .40, .52)]
g.plate([(-.655, .02), (.655, .02), (.655, .13), (-.655, .13)], hx, -.005, .005, 'dark', XZ(.655), .002)
for z in (.02, .13):
    g.box((0, .640, z), (1.31, .036, .008), 'dark', .002)
for x in (-.60, -.30, 0, .30, .60):
    g.bolt((x, .650, .035), (0, -1, 0), r=.007)
    g.bolt((x, .65, .115), (0, -1, 0), r=.006)
# springs that pull the cells open
for x in (-.40, -.10, .20):
    g.spring((x, .575, .075), (x + .14, .575, .075), .010, 'steel', 8, .002)
    for q in (x - .008, x + .148):
        g.cyl((q, .575, FRAME_T - .004 if False else .03), (q, .575, .085), .005, 'steel', 8, .001)
g.box((0, .600, .032), (1.28, .10, .010), 'cast', .003)
g.obj("table_frame", TABLE)

# respot cells: each row's jaws are ganged on a sliding rod
JAWS = []
for s, nm in ((-1, "L"), (1, "R")):
    g = Geo("table_jaws_" + nm)
    z = FRAME_T + .024
    for i, (x, y) in enumerate(SPOTS):
        n = 10
        ang = [math.radians((-78 + 156 * k / n)) for k in range(n + 1)]
        pad = [(x + s * .0245 * math.cos(t), y + .0245 * math.sin(t)) for t in ang] + \
              [(x + s * .036 * math.cos(t), y + .036 * math.sin(t)) for t in ang[::-1]]
        g.plate(pad, [], z - .010, z + .012, 'rubber')
        yr = y + (.128 if s < 0 else .152)
        d = Vector((s * .020, yr - y - .010, 0))
        p = Vector((x + s * .040, y + .010, z))
        g.box(p + d / 2, (.012, d.length, .010), 'chrome', .002, R=Matrix.Rotation(-math.atan2(d.x, d.y), 4, 'Z'))
        g.box((x + s * .036, y + .006, z), (.014, .034, .016), 'steel', .002)
    for r in range(4):
        xs = [SPOTS[i][0] for i in range(10) if ROW_OF[i] == r]
        yr = ROWS[r] + (.128 if s < 0 else .152)
        g.cyl((xs[0] - .085, yr, z), (xs[-1] + .085, yr, z), .0055, 'chrome', 8, .001)
    JAWS.append((g.obj("table_jaws_" + nm, TABLE), s))

# spotting cups
ROWSOBJ = []
for r in range(4):
    g = Geo(f"table_cups_{r + 1}")
    xs = [SPOTS[i][0] for i in range(10) if ROW_OF[i] == r]
    for x in xs:
        n = 12
        ys = [-.252, -.246, -.03, -.024]
        rad = [(.0655, .069), (.0635, .071), (.0635, .071), (.0655, .069)]
        for (ya, ra), (yb, rb) in zip(list(zip(ys, rad)), list(zip(ys, rad))[1:]):
            for side in (0, 1):
                vs, fs = [], []
                for k in range(n + 1):
                    t = math.pi + math.pi * k / n
                    vs += [(x + ra[side] * math.cos(t), ya, ra[side] * math.sin(t)), (x + rb[side] * math.cos(t), yb, rb[side] * math.sin(t))]
                for k in range(n):
                    f = (2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2)
                    fs.append(f if side == 0 else f[::-1])
                g.add(vs, fs, 'steel', smooth=True)
        for ya, fl in ((ys[0], 1), (ys[-1], 0)):
            rr = (.0655, .069)
            vs, fs = [], []
            for k in range(n + 1):
                t = math.pi + math.pi * k / n
                vs += [(x + rr[0] * math.cos(t), ya, rr[0] * math.sin(t)), (x + rr[1] * math.cos(t), ya, rr[1] * math.sin(t))]
            for k in range(n):
                f = (2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2)
                fs.append(f if not fl else f[::-1])
            g.add(vs, fs, 'steel')
        for s in (-1, 1):
            g.box((x + s * .0672, -.120, .003), (.0085, .262, .012), 'cast', .002)          # lip runs back to the trunnion
            g.cyl((x + s * .063, 0, 0), (x + s * .082, 0, 0), .009, 'chrome', 10, .001)
        for yy in (-.21, -.07):                                                            # ribs
            vs, fs = [], []
            for k in range(n + 1):
                t = math.pi + math.pi * k / n
                for rr, yo in ((.070, -.005), (.077, -.005), (.077, .005), (.070, .005)):
                    vs.append((x + rr * math.cos(t), yy + yo, rr * math.sin(t)))
            for k in range(n):
                for j in range(4):
                    fs.append((k * 4 + j, k * 4 + (j + 1) % 4, k * 4 + 4 + (j + 1) % 4, k * 4 + 4 + j))
            g.add(vs, fs, 'cast')
        g.box((x, -.14, -.078), (.030, .05, .016), 'cast', .003)
    if len(xs) > 1:
        g.box(((xs[0] + xs[-1]) / 2, -.14, -.088), (xs[-1] - xs[0] + .06, .020, .012), 'dark', .003)
    ROWSOBJ.append(g.obj(f"table_cups_{r + 1}", TABLE, (0, ROWS[r], CUP_H)))

# ==========================================================================
# sweep
# ==========================================================================
SWEEP = empty("sweep")
g = Geo("sweep_carriage")
for s in (-1, 1):
    g.box((s * .790, 0, .0), (.034, .20, .050), 'cast', .006)
    for y in (-.07, .07):
        g.cyl((s * .775, y, .016), (s * .806, y, .016), .016, 'steel', 14)
        g.bolt((s * .773, y, -.004), (-s, 0, 0), r=.007)
    g.cyl((s * .770, 0, 0), (s * .735, 0, 0), .017, 'chrome', 14)
g.obj("sweep_carriage", SWEEP)
SWA = empty("sweep_arm", SWEEP)
g = Geo("sweep_bar")
v = SW_H / 2
g.box((0, 0, -SW_LEN + .012), (1.465, .022, SW_H - .024), 'board', .004, div=.10)
g.box((0, 0, -SW_LEN - v + .014), (1.05, .028, .028), 'rubber', .004)
for s in (-1, 1):
    g.box((s * .645, 0, -SW_LEN - v - .024), (.19, .018, .095), 'rubber', .006)
g.box((0, .018, -SW_LEN + v - .012), (1.47, .030, .024), 'steel', .004)
g.box((0, .016, -SW_LEN - .02), (1.44, .014, .030), 'steel', .003)
for x in [-.6 + .2 * k for k in range(7)]:
    g.box((x, .016, -SW_LEN + .01), (.018, .014, .13), 'steel', .002)
    g.bolt((x, -.011, -SW_LEN + v - .030), (0, -1, 0), r=.006, h=.004)
for s in (-1, 1):
    pr = [(-.036, .010), (-.02, .036), (.02, .036), (.036, .010), (.026, -SW_LEN - .05), (-.012, -SW_LEN - .05)]
    g.plate(pr, [circle(.002, -.10 - .085 * k, .0135, 12) for k in range(5)], -.006, .006, 'cast', YZ(s * .742), .002)
    g.cyl((s * .731, 0, 0), (s * .752, 0, 0), .030, 'cast', 18)
g.obj("sweep_bar", SWA)

# ==========================================================================
# ball and pins
# ==========================================================================
g = Geo("ball")
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=4, radius=BALL_R)
bm.faces.ensure_lookup_table()
hd = [Vector((math.cos(a) * math.sin(b), math.sin(a) * math.sin(b), math.cos(b))) for a, b in ((.6, .75), (.95, .55), (1.6, .98))]
vs = [v.co.copy() for v in bm.verts]
bm.verts.index_update()
g.add(vs, [[v.index for v in f.verts] for f in bm.faces], 'ball', smooth=True)
for h, r in zip(hd, (.0125, .0125, .0145)):
    g.lathe([(0, r), (.0008, r)], 'hole', Matrix.Translation(h * (BALL_R - r * r / 2 / BALL_R)) @ frame_of(h), 16, False)
bm.free()
BALL = g.obj("ball")

pins = empty("pins")
g = Geo("pin")
prof, mats = [], []


def rad(h):
    for (a, ra), (b, rb) in zip(PIN_PROFILE, PIN_PROFILE[1:]):
        if a <= h <= b:
            u = (h - a) / (b - a)
            i = PIN_PROFILE.index((a, ra))
            p0 = PIN_PROFILE[max(0, i - 1)]
            p3 = PIN_PROFILE[min(len(PIN_PROFILE) - 1, i + 2)]
            m1 = (rb - p0[1]) / (b - p0[0]) * (b - a) if i > 0 else rb - ra
            m2 = (p3[1] - ra) / (p3[0] - a) * (b - a) if i + 2 < len(PIN_PROFILE) else rb - ra
            return (2 * u**3 - 3 * u * u + 1) * ra + (u**3 - 2 * u * u + u) * m1 + (3 * u * u - 2 * u**3) * rb + (u**3 - u * u) * m2


IN = .0254
hs = [0, .10, .3, .75, 1.5, 2.25, 3.1, 4, 4.8, 5.7, 6.6, 7.5, 8.3, 8.85, 9.30, 9.80, 10.30, 10.80, 11.3, 11.9, 12.6, 13.2, 13.7, 14.15, 14.5, 14.75, 14.92]
red = {(9.30, 9.80), (10.30, 10.80)}
prof = [(h * IN - PIN_COM, .92 * IN if h == 0 else rad(h * IN)) for h in hs] + [(PIN_H - PIN_COM, 0)]
mats = ['red' if (a, b) in red else 'pin' for a, b in zip(hs, hs[1:])] + ['pin']
g.lathe(prof, 'pin', None, 24, True, mats)
P0 = g.obj("pin_0", pins)
TR = MO.objects()
PINS = [P0]
for k in range(1, len(TR)):
    o = bpy.data.objects.new(f"pin_{k}", P0.data)
    SC.collection.objects.link(o)
    o.parent = pins
    PINS.append(o)
print("PINS", len(PINS))

# ==========================================================================
# animation
# ==========================================================================
say('modelled')
from bpy_extras import anim_utils
TS = [f / FPS for f in range(FRAMES + 1)]


def key(o, path, rows):
    if path == 'rotation_quaternion':
        o.rotation_mode = 'QUATERNION'
    ad = o.animation_data or o.animation_data_create()
    if not ad.action:
        ad.action = bpy.data.actions.new(o.name)
        ad.action_slot = ad.action.slots.new(id_type='OBJECT', name=o.name)
    cb = anim_utils.action_ensure_channelbag_for_slot(ad.action, ad.action_slot)
    for i in range(len(rows[0])):
        fc = cb.fcurves.new(path, index=i)
        fc.keyframe_points.add(len(rows))
        fc.keyframe_points.foreach_set('co', [c for f, r in enumerate(rows) for c in (f, r[i])])
        fc.keyframe_points.foreach_set('interpolation', [1] * len(rows))     # linear
        fc.update()


def about(axis, angs):
    ax = {'x': (1, 0, 0), 'y': (0, 1, 0), 'z': (0, 0, 1)}[axis]
    return [tuple(Quaternion(ax, 0)) if a == 0 else (math.cos(a / 2), *[math.sin(a / 2) * c for c in ax]) for a in angs]


def slide(o, rows):
    key(o, 'location', rows)


b = TABLE
slide(TABLE, [(0, 0, table_z(t)) for t in TS])
for o, s in JAWS:
    slide(o, [(s * .052 * (1 - jaws(t)), 0, 0) for t in TS])
for o in ROWSOBJ:
    key(o, 'rotation_quaternion', about('x', [cup_angle(t) for t in TS]))
key(LIFT, 'rotation_quaternion', about('x', [-math.asin((table_z(t) + LIFT_OFF - .672) / .64) for t in TS]))
slide(SWEEP, [(0, sweep_y(t), SW_PIV_Z) for t in TS])
key(SWA, 'rotation_quaternion', about('x', [-sweep_a(t) for t in TS]))
key(WHEEL, 'rotation_quaternion', about('y', [-2 * math.pi * WH_TURNS * t / T for t in TS]))
for o, n in SHAFTS:
    key(o, 'rotation_quaternion', about('x', [-2 * math.pi * n * t / T for t in TS]))
AR = [arm(t) for t in TS]
key(ARM, 'rotation_quaternion', about('z', [a for a, d in AR]))
slide(EXT, [(0, -(d - D0), 0) for a, d in AR])
key(HEAD, 'rotation_quaternion', about('z', [-a for a, d in AR]))
for o, s in FLAPS:
    key(o, 'rotation_quaternion', about('y', [-s * math.radians(84) * flap(t) for t in TS]))


def wob(t):
    a = 0
    for h in (MO.d['cutA'] / FPS - .10, MO.d['cutB'] / FPS - .10):
        if t > h:
            a += .16 * math.exp(-3.5 * (t - h)) * math.sin(11 * (t - h))
    return a


key(CUSH, 'rotation_quaternion', about('x', [wob(t) for t in TS]))
# cleats run round the belt loop
flat = Y1 - Y0
rr = ROLL_R + .003
LOOP = 2 * flat + 2 * math.pi * rr
STEPS = round(CARPET_V * T / (LOOP / NCL))
for k, o in enumerate(CLEATS):
    loc, rot = [], []
    for t in TS:
        s = (k + STEPS * t / T) / NCL * LOOP
        turn = math.floor(s / LOOP) * 2 * math.pi
        s %= LOOP
        if s < flat:
            p, a = (Y0 + s, ROLL_Z + rr), 0
        elif s < flat + math.pi * rr:
            a = (s - flat) / rr
            p = (Y1 + rr * math.sin(a), ROLL_Z + rr * math.cos(a))
        elif s < 2 * flat + math.pi * rr:
            a = math.pi
            p = (Y1 - (s - flat - math.pi * rr), ROLL_Z - rr)
        else:
            a = math.pi + (s - 2 * flat - math.pi * rr) / rr
            p = (Y0 + rr * math.sin(a), ROLL_Z + rr * math.cos(a))
        loc.append((0, *p))
        rot.append(-(a + turn))
    slide(o, loc)
    key(o, 'rotation_quaternion', about('x', rot))
for o, tr in zip(PINS, TR):
    slide(o, [tuple(p) for p, q in tr])
    key(o, 'rotation_quaternion', [tuple(q) for p, q in tr])
slide(BALL, [tuple(p) for p, q, s in MO.ball])
key(BALL, 'rotation_quaternion', [tuple(q) for p, q, s in MO.ball])
key(BALL, 'scale', [(max(s, 1e-4),) * 3 for p, q, s in MO.ball])

# ==========================================================================
# ambient occlusion -> vertex colour (multiplies the per-board tints)
# ==========================================================================
SC.frame_set(0)
dg = bpy.context.evaluated_depsgraph_get()


def soup(objs):
    vs, fs = [], []
    for o in objs:
        M = o.matrix_world
        k = len(vs)
        vs += [M @ v.co for v in o.data.vertices]
        fs += [[i + k for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(vs, fs)


meshes = [o for o in SC.objects if o.type == 'MESH']
moving = set(PINS) | {BALL}
still = [o for o in meshes if o not in moving and not o.name.startswith("sweep_bar")]
tree = soup(still)
ptree = soup([P0])
NR = 40
dirs = []
for k in range(NR):                            # cosine-weighted hemisphere
    u, ph = (k + .5) / NR, k * 2.399963
    r = math.sqrt(u)
    dirs.append(Vector((r * math.cos(ph), r * math.sin(ph), math.sqrt(1 - u))))
say('keyed')
seen = set()
if os.environ.get('NOAO'):
    NR, dirs = 1, dirs[:1]
for o in meshes:
    me = o.data
    if me.name in seen:
        continue
    seen.add(me.name)
    tr = ptree if o in moving else tree
    dist_ = .10 if o in moving else .38
    M = o.matrix_world
    N3 = M.to_3x3()
    col = me.color_attributes["Color"].data
    cache = {}
    nl = len(me.loops)
    nrm = [0.0] * (nl * 3)
    me.corner_normals.foreach_get('vector', nrm)
    buf = [0.0] * (nl * 4)
    col.foreach_get('color', buf)
    lv = [0] * nl
    me.loops.foreach_get('vertex_index', lv)
    for p in me.polygons:
        for li in p.loop_indices:
            vi = lv[li]
            n = N3 @ Vector(nrm[li * 3:li * 3 + 3])
            kk = (vi, round(n.x, 1), round(n.y, 1), round(n.z, 1))
            if kk not in cache:
                # nudge towards the face centre so edges do not sample inside neighbours
                w = M @ (me.vertices[vi].co.lerp(p.center, .04)) + n * .0015
                F = frame_of(n).to_3x3()
                occ = 0
                for d in dirs if NR > 1 else ():
                    h = tr.ray_cast(w, F @ d, dist_)
                    if h[0]:
                        occ += (1 - h[3] / dist_) ** .6
                cache[kk] = 1 - .80 * min(1, occ / NR * 1.15)
            for j in range(3):
                buf[li * 4 + j] *= cache[kk]
    col.foreach_set('color', buf)

say('occlusion done')
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
print("TRIS rendered", tris, "unique", sum(sum(len(p.vertices) - 2 for p in bpy.data.meshes[n].polygons) for n in seen))
for o in sorted(meshes, key=lambda o: -len(o.data.polygons))[:12]:
    print("  ", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
if len(ARGS) > 2:
    bpy.ops.wm.save_as_mainfile(filepath=ARGS[2])
bpy.ops.export_scene.gltf(
    filepath=ARGS[1], export_format='GLB', export_yup=True, export_apply=False,
    export_texcoords=False, export_normals=True, export_tangents=False,
    export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True,
    export_materials='EXPORT', export_cameras=False, export_lights=False,
    export_animations=True, export_animation_mode='SCENE', export_anim_scene_split_object=False,
    export_frame_range=True, export_force_sampling=True, export_frame_step=1,
    export_optimize_animation_size=False, export_morph=False, export_skins=False)
print("EXPORTED", os.path.getsize(ARGS[1]))
