# Python / Blender 4.5 / export and multi-view verification of the Kori v3 scene.
import bpy, json, math, os
from mathutils import Vector
BASE = 'D:/PLER/video/kori'
bpy.ops.wm.open_mainfile(filepath=BASE+'/blender/kori-v3.blend')
sc=bpy.context.scene
# Export actual evaluated geometry, including drawstrings and candy seam curves.
bpy.ops.object.select_all(action='DESELECT')
exported=[]
for ob in sc.objects:
    if ob.get('kori_part') and ob.get('kori_part')!='studio' and ob.type in {'MESH','CURVE'}:
        ob.select_set(True); exported.append(ob)
bpy.context.view_layer.objects.active=exported[0]
# Curves need conversion because glTF's selection filter otherwise skips them.
bpy.ops.object.convert(target='MESH')
for ob in bpy.context.selected_objects:
    if ob.name=='Kori_Hair' and len(ob.data.polygons)>100000:
        mod=ob.modifiers.new('Web mesh reduction','DECIMATE');mod.ratio=.35
bpy.ops.export_scene.gltf(filepath=BASE+'/kori-blender-v3.glb',export_format='GLB',use_selection=True,export_apply=True,export_yup=True,export_cameras=False,export_lights=False,export_animations=False)
# Reload editable source so export conversions and reduction do not affect renders or source.
bpy.ops.wm.open_mainfile(filepath=BASE+'/blender/kori-v3.blend')
sc=bpy.context.scene;cam=sc.camera
sc.render.resolution_percentage=100;sc.cycles.samples=96
sc.render.filepath=BASE+'/kori-v3-front.png';bpy.ops.render.render(write_still=True)
original=(cam.location.copy(),cam.rotation_euler.copy(),cam.data.type,cam.data.lens)
cam.location=(0,-4.4,1.92);target=Vector((0,-.04,1.72));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=63
sc.render.resolution_x=1000;sc.render.resolution_y=1000
sc.render.filepath=BASE+'/kori-v3-closeup.png';bpy.ops.render.render(write_still=True)
sc.render.resolution_x=672;sc.render.resolution_y=900;sc.cycles.samples=64
for name,loc in [('three-quarter',(4.4,-6.5,1.65)),('side',(7.3,-.08,1.52)),('back',(0,7.3,1.52))]:
    cam.location=loc;cam.data.lens=62;target=Vector((0,0,1.17));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=BASE+'/kori-v3-'+name+'.png';bpy.ops.render.render(write_still=True)
cam.location,cam.rotation_euler,cam.data.type,cam.data.lens=original
sc.render.resolution_x=896;sc.render.resolution_y=1200;sc.cycles.samples=96
sc.render.filepath=BASE+'/kori-v3-front.png'
bpy.ops.wm.save_as_mainfile(filepath=BASE+'/blender/kori-v3.blend')
print('KORI_V3_DELIVERED',len(sc.objects),os.path.getsize(BASE+'/kori-blender-v3.glb'),flush=True)
