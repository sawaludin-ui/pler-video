# Kori (KR-01) v2 — vinyl chibi figure, built part by part in Blender.
#   exec(open(r"D:\PLER\video\kori\blender\kori_v2.py", encoding="utf-8").read())   -> full build
#   KORI_PART = "hair"; exec(...)                                                     -> rebuild one part
# Parts: hair, headset, face, body, lolli, studio.   Blender axes: Z up, character faces -Y.
import bpy, math, random
import numpy as np
from mathutils import Vector, Matrix

TEX_DIR = r"D:\PLER\video\kori\blender"
SKIN_HEX = "#F3D7C6"
HEAD_C = Vector((0, 0, 1.49))          # head centre (head space, before HEAD_SCALE)
HS = Vector((1.01, 1.0, 1.1))           # head sphere scale; skull radius .5
HEAD_SCALE = .86
PIVOT = Vector((0, 0, .95))
LIFT, Z0, SZ, SX, SY = .1, .398, 1.3, 1.18, 1.1      # upper body: taller + wider, head rides on top
HM = Matrix.Translation((0, 0, LIFT)) @ Matrix.Translation(PIVOT) @ Matrix.Scale(HEAD_SCALE, 4) @ Matrix.Translation(-PIVOT)
def zt(p): return Vector((p[0] * SX, p[1] * SY, Z0 + (p[2] - .45) * SZ))
EYE_X, EYE_Z = .215, -.12               # lid line centre, in skull units (radius .5)

