# Python / Blender 4.5 / incremental reference-traced Kori head refinement, preserving v3.
import bpy, math, json, os
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
BASE='D:/PLER/video/kori'
OUT=BASE+'/blender/v4'
os.makedirs(OUT,exist_ok=True)

def srgb(h):
    c=[int(h[i:i+2],16)/255 for i in (1,3,5)]
    return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in c)+(1,)

def material(name,color,rough=.4,coat=.15):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name);m.use_nodes=True
    n=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    n.inputs['Base Color'].default_value=srgb(color);n.inputs['Roughness'].default_value=rough
    n.inputs['Coat Weight'].default_value=coat;m.diffuse_color=srgb(color)
    return m

def mesh(name,vs,fs,mat):
    me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update()
    ob=bpy.data.objects.new(name,me);bpy.data.collections['Kori'].objects.link(ob);me.materials.append(mat)
    import bmesh
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    for f in me.polygons:f.use_smooth=True
    ob['kori_part']='hair';return ob

def interp(points,t):
    n=len(points)-1;f=t*n;i=min(int(f),n-1);u=f-i
    p0=Vector(points[max(i-1,0)]);p1=Vector(points[i]);p2=Vector(points[i+1]);p3=Vector(points[min(i+2,n)])
    return .5*((2*p1)+(-p0+p2)*u+(2*p0-5*p1+4*p2-p3)*u*u+(-p0+3*p1-3*p2+p3)*u*u*u)

def pixel(px,py,y):
    sc=bpy.context.scene;cam=sc.camera
    frame=cam.data.view_frame(scene=sc)
    left=min(p.x for p in frame);right=max(p.x for p in frame)
    bottom=min(p.y for p in frame);top=max(p.y for p in frame);z=frame[0].z
    direction=cam.matrix_world.to_quaternion()@Vector((left+(right-left)*px/896,bottom+(top-bottom)*(1-py/1200),z))
    return cam.location+direction*((y-cam.location.y)/direction.y)

def depth(px,py):
    p=pixel(px,py,0);center=pixel(448,324,0)
    # 3D depth is derived from skull volume, never a flat billboard.
    q=max(.035,1-(p.x/.485)**2-((p.z-center.z)/.45)**2)
    return -.415*math.sqrt(q)

def clump(name,points,widths,thickness=.035,offset=0):
    steps=80;rad=32;vs=[];fs=[]
    for i in range(steps+1):
        t=i/steps;c=interp(points,t);c0=interp(points,max(0,t-.005));c1=interp(points,min(1,t+.005))
        d=(c1-c0).normalized();normal=Vector((-d.y,d.x))
        f=t*(len(widths)-1);j=min(int(f),len(widths)-2);u=f-j
        w=interp([(v,0) for v in widths],t).x
        w=max(.16,w)
        y=depth(c.x,c.y)+offset
        h=thickness*(.30+.70*math.sin(math.pi*t)**.5)*min(1,(1-t)*12+.04)
        for k in range(rad):
            a=k*2*math.pi/rad;xy=c+normal*(math.cos(a)*w)
            # Projected outline remains traceable while the crown rolls over the skull.
            p=pixel(xy.x,xy.y,y-math.sin(a)*h)
            vs.append(tuple(p))
    for i in range(steps):
        for k in range(rad):
            a=i*rad+k;b=i*rad+(k+1)%rad;fs.append((a,b,b+rad,a+rad))
    fs.append(tuple(range(rad-1,-1,-1)));fs.append(tuple(steps*rad+k for k in range(rad)))
    ob=mesh(name,vs,fs,material('K4_Hair','#DCD9C9',.36,.22))
    sub=ob.modifiers.new('Smooth sculpted clump','SUBSURF');sub.levels=1;sub.render_levels=2
    ob['reference_points']=json.dumps(points);return ob

