# Does the gold hip cord lie ON the thigh when the hip bends? blender -b FILE -P cord.py [-- film: in the test film instead of for every angle]. Left side: how far the front of the cord would have to move along (0,-.5,.87) (hips) to come out of skin, shorts and boot. 0: it lies outside.
import os; HERE=os.path.dirname(os.path.abspath(__file__)); exec(open(HERE+'/posing.py',encoding='utf8').read())
from mathutils.bvhtree import BVHTree
D=bpy.data.objects; C=D['Hip cord.L']; P0=np.array([v.co for v in C.data.vertices]); I=np.nonzero(P0[:,1]<.05)[0][::5]; F={n:[tuple(p.vertices) for p in D[n].data.polygons] for n in('Shorts','Body','Shorts hem.L','Boot.L','Boot trim.L')}; u0=Vector((0,-.5,.87)).normalized()
def ev(n): e=D[n].evaluated_get(bpy.context.evaluated_depsgraph_get()).data; a=np.empty(len(e.vertices)*3,'f'); e.vertices.foreach_get('co',a); return a.reshape(-1,3)[:len(D[n].data.vertices)]
def sunk(t):
    q=PB['DEF-hips']; u=((q.matrix@q.bone.matrix_local.inverted()).to_3x3()@u0).normalized(); T=[BVHTree.FromPolygons(ev(n).tolist(),f) for n,f in F.items()]; c=ev('Hip cord.L'); o=[]
    for i in I:
        p=Vector(c[i].tolist()); h=[t.ray_cast(p+u*.7,-u,.7)[3] for t in T]; h=[.7-x for x in h if x is not None]; o.append(max(h) if h else 0.)
    o=np.array(o); k=o>.02; x=P0[I]; s=PB['DEF-thigh.L'].matrix.to_quaternion().rotation_difference(PB['STILL-thigh.L'].matrix.to_quaternion()).angle; print(f'CORD {t} ({min(s,6.2832-s):.2f} rad) sunk {k.mean()*100:.0f} % most {o.max():.2f}','| by x:',[(float(round(v,2)),round(float(o[(x[:,0]>=v)&(x[:,0]<v+.15)].max(initial=0)),2)) for v in np.arange(.1,1.2,.15)])
import sys
if sys.argv[-1]=='film':
    exec(open(HERE+'/film.py',encoding='utf8').read()); M=[o for o in D if o.type=='MESH' and not o.hide_viewport]; film(); store_swing(); [setattr(o,'hide_viewport',False) for o in M if o.name in F or o is C]
    for f in range(94,140,3): sc.frame_set(f); sunk(f'picture {f}')
else:
    for side in(0,20):
        for a in(0,20,30,40,50,60,70,84,95): reset(); turn('thigh.L','Y',-side) if side else 0; turn('thigh.L','X',-a); upd(); sunk(f'side {side} up {a}')