# ================================================================ helpers
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (1.0,)
def raw(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
def sock(node, ident):
    return next((s for s in node.inputs if s.identifier == ident), None)

def make_mat(name, hexcol, rough=.4, coat=0., coat_rough=.1, sss=0., trans=0.):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    sock(b, 'Base Color').default_value = srgb(hexcol)
    sock(b, 'Roughness').default_value = rough
    for ident, val in (('Coat Weight', coat), ('Coat Roughness', coat_rough), ('Subsurface Weight', sss), ('Transmission Weight', trans)):
        if sock(b, ident): sock(b, ident).default_value = val
    if sss and sock(b, 'Subsurface Radius'):
        sock(b, 'Subsurface Radius').default_value = (0.9, 0.35, 0.2)
        if sock(b, 'Subsurface Scale'): sock(b, 'Subsurface Scale').default_value = 0.04
    m.diffuse_color = srgb(hexcol)
    return m

COLL = None; M = {}
def ctx():
    global COLL, M
    COLL = bpy.data.collections.get("Kori") or bpy.data.collections.new("Kori")
    if COLL.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(COLL)
    M = dict(
        skin=make_mat("K_Skin", SKIN_HEX, rough=.42, coat=.25, coat_rough=.3, sss=.2),
        hair=make_mat("K_Hair", "#C9C4B6", rough=.42, coat=.2, coat_rough=.25),
        phone=make_mat("K_Headphone", "#F2F2F0", rough=.22, coat=.7, coat_rough=.08),
        pad=make_mat("K_Cushion", "#77797F", rough=.65),
        padDark=make_mat("K_CushionDark", "#3C3E44", rough=.7),
        teal=make_mat("K_Teal", "#2AB7A9", rough=.2, coat=1.),
        hood=make_mat("K_Hoodie", "#C4C7CC", rough=.7),
        jacket=make_mat("K_Jacket", "#141518", rough=.28, coat=.6, coat_rough=.15),
        pants=make_mat("K_Pants", "#1D2538", rough=.55, coat=.15),
        shoe=make_mat("K_Shoe", "#F5F5F4", rough=.3, coat=.5),
        sole=make_mat("K_Sole", "#D9DBDE", rough=.5),
        white=make_mat("K_White", "#FAFAFA", rough=.3, coat=.4),
        candy=make_mat("K_Candy", "#E86FA2", rough=.12, coat=1., trans=.25),
        floor=make_mat("K_Floor", "#0E0E10", rough=.75),
    )

def link(ob):
    for c in ob.users_collection: c.objects.unlink(ob)
    COLL.objects.link(ob); return ob
def mesh_obj(name, verts, faces, mat=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    ob = bpy.data.objects.new(name, me); COLL.objects.link(ob)
    if mat: me.materials.append(mat)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return ob
def subsurf(ob, lvl=2):
    m = ob.modifiers.new("Subdiv", 'SUBSURF'); m.levels = lvl; m.render_levels = lvl; return m
def headify(ob):
    ob.matrix_world = HM @ ob.matrix_world; ob["kori_part"] = ob.get("kori_part", ""); return ob
def tag(ob, part): ob["kori_part"] = part; return ob
def lathe(name, prof, mat, segs=48, a0=0.0, a1=2*math.pi, sy=1.0, closed=True):
    n = segs if closed else segs + 1; verts, faces = [], []
    for i in range(n):
        a = a0 + (a1 - a0) * i / segs
        for r, z in prof: verts.append((r * math.sin(a), -r * math.cos(a) * sy, z))
    P = len(prof)
    for i in range(segs):
        i2 = (i + 1) % n
        for j in range(P - 1): faces.append((i * P + j, i2 * P + j, i2 * P + j + 1, i * P + j + 1))
    return mesh_obj(name, verts, faces, mat)
def capsule_prof(r1, r2, length, n=8):
    p = []
    for i in range(n + 1):
        a = -math.pi / 2 + i / n * math.pi / 2; p.append((max(r2 * math.cos(a), 1e-4), r2 * math.sin(a)))
    for i in range(n + 1):
        a = i / n * math.pi / 2; p.append((max(r1 * math.cos(a), 1e-4), length + r1 * math.sin(a)))
    return p
def capsule_between(name, p0, p1, r0, r1, mat):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0
    ob = lathe(name, capsule_prof(r1, r0, d.length), mat, segs=24)
    ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    ob.location = p0; subsurf(ob, 1); return ob
def uv_sphere(name, loc, scale, mat, seg=32, ring=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=1, location=tuple(loc))
    ob = link(bpy.context.active_object); ob.name = name; ob.scale = scale
    ob.data.materials.append(mat); bpy.ops.object.shade_smooth(); return ob
def tube_curve(name, pts, r, mat, caps=True):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = r; cu.bevel_resolution = 4; cu.use_fill_caps = caps
    sp = cu.splines.new('NURBS'); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (q[0], q[1], q[2], 1)
    sp.use_endpoint_u = True; sp.order_u = min(4, len(pts))
    ob = bpy.data.objects.new(name, cu); COLL.objects.link(ob); cu.materials.append(mat); return ob
def smooth01(a, b, x):
    t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def catmull(pts, n):
    P = [pts[0]] + pts + [pts[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n; t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(pts[-1]); return out
def sweep(pts, wfn, hfn, center, rad=14, sub=8):
    """Elliptic tube along pts; width axis tangent to the surface around `center`."""
    C = catmull(pts, sub); S = len(C) - 1; verts, faces = [], []
    for i, c in enumerate(C):
        t = i / S; tan = (C[min(i + 1, S)] - C[max(i - 1, 0)]).normalized()
        n = c - center; n = (n - tan * n.dot(tan)).normalized(); b = tan.cross(n).normalized()
        w, h = wfn(t), hfn(t)
        for j in range(rad):
            a = j / rad * 2 * math.pi
            # lens profile: flatter underside, rounded ridge on top
            ss = math.sin(a); top = .8 * ss ** .8 + .2 * (1 - abs(math.cos(a)))
            verts.append(c + b * (math.cos(a) * w) + n * ((top if ss > 0 else ss * .45) * h))
    for i in range(S):
        for j in range(rad):
            a, b2 = i * rad + j, i * rad + (j + 1) % rad; faces.append((a, b2, b2 + rad, a + rad))
    s0 = len(verts); verts.append(C[0]); verts.append(C[-1])
    for j in range(rad):
        faces.append((s0, (j + 1) % rad, j)); faces.append((s0 + 1, S * rad + j, S * rad + (j + 1) % rad))
    return verts, faces
def delete_part(part):
    for ob in list(bpy.data.objects):
        if ob.get("kori_part") == part: bpy.data.objects.remove(ob, do_unlink=True)
    for blk in (bpy.data.meshes, bpy.data.curves):
        for d in list(blk):
            if d.users == 0: blk.remove(d)

# skull-space point: radius r (skull = .5), theta from top, phi=0 front (-Y), phi>0 toward +X
def hdir(th, ph): return Vector((math.sin(th) * math.sin(ph), -math.sin(th) * math.cos(ph), math.cos(th)))
def hpt(r, th, ph):
    d = hdir(th, ph) * r; return HEAD_C + Vector((d.x * HS.x, d.y * HS.y, d.z * HS.z))

# ================================================================ HAIR
# Each lock: tip phi, tip theta, half-width, bend (phi offset at mid), tip lift
FRONT_LOCKS = [(-.74, 1.68, .15, -.06), (-.5, 1.78, .155, -.05), (-.27, 1.74, .15, -.03),
               (-.04, 1.81, .155, .0), (.2, 1.75, .15, .03), (.43, 1.79, .155, .04),
               (.68, 1.69, .148, .06)]
SWEEP_LOCK = (-.1, 1.84, .16, -.55)        # the big diagonal lock crossing the forehead
def hair_r(th, ph, layer):
    side = min(1, max(0, (abs(ph) - .55) / .5)) * (1 - min(1, max(0, (abs(ph) - 2.3) / .5)))
    puff = .05 * side * math.exp(-((th - 1.45) / .45) ** 2)
    base = .5 * (1.055 + .035 * math.sin(min(th, 2.2) / 2.2 * math.pi) + .03 * math.exp(-((th - .35) / .45) ** 2) + puff) - (.03 if layer else 0)
    return base
def make_lock(V, F, ph_tip, th_tip, w, bend, layer=0, rnd=None):
    crown = hdir(.38, math.pi); tipd = hdir(th_tip, ph_tip)
    root = (crown * .78 + tipd * .22).normalized()
    rth = math.acos(max(-1, min(1, root.z))); rph = math.atan2(root.x, -root.y)
    pts = [] if layer else [hpt(hair_r(rth, rph, layer) + .002, rth, rph)]
    if abs(ph_tip) < 1.7 and not layer:
        pts.append(hpt(hair_r(.08, ph_tip, layer) + .004, .08, ph_tip + bend))
    nseg = 6
    for k in range(1, nseg + 1):
        t = k / nseg; th0 = .7 if layer else .3; th = th0 + (th_tip - th0) * t
        ph = ph_tip + bend * math.sin(math.pi * (1 - t) * .5) * (1 - t)
        r = hair_r(th, ph, layer)
        if t > .7: r += .022 * (t - .7) / .3 * (1 if abs(ph_tip) > .8 else .7)   # tips stand off the skin
        pts.append(hpt(r, th, ph))
    hb = .06 if not layer else .03
    wfn = lambda t: w * (.72 + .28 * smooth01(0, .3, t)) * (1 - .82 * min(1, max(0, (t - .74) / .26)) ** 1.3)
    hfn = lambda t: hb * (.5 + .5 * smooth01(0, .3, t)) * (1 - .35 * smooth01(.75, 1., t))
    v, f = sweep(pts, wfn, hfn, HEAD_C, rad=14, sub=7); o = len(V); V.extend(v); F.extend([tuple(i + o for i in q) for q in f])

def part_hair():
    delete_part("hair"); rnd = random.Random(11); V, F = [], []
    # inner shell so no skull shows between roots
    U, VV = 96, 28; cv, cf = [], []
    def cap_edge(ph):
        a = abs(ph); return 1.45 + (2.15 - 1.45) * smooth01(.75, 1.9, a)
    for j in range(VV + 1):
        for i in range(U + 1):
            ph = -math.pi + 2 * math.pi * i / U; th = j / VV * cap_edge(ph)
            dc = hdir(th, ph).angle(hdir(.38, math.pi))
            cv.append(hpt(.5 * (1.035 + .07 * math.exp(-(dc / .32) ** 2)), th, ph))
    for j in range(VV):
        for i in range(U):
            a = j * (U + 1) + i; b = a + U + 1; cf.append((a, b, b + 1, a + 1))
    capob = tag(mesh_obj("Kori_HairCap", cv, cf, M['hair']), "hair")
    import bmesh as _bm; bm = _bm.new(); bm.from_mesh(capob.data); _bm.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(capob.data); bm.free()
    sol = capob.modifiers.new("Thick", 'SOLIDIFY'); sol.thickness = .02; sol.offset = -1
    subsurf(capob, 1); headify(capob)
    # underlayer fills between the visible locks (shorter tips)
    for i in range(26):
        ph = -math.pi + 2 * math.pi * (i + .5) / 26
        a = abs(ph)
        th_tip = 1.38 if a < .8 else (1.9 if a < 1.8 else 2.24)
        make_lock(V, F, ph, th_tip - .06, .085, 0, layer=1)
    # front bangs
    for ph, th, w, bend in FRONT_LOCKS: make_lock(V, F, ph, th, w, bend)
    # sides: fall beside the cheeks, behind the ear cups
    for s in (-1, 1):
        for k, ph in enumerate((.86, 1.06, 1.27, 1.48, 1.7)):
            make_lock(V, F, ph * s, 2.0 + .06 * math.sin(k * 1.7), .11, .05 * s)
    # back: long locks to the nape, radiating from the crown
    for k in range(10):
        ph = 1.9 + (2 * math.pi - 3.8) * k / 9
        ph = ph if ph <= math.pi else ph - 2 * math.pi
        make_lock(V, F, ph, 2.33 + .05 * math.sin(k * 2.3), .12, 0)
    # the sweeping lock goes last so it sits on top
    ph, th, w, bend = SWEEP_LOCK; make_lock(V, F, ph, th, w, bend)
    ob = tag(mesh_obj("Kori_Hair", V, F, M['hair']), "hair")
    rm = ob.modifiers.new("Fuse", 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = .0032; rm.use_smooth_shade = True
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier="Fuse")
    sm = ob.modifiers.new("Soften", 'CORRECTIVE_SMOOTH'); sm.factor = .5; sm.iterations = 3; sm.smooth_type = 'LENGTH_WEIGHTED'
    headify(ob); return ob

# ================================================================ HEADSET
CUP_X, CUP_Y, CUP_Z = .665, .04, -.2
BAND_X = .59      # cup centre offsets from HEAD_C (head space)
def part_headset():
    delete_part("headset")
    zc = HEAD_C.z + CUP_Z; obs = []
    for s in (-1, 1):
        x = CUP_X * s
        # cup shell: rounded oval puck
        prof = [(.0001, -.065), (.15, -.065), (.185, -.055), (.2, -.03), (.203, 0), (.2, .03), (.185, .055), (.16, .066), (.0001, .066)]
        cup = lathe("Kori_Cup", prof, M['phone'], segs=64)
        cup.rotation_euler = (0, math.pi / 2 * s, 0); cup.location = (x, CUP_Y, zc); cup.scale = (1.12, 1, 1)   # taller than wide
        subsurf(cup, 1); obs.append(cup)
        # outer face plate (slightly raised disc with a soft rim)
        plate = lathe("Kori_CupPlate", [(.0001, 0), (.15, 0), (.162, .006), (.158, .014), (.0001, .016)], M['phone'], segs=64)
        plate.rotation_euler = (0, math.pi / 2 * s, 0); plate.location = (x + .064 * s, CUP_Y, zc); plate.scale = (1.12, 1, 1); subsurf(plate, 1); obs.append(plate)
        # cushion ring between cup and head
        bpy.ops.mesh.primitive_torus_add(major_radius=.148, minor_radius=.052, major_segments=64, minor_segments=20,
                                         location=(x - .085 * s, CUP_Y, zc), rotation=(0, math.pi / 2, 0))
        cu = link(bpy.context.active_object); cu.name = "Kori_Cushion"; cu.scale = (1, 1.12, 1); cu.data.materials.append(M['pad'])
        bpy.ops.object.shade_smooth(); obs.append(cu)
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=.12, depth=.02, location=(x - .1 * s, CUP_Y, zc), rotation=(0, math.pi / 2, 0))
        mesh_in = link(bpy.context.active_object); mesh_in.name = "Kori_CushionFabric"; mesh_in.scale = (1, 1.12, 1); mesh_in.data.materials.append(M['padDark']); obs.append(mesh_in)
        # teal dot on the outer plate, a little forward and up
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=(x + .052 * s, CUP_Y - .178, zc + .03))
        dot = link(bpy.context.active_object); dot.name = "Kori_TealDot"; dot.scale = (.02, .02, .02); dot.data.materials.append(M['teal']); bpy.ops.object.shade_smooth(); obs.append(dot)
        # slider block where the band enters the cup
        bpy.ops.mesh.primitive_cube_add(size=1, location=((CUP_X + BAND_X) / 2 * s, CUP_Y, zc + .235))
        sl = link(bpy.context.active_object); sl.name = "Kori_Slider"; sl.scale = (.1, .13, .1)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); sl.data.materials.append(M['phone'])
        bv = sl.modifiers.new("Bevel", 'BEVEL'); bv.width = .02; bv.segments = 5; bv.limit_method = 'NONE'; subsurf(sl, 1); bpy.ops.object.shade_smooth(); obs.append(sl)
    # band: flat strap, vertical at the sides, arching close over the hair
    top = .5 * HS.z * 1.1 + .012
    pts = []
    for k in range(31):
        a = math.pi * k / 30
        cx, sz = math.cos(a), math.sin(a)
        x = cx * BAND_X
        z = HEAD_C.z + .2 + (top - .2) * sz ** .9
        pts.append(Vector((x, CUP_Y, z)))
    low = [Vector((p.x, CUP_Y, zc + .29)) for p in (pts[0], pts[-1])]
    path = [low[0]] + pts + [low[1]]
    v, f = sweep(path, lambda t: .074, lambda t: .05, Vector((0, CUP_Y, HEAD_C.z - .1)), rad=16, sub=3)
    band = mesh_obj("Kori_Band", v, f, M['phone']); subsurf(band, 1); obs.append(band)
    inner = [Vector((p.x * .985, p.y, HEAD_C.z + (p.z - HEAD_C.z) * .985)) for p in pts[4:-4]]
    v, f = sweep(inner, lambda t: .045, lambda t: .014, Vector((0, CUP_Y, HEAD_C.z - .1)), rad=12, sub=3)
    pad = mesh_obj("Kori_BandPad", v, f, M['padDark']); obs.append(pad)
    for ob in obs: tag(ob, "headset"); headify(ob)

# ================================================================ FACE (head, print, nose, lids)
def face_texture(N=1024):
    xs = (np.arange(N) + .5) / N - .5
    X, Z = np.meshgrid(xs, xs); px = 1.0 / N
    rgba = np.zeros((N, N, 4), np.float32)
    def put(cov, col, a=1.0):
        c = raw(col); m = np.clip(cov, 0, 1)[..., None] * a
        rgba[..., :3] = rgba[..., :3] * (1 - m) + c * m; rgba[..., 3:] = np.maximum(rgba[..., 3:], m)
    inside = lambda sd: np.clip(.5 - sd / (1.5 * px), 0, 1)
    for side in (-1, 1):
        cx, lz = EYE_X * side, EYE_Z
        ex, ez = .12, .076                              # half-width, depth below the lid
        u = (X - cx) / ex
        lid = lz + .005 * (1 - u ** 2) - .01 * np.clip(u * side, 0, 1) ** 2   # shallow arc, dips at the outer corner
        eye = np.maximum(np.sqrt(u ** 2 + ((Z - lz) / ez) ** 2) - 1, (Z - lid) / ez)
        cov = inside(eye * ez)
        put(cov, "#FAF8F4")
        put(cov * np.clip(1 - (lid - Z) / .03, 0, 1) ** 2, "#C9C2BE", .6)      # lid shadow on the eyeball
        icx, icz = cx - .004 * side, lz - .032
        d = np.sqrt((X - icx) ** 2 + (Z - icz) ** 2)
        put(inside(d - .064) * cov, "#4A5C6E")
        put(inside(d - .057) * cov, "#7D93A8")
        put(inside(np.sqrt((X - icx) ** 2 + (Z - icz + .02) ** 2) - .03) * cov, "#A9BCCB", .55)
        put(inside(d - .027) * cov, "#1D252E")
        put(inside(d - .064) * cov * np.clip(1 - (lid - Z) / .025, 0, 1), "#2B3640", .5)   # shade under the lid
        put(inside(np.sqrt((X - icx - .02) ** 2 + (Z - icz - .012) ** 2) - .011) * cov, "#FFFFFF")
        put(inside(np.sqrt((X - icx + .016) ** 2 + (Z - icz + .024) ** 2) - .005) * cov, "#FFFFFF", .7)
        # heavy upper lid: thick near-straight line running past both corners
        lw = .0155 * (.45 + .55 * np.clip((u * side + 1.1) / 1.6, 0, 1))
        band = np.maximum(np.abs(Z - (lid + .003)) - lw, np.abs(X - cx - .012 * side) - (ex + .01))
        put(inside(band), "#231A17")
        # thin lower outline
        ring = np.abs(np.sqrt(u ** 2 + ((Z - lz) / ez) ** 2) - 1) * ez - .003
        ring = np.maximum(ring, (Z - (lz - .028)))
        put(inside(ring), "#6E4B45", .85)
        # faint under-eye warmth + cheek blush
        put(np.clip(1 - np.sqrt(((X - .27 * side) / .09) ** 2 + ((Z + .235) / .055) ** 2), 0, 1) ** 1.6, "#F0A39A", .3)
    # airbrushed shade on the forehead under the bangs
    fz = np.clip((Z - (EYE_Z + .03)) / .12, 0, 1) * np.clip(1 - (np.abs(X) - .3) / .15, 0, 1)
    put(fz ** 1.3, "#B8917F", .42)
    # pursed little mouth (lips) + nostril hint
    mz = -.315
    lips = np.sqrt((X / .03) ** 2 + ((Z - mz) / .02) ** 2) - 1
    put(inside(lips * .02), "#D9988F", .9)
    put(inside(np.maximum(np.abs(Z - mz) - .0025, np.abs(X) - .018)), "#8A4740")
    for s in (-1, 1):
        put(inside(np.sqrt(((X - .014 * s) / .006) ** 2 + ((Z + .238) / .004) ** 2) - 1) * .5, "#B98272", .45)
    skin = raw(SKIN_HEX); a = rgba[..., 3:]
    out = np.ones_like(rgba); out[..., :3] = rgba[..., :3] + skin * (1 - a)
    img = bpy.data.images.get("K_FacePrint") or bpy.data.images.new("K_FacePrint", N, N, alpha=False)
    if img.size[0] != N: img.scale(N, N)
    img.pixels.foreach_set(out.ravel())
    img.filepath_raw = TEX_DIR + "\\K_FacePrint.png"; img.file_format = 'PNG'; img.save(); img.pack()
    return img

def part_face():
    delete_part("face")
    img = face_texture()
    m = bpy.data.materials.get("K_SkinFace")
    if m: bpy.data.materials.remove(m)
    m = M['skin'].copy(); m.name = "K_SkinFace"
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img; tex.extension = 'EXTEND'; tex.interpolation = 'Cubic'
    nt.links.new(tex.outputs['Color'], sock(b, 'Base Color'))
    # head: sphere, fuller lower cheeks (baby face)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=64, radius=1, location=tuple(HEAD_C))
    head = link(bpy.context.active_object); head.name = "Kori_Head"; head.data.materials.append(m)
    me = head.data
    for v in me.vertices:
        z = v.co.z; w = smooth01(.15, -.55, z) * (1 - smooth01(-.75, -1.0, z))
        v.co.x *= 1 + .085 * w; v.co.y *= 1 + .04 * w * (1 if v.co.y < 0 else 0)
        if v.co.y < -.3:
            c = v.co
            k = 1.0
            for sx in (-1, 1):   # full baby cheeks
                k += .055 * math.exp(-((c.x - .5 * sx) / .3) ** 2 - ((c.z + .5) / .24) ** 2)
            k += .055 * math.exp(-(c.x / .055) ** 2 - ((c.z + .45) / .075) ** 2)   # button nose
            k += .012 * math.exp(-(c.x / .09) ** 2 - ((c.z + .64) / .05) ** 2)    # little pout
            v.co *= k
    uv = me.uv_layers.active.data
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            u = co.x * .5 + .5; vv = co.z * .5 + .5
            if co.y > -0.05: u = 0.002 if co.x < 0 else 0.998
            uv[li].uv = (u, vv)
    head.scale = HS * .5; bpy.ops.object.shade_smooth()
    obs = [head]
    # small button nose
    nz = -.222; ny = -math.sqrt(max(.25 - nz * nz, 0)) * HS.y
    if False: obs.append(uv_sphere("Kori_Nose", HEAD_C + Vector((0, ny - .006, nz)), (.028, .022, .024), M['skin']))
    # sculpted heavy upper eyelids (a soft skin shelf right above the printed lid line)
    for s in ():
        pts = []
        for k in range(9):
            u = -1.15 + 2.3 * k / 8
            x = EYE_X * s + u * .1 * s
            z = EYE_Z + .016 - .006 * max(u, 0) ** 2
            xs_, zs = x, z
            ysurf = -math.sqrt(max(.25 - (xs_ / 1.0) ** 2 - zs ** 2, 1e-4))
            pts.append(HEAD_C + Vector((x * HS.x * (1 + .0), ysurf * HS.y, z * HS.z)))
        v, f = sweep(pts, lambda t: .011 * (.3 + .7 * math.sin(math.pi * t)), lambda t: .006 * math.sin(math.pi * t) + .001, HEAD_C, rad=12, sub=4)
        obs.append(mesh_obj("Kori_Eyelid", v, f, M['skin']))
    for ob in obs: tag(ob, "face"); headify(ob)

# ================================================================ BODY
def part_body():
    delete_part("body"); before = set(bpy.data.objects)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=.08, depth=.16, location=(0, 0, .97))
    nk = link(bpy.context.active_object); nk.name = "Kori_Neck"; nk.data.materials.append(M['skin']); bpy.ops.object.shade_smooth()
    # slimmer, upright torso (hoodie) — the reference is a straight trapezoid, not a barrel
    torso = [(.0001, .44), (.228, .44), (.258, .47), (.262, .6), (.258, .72), (.245, .82), (.205, .9), (.13, .945), (.0001, .955)]
    t = lathe("Kori_Hoodie", torso, M['hood'], sy=.78); subsurf(t, 2)
    # kangaroo pocket seam
    hem = lathe("Kori_HoodieHem", [(.0001, .425), (.25, .425), (.268, .44), (.264, .478), (.0001, .478)], M['hood'], sy=.78); subsurf(hem, 1)
    # open jacket: longer than the hoodie, flares a little at the hem
    jprof = [(.25, .45), (.278, .48), (.285, .6), (.28, .72), (.268, .82), (.228, .9), (.155, .945)]
    j = lathe("Kori_Jacket", jprof, M['jacket'], segs=56, a0=.42, a1=2 * math.pi - .42, sy=.8, closed=False)
    so = j.modifiers.new("Thick", 'SOLIDIFY'); so.thickness = .016; so.offset = 1; subsurf(j, 2)
    # folded lapels along the opening: flat strips that widen toward the chest
    for s in (-1, 1):
        pts = []
        for r, z in [(.165, .935), (.215, .89), (.262, .8), (.285, .7), (.288, .62)]:
            a = .42 * s + .1 * s * (1 - (z - .6) / .35); pts.append(Vector((r * math.sin(a) * 1.04, -r * math.cos(a) * .8 - .02, z)))
        v, f = sweep(pts, lambda t: .03 * (1 - .55 * t) + .006, lambda t: .011, Vector((0, .05, .75)), rad=12, sub=6)
        lp = mesh_obj("Kori_Lapel", v, f, M['jacket']); subsurf(lp, 1)
    # hood: thick grey roll around the neck that drops into a V at the front
    path = [Vector((.045, -.215, .845)), Vector((.12, -.19, .915)), Vector((.2, -.07, .965)), Vector((.19, .1, .99)),
            Vector((0, .2, 1.01)), Vector((-.19, .1, .99)), Vector((-.2, -.07, .965)), Vector((-.12, -.19, .915)), Vector((-.045, -.215, .845))]
    v, f = sweep(path, lambda t: .062 - .022 * (abs(t - .5) * 2) ** 3, lambda t: .07 - .025 * (abs(t - .5) * 2) ** 3, Vector((0, 0, .9)), rad=18, sub=8)
    hr = mesh_obj("Kori_HoodRoll", v, f, M['hood']); subsurf(hr, 1)
    uv_sphere("Kori_HoodBack", (0, .225, .9), (.21, .055, .16), M["hood"])
    # drawstrings come out of the hood V
    for s in (-1, 1):
        tube_curve("Kori_String", [(.04 * s, -.222, .87), (.046 * s, -.238, .8), (.05 * s, -.236, .7)], .01, M['white'])
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=.013, depth=.04, location=(.05 * s, -.236, .675))
        ag = link(bpy.context.active_object); ag.name = "Kori_Aglet"; ag.data.materials.append(M['white'])
    # teal pin on the wearer's left lapel
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=.034, depth=.016, location=(.175, -.245, .745), rotation=(math.pi / 2 - .15, 0, .35))
    pin = link(bpy.context.active_object); pin.name = "Kori_Pin"; pin.data.materials.append(M['teal'])
    bv = pin.modifiers.new("Bevel", 'BEVEL'); bv.width = .006; bv.segments = 4; subsurf(pin, 1); bpy.ops.object.shade_smooth()
    A = Matrix.Translation((0, 0, Z0)) @ Matrix.Diagonal((SX, SY, SZ, 1)) @ Matrix.Translation((0, 0, -.45))
    for ob in set(bpy.data.objects) - before:
        if ob.name.startswith("Kori_Neck"): ob.location.z += LIFT + .02; continue
        if ob.name.startswith("Kori_Hood"):   # hood keeps its height, rests on the shoulders
            ob.matrix_world = Matrix.Translation((0, 0, LIFT + .005)) @ Matrix.Diagonal((SX, SY, 1, 1)) @ ob.matrix_world; continue
        ob.matrix_world = A @ ob.matrix_world
    # pants: straight, slightly loose
    hp = lathe("Kori_Hips", [(.0001, .3), (.262, .3), (.285, .36), (.29, .44), (.27, .5), (.0001, .5)], M['pants'], sy=.82); subsurf(hp, 1)
    for s in (-1, 1):
        capsule_between("Kori_Leg", (.13 * s, -.005, .15), (.13 * s, 0, .36), .115, .108, M['pants'])
        # sneaker: chunky rounded upper, thick sole, toe cap, laces, heel tab
        bpy.ops.mesh.primitive_cube_add(size=1, location=(.125 * s, -.045, .095))
        sh = link(bpy.context.active_object); sh.name = "Kori_Shoe"; sh.scale = (.22, .38, .14)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); sh.data.materials.append(M['shoe'])
        bv = sh.modifiers.new("Bevel", 'BEVEL'); bv.width = .06; bv.segments = 8; bv.limit_method = 'NONE'; subsurf(sh, 2); bpy.ops.object.shade_smooth()
        uv_sphere("Kori_ToeCap", (.13 * s, -.2, .072), (.106, .092, .066), M['shoe'])
        bpy.ops.mesh.primitive_cube_add(size=1, location=(.125 * s, -.055, .025))
        so2 = link(bpy.context.active_object); so2.name = "Kori_Sole"; so2.scale = (.235, .425, .05)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); so2.data.materials.append(M['sole'])
        bv = so2.modifiers.new("Bevel", 'BEVEL'); bv.width = .022; bv.segments = 5; bv.limit_method = 'NONE'; bpy.ops.object.shade_smooth()
        for k in range(3):
            y = -.15 + k * .035; z = .158 - k * .004
            tube_curve("Kori_Lace", [(.125 * s - .04, y, z), (.125 * s, y - .006, z + .006), (.125 * s + .04, y, z)], .007, M['shoe'])
        bpy.ops.mesh.primitive_cube_add(size=1, location=(.125 * s, .115, .15))
        hl = link(bpy.context.active_object); hl.name = "Kori_HeelTab"; hl.scale = (.06, .03, .07)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); hl.data.materials.append(M['shoe'])
        bv = hl.modifiers.new("Bevel", 'BEVEL'); bv.width = .012; bv.segments = 4; bv.limit_method = 'NONE'; bpy.ops.object.shade_smooth()
    arm(zt((.245, 0, .86)), zt((.29, -.02, .67)), zt((.3, -.03, .52)), relaxed=True)
    for ob in set(bpy.data.objects) - before: tag(ob, "body")

