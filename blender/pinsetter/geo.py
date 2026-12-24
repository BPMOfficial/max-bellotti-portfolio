"""Small mesh kit: every part is collected into one bmesh per node."""
import bpy, bmesh, math
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

MATS = {   # base colour (linear), metallic, roughness
    'steel':  ((.37, .385, .40), .90, .33),
    'cast':   ((.200, .210, .225), .60, .48),
    'dark':   ((.048, .052, .060), .40, .40),
    'chrome': ((.78, .80, .82), 1.0, .16),
    'amber':  ((.95, .33, .010), .10, .34),
    'maple':  ((.62, .37, .175), .0, .22),
    'ply':    ((.40, .25, .12), .0, .60),
    'rubber': ((.028, .028, .030), .0, .75),
    'carpet': ((.105, .11, .12), .0, .92),
    'cleat':  ((.24, .25, .27), .0, .8),
    'gutter': ((.095, .102, .115), .15, .36),
    'kick':   ((.115, .123, .140), .10, .50),
    'board':  ((.50, .51, .52), .0, .38),
    'pin':    ((.86, .84, .79), .0, .22),
    'red':    ((.62, .012, .02), .0, .28),
    'ball':   ((.015, .055, .23), .1, .07),
    'hole':   ((.004, .004, .006), .0, .8),
}


def material(n):
    m = bpy.data.materials.get(n)
    if not m:
        c, me, ro = MATS[n]
        m = bpy.data.materials.new(n)
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*c, 1)
        b.inputs['Metallic'].default_value = me
        b.inputs['Roughness'].default_value = ro
        m.use_backface_culling = True
    return m


def frame_of(d):
    """rotation that takes +Z onto direction d"""
    return Vector((0, 0, 1)).rotation_difference(Vector(d).normalized()).to_matrix().to_4x4()


