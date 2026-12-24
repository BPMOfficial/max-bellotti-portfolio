"""Rigid body simulation of both balls. Writes the trajectories to a JSON file.

blender -b --factory-startup -P sim.py -- out.json [search]
"""
import bpy, sys, json, math, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Matrix, Vector, Quaternion

SUB = 40


def fr(t):
    return int(round(t * FPS))


def mesh_obj(name, verts, faces):
    m = bpy.data.meshes.new(name)
    m.from_pydata(verts, [], faces)
    o = bpy.data.objects.new(name, m)
    bpy.context.scene.collection.objects.link(o)
    return o


def box(name, lo, hi):
    c = [(a + b) / 2 for a, b in zip(lo, hi)]
    h = [(b - a) / 2 for a, b in zip(lo, hi)]
    v = [(x * h[0], y * h[1], z * h[2]) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = mesh_obj(name, v, f)
    o.location = c
    return o


def rigid(o, kind='PASSIVE', shape='BOX', mass=1, fric=.4, rest=.4, kin=False, margin=0.001):
    bpy.context.scene.rigidbody_world.collection.objects.link(o)
    b = o.rigid_body
    b.type = kind
    b.collision_shape = shape
    b.mass = mass
    b.friction = fric
    b.restitution = rest
    b.kinematic = kin
    b.use_margin = True
    b.collision_margin = margin
    b.linear_damping = .02
    b.angular_damping = .08
    return o


def linear(o):
    act = o.animation_data.action
    for cb in act.layers[0].strips[0].channelbags:
        for fc in cb.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = 'CONSTANT' if 'kinematic' in fc.data_path else 'LINEAR'


def run(t0, t1, launch, pins, bx, bdx, taken=None, ballcut=None, first=True):
    """pins: {id: (x, y)}; taken: (time, {id}) pins gripped by the table."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    f0, f1 = fr(t0), fr(t1)
    # Blender's solver starts at the first frame of the cache; shift to 1
    sh = 1 - f0
    sc.frame_start, sc.frame_end = 1, f1 + sh
    bpy.ops.rigidbody.world_add()
    w = sc.rigidbody_world
    w.collection = bpy.data.collections.new("RB")
    w.substeps_per_frame = SUB
    w.solver_iterations = 30
    w.point_cache.frame_start, w.point_cache.frame_end = 1, f1 + sh + 2

    G = .21
    rigid(box("deck", (-LANE_HW, -3.2, .1), (LANE_HW, DECK_END, LANE)), fric=.18, rest=.45)
    for s in (-1, 1):
        a, b = sorted((s * LANE_HW, s * GUT))
        rigid(box("gut", (a, -3.2, .1), (b, DECK_END, G)), fric=.3, rest=.3)
        a, b = sorted((s * GUT, s * (GUT + .5)))
        rigid(box("kick", (a, -3.2, -.5), (b, 1.7, 2.5)), fric=.25, rest=.55)
    rigid(box("cushion", (-GUT, CUSHION_Y, .335), (GUT, CUSHION_Y + .3, 1.3)), fric=.5, rest=.12)
    rigid(box("back", (-GUT, 1.75, -.2), (GUT, 1.9, .6)), rest=.1)
    # table plus stored pins as a lid that keeps the pins in the machine
    rigid(box("lid", (-GUT, -1.2, TBL_UP), (GUT, CUSHION_Y, TBL_UP + .3)), rest=.2)

    def anim(o, f, **k):
        for a, v in k.items():
            setattr(o, a, v)
            o.keyframe_insert(a, frame=f)

    c = rigid(box("carpet", (-GUT, -14, PIT_Z - .15), (GUT, 1.75, PIT_Z)), fric=.8, rest=.05, kin=True)
    y0 = c.location.y
    for f in (0, f1 + sh + 2):
        anim(c, f, location=(0, y0 + CARPET_V * f / FPS, c.location.z))
    linear(c)
    v = SW_H / 2
    sw = [rigid(box("sweep", (-GUT + .012, -.015, -v), (GUT - .012, .015, v)), fric=.3, rest=.1, kin=True)]
    sw += [rigid(box("sweepL", (-GUT + .012, -.015, -v - .085), (-LANE_HW - .02, .015, -v + .02)), fric=.3, rest=.1, kin=True)]
    sw += [rigid(box("sweepR", (LANE_HW + .02, -.015, -v - .085), (GUT - .012, .015, -v + .02)), fric=.3, rest=.1, kin=True)]
    offs = [o.location.copy() for o in sw]
    for f in range(f0, f1 + 3):
        y, z, a = sweep_bar(f / FPS)
        M = Matrix.Translation((0, y, z)) @ Matrix.Rotation(-a, 4, 'X')
        for o, of in zip(sw, offs):
            anim(o, f + sh, location=M @ of, rotation_euler=(-a, 0, 0))
    for o in sw:
        linear(o)

    seg = 20
    vs, fs = [], []
    for h, r in PIN_PROFILE[:-1]:
        vs += [(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), h - PIN_COM) for i in range(seg)]
    vs.append((0, 0, PIN_H - PIN_COM))
    n = len(PIN_PROFILE) - 1
    fs.append(tuple(reversed(range(seg))))
    for k in range(n - 1):
        fs += [(k * seg + i, k * seg + (i + 1) % seg, (k + 1) * seg + (i + 1) % seg, (k + 1) * seg + i) for i in range(seg)]
    fs += [((n - 1) * seg + i, (n - 1) * seg + (i + 1) % seg, n * seg) for i in range(seg)]
    P = {}
    for i, (x, y) in pins.items():
        o = mesh_obj(f"pin{i}", vs, fs)
        o.location = (x, y, LANE + PIN_COM + .0008)
        rigid(o, 'ACTIVE', 'CONVEX_HULL', 1.55, .3, .75)
        P[i] = o
        if taken and i in taken[1]:
            g = fr(taken[0])
            o.rigid_body.keyframe_insert("kinematic", frame=1)
            o.rigid_body.kinematic = True
            o.rigid_body.keyframe_insert("kinematic", frame=g + sh)
            for f in range(g, f1 + 3):
                anim(o, f + sh, location=(x, y, LANE + PIN_COM + max(0, table_z(f / FPS) - TBL_GRIP)))
            linear(o)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=BALL_R)
    ball = bpy.context.object
    ball.rotation_mode = 'QUATERNION'
    rigid(ball, 'ACTIVE', 'SPHERE', 6.8, .12, .55)

    def ball_kin(t):
        d = ball_run(t, launch)
        return (bx + bdx * d, BALL_Y0 + d, LANE + BALL_R + .0005), Quaternion((-1, bdx, 0), d / BALL_R)
    fk = None
    for f in range(f0, f1 + 1):
        p, q = ball_kin(f / FPS)
        if p[1] > ROWS[0] - .32:
            break
        fk = f
        anim(ball, f + sh, location=p, rotation_quaternion=q)
    rb = ball.rigid_body
    rb.kinematic = True
    rb.keyframe_insert("kinematic", frame=1)
    rb.kinematic = False
    rb.keyframe_insert("kinematic", frame=fk + sh)
    if ballcut:                    # after the cushion the ball follows its exit path
        fc, path = ballcut
        rb.kinematic = True
        rb.keyframe_insert("kinematic", frame=fc + sh)
        for k, p in enumerate(path):
            anim(ball, fc + sh + k, location=p)
    linear(ball)

    out = {i: [] for i in P}
    out['ball'] = []
    dg = bpy.context.evaluated_depsgraph_get()
    for f in range(f0, f1 + 1):
        sc.frame_set(f + sh)
        dg = bpy.context.evaluated_depsgraph_get()
        for i, o in list(P.items()) + [('ball', ball)]:
            m = o.evaluated_get(dg).matrix_world
            q = m.to_quaternion()
            out[i].append([*m.translation, *q])
    return out


def upright(s):
    return (Quaternion(s[3:]) @ Vector((0, 0, 1))).z


def exit_path(track0, f0):
    """Find where the ball has met the cushion and route it out through the side door."""
    fc = next((k for k, s in enumerate(track0) if s[1] > CUSHION_Y - BALL_R - .02), None)
    if fc is None:
        fc = next(k for k, s in enumerate(track0) if s[1] > DECK_END + .15)
    fc += 4
    x, y, z = track0[fc][:3]
    path = []
    n = int(1.35 * FPS)
    for k in range(int(9 * FPS)):
        u = min(1, k / n)
        e = u * u * (3 - 2 * u)
        zz = PIT_Z + BALL_R
        path.append((x + (-.98 - x) * e, y + (.90 - y) * min(1, k / 12), z + (zz - z) * min(1, k / 6)))
    return f0 + fc, path


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    allp = dict(enumerate(SPOTS))
    if len(args) > 1 and args[1] == 'spare':
        left = {i: SPOTS[i] for i in (2, 5, 9)}
        for n in range(16):
            bx, bdx = .10 + .02 * (n % 4), .01 + .025 * (n // 4)
            o = run(8.0, 11.0, LAUNCH2, left, bx, bdx)
            print("SPARE", round(bx, 3), round(bdx, 3), [[round(v, 2) for v in o[i][-1][:3]] for i in left], 'fly', round(max(s[2] for i in left for s in o[i]), 2), flush=True)
        return
    if len(args) > 1:
        import random
        rnd = random.Random(int(args[2]) if len(args) > 2 else 4)
        res = []
        for n in range(int(args[1])):
            bx, bdx = rnd.uniform(.02, .16), rnd.uniform(-.05, .02)
            o = run(0, 3.4, LAUNCH1, allp, bx, bdx)
            st, info = [], []
            for i in allp:
                s = o[i][fr(2.9)]
                if upright(s) > .99 and s[2] > LANE + .1:
                    st.append(i)
                    info.append(round(math.dist(s[:2], SPOTS[i]), 3))
            # tallest fallen pin on the deck when the table is down
            hi = max([round(s[2] + abs(upright(s)) * .2 - LANE, 2) for i in allp if i not in st
                      for s in [o[i][fr(3.1)]] if s[1] < DECK_END] or [0])
            left = sum(1 for i in allp if i not in st and o[i][fr(3.1)][1] < DECK_END)
            fly = round(max(s[2] for i in allp for s in o[i]), 2)
            r = (round(bx, 4), round(bdx, 4), st, info, 'dead', left, 'hi', hi, 'fly', fly)
            print("TRIAL", *r, flush=True)
        return
    cfg = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots.json")))
    a, b = cfg['first'], cfg['second']
    o = run(0, 7.6, LAUNCH1, allp, *a)
    st = [i for i in allp if upright(o[i][fr(2.9)]) > .99 and o[i][fr(2.9)][2] > LANE + .1]
    cut = exit_path(o['ball'], 0)
    o = run(0, 7.6, LAUNCH1, allp, *a, taken=(GRIP + .1, st), ballcut=cut)
    st2 = [i for i in allp if upright(o[i][fr(2.9)]) > .99 and o[i][fr(2.9)][2] > LANE + .1]
    print("STANDING", st, st2)
    left = {i: SPOTS[i] for i in st2}
    p = run(8.0, 15.0, LAUNCH2, left, *b)
    cut2 = exit_path(p['ball'], fr(8.0))
    p = run(8.0, 15.0, LAUNCH2, left, *b, ballcut=cut2)
    for tag, d in (('A', o), ('B', p)):
        for i, tr in d.items():
            ex = next((k for k, s in enumerate(tr) if s[1] > 1.08), None)
            print(tag, i, 'exit frame', ex, 'end', [round(v, 2) for v in tr[-1][:3]])
    json.dump({'standing': st2, 'A': o, 'B': p, 'A0': 0, 'B0': fr(8.0), 'cutA': cut[0], 'cutB': cut2[0]}, open(args[0], 'w'))


main()
