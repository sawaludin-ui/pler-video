# Kori (KR-01) v3 — reference-proportion vinyl figure, built part by part in Blender.
#   exec(open(r"D:\PLER\video\kori\blender\kori_v3.py", encoding="utf-8").read())   -> full build
# Full rebuild: starts a clean scene; writes kori-v3.blend and a preview without overwriting v2.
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
LIFT, Z0, SZ, SX, SY = .36, .60, 1.3, 1.18, 1.1      # upper body: taller + wider, head rides on top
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
        skin=make_mat("K_Skin", SKIN_HEX, rough=.42, coat=.25, coat_rough=.3, sss=.035),
        hair=make_mat("K_Hair", "#DFDDCA", rough=.42, coat=.18, coat_rough=.3),
        phone=make_mat("K_Headphone", "#F2F2F0", rough=.22, coat=.7, coat_rough=.08),
        pad=make_mat("K_Cushion", "#77797F", rough=.65),
        padDark=make_mat("K_CushionDark", "#3C3E44", rough=.7),
        teal=make_mat("K_Teal", "#2AB7A9", rough=.2, coat=1.),
        hood=make_mat("K_Hoodie", "#C4C7CC", rough=.7),
        jacket=make_mat("K_Jacket", "#171719", rough=.39, coat=.28, coat_rough=.15),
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
            ss = math.sin(a); top = ss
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
FRONT_LOCKS = [(-.72, 1.62, .115, -.18), (-.48, 1.62, .12, -.20), (-.25, 1.61, .115, -.18),
               (-.02, 1.65, .13, -.21), (.22, 1.60, .126, -.14), (.45, 1.62, .12, -.10),
               (.68, 1.59, .12, -.05)]
SWEEP_LOCK = (-.02, 1.67, .14, -.57)        # the big diagonal lock crossing the forehead
def hair_r(th, ph, layer):
    base = .5 * (1.055 + .035 * math.sin(min(th, 2.2) / 2.2 * math.pi) + .03 * math.exp(-((th - .35) / .45) ** 2)) - (.012 if layer else 0)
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
        if t > .75: r += .012 * (t - .75) / .25 * (1 if abs(ph_tip) > .8 else .35)   # tips stand off the skin
        pts.append(hpt(r, th, ph))
    hb = .075 if not layer else .025
    wfn = lambda t: w * (.72 + .28 * smooth01(0, .3, t)) * (1 - .9 * min(1, max(0, (t - .7) / .3)) ** 1.15)
    hfn = lambda t: hb * (.5 + .5 * smooth01(0, .3, t)) * (1 - .55 * smooth01(.7, 1., t))
    v, f = sweep(pts, wfn, hfn, HEAD_C, rad=24, sub=9); o = len(V); V.extend(v); F.extend([tuple(i + o for i in q) for q in f])

def part_hair():
    delete_part("hair"); rnd = random.Random(11); V, F = [], []
    # inner shell so no skull shows between roots
    U, VV = 96, 28; cv, cf = [], []
    def cap_edge(ph):
        a = abs(ph); return 1.40 + (1.96 - 1.40) * smooth01(.75, 1.9, a)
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
        th_tip = 1.38 if a < .8 else (1.77 if a < 1.8 else 2.05)
        make_lock(V, F, ph, th_tip - .06, .085, 0, layer=1)
    # front bangs
    for ph, th, w, bend in FRONT_LOCKS: make_lock(V, F, ph, th, w, bend)
    # sides: fall beside the cheeks, behind the ear cups
    for s in (-1, 1):
        for k, ph in enumerate((.86, 1.06, 1.27, 1.48, 1.7)):
            make_lock(V, F, ph * s, 1.70 + .12 * k / 4 + .025 * math.sin(k * 1.7), .11, .05 * s)
    # back: long locks to the nape, radiating from the crown
    for k in range(10):
        ph = 1.9 + (2 * math.pi - 3.8) * k / 9
        ph = ph if ph <= math.pi else ph - 2 * math.pi
        make_lock(V, F, ph, 2.10 + .04 * math.sin(k * 2.3), .12, 0)
    # the sweeping lock goes last so it sits on top
    ph, th, w, bend = SWEEP_LOCK; make_lock(V, F, ph, th, w, bend)
    ob = tag(mesh_obj("Kori_Hair", V, F, M['hair']), "hair")
    rm = ob.modifiers.new("Fuse", 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = .0025; rm.use_smooth_shade = True
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier="Fuse")
    sm = ob.modifiers.new("Soften", 'CORRECTIVE_SMOOTH'); sm.factor = .5; sm.iterations = 6; sm.smooth_type = 'LENGTH_WEIGHTED'
    headify(ob); return ob