def prepare():
    bpy.ops.wm.open_mainfile(filepath=BASE+'/blender/kori-v3.blend')
    sc=bpy.context.scene;sc.render.resolution_x=896;sc.render.resolution_y=1200;sc.render.resolution_percentage=70
    sc.cycles.samples=48;sc.cycles.use_denoising=True
    pivot=Vector((0,0,1.775))
    xform=Matrix.Translation((0,0,-.09))@Matrix.Translation(pivot)@Matrix.Scale(.94,4)@Matrix.Translation(-pivot)
    for ob in list(sc.objects):
        if ob.get('kori_part') in ('face','hair','headset'):ob.matrix_world=xform@ob.matrix_world
    # Keep the existing rear locks and scalp as underlying volumes, remove only front shell.
    old=bpy.data.objects.get('Kori_Hair')
    if old:
        bpy.data.objects.remove(old,do_unlink=True)
    bpy.context.view_layer.update()
    # Rear and side clumps are volumetric, arranged around the scalp rather than camera cards.
    center=pixel(448,324,0)
    mat=material('K4_Hair','#DCD9C9',.36,.22)
    for ob in [bpy.data.objects.get('Kori_HairCap')]:
        if ob: ob.data.materials.clear();ob.data.materials.append(mat)
    for k in range(15):
        phi=.92+(2*math.pi-1.84)*k/14
        pts=[]
        for j in range(6):
            theta=.10+(1.90-.10)*j/5
            p=center+Vector((.445*math.sin(theta)*math.sin(phi),-.385*math.sin(theta)*math.cos(phi),.445*math.cos(theta)))
            pts.append(p)
        vv=[];ff=[];N=60;R=24
        for j in range(N+1):
            t=j/N;c=interp(pts,t);tangent=(interp(pts,min(1,t+.01))-interp(pts,max(0,t-.01))).normalized()
            n=(c-center);n=(n-tangent*n.dot(tangent)).normalized();b=tangent.cross(n)
            w=.081*math.sin(math.pi*(.05+.95*t))**.55+.001
            h=.032*math.sin(math.pi*(.05+.95*t))**.5+.001
            for q in range(R):
                a=q*2*math.pi/R;vv.append(tuple(c+b*math.cos(a)*w+n*math.sin(a)*h))
        for j in range(N):
            for q in range(R):
                a=j*R+q;b=j*R+(q+1)%R;ff.append((a,b,b+R,a+R))
        ff.append(tuple(range(R-1,-1,-1)));ff.append(tuple(N*R+q for q in range(R)))
        ob=mesh('K4_Hair_Back_%02d'%k,vv,ff,mat)
        sub=ob.modifiers.new('Smooth locks','SUBSURF');sub.levels=1;sub.render_levels=2
    # Hero bangs: traced individually, varied widths, asymmetric sweep, no radial repeated teeth.
    specs=[
      ('UnderL1',[(419,140),(320,205),(279,290),(280,353),(291,397)],[10,35,29,24,.3],.026,.028),
      ('UnderL2',[(432,138),(371,211),(333,291),(333,351),(347,388)],[10,30,28,23,.3],.027,.012),
      ('UnderL3',[(441,136),(409,211),(382,289),(381,350),(396,378)],[10,30,28,25,.3],.027,.008),
      ('UnderR1',[(471,137),(517,210),(542,286),(540,345),(500,378)],[10,35,35,27,.3],.027,.010),
      ('UnderR2',[(494,142),(552,212),(590,289),(582,347),(556,376)],[10,32,33,25,.3],.027,.019),
      ('TempleL',[(412,150),(310,180),(253,259),(246,334),(276,401)],[4,23,25,22,.3],.027,.012),
      ('OuterL',[(426,143),(351,188),(302,270),(290,344),(307,391)],[5,30,29,21,.3],.039,-.012),
      ('MidL',[(437,139),(380,197),(352,278),(346,345),(367,383)],[5,30,30,23,.3],.039,-.022),
      ('InnerL',[(444,137),(408,205),(394,284),(396,350),(415,389)],[9,31,33,25,.3],.037,-.027),
      ('CenterUnder',[(448,133),(437,205),(430,282),(431,348),(435,396)],[9,30,34,26,.3],.036,-.032),
      ('OuterR',[(535,162),(593,212),(629,280),(630,347),(603,396)],[4,27,25,21,.3],.03,.006),
      ('MidR',[(501,145),(552,205),(574,283),(569,348),(540,386)],[4,30,30,22,.3],.038,-.015),
      ('InnerR',[(473,139),(510,202),(526,281),(517,348),(480,392)],[5,32,34,24,.3],.040,-.029),
      ('HeroSweep',[(459,132),(484,205),(494,276),(483,341),(452,401)],[10,39,41,31,.3],.041,-.043),
      ('CurlOverlay',[(448,133),(425,209),(432,277),(447,315),(462,335)],[6,18,18,11,.2],.013,-.095)
    ]
    for name,pts,widths,h,off in specs:clump('K4_Hair_'+name,pts,widths,h,off)
    # Stable reference asset inside Blender, hidden from render.
    img=bpy.data.images.load(BASE+'/kori-hero.jpg',check_existing=True)
    if not bpy.data.objects.get('REF_Kori_Hero'):
        ref=bpy.data.objects.new('REF_Kori_Hero',None);sc.collection.objects.link(ref);ref.empty_display_type='IMAGE';ref.data=img;ref.hide_render=True;ref.hide_viewport=True
    sc['reference']='kori-hero.jpg';sc['revision']='v4 WORK IN PROGRESS - traced hair pass'
    bpy.ops.wm.save_as_mainfile(filepath=OUT+'/kori-v4-hair.blend')
    print('KORI_V4_HAIR_READY',len(sc.objects),flush=True)

if __name__=='__main__':prepare()
