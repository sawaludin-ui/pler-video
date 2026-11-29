# Python / Blender 4.5 / Kori v4 headset module; source-only handoff.
"""Build on an already opened v4 copy, with the v3 camera unchanged.

Usage: objects = build_headset({'pixel': pixel, 'material': material, 'mesh': mesh})
No import-time scene mutation, operators, file IO, camera edits, or rendering.
The hero sets front landmarks; the side sheet constrains real cup depth.
Profile/occlusion and the small teal button still need a rendered review.
"""
import math
import bpy
from mathutils import Vector


def build_headset(api):
    """Replace only current-scene headset-tagged objects; return all new objects.

    Helpers have the exact refine_head signatures. Its mesh helper tags hair,
    so emit() immediately overrides that tag on EVERY object. Existing headset
    objects are removed only after the complete replacement has been built.
    """
    pixel, material, mesh = (api[k] for k in ('pixel', 'material', 'mesh'))
    scene = bpy.context.scene
    if not scene.camera:
        raise ValueError('Headset needs the locked v3 camera in a v4 working copy')
    if not (str(scene.get('revision', '')).startswith('v4') or
            'v4' in bpy.data.filepath.replace('\\', '/').lower()):
        raise ValueError('Open a v4 working copy first; original v3 must stay intact')
    old = [ob for ob in scene.objects if ob.get('kori_part') == 'headset']
    created = []
    # World units per reference pixel at the ear plane, not a scene scale edit.
    unit = (pixel(449, 447, 0) - pixel(448, 447, 0)).length
    if unit <= 0:
        raise ValueError('Invalid pixel-to-world scale')
    white = material('K4_Phone_Porcelain', '#E6E7E3', .32, .16)
    face = material('K4_Phone_Plate', '#E1E4E2', .37, .11)
    cushion = material('K4_Phone_Cushion', '#B6B8B5', .62, .025)
    seam = material('K4_Phone_Seam', '#9DA39F', .60, .015)
    fabric = material('K4_Phone_InnerFabric', '#858D89', .83, 0)
    teal = material('K4_Phone_Teal', '#47BDB4', .32, .20)

    def emit(name, vertices, faces, mat):
        ob = mesh('K4_Headset_' + name, vertices, faces, mat)
        ob['kori_part'] = 'headset'
        ob['headset_revision'] = 'v4 hero / side volumetric'
        created.append(ob)
        return ob

    def revolve(name, center, normal, horizontal, vertical, profile, mat,
                y_ratio=.88, segments=96, closed=False):
        # Profile is (oval radius, axial depth) in reference-pixel units.
        # Radius zero becomes one pole, avoiding coincident degenerate rings.
        vertices, rings, faces = [], [], []
        for radius, depth in profile:
            ring = []
            count = 1 if radius == 0 else segments
            for k in range(count):
                a = 2 * math.pi * k / segments
                p = center + unit * (normal * depth +
                    horizontal * (radius * y_ratio * math.cos(a)) +
                    vertical * (radius * math.sin(a)))
                ring.append(len(vertices))
                vertices.append(tuple(p))
            rings.append(ring)
        pairs = list(zip(rings[:-1], rings[1:]))
        if closed:
            pairs.append((rings[-1], rings[0]))
        for ra, rb in pairs:
            for k in range(segments):
                j = (k + 1) % segments
                if len(ra) == 1:
                    faces.append((ra[0], rb[k], rb[j]))
                elif len(rb) == 1:
                    faces.append((ra[k], rb[0], ra[j]))
                else:
                    faces.append((ra[k], rb[k], rb[j], ra[j]))
        return emit(name, vertices, faces, mat)

    def strap(name, path, half_width, half_depth, mat):
        # Rounded-rectangle cross section: broad strap, never a round cable.
        vertices, faces = [], []
        count = 24
        for i, point in enumerate(path):
            tangent = (path[min(i + 1, len(path)-1)] -
                       path[max(0, i-1)]).normalized()
            across = Vector((0, 1, 0))
            radial = tangent.cross(across).normalized()
            for j in range(count):
                a = 2 * math.pi * j / count
                c, s = math.cos(a), math.sin(a)
                c = math.copysign(abs(c)**.48, c)
                s = math.copysign(abs(s)**.48, s)
                vertices.append(tuple(point + unit *
                    (radial * (half_width*c) + across * (half_depth*s))))
        for i in range(len(path)-1):
            for j in range(count):
                a = i*count+j
                b = i*count+(j+1)%count
                faces.append((a, b, b+count, a+count))
        faces.extend((tuple(range(count-1, -1, -1)),
                      tuple((len(path)-1)*count+j for j in range(count))))
        return emit(name, vertices, faces, mat)

    try:
        for side, label, px, dot_x in ((-1, 'L', 236, 211), (1, 'R', 660, 685)):
            center = pixel(px, 447, -.005)
            # Slight forward splay gives a real outer face in both hero and side.
            normal = Vector((side*.966, -.245, .080)).normalized()
            horizontal = Vector((.245*side, .966, 0)).normalized()
            vertical = normal.cross(horizontal).normalized()
            if vertical.z < 0:
                vertical = -vertical
            horizontal = vertical.cross(normal).normalized()
            # Molded housing and a separate seated plate; lip is higher than plate.
            revolve(label+'_Shell', center, normal, horizontal, vertical,
                    [(0,-8),(57,-8),(66,-7),(70,-4),(71,0),
                     (70.7,8),(68.8,16),(66,20),(63,21),
                     (61.5,19.5),(61.5,17),(0,17)], white)
            revolve(label+'_RecessGasket', center, normal, horizontal, vertical,
                    [(60.5,17.3),(61.5,17.4),(62,18.1),(61.5,18.8),
                     (60.5,18.8)], seam, closed=True)
            revolve(label+'_InsetPlate', center, normal, horizontal, vertical,
                    [(0,16.9),(57,16.9),(60,17.3),(61,18.1),
                     (60.6,18.8),(58.5,19.4),(48,19.9),(0,20.0)], face)
            # Thick soft annulus with a recessed inner opening, not a dark solid torus.
            revolve(label+'_Padding', center, normal, horizontal, vertical,
                    [(47,-8.2),(63,-8.2),(70,-10),(73,-15),(74,-23),
                     (73,-31),(69,-36),(62,-38),(52,-37),(46,-33),
                     (43,-25),(43,-17),(45,-11)], cushion, closed=True)
            # A single fine welt follows the manufacturing join; no zebra wrinkles.
            revolve(label+'_PadWelt', center, normal, horizontal, vertical,
                    [(72.2,-13.0),(73.1,-13.3),(73.4,-14.0),
                     (73.1,-14.7),(72.2,-14.9)], seam, closed=True)
            revolve(label+'_InnerFabric', center, normal, horizontal, vertical,
                    [(0,-11),(43,-11),(45,-13),(43,-15),(0,-15)], fabric)
            # Intersect the hero landmark ray with the outer disk plane. Unlike v3,
            # the accent is seated on the face, not attached to its anterior rim.
            ray_a = pixel(dot_x, 413, -1)
            ray_b = pixel(dot_x, 413, 1)
            direction = ray_b-ray_a
            denominator = direction.dot(normal)
            if abs(denominator) < 1e-8:
                raise ValueError('Cup plane is parallel to the reference ray')
            plane = center + normal*(20.1*unit)
            dot_center = ray_a + direction*((plane-ray_a).dot(normal)/denominator)
            # Bound the landmark correction to the face; retain side top-center.
            delta = dot_center - plane
            h = max(-14, min(14, delta.dot(horizontal)/unit))
            v = max(26, min(38, delta.dot(vertical)/unit))
            dot_center = plane + unit*(horizontal*h + vertical*v)
            revolve(label+'_TealButton', dot_center, normal, horizontal, vertical,
                    [(0,-.4),(5.5,-.4),(6.8,.7),(7,2.5),(6.6,4.0),
                     (5.4,5.4),(3,6.4),(0,6.8)], teal, y_ratio=1, segments=48)
            # A short rounded receiver and a narrower sliding tongue join the band.
            slider_x = 218 if side < 0 else 678
            strap(label+'_SliderReceiver',
                  [pixel(slider_x + side*(i/20)*1.5, 335+i*2.5, -.005)
                   for i in range(21)], 10.5, 24, white)
            strap(label+'_SliderTongue',
                  [pixel(slider_x-side*6*math.sin(math.pi*i/48),
                         264+i*1.7, -.005) for i in range(49)], 5.0, 19, face)

        # Analytic arc, shared cross section, symmetric in the locked hero camera.
        # The outer crown is y~108; side ends y~273 meet the exposed slider.
        arc = [pixel(448 + 239*math.cos(a), 362 - 245*math.sin(a), -.005)
               for a in [.37+(math.pi-.74)*i/128 for i in range(129)]]
        strap('CrownBand', arc, 9.0, 25, white)
        # A discreet grey lining on the underside, not an exposed black stripe.
        lining = [pixel(448 + 231*math.cos(a), 362 - 237*math.sin(a), -.005)
                  for a in [.42+(math.pi-.84)*i/112 for i in range(113)]]
        strap('CrownLining', lining, 2.0, 21, cushion)
    except Exception:
        # Never leave a half-build tagged hair, or erase the prior headset on error.
        for ob in reversed(created):
            data = ob.data
            bpy.data.objects.remove(ob, do_unlink=True)
            if data.users == 0:
                bpy.data.meshes.remove(data)
        raise
    for ob in old:
        # Remove from this working scene only if linked elsewhere too.
        other_scenes = [sc for sc in bpy.data.scenes if sc != scene and ob.name in sc.objects]
        if other_scenes:
            for collection in list(ob.users_collection):
                if collection.name in scene.collection.children_recursive or collection == scene.collection:
                    collection.objects.unlink(ob)
        else:
            bpy.data.objects.remove(ob, do_unlink=True)
    return created
