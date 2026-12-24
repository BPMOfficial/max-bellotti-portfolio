"""The finished rod leaves the lathe and stands up at the front of the picture, where the page takes it over.

  blender -b lathe_film.blend -P exit.py -- <out dir> <d|m> plate              the machine without the rod
  blender -b lathe_film.blend -P exit.py -- <out dir> <d|m> fly [0 .5 1 ...]   the rod alone, transparent
  blender -b lathe_film.blend -P exit.py -- <out dir> d sprite                 the rod upright, for the scroll bar
  blender -b lathe_film.blend -P exit.py -- <out dir> d nut                    the nut, one sixth of a turn
"""
import math, os, sys
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film as f

OUT, CUT, WHAT, *TS = sys.argv[sys.argv.index("--") + 1:]
S = bpy.context.scene
FRAMES = 54
BLUR = {"d": 1 / 27, "m": 1 / 18}[CUT]           # how much of the move the shutter sees
LEFT, RIGHT = -.40, f.END                     # the finished bar, chuck end to threaded end
FREE = .26                                    # how far it slides to clear the jaws
TALL = .62                                    # share of the picture height it ends up filling
AT = {"d": .34, "m": .30}[CUT]                # where it stands: 0 centre, 1 right edge
NEAR = .34                                    # distance from the lens at the end


def smooth(x, a=0., b=1.):
    x = min(max((x - a) / (b - a), 0), 1)
    return x * x * (3 - 2 * x)


def solo():
    """Leave the lathe in the reflections and out of the picture."""
    S.render.film_transparent = True
    S.render.image_settings.color_mode = "RGBA"
    for o in S.objects:
        if o.type == "MESH" and o is not rod:
            o.visible_camera = False


f.setup()
f.pose(95.)
cam = f.cam
os.makedirs(OUT, exist_ok=True)

# the finished bar as an object of its own, origin at its middle, axis on X
me = f.bar(95.)
co = np.empty(len(me.vertices) * 3, np.float32)
me.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)
a = f.angle(95.) * f.TAU
y, z = co[:, 1].copy(), co[:, 2].copy()
co[:, 1], co[:, 2] = y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)
MID = (LEFT + RIGHT) / 2
co[:, 0] -= MID
me.vertices.foreach_set("co", co.ravel())
me.update()
rod = bpy.data.objects.new("LooseRod", me)
S.collection.objects.link(rod)
rod.rotation_mode = "QUATERNION"
f.rod_ob.hide_render = True
bpy.context.view_layer.update()
C = cam.matrix_world.copy()
# a rear face, so the bar is solid once it is out of the chuck
bpy.ops.mesh.primitive_circle_add(vertices=160, radius=f.R0, fill_type="NGON", rotation=(0, math.pi / 2, 0))
cap = bpy.context.object
cap.location = (LEFT - MID, 0, 0)
cap.parent = rod
cap.data.materials.append(bpy.data.materials["M_Cut"])
chuck = [o for o in S.objects if o.type == "MESH" and o not in (rod, cap)]


def shot(name):
    S.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("SHOT", name, flush=True)