def arm(sh, el, hand, relaxed=False):
    capsule_between("Kori_UpperArm", sh, el, .078, .074, M['jacket'])
    capsule_between("Kori_Forearm", el, hand, .074, .07, M['jacket'])
    uv_sphere("Kori_Shoulder", sh, (.08, .08, .08), M['jacket'])
    uv_sphere("Kori_Elbow", el, (.075, .075, .075), M['jacket'])
    d = (Vector(hand) - Vector(el)).normalized(); cuffp = Vector(hand) - d * .055
    capsule_between("Kori_Cuff", cuffp - d * .025, cuffp + d * .02, .066, .066, M['hood'])
    hc = Vector(hand) + d * .035
    uv_sphere("Kori_Hand", hc, (.066, .058, .074), M['skin'])
    if relaxed:   # loosely curled fingers + thumb on the front
        for i in range(4):
            uv_sphere("Kori_Finger", hc + Vector((-.006, -.04, .02 - i * .022)), (.026, .022, .013), M['skin'])
        uv_sphere("Kori_Thumb", hc + Vector((-.03, -.035, .03)), (.02, .02, .03), M['skin'])

def mouth_world():
    mz = -.315; my = -math.sqrt(.25 - mz * mz) * HS.y
    return HM @ (HEAD_C + Vector((0, my, mz * HS.z)))