class Geo:
    def __init__(self, name):
        self.name, self.bm, self.mats = name, bmesh.new(), []
        self.tint = self.bm.loops.layers.float_color.new("Color")
        self.M = Matrix()

    def _mat(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def add(self, verts, faces, mat, M=None, smooth=False, tint=1.0):
        M = self.M @ (M or Matrix())
        used = {k for f in faces for k in f}         # skip vertices no face needs
        vs = [self.bm.verts.new(M @ Vector(v)) if k in used else None for k, v in enumerate(verts)]
        i = self._mat(mat)
        out = []
        for f in faces:
            try:
                fc = self.bm.faces.new([vs[k] for k in f])
            except ValueError:
                continue
            fc.material_index = i
            fc.smooth = smooth
            for l in fc.loops:
                l[self.tint] = (tint, tint, tint, 1)
            out.append(fc)
        return out

    def box(self, c, s, mat, bev=.004, R=None, tint=1.0, div=None):
        """bevelled box, centre c, size s; div = target cell size for shading"""
        h = [x / 2 for x in s]
        b = min(bev, min(h) * .8)
        M = Matrix.Translation(c) @ (R or Matrix())
        if b <= 0:
            return self._grid_box(h, mat, M, tint, div)
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1)
        for v in tmp.verts:
            v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
        if div:
            for ax in range(3):
                n = int(s[ax] / div)
                for k in range(1, n):
                    co = [0, 0, 0]; no = [0, 0, 0]
                    co[ax] = -h[ax] + s[ax] * k / n; no[ax] = 1
                    bmesh.ops.bisect_plane(tmp, geom=tmp.verts[:] + tmp.edges[:] + tmp.faces[:], plane_co=co, plane_no=no)
        ed = [e for e in tmp.edges if len(e.link_faces) == 2 and e.link_faces[0].normal.dot(e.link_faces[1].normal) < .5]
        bmesh.ops.bevel(tmp, geom=ed, offset=b, segments=1, affect='EDGES')
        self._merge(tmp, mat, M, tint)

    def _grid_box(self, h, mat, M, tint, div):
        v = [(x * h[0], y * h[1], z * h[2]) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        self.add(v, f, mat, M, tint=tint)

    def _merge(self, tmp, mat, M, tint=1.0, smooth=None):
        tmp.verts.index_update()
        vs = [v.co.copy() for v in tmp.verts]
        fs = [[v.index for v in f.verts] for f in tmp.faces]
        self.add(vs, fs, mat, M, tint=tint, smooth=bool(smooth))
        tmp.free()

    def lathe(self, prof, mat, M=None, seg=20, smooth=True, mats=None, cap=True, sharp=True):
        """prof: [(z, r)] turned about Z. mats: material per band."""
        vs, rings = [], []
        for z, r in prof:
            if r < 1e-6:
                rings.append([len(vs)]); vs.append((0, 0, z))
            else:
                rings.append(list(range(len(vs), len(vs) + seg)))
                vs += [(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z) for i in range(seg)]
        by = {}
        for k, (a, b) in enumerate(zip(rings, rings[1:])):
            m = mats[k] if mats else mat
            L = by.setdefault(m, [])
            for i in range(seg):
                j = (i + 1) % seg
                if len(a) == 1 and len(b) == 1:
                    continue
                if len(a) == 1:
                    L.append((a[0], b[j], b[i]))
                elif len(b) == 1:
                    L.append((a[i], a[j], b[0]))
                else:
                    L.append((a[i], a[j], b[j], b[i]))
        if cap:
            for r, fl in ((rings[0], True), (rings[-1], False)):
                if len(r) > 1:
                    by.setdefault(mat, []).append(tuple(reversed(r)) if fl else tuple(r))
        # one shared vertex set per material keeps the normals smooth within a band
        for m, fs in by.items():
            for fc in self.add(vs, fs, m, M, smooth=smooth):
                if len(fc.verts) == seg:
                    fc.smooth = False

    def cyl(self, p0, p1, r, mat, seg=14, bev=.002, r1=None):
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        L = d.length
        r1 = r1 or r
        b = min(bev, L * .3, r * .5)
        prof = [(0, r - b), (b, r), (L - b, r1), (L, r1 - b)] if b > 0 else [(0, r), (L, r1)]
        self.lathe(prof, mat, Matrix.Translation(p0) @ frame_of(d), seg)

    def ring(self, c, axis, r0, r1, w, mat, seg=32, b=.002):
        """tube with bore r0, outside r1, width w centred on c"""
        h = w / 2
        prof = [(-h, r0), (-h, r1 - b), (-h + b, r1), (h - b, r1), (h, r1 - b), (h, r0), (-h, r0)]
        self.lathe(prof, mat, Matrix.Translation(c) @ frame_of(axis), seg, cap=False)

    def tube(self, pts, r, mat, seg=8, closed=False):
        pts = [Vector(p) for p in pts]
        n = len(pts)
        vs = []
        ref = None
        for i, p in enumerate(pts):
            a = pts[i - 1] if i or closed else p
            b = pts[(i + 1) % n] if i < n - 1 or closed else p
            t = (b - a).normalized()
            if ref is None:
                ref = t.orthogonal().normalized()
            ref = (ref - t * ref.dot(t)).normalized()
            s = t.cross(ref)
            vs += [p + (ref * math.cos(2 * math.pi * k / seg) + s * math.sin(2 * math.pi * k / seg)) * r for k in range(seg)]
        fs = []
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            fs += [(i * seg + k, i * seg + (k + 1) % seg, j * seg + (k + 1) % seg, j * seg + k) for k in range(seg)]
        self.add(vs, fs, mat, smooth=True)
        if not closed:
            self.add(vs[:seg], [tuple(reversed(range(seg)))], mat)
            self.add(vs[-seg:], [tuple(range(seg))], mat)

    def plate(self, outer, holes, z0, z1, mat, M=None, bev=0.0, edge=None):
        """extruded polygon with holes; edge = material of the cut edge"""
        def area(p):
            return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))
        outer = outer if area(outer) > 0 else outer[::-1]
        holes = [h if area(h) < 0 else h[::-1] for h in holes]
        loops = [outer] + holes

        def inset(p, b):
            r = []
            for i in range(len(p)):
                a, c, d = Vector(p[i - 1]), Vector(p[i]), Vector(p[(i + 1) % len(p)])
                e1, e2 = (c - a).normalized(), (d - c).normalized()
                n = Vector((-e1.y, e1.x)) + Vector((-e2.y, e2.x))
                n = n / max(.3, n.length_squared / 2) if n.length > 1e-6 else Vector((-e1.y, e1.x))
                r.append(tuple(c + n * b))
            return r
        ins = [inset(l, bev) for l in loops] if bev else loops
        flat = [p for l in ins for p in l]
        tri = tessellate_polygon([[Vector((*p, 0)) for p in l] for l in ins])
        up = []
        for t in tri:
            a, b, c = (flat[k] for k in t)
            s = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if abs(s) > 1e-10:
                up.append(t if s > 0 else t[::-1])
        self.add([(*p, z1) for p in flat], up, mat, M)
        self.add([(*p, z0) for p in flat], [t[::-1] for t in up], mat, M)
        for l, q in zip(loops, ins):
            n = len(l)
            rows = [[(*p, z0) for p in q], [(*p, z0 + bev) for p in l], [(*p, z1 - bev) for p in l], [(*p, z1) for p in q]] if bev \
                else [[(*p, z0) for p in l], [(*p, z1) for p in l]]
            vs = [p for r in rows for p in r]
            fs = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i)
                  for k in range(len(rows) - 1) for i in range(n)]
            self.add(vs, fs, edge or mat, M, smooth=n > 12)

    def bolt(self, p, d, mat='steel', r=.009, h=.007):
        d = Vector(d).normalized()
        p = Vector(p)
        self.cyl(p, p + d * .002, r * 1.45, mat, 10, 0)
        self.cyl(p + d * .002, p + d * (.002 + h), r, mat, 6, .0015)

    def spring(self, p0, p1, r, mat, turns=9, wire=.0025):
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        F = frame_of(d)
        n = turns * 8
        self.tube([p0 + d * (i / n) + F @ Vector((r * math.cos(i * math.pi / 4), r * math.sin(i * math.pi / 4), 0)) for i in range(n + 1)], wire, mat, 4)

    def belt(self, c0, r0, c1, r1, x, w, mat, th=.006):
        """flat belt round two pulleys in a YZ plane at x"""
        (y0, z0), (y1, z1) = c0, c1
        d = math.hypot(y1 - y0, z1 - z0)
        a = math.atan2(z1 - z0, y1 - y0)
        g = math.acos((r0 - r1) / d)

        def path(e):
            p = []
            for k in range(13):
                t = a + g + (2 * math.pi - 2 * g) * k / 12
                p.append((y0 + (r0 + e) * math.cos(t), z0 + (r0 + e) * math.sin(t)))
            for k in range(13):
                t = a - g + 2 * g * k / 12
                p.append((y1 + (r1 + e) * math.cos(t), z1 + (r1 + e) * math.sin(t)))
            return p
        M = Matrix(((0, 0, 1, x - w / 2), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        self.plate(path(th), [path(0)], 0, w, mat, M)

    def pulley(self, c, r, w, mat='cast', holes=5, hub=.02, seg=28):
        """spoked sheave turning about X, centred at c"""
        x, y, z = c
        M = Matrix(((0, 0, 1, x), (1, 0, 0, y), (0, 1, 0, z), (0, 0, 0, 1)))
        cir = lambda R_, a=0, b=0, n=seg: [(a + R_ * math.cos(2 * math.pi * k / n), b + R_ * math.sin(2 * math.pi * k / n)) for k in range(n)]
        hs = []
        if holes:
            q = (hub + r * .84) / 2
            hr = min((r * .84 - hub) * .40, q * math.sin(math.pi / holes) * .8)
            hs = [cir(hr, q * math.cos(2 * math.pi * k / holes), q * math.sin(2 * math.pi * k / holes), 12) for k in range(holes)]
        self.plate(cir(r * .9), hs, -w * .22, w * .22, mat, M)
        self.ring(c, (1, 0, 0), r * .86, r, w, mat, seg)
        self.cyl((x - w * .6, y, z), (x + w * .6, y, z), hub, 'steel', 12)

    def obj(self, name=None, parent=None, loc=(0, 0, 0)):
        bmesh.ops.triangulate(self.bm, faces=[f for f in self.bm.faces if len(f.verts) > 4])
        m = bpy.data.meshes.new(name or self.name)
        self.bm.to_mesh(m)
        self.bm.free()
        for n in self.mats:
            m.materials.append(material(n))
        m.color_attributes.active_color_index = 0
        m.color_attributes.render_color_index = 0
        o = bpy.data.objects.new(name or self.name, m)
        bpy.context.scene.collection.objects.link(o)
        o.parent = parent
        o.location = loc
        return o


def empty(name, parent=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    o.location = loc
    return o


def circle(x, y, r, n=32):
    return [(x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def hull_offset(pts, r, n=8):
    """outline of the convex hull of pts grown by r, with round corners"""
    pts = sorted(set(pts))

    def half(p):
        h = []
        for q in p:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= 1e-9:
                h.pop()
            h.append(q)
        return h[:-1]
    H = half(pts) + half(pts[::-1])
    out = []
    for i, p in enumerate(H):
        a, b = H[i - 1], H[(i + 1) % len(H)]
        t0 = math.atan2(p[1] - a[1], p[0] - a[0]) - math.pi / 2
        t1 = math.atan2(b[1] - p[1], b[0] - p[0]) - math.pi / 2
        while t1 < t0:
            t1 += 2 * math.pi
        for k in range(n + 1):
            t = t0 + (t1 - t0) * k / n
            out.append((p[0] + r * math.cos(t), p[1] + r * math.sin(t)))
    return out
