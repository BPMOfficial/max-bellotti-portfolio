"""Restores the derelict engine lathe from my machining game into a clean, running machine for the site's hero film.

  blender -b --factory-startup -P blender/lathe/build_lathe.py -- <lathe_wreck.blend> <out.blend>

Opens the game model, throws away everything broken, loose or rusty, rebuilds the parts that matter up close
(chuck, tool post, tooling), gives it new paint and ground steel, and saves a scene that film.py animates.
Metres, Z up, spindle along X at height AX, operator on the -Y side.
"""
import math, random, sys
import bpy, bmesh
from mathutils import Matrix, Vector

SRC, OUT = sys.argv[sys.argv.index("--") + 1:][:2]
AX = 1.05
T, R, D = Matrix.Translation, Matrix.Rotation, math.radians
bpy.ops.wm.open_mainfile(filepath=SRC)
S = bpy.context.scene
O = bpy.data.objects
for o in O:                                  # the game file keeps its parts in a library collection, outside any scene
    if o.name not in S.objects:
        S.collection.objects.link(o)
bpy.context.view_layer.update()


# ------------------------------------------------------------------ materials
class G:
    def __init__(s, name):
        old = bpy.data.materials.get(name)
        s.m = old or bpy.data.materials.new(name)
        s.m.use_nodes = True
        s.t = s.m.node_tree
        s.t.nodes.clear()

    def n(s, kind, out=0, props=None, **kw):
        n = s.t.nodes.new(kind)
        for k, v in (props or {}).items():
            setattr(n, k, v)
        for k, v in kw.items():
            i = n.inputs[int(k[1:]) if k[0] == "i" and k[1:].isdigit() else k.replace("_", " ")]
            if isinstance(v, bpy.types.NodeSocket):
                s.t.links.new(v, i)
            else:
                i.default_value = (*v, 1) if i.type == "RGBA" and len(v) == 3 else v
        return n.outputs[out]

    def math(s, op, a, b=0., clamp=False):
        return s.n("ShaderNodeMath", 0, dict(operation=op, use_clamp=clamp), i0=a, i1=b)

    def ramp(s, v, a, b, c=0., d=1.):
        return s.n("ShaderNodeMapRange", 0, dict(interpolation_type="SMOOTHSTEP"), i0=v, i1=a, i2=b, i3=c, i4=d)

    def mix(s, f, a, b):
        n = s.t.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket):
                s.t.links.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v if i == 0 else (*v, 1)
        return n.outputs[2]

    def noise(s, scale, detail=5, stretch=(1, 1, 1), co="Object"):
        c = s.n("ShaderNodeMapping", Vector=s.n("ShaderNodeTexCoord", co), Scale=stretch)
        return s.n("ShaderNodeTexNoise", Vector=c, Scale=scale, Detail=detail)

    def done(s, **kw):
        b = s.n("ShaderNodeBsdfPrincipled", **kw)
        s.n("ShaderNodeOutputMaterial", Surface=b) if False else None
        o = s.t.nodes.new("ShaderNodeOutputMaterial")
        s.t.links.new(b, o.inputs[0])
        return s.m


def enamel(name, c1, c2, wear=1.):
    g = G(name)
    rounded = g.n("ShaderNodeBevel", 0, dict(samples=4), Radius=.0022)
    dot = g.n("ShaderNodeVectorMath", 1, dict(operation="DOT_PRODUCT"), i0=rounded, i1=g.n("ShaderNodeNewGeometry", "Normal"))
    n = g.noise(38, 6)
    edge = g.math("MULTIPLY", g.ramp(dot, .985, .90), g.ramp(n, .52, .66))
    edge = g.math("MULTIPLY", edge, wear, True)
    col = g.mix(edge, g.mix(g.ramp(g.noise(5), .3, .7), c1, c2), (.34, .35, .36))
    ro = g.math("ADD", g.ramp(g.noise(70, 4), .3, .7, .24, .36), g.math("MULTIPLY", edge, .08))
    orange = g.n("ShaderNodeBump", Strength=.06, Distance=.002, Height=g.noise(260, 2), Normal=rounded)
    return g.done(Base_Color=col, Metallic=edge, Roughness=ro, Normal=orange, Coat_Weight=.55, Coat_Roughness=.12)