def part_lolli():
    delete_part("lolli"); before = set(bpy.data.objects)
    mouth = mouth_world(); hand = mouth + Vector((-.06, -.03, -.18))
    arm(zt((-.245, 0, .86)), zt((-.31, -.15, .66)), hand)
    c = mouth + Vector((0, -.07, -.008))
    uv_sphere("Kori_Candy", c, (.068, .062, .068), M['candy'], 48, 32)
    bpy.ops.mesh.primitive_torus_add(major_radius=.036, minor_radius=.006, location=tuple(c + Vector((0, -.054, .004))), rotation=(math.pi / 2 + .15, 0, 0))
    sw = link(bpy.context.active_object); sw.name = "Kori_CandySwirl"; sw.data.materials.append(make_mat("K_CandyLight", "#F6B3CF", rough=.15, coat=1.)); bpy.ops.object.shade_smooth()
    tube_curve("Kori_Stick", [tuple(c + Vector((-.01, 0, -.05))), tuple(hand + Vector((.01, -.035, .03)))], .009, M['white'])
    uv_sphere("Kori_Thumb", hand + Vector((.035, -.05, .035)), (.026, .024, .034), M['skin'])
    for i in range(4):
        uv_sphere("Kori_Finger", hand + Vector((-.012 + i * .0, -.055, .025 - i * .028)), (.03, .024, .016), M['skin'])
    for ob in set(bpy.data.objects) - before: tag(ob, "lolli")

