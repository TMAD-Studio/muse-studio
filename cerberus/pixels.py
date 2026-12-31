# The same pictures from the approved file and the rigged one: blender -b FILE -P pixels.py -- <name> [angles]; python pixels.py --compare a b
import os,sys; HERE=os.path.dirname(os.path.abspath(__file__)); O=HERE+'/renders/rig/px_'; A=(0,-38,38,-54,-60,-90,180)
if '--compare' in sys.argv:
    import numpy as np; from PIL import Image
    a,b=sys.argv[-2:]
    for v in A:
        p,q=[np.asarray(Image.open(f'{O}{n}_{v}.png').convert('RGBA')).astype(int) for n in(a,b)]; d=np.abs(p-q).max(2); print(f'PIXELS {v:4d}: {100*(d>12).mean():.3f} % differ, largest {d.max()}')
else:
    import bpy,math; from mathutils import Vector,Matrix
    exec(open(HERE+'/facing.py',encoding='utf8').read()); n=sys.argv[sys.argv.index('--')+1]; sc=bpy.context.scene; cam=bpy.data.objects['Camera']; so=bpy.data.objects['Sun']; rigged=bool(bpy.data.objects['Head'].data.shape_keys.animation_data)
    for v in A:
        a=math.radians(v); d=Vector((math.sin(a),-math.cos(a),0)); cam.location=Vector((0,0,4.93))+d*30; cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); cam.data.type='ORTHO'; cam.data.ortho_scale=11; sc.render.resolution_x=900; sc.render.resolution_y=1700
        if not rigged:
            so.rotation_euler=(-(Matrix.Rotation(a+math.radians(-32),3,'Z')@Vector((0,-1,.95)))).to_track_quat('-Z','Y').to_euler()
            for o in bpy.data.objects:
                if o.type=='MESH' and o.data.shape_keys:
                    for i,k in KEYS.items():
                        if k in o.data.shape_keys.key_blocks: o.data.shape_keys.key_blocks[k].value=weights(v)[i]
        sc.render.filepath=f'{O}{n}_{v}.png'; bpy.ops.render.render(write_still=True)