def steel(name, c, ro, dirs=(1, 1, 1), scratch=.03, scale=220, bevel=.0008, aniso=0., axis=None, metal=1.):
    g = G(name)
    n = g.noise(scale, 4, dirs)
    big = g.ramp(g.noise(9, 4), .3, .7, -.05, .07)
    r = g.math("ADD", g.ramp(n, .25, .75, ro - .05, ro + .07), big)
    nr = g.n("ShaderNodeBevel", 0, dict(samples=4), Radius=bevel) if bevel else g.n("ShaderNodeNewGeometry", "Normal")
    kw = {}
    if axis:
        kw = dict(Anisotropic=aniso, Tangent=g.n("ShaderNodeTangent", 0, dict(direction_type="RADIAL", axis=axis)))
    return g.done(Base_Color=g.mix(g.ramp(n, .3, .7), c, [x * .82 for x in c]), Metallic=metal, Roughness=r,
                  Normal=g.n("ShaderNodeBump", Strength=scratch, Distance=.001, Height=n, Normal=nr), **kw)


def plain(name, c, ro, metal=0., **kw):
    return G(name).done(Base_Color=c, Roughness=ro, Metallic=metal, **kw)


GREEN = enamel("M_Enamel", (.012, .034, .029), (.016, .042, .036))
GRAPH = enamel("M_Graphite", (.018, .021, .024), (.024, .027, .030), .5)
STEEL = steel("M_Steel", (.56, .57, .58), .26)
GROUND = steel("M_Ground", (.36, .365, .375), .27, (.04, 1, 1), .05, 420)
MSLIDE = steel("M_Slide", (.15, .154, .162), .40, (.05, 1, 1), .06, 300)
HUB = steel("M_Hub", (.24, .245, .255), .30)
CHUCK = steel("M_Chuck", (.50, .51, .53), .24, (1, 1, 1), .02, 300, .0009, .55, "X")
JAW = steel("M_Jaw", (.42, .43, .45), .25, (1, 1, 1), .02, 260, .0007)
BLACK = steel("M_BlackOxide", (.055, .057, .062), .34, (1, 1, 1), .03, 200, .0008, metal=.85)
POST = steel("M_Post", (.085, .088, .095), .34, (.1, 1, 1), .03, 200, .0009)
BRASS = steel("M_Brass", (.80, .53, .20), .20, scratch=.02)
KNOB = plain("M_Knob", (.010, .010, .011), .18, Coat_Weight=.6)
VOID = plain("M_Void", (.004, .004, .005), .8)
OILGLASS = plain("M_OilGlass", (.62, .34, .06), .06, Coat_Weight=1.)
CARBIDE = steel("M_Carbide", (.72, .50, .19), .24, scratch=.02, scale=500, bevel=.0003)
INK = plain("M_Ink", (.010, .010, .010), .5)
CHIP = steel("M_Chip", (.74, .69, .60), .24, scale=900, bevel=0, scratch=.05)

# freshly turned steel: tight rings that wind along the bar
g = G("M_Cut")
sep = g.n("ShaderNodeSeparateXYZ", 0, Vector=g.n("ShaderNodeTexCoord", "Object"))
wob = g.noise(60, 3)
line = g.math("SINE", g.math("ADD", g.math("MULTIPLY", sep, 2 * math.pi / .00055), g.math("MULTIPLY", wob, 3.)))
band = g.n("ShaderNodeTexNoise", Vector=g.n("ShaderNodeMapping", Vector=g.n("ShaderNodeTexCoord", "Object"), Scale=(1, .01, .01)), Scale=900, Detail=3)
g.done(Base_Color=(.80, .81, .82), Metallic=1., Roughness=g.ramp(band, .3, .7, .15, .22), Anisotropic=.45,
       Tangent=g.n("ShaderNodeTangent", 0, dict(direction_type="RADIAL", axis="X")),
       Normal=g.n("ShaderNodeBump", Strength=.10, Distance=.0004, Height=g.math("ADD", line, g.math("MULTIPLY", band, 2.))))