q0 = Quaternion()
right, up, back = (C.to_3x3() @ Vector(v) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
# upright: +X of the bar along the camera's up
q1 = Matrix((up, -right, back)).transposed().to_quaternion()
high = NEAR * (cam.data.sensor_width if CUT == "d" else cam.data.sensor_height) / cam.data.lens * (9 / 16 if CUT == "d" else 1)
wide = high * f.RES[0] / f.RES[1]
K1 = TALL * high / (RIGHT - LEFT)
P0 = Vector((MID, 0, f.AX))
P1 = C.translation - back * NEAR + right * (AT * wide / 2)


def place(u):
    """u 0..1: slides straight out of the jaws, then swings upright."""
    s = FREE * smooth(u, 0, .52)
    v = smooth(u, .40, .97)
    v = v if s > .20 else 0
    p = P0 + Vector((s, 0, 0))
    mid = p.lerp(P1, .5) - back * -.02 + right * .015
    b = (1 - v) ** 2 * p + 2 * v * (1 - v) * mid + v * v * P1
    q = q0.slerp(q1, smooth(v, 0, 1))
    k = math.exp(v * math.log(K1))
    return b, q, k


if WHAT == "plate":
    rod.hide_render = cap.hide_render = True
    shot("plate")
elif WHAT == "fly":
    S.render.film_transparent = True
    S.render.image_settings.color_mode = "RGBA"
    S.cycles.samples = 48
    us = [float(t) for t in TS] or [i / FRAMES for i in range(1, FRAMES + 1)]
    for i, u in enumerate(us):
        name = f"u{u:.2f}" if TS else f"{i + 1:03d}"
        if not TS and os.path.exists(os.path.join(OUT, name + ".png")):
            continue
        for fr, w in ((1, u), (2, min(1, u + BLUR))):
            b, q, k = place(w)
            rod.location, rod.rotation_quaternion, rod.scale = b, q, (k,) * 3
            for path in ("location", "rotation_quaternion", "scale"):
                rod.keyframe_insert(path, frame=fr)
        jaws = smooth(u, 0, .52) * FREE < .20
        for o in chuck:
            o.is_holdout = jaws
            o.visible_camera = jaws
        S.frame_set(1)
        b = place(u)[0]
        d0 = f.cam.data.dof.focus_distance if i == 0 else d0
        d1 = (b - C.translation).dot(-back)
        w = smooth(u, .3, .8)
        cam.data.dof.focus_distance = d0 + (d1 - d0) * w
        cam.data.dof.aperture_fstop = 4 + 12 * w
        shot(name)
elif WHAT == "sprite":
    solo()
    S.render.use_motion_blur = False
    b, q, k = place(1)
    rod.location, rod.rotation_quaternion, rod.scale = b, q, (k,) * 3
    cam.data.dof.use_dof = False
    cam.data.type = "ORTHO"
    L = (RIGHT - LEFT) * k
    cam.location = b + back * NEAR
    S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 360, 2160, 100
    cam.data.sensor_fit = "VERTICAL"
    cam.data.ortho_scale = L * 1.02
    S.cycles.samples = 256
    shot("sprite")
elif WHAT == "nut":
    import bmesh
    solo()
    S.render.use_motion_blur = False
    bm = bmesh.new()
    rad, tk = .034, .030                       # across corners / 2 and thickness, on the bar's own scale
    prof = [(f.R3 - .001, -tk / 2), (rad * .84, -tk / 2), (rad * 1.02, -tk / 2 + .0045), (rad * 1.02, tk / 2 - .0045), (rad * .84, tk / 2), (f.R3 - .001, tk / 2)]
    seg = 180
    apo = rad * math.cos(math.pi / 6)
    ring = []
    for r, h in prof:
        row = []
        for i in range(seg):
            t = i / seg * f.TAU
            m = (t + math.pi / 6) % (math.pi / 3) - math.pi / 6
            row.append(bm.verts.new((h, *(min(r, apo / math.cos(m)) * c for c in (math.cos(t), math.sin(t))))))
        ring.append(row)
    for A, B in zip(ring, ring[1:]):
        for i in range(seg):
            bm.faces.new((A[i], A[(i + 1) % seg], B[(i + 1) % seg], B[i]))
    nm = bpy.data.meshes.new("Nut")
    bm.to_mesh(nm)
    red = bpy.data.materials.new("Red")
    red.use_nodes = True
    n = red.node_tree.nodes["Principled BSDF"]
    n.inputs["Base Color"].default_value = (.62, .012, .022, 1)
    n.inputs["Metallic"].default_value, n.inputs["Roughness"].default_value = 1, .30
    nm.materials.append(red)
    nm.shade_auto_smooth(angle=math.radians(25)) if hasattr(nm, "shade_auto_smooth") else None
    nut = bpy.data.objects.new("Nut", nm)
    S.collection.objects.link(nut)
    rod.hide_render = cap.hide_render = True
    b, q, k = place(1)
    nut.location, nut.scale = b, (k,) * 3
    nut.rotation_mode = "QUATERNION"
    cam.data.dof.use_dof = False
    cam.data.type = "ORTHO"
    cam.location = b + back * NEAR
    cam.data.sensor_fit = "VERTICAL"
    S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 192, 96, 100
    cam.data.ortho_scale = .036 * k
    S.cycles.samples = 256
    for i in range(12):
        nut.rotation_quaternion = q @ Quaternion((1, 0, 0), math.radians(60 * i / 12))
        shot(f"nut{i:02d}")