# ================================================================ HEADSET
CUP_X, CUP_Y, CUP_Z = .625, .04, -.2
BAND_X = .595      # cup centre offsets from HEAD_C (head space)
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
    top = .5 * HS.z * 1.1 + .035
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
        ex, ez = .126, .075                              # half-width, depth below the lid
        u = (X - cx) / ex
        lid = lz + .005 * (1 - u ** 2) - .01 * np.clip(u * side, 0, 1) ** 2   # shallow arc, dips at the outer corner
        eye = np.maximum(np.sqrt(u ** 2 + ((Z - lz) / ez) ** 2) - 1, (Z - lid) / ez)
        cov = inside(eye * ez)
        put(cov, "#FAF8F4")
        put(cov * np.clip(1 - (lid - Z) / .03, 0, 1) ** 2, "#C9C2BE", .6)      # lid shadow on the eyeball
        icx, icz = cx - .004 * side, lz - .005
        d = np.sqrt((X - icx) ** 2 + (Z - icz) ** 2)
        put(inside(d - .064) * cov, "#4A5C6E")
        put(inside(d - .057) * cov, "#7D93A8")
        put(inside(np.sqrt((X - icx) ** 2 + (Z - icz + .02) ** 2) - .03) * cov, "#A9BCCB", .55)
        put(inside(d - .027) * cov, "#1D252E")
        put(inside(d - .064) * cov * np.clip(1 - (lid - Z) / .025, 0, 1), "#2B3640", .5)   # shade under the lid
        put(inside(np.sqrt((X - icx - .02) ** 2 + (Z - icz - .012) ** 2) - .011) * cov, "#FFFFFF")
        put(inside(np.sqrt((X - icx + .016) ** 2 + (Z - icz + .024) ** 2) - .005) * cov, "#FFFFFF", .7)
        # heavy upper lid: thick near-straight line running past both corners
        lw = .010 * (.85 + .15 * np.clip((u * side + 1.1) / 1.6, 0, 1))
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
    img.filepath_raw = TEX_DIR + "/K_FacePrint_v3.png"; img.file_format = 'PNG'; img.save()
    # Reload saved sRGB bytes to make packed render and glTF transfer functions agree.
    loaded = bpy.data.images.load(img.filepath_raw, check_existing=False)
    loaded.colorspace_settings.name = "sRGB"; loaded.pack()
    return loaded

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
            k += .12 * math.exp(-(c.x / .12) ** 2 - ((c.z + .45) / .12) ** 2)   # button nose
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
    for s in (-1, 1):
        pts = []
        for k in range(9):
            u = -1.15 + 2.3 * k / 8
            x = EYE_X * s + u * .1 * s
            z = EYE_Z + .016 - .006 * max(u, 0) ** 2
            xs_, zs = x, z
            ysurf = -math.sqrt(max(.25 - (xs_ / 1.0) ** 2 - zs ** 2, 1e-4))
            pts.append(HEAD_C + Vector((x * HS.x * (1 + .0), ysurf * HS.y - .014, z * HS.z)))
        v, f = sweep(pts, lambda t: .011 * (.3 + .7 * math.sin(math.pi * t)), lambda t: .006 * math.sin(math.pi * t) + .001, HEAD_C, rad=12, sub=4)
        obs.append(mesh_obj("Kori_Eyelid", v, f, M['skin']))
    for ob in obs: tag(ob, "face"); headify(ob)

# Mouth anchor shared by the sculpted hand and candy.
def mouth_world():
    mz = -.315; my = -math.sqrt(.25 - mz * mz) * HS.y
    return HM @ (HEAD_C + Vector((0, my, mz * HS.z)))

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

PARTS = dict(face=part_face, hair=part_hair, headset=part_headset, studio=part_studio)
def build_all():
    for ob in list(bpy.data.objects): bpy.data.objects.remove(ob, do_unlink=True)
    for blk in (bpy.data.meshes, bpy.data.curves, bpy.data.lights, bpy.data.cameras):
        for d in list(blk):
            if d.users == 0: blk.remove(d)
    ctx()
    for k in ("face", "hair", "headset", "body", "lolli", "studio"): PARTS[k]()