# bar stock as it comes off the rack: darker, dull, scuffed along its length
g = G("M_Stock")
sc = g.noise(120, 5, (.06, 1, 1))
pat = g.ramp(g.noise(34, 6), .35, .7)
g.done(Base_Color=g.mix(pat, (.17, .165, .16), (.105, .10, .10)), Metallic=.9, Roughness=g.ramp(sc, .3, .7, .38, .56),
       Normal=g.n("ShaderNodeBump", Strength=.12, Distance=.0006, Height=sc))
g = G("M_Thread")
g.done(Base_Color=(.74, .75, .765), Metallic=1., Roughness=g.ramp(g.noise(300, 3), .3, .7, .17, .26))
for m in ("M_Thread", "M_Cut", "M_Stock", "M_Chip"):
    bpy.data.materials[m].use_fake_user = True

REMAP = dict(wreck_green=GREEN, wreck_steel=STEEL, steel=GROUND, steel_rusty=BLACK, steel_dark=BLACK, wreck_brass=BRASS, bottle=OILGLASS,
             bakelite=KNOB, wreck_black=GRAPH, wreck_gear=STEEL, void=VOID, wreck_inside=GRAPH, plate_alu=STEEL)


# ------------------------------------------------------------------ mesh helpers
def finish(name, bm, mat, bevel=0., segs=3, angle=30, m=None, parent=None):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel:
        ed = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > D(angle)]
        bmesh.ops.bevel(bm, geom=ed, offset=bevel, segments=segs, profile=.5, affect="EDGES", clamp_overlap=True)
    if m:
        bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0) < D(38)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = O.new(name, me)
    S.collection.objects.link(o)
    me.materials.append(mat)
    o.modifiers.new("WN", "WEIGHTED_NORMAL").keep_sharp = True
    if parent:
        o.parent = parent
    return o


AXM = {"Z": Matrix.Identity(4), "X": R(D(90), 4, "Y"), "-X": R(D(-90), 4, "Y"), "Y": R(D(-90), 4, "X"), "-Y": R(D(90), 4, "X")}


