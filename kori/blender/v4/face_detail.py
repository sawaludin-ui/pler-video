# Python / Blender 4.5 / rounded facial volumes and separate surface-conforming bored eyes.
import bpy,math
from mathutils import Vector

def build_face(api):
    pixel=api['pixel'];mesh=api['mesh'];mat=api['material'];srgb=api['srgb']
    for ob in list(bpy.data.objects):
        if ob.get('kori_part')=='face':bpy.data.objects.remove(ob,do_unlink=True)
    created=[]
    def made(ob):ob['kori_part']='face';created.append(ob);return ob
    # Rounded cranial section and soft cheek-to-chin transitions in hero image coordinates.
    profile=[(156,84,.27),(210,144,.34),(280,173,.395),(350,180,.425),(400,178,.425),(450,169,.402),(485,161,.365),(512,147,.325),(539,117,.25),(556,73,.15),(566,1,.01)]
    def section(y):
        i=next((j for j in range(len(profile)-1) if y<=profile[j+1][0]),len(profile)-2)
        a=profile[i];b=profile[i+1];t=max(0,min(1,(y-a[0])/(b[0]-a[0])))
        # Cubic Hermite with derivatives with respect to image y prevents faceted rings.
        vals=[]
        for c in (1,2):
            prev=profile[max(0,i-1)];nxt=profile[min(len(profile)-1,i+2)]
            m0=(b[c]-prev[c])/(b[0]-prev[0]);m1=(nxt[c]-a[c])/(nxt[0]-a[0]);h=b[0]-a[0]
            vals.append((2*t**3-3*t*t+1)*a[c]+(t**3-2*t*t+t)*h*m0+(-2*t**3+3*t*t)*b[c]+(t**3-t*t)*h*m1)
        return max(1,vals[0]),max(.008,vals[1])
    def bulge(x,y):
        nose=.061*math.exp(-((x-451)/15)**2-((y-472)/15)**2)
        bridge=.015*math.exp(-((x-451)/10)**2-((y-447)/28)**2)
        cheeks=sum(.027*math.exp(-((x-c)/44)**2-((y-487)/27)**2) for c in (322,574))
        sockets=sum(-.014*math.exp(-((x-c)/43)**2-((y-432)/24)**2) for c in (353,544))
        muzzle=.013*math.exp(-((x-446)/28)**2-((y-526)/17)**2)
        return nose+bridge+cheeks+sockets+muzzle
    def surface(x,y):
        w,d=section(y);r=max(0,1-((x-448)/w)**2)
        return -.005-d*r**.34-bulge(x,y)
    vs=[];fs=[];colors=[];N=164;R=192
    skin=mat('K4_Skin','#EED0B7',.44,.13)
    bs=next(n for n in skin.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Subsurface Weight'].default_value=.055;bs.inputs['Subsurface Scale'].default_value=.025
    bs.inputs['Specular IOR Level'].default_value=.28
    base=srgb('#EED0B7');blush=srgb('#E5A69A')
    for j in range(N+1):
        y=156+(566-156)*j/N;w,d=section(y)
        for k in range(R):
            a=k*2*math.pi/R;co=math.cos(a);x=448+w*math.sin(a)
            yy=-.005-(d*max(0,co)**.68 if co>=0 else d*co*.90)
            if co>0:yy-=bulge(x,y)*co**.4
            vs.append(tuple(pixel(x,y,yy)))
            amount=.15*sum(math.exp(-((x-c)/35)**2-((y-490)/22)**2) for c in (316,580))*max(co,0)
            colors.append(tuple(base[i]*(1-amount)+blush[i]*amount for i in range(3))+(1,))
    for j in range(N):
        for k in range(R):
            a=j*R+k;b=j*R+(k+1)%R;fs.append((a,b,b+R,a+R))
    fs.append(tuple(range(R-1,-1,-1)));fs.append(tuple(N*R+k for k in range(R)))
    head=made(mesh('K4_Head_Sculpt',vs,fs,skin))
    attr=head.data.color_attributes.new(name='SkinBlush',type='FLOAT_COLOR',domain='POINT')
    for dst,c in zip(attr.data,colors):dst.color=c
    vcol=skin.node_tree.nodes.new('ShaderNodeVertexColor');vcol.layer_name='SkinBlush';skin.node_tree.links.new(vcol.outputs['Color'],bs.inputs['Base Color'])
    sub=head.modifiers.new('Facial surface refinement','SUBSURF');sub.levels=1;sub.render_levels=1
    # Individual materials allow the eye to stay crisp instead of diffusion through skin texture.
    sclera=mat('K4_Sclera','#EEEAE2',.48,.10)
    rim=mat('K4_IrisRim','#3C4B54',.45,.10)
    iris=mat('K4_Iris','#6E858F',.45,.12)
    inner=mat('K4_IrisLower','#91A2AA',.47,.10)
    pupil=mat('K4_Pupil','#253038',.43,.13)
    lid=mat('K4_UpperLid','#28211E',.42,.14)
    lower=mat('K4_LowerLid','#827165',.5,.05)
    brow=mat('K4_Brow','#A69B84',.65,0)
    def eye_surface(x,y,cx):
        q=max(0,1-((x-cx)/46)**2-((y-418)/44)**2)
        return surface(x,y)-.003-.009*q
    def disc(name,cx,cy,rx,ry,material,eye_cx,offset=.001,clip=418):
        # Clipped circular/elliptic eye component, closed boundary starts on upper lid.
        S=128;L=12;v=[];f=[]
        for ring in range(L+1):
            r=max(.00001,ring/L)
            for k in range(S):
                a=k*2*math.pi/S;x=cx+rx*r*math.cos(a);y=max(clip,cy+ry*r*math.sin(a))
                v.append(tuple(pixel(x,y,eye_surface(x,y,eye_cx)-offset)))
        for i in range(L):
            for k in range(S):
                a=i*S+k;b=i*S+(k+1)%S;f.append((a,b,b+S,a+S))
        ob=made(mesh(name,v,f,material));return ob
    def curve(name,pts,radius,material):
        cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.resolution_u=12;cu.bevel_depth=radius;cu.bevel_resolution=5;cu.use_fill_caps=True
        sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
        for p,c in zip(sp.points,pts):p.co=(*c,1)
        ob=bpy.data.objects.new(name,cu);bpy.data.collections['Kori'].objects.link(ob);cu.materials.append(material);return made(ob)
    for side,cx,icx in [('L',353,360),('R',544,537)]:
        disc('K4_EyeWhite_'+side,cx,418,44,43,sclera,cx,.001)
        disc('K4_IrisRim_'+side,icx,420,28,28,rim,cx,.0022)
        disc('K4_Iris_'+side,icx,420,24.7,24.7,iris,cx,.0031)
        disc('K4_IrisLower_'+side,icx,424,20.8,20.8,inner,cx,.0038)
        disc('K4_Pupil_'+side,icx,419,13,13,pupil,cx,.0048)
        # Soft cylindrical upper lid, round terminations, nearly straight bored expression.
        pts=[]
        for i in range(65):
            u=-1+2*i/64;x=cx+u*46;y=417-.8*(1-u*u)
            pts.append(pixel(x,y,eye_surface(x,y,cx)-.008))
        curve('K4_UpperLid_'+side,pts,.0055,lid)
        for p in (pts[0],pts[-1]):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,radius=.0055,location=p)
            ob=bpy.context.object;ob.name='K4_LidEnd_'+side;ob.data.materials.append(lid)
            for poly in ob.data.polygons:poly.use_smooth=True
            made(ob)
        pts=[]
        for i in range(81):
            a=.13+(math.pi-.26)*i/80;x=cx+44*math.cos(a);y=418+43*math.sin(a)
            pts.append(pixel(x,y,surface(x,y)-.002))
        curve('K4_LowerLid_'+side,pts,.0015,lower)
        pts=[]
        for i in range(40):
            u=-1+2*i/39;x=cx+u*40;y=382-3*(1-u*u)
            pts.append(pixel(x,y,surface(x,y)-.003))
        curve('K4_Brow_'+side,pts,.003,brow)
    # Small warm lip aperture, mostly obscured by the candy in the hero pose.
    lip=mat('K4_Lips','#CE9689',.49,.1)
    disc('K4_Mouth',446,531,12,5,lip,446,.001,clip=526)
    # Reference eyes contain no large anime sparkles; keep only physically lit sheen.
    return created
