# Kori (KR-01) — vinyl chibi figure, built procedurally in Blender.
# Run inside Blender:  exec(open(r"D:\PLER\video\kori\blender\kori_build.py").read())
# Blender axes: Z up, character faces -Y.
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix

TEX_DIR = r"D:\PLER\video\kori\blender"

# ---------------------------------------------------------------- helpers
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (1.0,)

def sock(node, ident):
    for s in node.inputs:
        if s.identifier == ident:
            return s
    return None

def make_mat(name, hexcol, rough=.4, coat=0., coat_rough=.1, sss=0., trans=0., spec=.5):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    sock(b, 'Base Color').default_value = srgb(hexcol)
    sock(b, 'Roughness').default_value = rough
    if sock(b, 'Coat Weight'): sock(b, 'Coat Weight').default_value = coat
    if sock(b, 'Coat Roughness'): sock(b, 'Coat Roughness').default_value = coat_rough
    if sock(b, 'Subsurface Weight'):
        sock(b, 'Subsurface Weight').default_value = sss
        sock(b, 'Subsurface Radius').default_value = (0.9, 0.35, 0.2)
        if sock(b, 'Subsurface Scale'): sock(b, 'Subsurface Scale').default_value = 0.05
    if sock(b, 'Transmission Weight'): sock(b, 'Transmission Weight').default_value = trans
    if sock(b, 'Specular IOR Level'): sock(b, 'Specular IOR Level').default_value = spec
    m.diffuse_color = srgb(hexcol)
    return m

COLL = None
def link(ob):
    for c in ob.users_collection: c.objects.unlink(ob)
    COLL.objects.link(ob); return ob

def mesh_obj(name, verts, faces, mat=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    ob = bpy.data.objects.new(name, me); COLL.objects.link(ob)
    if mat: me.materials.append(mat)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return ob

def add_mod_subsurf(ob, lvl=2):
    m = ob.modifiers.new("Subdiv", 'SUBSURF'); m.levels = lvl; m.render_levels = lvl; return m

def lathe(name, prof, mat, segs=48, a0=0.0, a1=2*math.pi, sy=1.0, closed=True):
    """Revolve (r, z) profile around Z. Angle 0 faces -Y (front)."""
    n = segs if closed else segs + 1
    verts, faces = [], []
    for i in range(n):
        a = a0 + (a1 - a0) * i / segs
        for r, z in prof:
            verts.append((r * math.sin(a), -r * math.cos(a) * sy, z))
    P = len(prof)
    for i in range(segs):
        i2 = (i + 1) % n
        for j in range(P - 1):
            faces.append((i * P + j, i2 * P + j, i2 * P + j + 1, i * P + j + 1))
    return mesh_obj(name, verts, faces, mat)

def capsule_prof(r1, r2, length, n=8):
    p = []
    for i in range(n + 1):
        a = -math.pi / 2 + i / n * math.pi / 2; p.append((max(r2 * math.cos(a), 1e-4), r2 * math.sin(a)))
    for i in range(n + 1):
        a = i / n * math.pi / 2; p.append((max(r1 * math.cos(a), 1e-4), length + r1 * math.sin(a)))
    return p

def capsule_between(name, p0, p1, r0, r1, mat):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; L = d.length
    ob = lathe(name, capsule_prof(r1, r0, L), mat, segs=24)
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    ob.location = p0
    add_mod_subsurf(ob, 1)
    return ob

def uv_sphere(name, loc, scale, mat, seg=32, ring=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=1, location=loc)
    ob = link(bpy.context.active_object); ob.name = name; ob.scale = scale
    ob.data.materials.append(mat); bpy.ops.object.shade_smooth(); return ob

def tube_curve(name, pts, r, mat, caps=True):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = r; cu.bevel_resolution = 4; cu.use_fill_caps = caps
    sp = cu.splines.new('NURBS'); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (q[0], q[1], q[2], 1)
    sp.use_endpoint_u = True; sp.order_u = min(4, len(pts))
    ob = bpy.data.objects.new(name, cu); COLL.objects.link(ob); cu.materials.append(mat); return ob

# ---------------------------------------------------------------- reset
def reset():
    global COLL
    for ob in list(bpy.data.objects): bpy.data.objects.remove(ob, do_unlink=True)
    for blk in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.lights, bpy.data.cameras, bpy.data.images):
        for d in list(blk):
            if d.users == 0: blk.remove(d)
    COLL = bpy.data.collections.get("Kori") or bpy.data.collections.new("Kori")
    if COLL.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(COLL)