def box(name, lo, hi, mat, bevel=.0012, m=None, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector([(a + b) / 2 + c * (b - a) for a, b, c in zip(lo, hi, v.co)])
    return finish(name, bm, mat, bevel, m=m, parent=parent)


def prism(name, pts, z0, z1, mat, bevel=.001, m=None, parent=None):
    """2D outline (x, y) pushed from z0 to z1."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y, z0)) for x, y in pts]
    b = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(a[::-1]), bm.faces.new(b)
    for i in range(len(a)):
        j = (i + 1) % len(a)
        bm.faces.new((a[i], a[j], b[j], b[i]))
    return finish(name, bm, mat, bevel, m=m, parent=parent)


def turn(name, prof, loc, mat, axis="Z", n=96, bevel=0., closed=False, parent=None):
    """Revolve [(radius, z)...]."""
    bm = bmesh.new()
    rings = [[bm.verts.new((0, 0, z))] if r < 1e-6 else [bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z)) for i in range(n)] for r, z in prof]
    for a, b in list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else []):
        for i in range(n):
            j = (i + 1) % n
            q = [a[0], b[i], b[j]] if len(a) == 1 else [a[i], a[j], b[0]] if len(b) == 1 else [a[i], a[j], b[j], b[i]]
            if len(set(q)) > 2 and not (len(a) == 1 and len(b) == 1):
                bm.faces.new(q)
    return finish(name, bm, mat, bevel, 3, 25, T(loc) @ AXM[axis], parent)


def rod(name, a, b, r, mat, n=20, parent=None):
    a, b = Vector(a), Vector(b)
    m = T(a) @ Vector((0, 0, 1)).rotation_difference(b - a).to_matrix().to_4x4()
    L = (b - a).length
    bm = bmesh.new()
    vs = [[bm.verts.new((q * math.cos(6.2831853 * i / n), q * math.sin(6.2831853 * i / n), z)) for i in range(n)] for q, z in ((r, 0), (r, L))]
    for i in range(n):
        bm.faces.new((vs[0][i], vs[0][(i + 1) % n], vs[1][(i + 1) % n], vs[1][i]))
    bm.faces.new(vs[0][::-1]), bm.faces.new(vs[1])
    return finish(name, bm, mat, min(r * .12, .001), 2, m=m, parent=parent)


def hexhead(loc, r, mat=BLACK, axis="Z", h=.65, parent=None):
    return turn("Bolt", [(0, 0), (r, 0), (r, r * h), (r * .86, r * (h + .10)), (0, r * (h + .10))], loc, mat, axis, 6, parent=parent)


def caphead(loc, r, axis="Z", mat=BLACK, parent=None):
    """Socket head cap screw."""
    turn("CapScrew", [(r * .56, r * .3), (r * .56, r * 1.05), (r * .9, r * 1.05), (r, r * .93), (r, 0), (0, 0)][::-1], loc, mat, axis, 28, parent=parent)
    bm = bmesh.new()
    vs = [bm.verts.new((r * .60 * math.cos(6.2831853 * i / 6), r * .60 * math.sin(6.2831853 * i / 6), r * .32)) for i in range(6)]
    bm.faces.new(vs)
    finish("Socket", bm, VOID, m=T(loc) @ AXM[axis], parent=parent)


def cut(o, c):
    bpy.context.view_layer.update()
    m = o.modifiers.new("cut", "BOOLEAN")
    m.object, m.solver = c, "EXACT"
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
        bpy.ops.object.modifier_move_to_index(modifier="cut", index=0)
        bpy.ops.object.modifier_apply(modifier="cut")
    O.remove(c)


def islands(o):
    me = o.data
    p = list(range(len(me.vertices)))

    def f(a):
        while p[a] != a:
            p[a] = p[p[a]]
            a = p[a]
        return a
    for e in me.edges:
        a, b = map(f, e.vertices)
        p[a] = b
    out, mat = {}, {}
    for v in me.vertices:
        out.setdefault(f(v.index), []).append(v.index)
    for q in me.polygons:
        mat[f(q.vertices[0])] = q.material_index
    for k, vs in out.items():
        c = [me.vertices[i].co for i in vs]
        mm = me.materials[mat[k]] if k in mat else None
        yield vs, mm.name if mm else "", [min(v[i] for v in c) for i in range(3)], [max(v[i] for v in c) for i in range(3)]


def drop(name, test):
    """Removes the loose pieces of an object for which test(material, low corner, high corner) holds (object space)."""
    o = O[name]
    kill = {i for vs, m, lo, hi in islands(o) if test(m, lo, hi) for i in vs}
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in kill], context="VERTS")
    bm.to_mesh(o.data)
    bm.free()


def split(name, new, test):
    """Moves the loose pieces that pass the test into an object of their own."""
    o = O[name]
    c = o.copy()
    c.data = o.data.copy()
    c.name = c.data.name = new
    S.collection.objects.link(c)
    drop(name, test)
    drop(new, lambda *a: not test(*a))
    return c


# ------------------------------------------------------------------ strip the wreck
for n in ("Belt", "Tag", "Loose", "OilStain", "GuardDoor", "GuardFrame", "ElectricLid", "Electrics", "Cover", "Plates", "Gears", "Chuck", "ChangeGears",
          "ConePulley", "CompoundCrank"):
    O.remove(O["Lathe_" + n])
for l in [o for o in O if o.type in ("LIGHT", "CAMERA")]:
    O.remove(l)
drop("Lathe_Tray", lambda m, lo, hi: m in ("swarf", "rust"))
drop("Lathe_Headstock", lambda m, lo, hi: m in ("oil", "void", "break") or lo[2] > 1.2 or (lo[0] > .2 and lo[1] < -.27 and hi[2] < 1.07 and m == "wreck_steel"))
drop("Lathe_Tailstock", lambda m, lo, hi: m == "rust")
drop("Lathe_Screws", lambda m, lo, hi: hi[2] - lo[2] > .06 and m == "wreck_steel" or (m == "wreck_steel" and lo[1] < -.09))
drop("Lathe_Carriage", lambda m, lo, hi: m == "wreck_copper" or lo[2] > .0695 and m != "wreck_brass" or lo[1] > .21 or m == "steel"
     or (m == "wreck_steel" and lo[0] > .16 and lo[2] > .015 and lo[1] > .1))
slide = split("Lathe_Carriage", "CrossSlide", lambda m, lo, hi: lo[2] > .010 and hi[2] < .0745 and (hi[1] - lo[1] > .4 or hi[1] < -.28))
for o in O:
    if o.type == "MESH":
        for i, m in enumerate(o.data.materials):
            o.data.materials[i] = REMAP.get(m.name if m else "", GREEN)
for s, mt in (("Lathe_Ways", GROUND), ("CrossSlide", MSLIDE)):
    for i, m in enumerate(O[s].data.materials):
        if m == STEEL:
            O[s].data.materials[i] = mt

# ------------------------------------------------------------------ fixed parts it was missing
rr = lambda w, h, r, n=6: [(cx + r * math.cos(D(a + 90 * i / n)), cy + r * math.sin(D(a + 90 * i / n)))
                           for cx, cy, a in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)) for i in range(n + 1)]
prism("HeadCover", rr(.685, .50, .03), 0, .016, GREEN, .003, T((-.80, .01, 1.2015)))
prism("HeadCrown", rr(.600, .415, .05), 0, .022, GREEN, .010, T((-.80, .01, 1.2165)))
for x in (-1.11, -.80, -.49):
    for y in (-.222, .242):
        caphead((x, y, 1.2175), .008)
for x, y in ((-.955, -.212), (-.645, -.212)):                 # drip oilers
    k, z = 1.15, 1.2175
    turn("Oiler", [(0, 0), (.009 * k, 0), (.009 * k, .010 * k), (.017 * k, .014 * k), (.017 * k, .021 * k), (0, .021 * k)], (x, y, z), BRASS, n=40)
    turn("OilerGlass", [(.0135 * k, .021 * k), (.0135 * k, .058 * k)], (x, y, z), OILGLASS, n=40)
    turn("OilerCap", [(0, .058 * k), (.0135 * k, .058 * k), (.017 * k, .060 * k), (.017 * k, .066 * k), (.006 * k, .071 * k), (.005 * k, .082 * k), (0, .083 * k)], (x, y, z), BRASS, n=40)
rod("Lever", (-.585, -.272, 1.055), (-.535, -.298, 1.135), .0085, STEEL)
turn("LeverKnob", [(0, -.018), (.010, -.017), (.018, -.006), (.019, .006), (.012, .017), (0, .020)], (-.532, -.300, 1.142), KNOB, n=36)
# end guard over the belt and change gears
prism("EndGuard", [(-.20, .36), (.25, .36), (.29, .40), (.29, 1.10), (.22, 1.21), (-.12, 1.21), (-.20, 1.10), (-.245, .86), (-.245, .40)], -1.40, -1.146, GREEN, .022,
      Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
box("ElectricBox", (-.98, -.385, .155), (-.62, -.27, .515), GREEN, .006)
box("ElectricDoor", (-.970, -.393, .165), (-.630, -.384, .505), GREEN, .004)
turn("Switch", [(0, 0), (.022, 0), (.022, .012), (.016, .016), (.016, .030), (0, .032)], (-.80, -.393, .40), KNOB, "-Y", 40)
# nameplate, in English this time
def lettering(body, size, loc, m):
    c = bpy.data.curves.new("txt", "FONT")
    c.body, c.size, c.extrude, c.align_x, c.align_y = body, size, .0004, "CENTER", "CENTER"
    t = O.new("Lettering", c)
    S.collection.objects.link(t)
    t.matrix_world = T(loc) @ m
    c.materials.append(INK)
box("Nameplate", (-.860, -.2445, 1.02), (-.670, -.236, 1.116), BRASS, .001, None)
lettering("ENGINE LATHE", .021, (-.765, -.2448, 1.088), R(D(90), 4, "X"))
lettering("No. 274", .017, (-.765, -.2448, 1.062), R(D(90), 4, "X"))
lettering("1938", .017, (-.765, -.2448, 1.038), R(D(90), 4, "X"))

# straight lead screw with a real thread
def helix(name, x0, x1, r, pitch, depth, mat, loc, n=20):
    bm, S6 = bmesh.new(), 6
    K = int((x1 - x0) / pitch * S6) + S6
    lift = [0, 0, 0, 1, 1, 1]
    g = [[bm.verts.new((min(max(x0 + (k / S6 + i / n - 1) * pitch, x0), x1), (r - depth * lift[k % S6]) * math.cos(6.2831853 * i / n), (r - depth * lift[k % S6]) * math.sin(6.2831853 * i / n)))
          for i in range(n)] for k in range(K)]
    for k in range(K - 1):
        for i in range(n):
            a, b = (g[k][i], g[k + 1][i])
            if i < n - 1:
                c, d = g[k + 1][i + 1], g[k][i + 1]
            elif k + 1 + S6 < K:
                c, d = g[k + 1 + S6][0], g[k + S6][0]
            else:
                continue
            bm.faces.new((a, b, c, d))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    o = O.new(name, me)
    S.collection.objects.link(o)
    o.location = loc
    me.materials.append(mat)
helix("LeadScrew", -.50, 1.13, .0155, .010, .003, GROUND, (0, -.262, .738))
rod("LeadScrewCore", (-.54, -.262, .738), (1.20, -.262, .738), .0118, STEEL)


# ------------------------------------------------------------------ carriage: everything here rides on an empty
def empty(name, loc, parent=None):
    e = O.new(name, None)
    S.collection.objects.link(e)
    e.location = loc
    if parent:
        e.parent = parent
    return e


def ride(o, parent):
    """Child keeps its place in the world."""
    bpy.context.view_layer.update()
    w = o.matrix_world.copy()
    o.parent = parent
    o.matrix_parent_inverse = Matrix.Identity(4)
    bpy.context.view_layer.update()
    o.matrix_basis = parent.matrix_world.inverted() @ w


CAR = empty("Rig_Carriage", (.16, 0, 0))
SLIDE = empty("Rig_CrossSlide", (0, 0, 0), CAR)
before = set(O)
# carriage handwheel on the bare shaft
wx, wy, wz = .055, -.405, .765
turn("Handwheel", [(.078 + .0095 * math.cos(a), .0085 * math.sin(a)) for a in (6.2831853 * i / 16 for i in range(16))], (wx, wy, wz), GROUND, "-Y", 72, closed=True)
turn("HandwheelHub", [(0, -.022), (.018, -.022), (.022, -.008), (.020, .010), (.012, .016), (0, .016)], (wx, wy, wz), STEEL, "-Y", 40)
for i in range(4):
    a = D(20 + 90 * i)
    rod("Spoke", (wx + .015 * math.cos(a), wy, wz + .015 * math.sin(a)), (wx + .075 * math.cos(a), wy, wz + .075 * math.sin(a)), .0055, STEEL)
a = D(65)
turn("HandwheelGrip", [(0, 0), (.006, 0), (.006, .010), (.011, .015), (.013, .038), (.009, .062), (0, .066)], (wx + .078 * math.cos(a), wy - .004, wz + .078 * math.sin(a)), KNOB, "-Y", 32)
bpy.context.view_layer.update()
for o in [o for o in O if o not in before] + [O["Lathe_Carriage"]]:
    ride(o, CAR)
for o in (O["CrossSlide"], O["Lathe_CrossSlideCrank"]):
    ride(o, SLIDE)

# compound slide and four-way tool post. Local frame of Rig_Post: origin on the post's axis at spindle height.
POSTC = Vector((.16, -.06, 0))             # where the post stands when the rig is at rest
before = set(O)
P0 = (POSTC.x, POSTC.y, 0)
turn("Swivel", [(0, .951), (.080, .951), (.080, .966), (.076, .970), (0, .970)], P0, GROUND, n=96, bevel=.0006)
for i in range(37):                         # degree marks
    a = D(-180 + i * 5)
    rod("Tick", Vector(P0) + Vector((.0803 * math.cos(a), .0803 * math.sin(a), .955)), Vector(P0) + Vector((.0803 * math.cos(a), .0803 * math.sin(a), .9635 if i % 2 else .960)), .0004, INK, 6)
m = T(P0) @ R(D(29), 4, "Z")
prism("TopSlide", [(-.038, .970), (-.048, .981), (-.055, .981), (-.055, 1.008), (.055, 1.008), (.055, .981), (.048, .981), (.038, .970)], -.165, .075, MSLIDE, .0012,
      m @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
box("TopSlideEnd", (-.045, -.181, .966), (.045, -.165, 1.010), STEEL, .002, m)
bpy.context.view_layer.update()
e = lambda *v: m @ Vector(v)
rod("TopDial", e(0, -.181, .989), e(0, -.203, .989), .021, GROUND, 64)
rod("TopShaft", e(0, -.2, .989), e(0, -.228, .989), .007, STEEL)
rod("TopCrank", e(-.040, -.224, .969), e(.050, -.224, 1.014), .0062, STEEL)
turn("TopBall", [(0, -.013), (.0092, -.0092), (.013, 0), (.0092, .0092), (0, .013)], e(-.042, -.224, .968), STEEL, n=40)
rod("TopGrip", e(.050, -.224, 1.014), e(.050, -.272, 1.014), .0085, KNOB, 28)
for o in [o for o in O if o not in before]:
    ride(o, SLIDE)

PR = empty("Rig_Post", (0, 0, 0), SLIDE)
bpy.context.view_layer.update()
PR.matrix_basis = SLIDE.matrix_world.inverted() @ T((POSTC.x, POSTC.y, AX))
h = .050
box("PostBase", (-h, -h, -.0418), (h, h, -.0205), POST, .0016, parent=PR)
box("PostCore", (-.033, -.033, -.0206), (.033, .033, .0066), POST, .0008, parent=PR)
box("PostTop", (-h, -h, .0065), (h, h, .0200), POST, .0016, parent=PR)
turn("PostHub", [(0, .0200), (.021, .0200), (.021, .0235), (.016, .026), (.016, .036), (.013, .040), (0, .040)], (0, 0, 0), HUB, n=64, parent=PR)
rod("PostLever", (-.002, -.008, .031), (-.024, -.082, .046), .0055, STEEL, parent=PR)
turn("PostKnob", [(0, -.014), (.009, -.012), (.014, -.003), (.014, .004), (.009, .013), (0, .015)], (-.0255, -.086, .047), KNOB, n=40, parent=PR)
for i in range(4):
    for s in (-.030, .0, .030):
        v = R(D(90 * i), 4, "Z") @ Vector((-.0425, s, 0))
        turn("PostScrew", [(0, .0200), (.0055, .0200), (.0055, .0245), (0, .0245)], (v.x, v.y, 0), BLACK, n=24, parent=PR)
        box("PostScrewSq", (v.x - .0036, v.y - .0036, .024), (v.x + .0036, v.y + .0036, .0305), BLACK, .0005, parent=PR)


def holder(name, m, insert, cx, cy):
    """Tool shank along +Y with its cutting tip at the local origin, top of the insert at z = 0."""
    x0, x1 = .0018, .0218
    # shank, set down under the insert at the nose
    prism(name + "Shank", [(-.160, -.0203), (-.0035, -.0203), (-.0012, -.0052), (-.0200, -.0052), (-.0205, .0045), (-.0300, .0062), (-.160, .0062)], x0, x1, BLACK, .0006,
          m @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), PR)
    prism(name + "Insert", insert, -.0052, 0, CARBIDE, .00025, m, PR)
    turn(name + "Screw", [(0, .0004), (.0015, .0004), (.0017, .0011), (.0029, .0009), (.0032, 0)], m @ Vector((cx, cy, 0)), BLACK, n=32, parent=PR)
    prism(name + "Clamp", [(cx - .0040, -.030), (cx + .0050, -.030), (cx + .0045, -.0150), (cx - .0035, -.0150)], .0050, .0092, BLACK, .0008, m, PR)
    turn(name + "ClampScrew", [(0, .0085), (.0022, .0085), (.0022, .0118), (.0040, .0118), (.0042, .0092)][::-1], m @ Vector((cx + .0005, -.0245, 0)), STEEL, n=32, parent=PR)


def nose(a0, a1, r, tip, n=5):
    return [(tip[0] + r * math.cos(D(a0 + (a1 - a0) * i / n)), tip[1] + r * math.sin(D(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


L, rn = .0125, .0007
A, B = Vector((.0872, -.9962)), Vector((.9962, -.0872))     # the two edges leaving the tip of an 80 degree insert
c = (rn, -rn)
rh = nose(185, 85, rn, c) + [tuple(Vector(c) + B * L + Vector((0, rn)) * .99), tuple(Vector(c) + (A + B) * L + Vector((rn, 0)) * .5), tuple(Vector(c) + A * L - Vector((rn, 0)) * .99)]
OFF = Vector((-.0548, .112, 0))             # tip of the working tool, seen from the post axis
holder("Turning", T(OFF), rh, .0076, -.0076)
# threading insert: a 60 degree point centred on the tip
w = .0055
th = [(-.0002, 0), (.0002, 0), (.0002 + w * .577, -w), (.0085, -w - .001), (.0085, -.0165), (-.0005, -.0165), (-.0005 - .0012, -w - .001), (-.0002 - w * .577, -w)][::-1]
holder("Threading", R(D(-90), 4, "Z") @ T(OFF), th, .0040, -.0112)

# ------------------------------------------------------------------ spindle, chuck
SP = empty("Rig_Spindle", (0, 0, AX))
cx = -.358
turn("ChuckPlate", [(.03, -.045), (.092, -.045), (.092, -.028), (.03, -.028)], (cx, 0, 0), STEEL, "X", 96, .0008, True, SP)
body = turn("ChuckBody", [(.028, -.030), (.1235, -.030), (.125, -.0285), (.125, .043), (.121, .047), (.060, .047), (.058, .0455), (.036, .0455), (.034, .047), (.028, .047)], (0, 0, 0), CHUCK, "X", 144, 0, True)
for k in range(3):
    m = R(D(120 * k + 90), 4, "X")
    c = box("c", (.018, -.0125, .020), (.060, .0125, .14), VOID, 0)
    c.data.transform(m)
    cut(body, c)
    c = box("c", (.018, -.0165, .020), (.031, .0165, .14), VOID, 0)
    c.data.transform(m)
    cut(body, c)
    m2 = R(D(120 * k + 150), 4, "X")
    c = turn("c", [(0, .112), (.0095, .112), (.0095, .14), (0, .14)], (.004, 0, 0), VOID, n=40)
    c.data.transform(m2)
    cut(body, c)
    box("Key", (-.0010, -.0050, .108), (.0090, .0050, .1125), VOID, 0, T((cx, 0, 0)) @ m2, SP)
    # stepped jaw, gripping at the bar's radius
    J = [(.022, .0252), (.098, .0252), (.098, .043), (.080, .043), (.080, .062), (.063, .062), (.063, .112), (.022, .112)]
    j = prism("Jaw", J, -.0118, .0118, JAW, .0010, None, SP)
    j.data.transform(T((cx, 0, 0)) @ m @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
    for z in (.072, .094):
        caphead((0, 0, 0), .0058, "X", parent=SP)
        for o in [o for o in O if o.name.startswith(("CapScrew", "Socket")) and o.parent == SP and not o.get("ok")]:
            o.data.transform(T((cx, 0, 0)) @ m @ T((.0625, 0, z)))
            o["ok"] = 1
body.data.transform(T((cx, 0, 0)))
body.parent = SP
for i in range(3):
    m = R(D(120 * i + 30), 4, "X")
    caphead((0, 0, 0), .0065, "X", parent=SP)
    for o in [o for o in O if o.name.startswith(("CapScrew", "Socket")) and o.parent == SP and not o.get("ok")]:
        o.data.transform(T((cx, 0, 0)) @ m @ T((.0405, 0, .078)))
        o["ok"] = 1

# studio floor, only there to catch a little light
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=12)
g = G("M_Floor")
g.done(Base_Color=(.012, .013, .015), Roughness=.42)
finish("Floor", bm, g.m)
bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
print("SAVED", OUT, len(O))
