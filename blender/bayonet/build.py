"""Perfume decant case with a twist-lock (bayonet) sleeve.
Reads the CAD meshes, adds materials and the "run" clip, writes the GLB and poster.
blender -b --factory-startup -P build.py -- OUT_DIR [poster]
"""
import bpy, sys, os, json, base64, math
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[sys.argv.index("--") + 1:]
OUT = args[0]
FPS, END = 30, 180
RISE, TURN, DROP = 19.0, 60.0, 5.0   # locked: only the push button clears the sleeve
VIEW = 30.0                       # camera azimuth from -Y toward +X, turned to face front
SCALE, MID = 1 / 129.0, 64.5

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "run"                    # the exporter names the clip after the scene
sc.render.fps, sc.frame_start, sc.frame_end = FPS, 0, END

def hexc(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]

def mat(name, color, metal, rough, alpha=1.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*hexc(color), 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Alpha"].default_value = alpha
    b.inputs["Coat Weight"].default_value = coat
    if alpha < 1:
        m.surface_render_method = "BLENDED"
    m.use_backface_culling = True
    return m

M = {
    "shell": mat("Aluminium satin", "#c3c8cd", 1, .34),
    "cut": mat("Cut face", "#5d646c", 1, .55),
    "sleeve": mat("Aluminium bright", "#e6e9ec", 1, .3),
    "bore": mat("Bore", "#14171b", 1, .6),
    "holder": mat("Aluminium graphite", "#3b4149", 1, .42),
    "pin": mat("Signal red", "#d6202e", 0, .32, coat=.6),
    "glass": mat("Glass", "#dff1f5", 0, .04, alpha=.16),
    "liquid": mat("Perfume", "#cf8400", 0, .08, alpha=.85),
    "sprayer": mat("Gloss black", "#0f1113", 0, .16, coat=.5),
}

def arr(s, t):
    return np.frombuffer(base64.b64decode(s), dtype=t)

cad = json.load(open(os.path.join(HERE, "cad-meshes.json")))
root = bpy.data.objects.new("case", None)
sc.collection.objects.link(root)
root.rotation_euler.z = math.radians(-VIEW)
root.scale = (SCALE,) * 3
root.location.z = -MID * SCALE

def part(name, mats, parent):
    d = cad[name]
    co, no, ix = arr(d["positions"], "<f4").reshape(-1, 3), arr(d["normals"], "<f4").reshape(-1, 3), arr(d["indices"], "<u4").reshape(-1, 3)
    me = bpy.data.meshes.new(name)
    me.from_pydata(co.tolist(), [], ix.tolist())
    for m in mats:
        me.materials.append(M[m])
    for first, count in d["cut"]:
        for i in range(first, first + count):
            me.polygons[i].material_index = 1
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.normals_split_custom_set_from_vertices(no.tolist())
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    o.parent = parent
    w = Matrix([d["matrix"][i::4] for i in range(4)])
    chain, p = Matrix(), parent
    while p is not root:
        chain = p.matrix_basis @ chain
        p = p.parent
    o.matrix_basis = chain.inverted() @ w
    return o

body = part("body", ["shell", "cut"], root)
front = part("body_front", ["shell", "cut"], body)
sleeve = part("sleeve", ["sleeve", "bore"], root)
holder = part("holder", ["holder"], root)
pin = part("pin", ["pin"], holder)
vial = part("vial", ["glass"], holder)
spray = part("sprayer", ["sprayer"], vial)
cap = part("cap", ["shell"], root)

# Liquid, just inside the glass
prof = [(0, 1.75), (6.6, 1.75), (7.3, 2.5), (7.3, 52), (0, 52)]
n = 48
vs = [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z) for r, z in prof[1:4] for k in range(n)]
fs = [(a * n + k, a * n + (k + 1) % n, (a + 1) * n + (k + 1) % n, (a + 1) * n + k) for a in range(2) for k in range(n)]
fs += [tuple(reversed(range(n))), tuple(range(2 * n, 3 * n))]
me = bpy.data.meshes.new("liquid")
me.from_pydata(vs, [], fs)
me.materials.append(M["liquid"])
liquid = bpy.data.objects.new("liquid", me)
sc.collection.objects.link(liquid)
liquid.parent = vial
bpy.context.view_layer.objects.active = liquid
liquid.select_set(True)
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))

# ---- the "run" clip ----
def stage(t, a, b):
    x = min(max((t - a) / (b - a), 0), 1)
    return x * x * x * (x * (6 * x - 15) + 10)

v = math.radians(VIEW)
toward, right = Vector((math.sin(v), -math.cos(v), 0)), Vector((math.cos(v), math.sin(v), 0))
cap0, front0, hold0 = cap.location.copy(), front.location.copy(), holder.location.copy()
for f in range(END + 1):
    t = f / END
    up, side, down = stage(t, 0, .06), stage(t, .04, .15), stage(t, .07, .15)
    cap.location = cap0 + Vector((0, 0, 26 * up - 74 * down)) + right * 41 * side - toward * 6 * side
    out, left = stage(t, .01, .08), stage(t, .05, .15)
    front.location = front0 + toward * 16 * (out - left) - right * 36 * left - toward * 4 * left
    holder.location = hold0 + Vector((0, 0, RISE * stage(t, .15, .60) - DROP * stage(t, .85, .97)))
    holder.rotation_mode = "XYZ"
    holder.rotation_euler.z = math.radians(TURN) * stage(t, .60, .85)
    cap.keyframe_insert("location", frame=f)
    front.keyframe_insert("location", frame=f)
    holder.keyframe_insert("location", frame=f)
    holder.keyframe_insert("rotation_euler", frame=f)

tris = sum(len(p.vertices) - 2 for o in sc.objects if o.type == "MESH" for p in o.data.polygons)
print("TRIS", tris)
os.makedirs(OUT, exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=os.path.join(OUT, "bayonet.glb"), export_format="GLB", export_yup=True, export_apply=False,
    export_texcoords=False, export_animation_mode="SCENE", export_nla_strips_merged_animation_name="run", export_anim_scene_split_object=False,
    export_anim_slide_to_zero=True, export_optimize_animation_size=True, export_force_sampling=True,
    export_meshopt_compression_enable=True, export_cameras=False, export_lights=False)

# ---- poster ----
if "poster" in args:
    sc.frame_set(int(END * .56))
    world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (*hexc("#0a0b0d"), 1)
    def area(loc, size, power, col="#ffffff", sy=None):
        l = bpy.data.lights.new("a", "AREA"); l.energy = power; l.size = size; l.color = hexc(col)
        if sy: l.shape, l.size_y = "RECTANGLE", sy
        o = bpy.data.objects.new("a", l); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    area((-1.6, -1.4, 1.2), .5, 28, sy=2.2)
    area((1.8, -.8, .6), .35, 16, "#dfeaf5", sy=2)
    area((.2, 1.6, 1.6), 1.2, 22, "#cfe6ef")
    area((.5, -2.4, -.2), 1.6, 16)
    c = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", c); sc.collection.objects.link(cam); sc.camera = cam
    c.angle = math.radians(28)
    cam.location = (0, -2.75, .5)
    cam.rotation_euler = (Vector((0, 0, 0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.engine = "CYCLES"; sc.cycles.samples = 160; sc.cycles.use_denoising = True
    try:
        p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices()
        for d in p.devices: d.use = True
        sc.cycles.device = "GPU"
    except Exception as e: print("CPU render", e)
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x = sc.render.resolution_y = 1200
    sc.render.filepath = os.path.join(OUT, "poster.png")
    bpy.ops.render.render(write_still=True)
