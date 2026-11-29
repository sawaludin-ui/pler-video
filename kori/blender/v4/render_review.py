# Python / Blender 4.5 / render an existing checkpoint without editing the source.
import bpy,sys
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
tag=args[0] if args else 'review'
sc=bpy.context.scene;sc.render.resolution_percentage=100;sc.cycles.samples=64
sc.render.use_border=True;sc.render.use_crop_to_border=True
sc.render.border_min_x=170/896;sc.render.border_max_x=730/896
sc.render.border_min_y=1-590/1200;sc.render.border_max_y=1-80/1200
sc.render.filepath='D:/PLER/video/kori/blender/v4/'+tag+'-head.png';bpy.ops.render.render(write_still=True)
sc.render.use_border=False;sc.render.resolution_percentage=70;sc.cycles.samples=40
cam=sc.camera;cam.location=(4.0,-7.0,1.6);target=Vector((0,0,1.15));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
sc.render.filepath='D:/PLER/video/kori/blender/v4/'+tag+'-quarter.png';bpy.ops.render.render(write_still=True)
