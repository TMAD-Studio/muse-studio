# Opens cerberus.blend, sets the face shape for one angle and saves a copy: blender -b cerberus.blend -P at_angle.py -- <deg> <copy.blend>. For inside.sh.
import bpy,sys,os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'facing.py'),encoding='utf8').read())
d,out=sys.argv[sys.argv.index('--')+1:]; W=weights(float(d))
for o in bpy.data.objects:
    if o.type!='MESH' or not o.data.shape_keys: continue
    o.data.shape_keys.animation_data_clear(); kb=o.data.shape_keys.key_blocks                                    # the rig's drivers follow the file's own camera; here the angle is given
    for k in kb[1:]: k.value=0
    for k,n in KEYS.items():
        if n in kb: kb[n].value=W[k]
bpy.ops.wm.save_as_mainfile(filepath=out,copy=True,compress=False)