# ================================================================ STUDIO
def part_studio():
    delete_part("studio"); before = set(bpy.data.objects); sc = bpy.context.scene
    for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try: sc.render.engine = eng; break
        except TypeError: pass
    for attr, val in (('use_raytracing', True), ('use_shadows', True)):
        try: setattr(sc.eevee, attr, val)
        except Exception: pass
    sc.render.resolution_x, sc.render.resolution_y = 1200, 1600
    w = sc.world or bpy.data.worlds.new("World"); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = srgb("#0B0B0D"); bg.inputs[1].default_value = 1
    def area(name, loc, target, power, col, size):
        ld = bpy.data.lights.new(name, 'AREA'); ld.energy = power; ld.color = col; ld.size = size
        ob = bpy.data.objects.new(name, ld); COLL.objects.link(ob); ob.location = loc
        ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    area("Key", (-2.3, -1.9, 3.4), (0, 0, 1.25), 330, (1, .96, .92), 2.2)
    area("Fill", (2.4, -2.4, 1.4), (0, 0, 1.1), 55, (.85, .9, 1), 2.5)
    area("RimRed", (1.7, 1.9, 2.6), (0, 0, 1.3), 520, (1, .16, .1), 1.4)
    area("RimRedL", (-1.9, 1.6, 2.4), (0, 0, 1.3), 70, (1, .2, .12), 1.2)
    area("Top", (0, .3, 3.6), (0, 0, 1.4), 45, (1, 1, 1), 1.5)
    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0))
    fl = link(bpy.context.active_object); fl.name = "Studio_Floor"; fl.data.materials.append(M['floor'])
    for name, loc, tgt, lens in (("Camera", (0, -7.0, 1.12), (0, 0, 1.04), 62), ("CamHead", (0, -5.6, 1.46), (0, 0, 1.4), 68)):
        cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24
        cam = bpy.data.objects.new(name, cd); COLL.objects.link(cam); cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = bpy.data.objects["Camera"]
    for ob in set(bpy.data.objects) - before: tag(ob, "studio")

PARTS = dict(face=part_face, hair=part_hair, headset=part_headset, body=part_body, lolli=part_lolli, studio=part_studio)
def build_all():
    for ob in list(bpy.data.objects): bpy.data.objects.remove(ob, do_unlink=True)
    for blk in (bpy.data.meshes, bpy.data.curves, bpy.data.lights, bpy.data.cameras):
        for d in list(blk):
            if d.users == 0: blk.remove(d)
    ctx()
    for k in ("face", "hair", "headset", "body", "lolli", "studio"): PARTS[k]()

_part = globals().pop("KORI_PART", None)
if _part: ctx(); PARTS[_part](); print("KORI_PART_DONE", _part)
else: build_all(); print("KORI_BUILT", len(bpy.data.objects))