# ---------------------------------------------------------------- materials
def materials():
    return dict(
        skin=make_mat("K_Skin", SKIN_HEX, rough=.42, coat=.25, coat_rough=.3, sss=.25),
        hair=make_mat("K_Hair", "#CFC9B8", rough=.5, coat=.3, coat_rough=.35, sss=0.),
        phone=make_mat("K_Headphone", "#F4F4F2", rough=.2, coat=.8, coat_rough=.08),
        pad=make_mat("K_Cushion", "#3A3C42", rough=.6),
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

# ---------------------------------------------------------------- face print texture (numpy)
def face_texture(name="K_FacePrint", N=1024):
    """Printed eyes/mouth in head-local coords x,z in [-0.5,0.5]."""
    xs = (np.arange(N) + .5) / N - .5
    X, Z = np.meshgrid(xs, xs)            # row 0 = z=-0.5 (Blender images are bottom-up)
    px = 1.0 / N
    rgba = np.zeros((N, N, 4), np.float32)
    def put(mask_soft, col, a=1.0):
        c = np.array([int(col[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
        m = np.clip(mask_soft, 0, 1)[..., None] * a
        rgba[..., :3] = rgba[..., :3] * (1 - m) + c * m
        rgba[..., 3:] = np.maximum(rgba[..., 3:], m)
    def inside(sd):  # signed distance (neg inside) -> AA coverage
        return np.clip(.5 - sd / (1.5 * px), 0, 1)
    for side in (-1, 1):
        cx, cz = .215 * side, -.135
        ex, ez = .1, .06
        lid = cz + .012 + .006 * (1 - ((X - cx) / ex) ** 2)         # slightly arched heavy lid
        ell = np.sqrt(((X - cx) / ex) ** 2 + ((Z - (cz - .006)) / ez) ** 2) - 1
        white = np.maximum(ell * ez, Z - lid)
        put(inside(white), "#FBFAF7")
        icx, icz = cx - .004 * side, cz - .012
        d_iris = np.sqrt((X - icx) ** 2 + (Z - icz) ** 2)
        clipw = inside(white)
        put(inside(d_iris - .05) * clipw, "#5F7489")
        put(inside(d_iris - .036) * clipw, "#7F95AA", .55)
        put(inside(np.sqrt((X - icx) ** 2 + (Z - icz + .018) ** 2) - .03) * clipw, "#9DB1C3", .45)
        put(inside(d_iris - .02) * clipw, "#1E2630")
        put(inside(np.abs(Z - lid - .0) - .0) * 0, "#000000")
        put(inside(np.sqrt((X - icx - .016) ** 2 + (Z - icz - .016) ** 2) - .009) * clipw, "#FFFFFF")
        put(inside(np.sqrt((X - icx + .014) ** 2 + (Z - icz + .02) ** 2) - .004) * clipw, "#FFFFFF", .8)
        # heavy upper lid line + small outer flick
        lidband = np.abs(Z - (lid + .002)) - .0075 * (1 - .35 * ((X - cx) / ex) ** 2)
        lidband = np.maximum(lidband, np.abs(X - cx) - ex - .006)
        put(inside(lidband), "#2B201C")
        flick = np.maximum(np.abs((Z - (lid + .004)) - (X - (cx + ex * side)) * .35 * side) - .004,
                           np.abs(X - (cx + (ex + .012) * side)) - .013)
        put(inside(flick), "#2B201C")
        # soft lower lid crease
        low = np.abs(np.sqrt(((X - cx) / (ex * .8)) ** 2 + ((Z - (cz - .006)) / (ez * 1.25)) ** 2) - 1) * ez - .0018
        low = np.maximum(low, Z - (cz - .03))
        put(inside(low), "#B98A78", .55)
        # cheek blush
        blush = np.sqrt(((X - .28 * side) / .085) ** 2 + ((Z + .235) / .05) ** 2)
        put(np.clip(1 - blush, 0, 1) ** 1.5, "#F2A39A", .35)
    # small closed mouth
    mz = -.315
    mouth = np.maximum(np.abs(Z - (mz + 40 * X ** 2 * .02)) - .0045, np.abs(X) - .03)
    put(inside(mouth), "#8E4A45")
    # bake the print over the skin colour so the head uses one plain image (exports to glTF)
    skin = np.array([int(SKIN_HEX[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
    a = rgba[..., 3:]
    out = np.ones_like(rgba); out[..., :3] = rgba[..., :3] + skin * (1 - a)
    img = bpy.data.images.get(name) or bpy.data.images.new(name, N, N, alpha=False)
    img.pixels.foreach_set(out.ravel())
    img.filepath_raw = TEX_DIR + "\\" + name + ".png"; img.file_format = 'PNG'; img.save()
    img.pack()
    return img

def head_uvs(ob):
    """Planar front projection matching the print; back faces sample the skin-only edge column."""
    me = ob.data; uv = me.uv_layers.active.data
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            u = co.x * .5 + .5; v = co.z * .5 + .5
            if co.y > -0.05: u = 0.002 if co.x < 0 else 0.998
            uv[li].uv = (u, v)

def skin_with_print(skin_mat, img):
    m = skin_mat.copy(); m.name = "K_SkinFace"
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img; tex.extension = 'EXTEND'; tex.interpolation = 'Cubic'
    nt.links.new(tex.outputs['Color'], sock(b, 'Base Color'))
    return m

# ---------------------------------------------------------------- hair (sculpted bowl cut)
HEAD_C = Vector((0, 0, 1.44)); HS = Vector((1.1, 1.0, 1.0))   # head centre & scale (before HEAD_SCALE)
HEAD_SCALE = .86
SKIN_HEX = "#F2D2BE"
def hpt(r, th, ph):
    """Point on head-shell: th from top, ph=0 faces front (-Y)."""
    return Vector((r * math.sin(th) * math.sin(ph) * HS.x, -r * math.sin(th) * math.cos(ph) * HS.y, r * math.cos(th) * HS.z))

def smooth01(a, b, x):
    t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

def edge_of(ph):
    a = abs(ph); return 1.68 + (2.2 - 1.68) * smooth01(.55, 1.75, a)

def catmull(pts, n):
    P = [pts[0]] + pts + [pts[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n; t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(pts[-1]); return out

def sweep(pts, wfn, hfn, rad=12):
    C = catmull(pts, 7); S = len(C) - 1; verts, faces = [], []
    for i, c in enumerate(C):
        t = i / S
        tan = (C[min(i + 1, S)] - C[max(i - 1, 0)]).normalized()
        n = c.copy(); n = (n - tan * n.dot(tan)).normalized()
        b = tan.cross(n).normalized(); w, h = wfn(t), hfn(t)
        for j in range(rad):
            a = j / rad * 2 * math.pi
            verts.append(c + b * (math.cos(a) * w) + n * (math.sin(a) * h))
    for i in range(S):
        for j in range(rad):
            a, b2 = i * rad + j, i * rad + (j + 1) % rad
            faces.append((a, b2, b2 + rad, a + rad))
    s0 = len(verts); verts.append(C[0]); verts.append(C[-1])
    for j in range(rad):
        faces.append((s0, (j + 1) % rad, j)); faces.append((s0 + 1, S * rad + j, S * rad + (j + 1) % rad))
    return verts, faces

def build_hair(mat):
    rnd = random.Random(7); V, F = [], []
    def add(vf):
        o = len(V); V.extend(vf[0]); F.extend([tuple(i + o for i in f) for f in vf[1]])
    # inner cap
    U, VV = 96, 26; cap_v, cap_f = [], []
    for j in range(VV + 1):
        for i in range(U + 1):
            ph = -math.pi + 2 * math.pi * i / U; th = j / VV * (edge_of(ph) - .16)
            cap_v.append(hpt(.515 + .045 * math.sin(th * 1.1), th, ph))
    for j in range(VV):
        for i in range(U):
            a = j * (U + 1) + i; b = a + U + 1; cap_f.append((a, b, b + 1, a + 1))
    add((cap_v, cap_f))
    def clump(ph, layer):
        front = 1 - smooth01(.5, 1.4, abs(ph))
        e = edge_of(ph) + (-.08 if layer else 0) + (rnd.random() - .5) * (.1 * front + .03)
        swirl = (rnd.random() - .5) * .1; lift = -.02 if layer else 0
        R = lambda t: .545 + lift + .045 * math.sin(t * math.pi * .85)
        th0 = -.22 * front * front + .06
        ths = [th0, th0 + (e - th0) * .25, th0 + (e - th0) * .5, th0 + (e - th0) * .72, e - .12, e - .02, e + .06]
        pts = []
        for i, th in enumerate(ths):
            t = i / (len(ths) - 1); r = R(t)
            if i >= len(ths) - 2: r += (-.022 * (i - len(ths) + 3)) if front > .5 else .006
            pts.append(hpt(r, th, ph + swirl * t * t))
        wb = (.12 if layer else .14) * (.85 + rnd.random() * .3); hb = (.05 if layer else .06) * (.9 + rnd.random() * .2)
        wfn = lambda t: wb * (.55 + .45 * smooth01(0, .15, t) if t < .15 else 1 - .94 * ((t - .15) / .85) ** 1.5)
        hfn = lambda t: hb * (.6 + .4 * smooth01(0, .15, t) if t < .15 else 1 - .7 * ((t - .15) / .85) ** 1.4)
        add(sweep(pts, wfn, hfn))
    N = 40
    for i in range(N):
        ph = -math.pi + 2 * math.pi * (i + .5) / N
        if abs(ph) < .75: clump(ph, 1)
    for i in range(N): clump(-math.pi + 2 * math.pi * i / N, 0)
    ob = mesh_obj("Kori_Hair", [tuple(v) for v in V], F, mat)
    ob.location = HEAD_C
    # fuse strands into one sculpted vinyl piece
    rm = ob.modifiers.new("Fuse", 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = .0075; rm.use_smooth_shade = True
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier="Fuse")
    sm = ob.modifiers.new("Soften", 'CORRECTIVE_SMOOTH'); sm.factor = .5; sm.iterations = 6; sm.smooth_type = 'LENGTH_WEIGHTED'
    return ob

# ---------------------------------------------------------------- build
def build():
    reset(); M = materials()
    img = face_texture(); skinface = skin_with_print(M['skin'], img)
    # head
    head = uv_sphere("Kori_Head", HEAD_C, HS * .5, skinface, 64, 40)
    head_uvs(head); add_mod_subsurf(head, 1)
    uv_sphere("Kori_Nose", (0, -.445, HEAD_C.z - .235), (.03, .028, .026), M['skin'])
    build_hair(M['hair'])
    # headphones
    zc = HEAD_C.z - .04; R = .665
    arc = [(math.cos(a) * (R - .02), .02, zc + math.sin(a) * .66) for a in [i * math.pi / 14 for i in range(15)]]
    band = tube_curve("Kori_HeadphoneBand", arc, .036, M['phone'])
    band.data.bevel_mode = 'ROUND'
    inner = tube_curve("Kori_BandCushion", [(p[0] * .955, p[1], zc + (p[2] - zc) * .955) for p in arc[2:-2]], .028, M['pad'])
    for s in (-1, 1):
        x = .64 * s
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=.19, depth=.15, location=(x, -.01, zc), rotation=(0, math.pi / 2, 0))
        cup = link(bpy.context.active_object); cup.name = "Kori_Cup_" + ("R" if s < 0 else "L"); cup.data.materials.append(M['phone'])
        bv = cup.modifiers.new("Bevel", 'BEVEL'); bv.width = .045; bv.segments = 5; add_mod_subsurf(cup, 1); bpy.ops.object.shade_smooth()
        bpy.ops.mesh.primitive_torus_add(major_radius=.15, minor_radius=.05, location=(x - .085 * s, -.01, zc), rotation=(0, math.pi / 2, 0))
        cu = link(bpy.context.active_object); cu.name = "Kori_Cushion"; cu.data.materials.append(M['pad']); bpy.ops.object.shade_smooth()
        uv_sphere("Kori_TealDot", (x + .078 * s, -.09, zc + .06), (.008, .026, .026), M['teal'], 24, 12)
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=.032, depth=.16, location=(x * .985, .02, zc + .2))
        yk = link(bpy.context.active_object); yk.name = "Kori_Yoke"; yk.data.materials.append(M['phone']); add_mod_subsurf(yk, 1); bpy.ops.object.shade_smooth()
    # shrink the whole head group about the neck so the head/body ratio matches the render
    piv = Vector((0, 0, .95))
    HM = Matrix.Translation(piv) @ Matrix.Scale(HEAD_SCALE, 4) @ Matrix.Translation(-piv)
    for ob in list(COLL.objects):
        if ob.type in ('MESH', 'CURVE') and ob.name.startswith('Kori'):
            ob.matrix_world = HM @ ob.matrix_world
    headpt = lambda p: HM @ Vector(p)
    # neck + torso (hoodie) + open jacket
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=.08, depth=.16, location=(0, 0, .97))
    nk = link(bpy.context.active_object); nk.name = "Kori_Neck"; nk.data.materials.append(M['skin']); bpy.ops.object.shade_smooth()
    torso_prof = [(.0001, .38), (.24, .385), (.29, .42), (.31, .52), (.30, .68), (.265, .82), (.19, .91), (.1, .95), (.0001, .955)]
    t = lathe("Kori_Hoodie", torso_prof, M['hood'], sy=.8); add_mod_subsurf(t, 2)
    jprof = [(r * 1.07 + .008 if r > .001 else .0001, z) for r, z in torso_prof[1:-1]]
    j = lathe("Kori_Jacket", jprof, M['jacket'], segs=48, a0=.5, a1=2 * math.pi - .5, sy=.8, closed=False)
    so = j.modifiers.new("Thick", 'SOLIDIFY'); so.thickness = .018; so.offset = 1; add_mod_subsurf(j, 2)
    # lapels: fold strips along the jacket opening
    for s in (-1, 1):
        lp = [((r * 1.07 + .03) * math.sin(.5 * s), -(r * 1.07 + .03) * math.cos(.5 * s) * .8, z) for r, z in torso_prof[2:7]]
        tube_curve("Kori_Lapel", lp, .022, M['jacket'])
    hem = lathe("Kori_HoodieHem", [(.0001, .35), (.3, .35), (.318, .37), (.312, .41), (.0001, .41)], M['hood'], sy=.8); add_mod_subsurf(hem, 1)
    bpy.ops.mesh.primitive_torus_add(major_radius=.17, minor_radius=.085, location=(0, .02, .94), rotation=(-.3, 0, 0))
    hd = link(bpy.context.active_object); hd.name = "Kori_HoodCollar"; hd.scale = (1.15, 1.3, 1); hd.data.materials.append(M['hood']); bpy.ops.object.shade_smooth()
    uv_sphere("Kori_HoodBack", (0, .2, .86), (.21, .11, .16), M['hood'])
    for s in (-1, 1):
        tube_curve("Kori_String", [(.055 * s, -.2, .9), (.06 * s, -.245, .82), (.066 * s, -.252, .7)], .011, M['white'])
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=.014, depth=.045, location=(.066 * s, -.252, .67))
        ag = link(bpy.context.active_object); ag.name = "Kori_Aglet"; ag.data.materials.append(M['white'])
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=.036, depth=.02, location=(.2, -.232, .73), rotation=(math.pi / 2 - .2, 0, .25))
    pin = link(bpy.context.active_object); pin.name = "Kori_Pin"; pin.data.materials.append(M['teal']); add_mod_subsurf(pin, 1); bpy.ops.object.shade_smooth()
    # pants + legs + sneakers
    hp = lathe("Kori_Hips", [(.0001, .3), (.27, .3), (.29, .34), (.28, .42), (.0001, .42)], M['pants'], sy=.8); add_mod_subsurf(hp, 1)
    for s in (-1, 1):
        capsule_between("Kori_Leg", (.13 * s, 0, .12), (.13 * s, 0, .34), .105, .11, M['pants'])
        bpy.ops.mesh.primitive_cube_add(size=1, location=(.14 * s, -.05, .085))
        sh = link(bpy.context.active_object); sh.name = "Kori_Shoe"; sh.scale = (.25, .4, .16); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); sh.data.materials.append(M['shoe'])
        bv = sh.modifiers.new("Bevel", "BEVEL"); bv.width = .075; bv.segments = 8; bv.limit_method = "NONE"; add_mod_subsurf(sh, 2); bpy.ops.object.shade_smooth()
        bpy.ops.mesh.primitive_cube_add(size=1, location=(.14 * s, -.05, .022))
        so2 = link(bpy.context.active_object); so2.name = "Kori_Sole"; so2.scale = (.275, .415, .045); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); so2.data.materials.append(M['sole'])
        bv = so2.modifiers.new("Bevel", "BEVEL"); bv.width = .02; bv.segments = 4; bv.limit_method = 'NONE'; bpy.ops.object.shade_smooth()
        for k in range(3):
            tube_curve("Kori_Lace", [(.14 * s - .045, -.17 + k * .035, .165 - k * .006), (.14 * s + .045, -.17 + k * .035, .165 - k * .006)], .008, M['shoe'])
    # arms: left hangs, right brings the lollipop to the mouth
    def arm(sh, el, hand, s):
        capsule_between("Kori_UpperArm", sh, el, .085, .08, M['jacket'])
        capsule_between("Kori_Forearm", el, hand, .08, .072, M['jacket'])
        uv_sphere("Kori_Elbow", el, (.08, .08, .08), M['jacket'])
        d = (Vector(hand) - Vector(el)).normalized(); cuffp = Vector(hand) - d * .06
        capsule_between("Kori_Cuff", cuffp - d * .03, cuffp + d * .02, .07, .07, M['hood'])
        uv_sphere("Kori_Hand", Vector(hand) + d * .03, (.072, .065, .08), M['skin'])
    arm((.27, 0, .85), (.33, -.03, .64), (.37, -.04, .46), 1)
    mouth = headpt((0, -.385, HEAD_C.z - .315))
    hand = mouth + Vector((-.06, -.03, -.18))
    arm((-.27, 0, .85), (-.36, -.17, .66), hand, -1)
    # lollipop: flat round candy at the lips, stick down to the fingers
    candy_c = mouth + Vector((0, -.045, -.004))
    uv_sphere("Kori_Candy", candy_c, (.07, .03, .07), M['candy'])
    bpy.ops.mesh.primitive_torus_add(major_radius=.042, minor_radius=.006, location=tuple(candy_c + Vector((0, -.027, 0))), rotation=(math.pi / 2, 0, 0))
    sw = link(bpy.context.active_object); sw.name = "Kori_CandySwirl"; sw.data.materials.append(M['white']); bpy.ops.object.shade_smooth()
    tube_curve("Kori_Stick", [tuple(candy_c + Vector((-.01, 0, -.05))), tuple(hand + Vector((.01, -.035, .03)))], .009, M['white'])
    uv_sphere("Kori_Thumb", hand + Vector((.035, -.05, .03)), (.026, .024, .034), M['skin'])
    # floor
    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0))
    fl = link(bpy.context.active_object); fl.name = "Studio_Floor"; fl.data.materials.append(M['floor'])
    studio()

def studio():
    sc = bpy.context.scene
    for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try: sc.render.engine = eng; break
        except TypeError: pass
    try: sc.eevee.use_raytracing = True
    except Exception: pass
    try: sc.eevee.use_shadows = True
    except Exception: pass
    sc.render.resolution_x, sc.render.resolution_y = 1200, 1600
    w = sc.world or bpy.data.worlds.new("World"); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = srgb("#0B0B0D"); bg.inputs[1].default_value = 1
    def area(name, loc, target, power, col, size):
        ld = bpy.data.lights.new(name, 'AREA'); ld.energy = power; ld.color = col; ld.size = size
        ob = bpy.data.objects.new(name, ld); COLL.objects.link(ob); ob.location = loc
        ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return ob
    area("Key", (-1.8, -2.6, 2.9), (0, 0, 1.2), 420, (1, .96, .92), 2.2)
    area("Fill", (2.4, -2.4, 1.4), (0, 0, 1.1), 120, (.85, .9, 1), 2.5)
    area("RimRed", (1.7, 1.9, 2.6), (0, 0, 1.3), 520, (1, .16, .1), 1.4)
    area("RimRedL", (-1.9, 1.6, 2.4), (0, 0, 1.3), 110, (1, .2, .12), 1.2)
    area("Top", (0, .3, 3.6), (0, 0, 1.4), 90, (1, 1, 1), 1.5)
    cd = bpy.data.cameras.new("Cam"); cd.lens = 62; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24
    cam = bpy.data.objects.new("Camera", cd); COLL.objects.link(cam); cam.location = (0, -7.2, 1.2)
    cam.rotation_euler = (Vector((0, 0, 1.08)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); sc.camera = cam

build()
print("KORI_BUILT", len([o for o in bpy.data.objects if o.name.startswith("Kori")]))