# ================================================================ V3 SCULPT / OUTPUT
import bmesh, os, sys, json

def normals(ob):
    if ob.type != 'MESH': return
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(ob.data); bm.free()
    for p in ob.data.polygons: p.use_smooth = True

def rounded_box(name, loc, dims, mat, bevel):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    ob = link(bpy.context.object); ob.name = name; ob.scale = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(mat)
    b = ob.modifiers.new('Soft molded edge', 'BEVEL'); b.width = bevel; b.segments = 6
    ob.modifiers.new('Weighted normals', 'WEIGHTED_NORMAL')
    normals(ob); return ob

def pipe(name, points, radii, mat, segments=32):
    pp = [Vector(p) for p in points]; cc = catmull(pp, 10); vs=[]; fs=[]
    for i,c in enumerate(cc):
        t=i/(len(cc)-1); f=t*(len(radii)-1); j=min(int(f),len(radii)-2); a=f-j
        radius=radii[j]*(1-a)+radii[j+1]*a
        tangent=(cc[min(i+1,len(cc)-1)]-cc[max(0,i-1)]).normalized()
        n=Vector((0,1,0)); n=(n-tangent*n.dot(tangent)).normalized(); b=tangent.cross(n)
        for k in range(segments):
            angle=k*2*math.pi/segments; vs.append(c+radius*(math.cos(angle)*n+math.sin(angle)*b))
    for i in range(len(cc)-1):
        for k in range(segments):
            a=i*segments+k; b=i*segments+(k+1)%segments; fs.append((a,b,b+segments,a+segments))
    fs.append(tuple(range(segments-1,-1,-1))); fs.append(tuple((len(cc)-1)*segments+k for k in range(segments)))
    ob=mesh_obj(name,vs,fs,mat); normals(ob); subsurf(ob,1); return ob

def fuse_hand(obs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in obs: ob.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]; bpy.ops.object.join(); ob=bpy.context.object; ob.name=name
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    m=ob.modifiers.new('Continuous sculpt', 'REMESH'); m.mode='VOXEL'; m.voxel_size=.0025; m.use_smooth_shade=True
    bpy.ops.object.modifier_apply(modifier=m.name)
    m=ob.modifiers.new('Skin smoothing','SMOOTH'); m.factor=.7; m.iterations=4
    normals(ob); return ob

