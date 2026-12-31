# Close pictures of the landing, firm beside soft: blender -b FILE -P softfilm.py -- <part of 4>  -> renders/rig/soft/. Through ./softfilm.sh
import sys; HERE=__import__('os').path.dirname(__import__('os').path.abspath(__file__)); i=int(sys.argv[-1])
for f in('posing','film'): exec(open(f'{HERE}/{f}.py',encoding='utf8').read())
film(); store_swing(); [setattr(o,'hide_viewport',False) for o in bpy.data.objects if o.type=='MESH' and o.name!='Swing']
for k,(f,v,s) in enumerate([(f,v,s) for f in range(96,134) for v in(0,1) for s in(0,1)]):
    if k%4!=i: continue
    PB['head']['Softness']=float(s); rig.update_tag(); sc.frame_set(f); z=PB['torso'].matrix.translation.z; aim((-22,-90)[v],3,(0,(0,-.1)[v],5.1+(z-Z0 if 0 else 0)),(3.6,3.6)[v],480,480); snap(f'{HERE}/renders/rig/soft/{"fs"[v]}{s}_{f:03d}.png')
