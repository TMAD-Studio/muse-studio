# Do the face drivers still say what facing.py says when the head is turned and tilted, and in a perspective camera?   blender -b FILE -P turned.py
import os; HERE=os.path.dirname(os.path.abspath(__file__)); exec(open(HERE+'/posing.py',encoding='utf8').read()); exec(open(HERE+'/facing.py',encoding='utf8').read()); rng=np.random.default_rng(1); H=bpy.data.objects['Head']; top=0; n=0
for i in range(40):
    pose('sheet'); x,y,z=rng.uniform(-25,25,3); turn('head','Z',z*2); turn('head','X',x); turn('head','Y',y); turn('chest','Z',y)
    for j in range(8):
        aim(rng.uniform(-180,180),rng.uniform(-25,25)); cam.data.type='PERSP' if j%2 else 'ORTHO'; upd(); q=PB['DEF-head']; R=(q.matrix@q.bone.matrix_local.inverted()); o=PB['VIEW_o'].matrix.translation; d=(cam.location-o) if j%2 else cam.matrix_world.to_3x3().col[2]; d=R.to_3x3().inverted()@d; W=weights(math.degrees(math.atan2(d.x,-d.y)))
        e=H.evaluated_get(bpy.context.evaluated_depsgraph_get()); top=max([top]+[abs(e[f'view {k}']-W[k]) for k in W]); n+=1
print(f'TURNED {n} views, largest difference {top:.5f}'); assert top<.01