def v3_body():
    before=set(bpy.data.objects)
    uv_sphere('Kori_Neck',(0,0,1.31),(.09,.085,.16),M['skin'])
    # Taller hoodie and jacket are deliberately transformed together (v2 excluded Hoodie by prefix).
    prof=[(.001,.605),(.23,.605),(.255,.64),(.256,.79),(.248,.98),(.23,1.13),(.17,1.25),(.07,1.29),(.001,1.29)]
    ob=lathe('Kori_Hoodie',prof,M['hood'],sy=.84); subsurf(ob,2)
    ob=lathe('Kori_HoodieHem',[(.001,.59),(.235,.59),(.258,.608),(.258,.65),(.245,.665),(.001,.665)],M['hood'],sy=.84); subsurf(ob,2)
    prof=[(.29,.58),(.30,.595),(.302,.64),(.288,.87),(.26,1.10),(.21,1.21),(.13,1.29)]
    ob=lathe('Kori_Jacket',prof,M['jacket'],segs=64,a0=.53,a1=math.pi*2-.53,sy=.83,closed=False)
    normals(ob); sub=subsurf(ob,2); sol=ob.modifiers.new('Tailored thickness','SOLIDIFY'); sol.thickness=.025
    bevel=ob.modifiers.new('Rounded jacket edge','BEVEL'); bevel.width=.012; bevel.segments=3
    for s in (-1,1):
        # Low-profile lapels, no raised rails along the entire chest.
        ps=[Vector((s*.093,-.158,1.26)),Vector((s*.14,-.193,1.19)),Vector((s*.163,-.215,1.075)),Vector((s*.163,-.218,.99))]
        v,f=sweep(ps,lambda t:.028*(1-.55*t),lambda t:.012,Vector((0,0,1.1)),rad=20,sub=7)
        ob=mesh_obj('Kori_Lapel',v,f,M['jacket']); subsurf(ob,2)
    hood=[(.07,-.20,1.24),(.17,-.16,1.30),(.225,-.04,1.34),(.19,.13,1.36),(0,.205,1.36),(-.19,.13,1.36),(-.225,-.04,1.34),(-.17,-.16,1.30),(-.07,-.20,1.24)]
    pipe('Kori_HoodFold',hood,[.032,.048,.052,.055,.06,.055,.052,.048,.032],M['hood'])
    uv_sphere('Kori_HoodBack',(0,.205,1.23),(.22,.073,.15),M['hood'])
    for s in (-1,1):
        tube_curve('Kori_Drawstring',[(s*.065,-.215,1.23),(s*.067,-.235,1.16),(s*.07,-.238,1.06),(s*.069,-.233,1.015)],.0105,M['hood'])
        capsule_between('Kori_Aglet',(s*.069,-.234,.995),(s*.069,-.234,1.025),.012,.012,M['hood'])
    tube_curve('Kori_PocketSeam',[(-.13,-.207,.705),(-.105,-.219,.80),(0,-.226,.80),(.105,-.219,.80),(.13,-.207,.705)],.0035,M['hood'])
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=.039,depth=.017,location=(.213,-.192,1.10),rotation=(math.pi/2,0,.2))
    ob=link(bpy.context.object); ob.name='Kori_TealPin'; ob.data.materials.append(M['teal']); b=ob.modifiers.new('Pin edge','BEVEL');b.width=.005;b.segments=4
    # Waist hidden by jacket, two long legs rather than a barrel resting above short pegs.
    ob=lathe('Kori_Waist',[(.001,.55),(.21,.55),(.245,.59),(.245,.65),(.001,.65)],M['pants'],sy=.77);subsurf(ob,2)
    for s in (-1,1):
        prof=[(.001,.17),(.095,.17),(.105,.20),(.108,.27),(.11,.39),(.121,.52),(.125,.61),(.001,.63)]
        ob=lathe('Kori_TrouserLeg',prof,M['pants'],segs=48,sy=.90);ob.location.x=s*.135;subsurf(ob,2)
        rounded_box('Kori_Sole',(s*.14,-.065,.036),(.265,.435,.065),M['sole'],.029)
        rounded_box('Kori_SneakerUpper',(s*.14,-.063,.115),(.251,.398,.165),M['shoe'],.074)
        uv_sphere('Kori_ShoeTongue',(s*.14,.004,.195),(.078,.075,.077),M['shoe'])
        for k in range(3):
            y=-.16+k*.040; z=.181+k*.012
            tube_curve('Kori_Lace',[(s*.14-.059,y,z),(s*.14,y-.008,z+.012),(s*.14+.059,y,z)],.006,M['white'])
        tube_curve('Kori_SoleSeam',[(s*.14-.117,-.12,.065),(s*.14-.10,-.25,.065),(s*.14,-.278,.065),(s*.14+.10,-.25,.065),(s*.14+.117,-.12,.065)],.003,M['shoe'])
    # Relaxed sleeve is one bent volume, with a soft cuff rather than three joined capsules.
    wrist=Vector((.37,-.047,.66))
    pipe('Kori_RelaxedSleeve',[(.235,.015,1.19),(.285,.0,1.10),(.335,-.01,.91),tuple(wrist)],[.079,.088,.087,.081],M['jacket'])
    capsule_between('Kori_RelaxedCuff',wrist+Vector((0,0,-.023)),wrist+Vector((0,0,.004)),.078,.078,M['hood'])
    hc=wrist+Vector((0,-.006,-.095)); hand=[uv_sphere('Palm',hc,(.065,.049,.09),M['skin'])]
    for i in range(4):
        p=hc+Vector((-.041+i*.026,-.009,-.064+(abs(i-1.5))*.007))
        hand.append(uv_sphere('Finger',p,(.018,.035,.046),M['skin']))
    hand.append(uv_sphere('Thumb',hc+Vector((-.046,-.036,.01)),(.027,.030,.055),M['skin']))
    fuse_hand(hand,'Kori_RelaxedHand')
    for ob in set(bpy.data.objects)-before:tag(ob,'body')

def v3_lolli():
    before=set(bpy.data.objects); mouth=mouth_world(); c=mouth+Vector((0,-.075,-.006))
    hc=c+Vector((-.105,-.024,-.19))
    wrist=hc+Vector((-.052,.028,-.055))
    pipe('Kori_RaisedSleeve',[(-.24,.005,1.19),(-.32,-.06,1.10),(-.36,-.19,.96),(-.32,-.30,1.04),tuple(wrist)],[.083,.092,.102,.096,.083],M['jacket'])
    d=(hc-wrist).normalized()
    capsule_between('Kori_RaisedCuff',wrist-d*.015,wrist+d*.017,.084,.084,M['hood'])
    hand=[uv_sphere('Palm',hc,(.079,.059,.087),M['skin'])]
    # Fingers wrap horizontally around the stick and blend into the palm, not stacked beads.
    for i in range(4):
        p=hc+Vector((.018-i*.008,-.040,.056-i*.032))
        finger=uv_sphere('Finger',p,(.062-i*.004,.030,.024),M['skin']); finger.rotation_euler.y=-.22;hand.append(finger)
    hand.append(uv_sphere('Thumb',hc+Vector((.055,-.043,-.012)),(.035,.034,.06),M['skin']))
    fuse_hand(hand,'Kori_GrippingHand')
    uv_sphere('Kori_Candy',c,(.056,.052,.056),M['candy'],48,32)
    # Raised curved equatorial seam follows the candy sphere, not a flat white target.
    seam=[]
    for i in range(41):
        a=i*2*math.pi/40;seam.append(c+Vector((.055*math.cos(a),.051*math.sin(a),.008*math.cos(a))))
    tube_curve('Kori_CandySeam',seam,.004,make_mat('K_CandySeam','#F49AC0',rough=.24,coat=.4))
    tube_curve('Kori_Stick',[tuple(c+Vector((-.012,0,-.043))),tuple(hc+Vector((.027,-.01,.018)))],.008,M['white'])
    for ob in set(bpy.data.objects)-before:tag(ob,'lolli')

def finish_scene():
    for ob in list(bpy.data.objects): normals(ob)
    head=bpy.data.objects['Kori_Head']
    # Round-square cheek silhouette, broad lower face instead of a pointed spherical chin.
    for v in head.data.vertices:
        z=v.co.z
        if z<-.42:
            v.co.x *= 1+.055*math.exp(-((z+.73)/.24)**2)
            v.co.z = -.42+(z+.42)*.94
    subsurf(head,1)
    bpy.context.view_layer.update()
    ink=make_mat('K_LidInk','#211A18',rough=.5)
    for side in (-1,1):
        points=[]
        for i in range(19):
            u=-1+2*i/18; x=EYE_X*side+u*.126
            z=EYE_Z+.005*(1-u*u)-.01*max(u*side,0)**2+.004
            hit,loc,n,face_index=head.ray_cast(Vector((2*x,-3,2*z)),Vector((0,1,0)))
            if hit: points.append(head.matrix_world @ (loc+n*.008))
        if len(points)>3: tag(tube_curve('Kori_UpperLidInk',points,.0055,ink),'face')
    sc=bpy.context.scene
    sc.render.engine='CYCLES';sc.cycles.samples=48;sc.cycles.use_denoising=True
    sc.render.resolution_x=896;sc.render.resolution_y=1200;sc.render.resolution_percentage=75
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure=0;sc.view_settings.gamma=1
    bpy.data.objects['RimRed'].data.energy=150
    bpy.data.objects['RimRedL'].data.energy=35
    bpy.data.objects['Key'].data.energy=240
    bpy.data.objects['Fill'].data.energy=75
    cam=bpy.data.objects['Camera'];cam.location=(0,-7,1.43)
    target=Vector((0,0,1.17));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='PERSP';cam.data.lens=62;sc.camera=cam
    # Keep the final file immediately usable in Blender camera view.
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.region_3d.view_perspective='CAMERA'
    bpy.ops.object.select_all(action='DESELECT')
    head.select_set(True);bpy.context.view_layer.objects.active=head
    sc['reference']='kori-hero.jpg';sc['revision']='v3 - silhouette, gaze, hair, garment and hands'
    bpy.ops.wm.save_as_mainfile(filepath=TEX_DIR+'/kori-v3.blend')
    sc.render.filepath=TEX_DIR+'/../kori-v3-preview.png';bpy.ops.render.render(write_still=True)

PARTS['body']=v3_body;PARTS['lolli']=v3_lolli
if __name__=='__main__':
    build_all();finish_scene()
