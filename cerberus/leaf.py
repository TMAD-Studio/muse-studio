# How far cloth and skin come over the two gold leaves of her left hip, for every angle of the thigh:  blender -b FILE -P leaf.py [-- raw: without the lift]
import sys,os; HERE=os.path.dirname(os.path.abspath(__file__)); exec(open(HERE+'/posing.py',encoding='utf8').read())
from mathutils.bvhtree import BVHTree
D=bpy.data.objects; raw='raw' in sys.argv
if raw:
    for n in('DEF-leaf.L','DEF-belt.L'): rig.driver_remove(f'pose.bones["{n}"].location'); PB[n].location=(0,0,0)
def ev(n): o=D[n]; e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()); return np.array([v.co for v in e.data.vertices[:len(o.data.vertices)]])
F={n:[tuple(p.vertices) for p in D[n].data.polygons] for n in('Shorts','Body','Shorts hem.L')}
A={}; reset()
for k,n,b,c,nn in(('leaf','Thigh cord.L','DEF-leaf.L',(.685,-.46,5.425),(.35,-.93,0)),('belt','Hip cord.L','DEF-belt.L',(.38,-.56,5.765),(.2,-.98,0))): P=np.array([v.co for v in D[n].data.vertices]); A[k]=(n,np.nonzero(np.linalg.norm(P-np.array(c),axis=1)<.13)[0][::9],b,Vector(nn).normalized())
for side in(0,20):
    for a in(0,20,30,40,50,60,70,84,95):
        reset(); turn('thigh.L','Y',-side) if side else 0; turn('thigh.L','X',-a); T=[BVHTree.FromPolygons([Vector(p) for p in ev(n)],f) for n,f in F.items()]; R=[]
        for k,(n,I,b,nn) in A.items():
            q=PB[b]; d=((q.matrix@q.bone.matrix_local.inverted()).to_3x3()@nn).normalized(); x=[]
            for p in ev(n)[I]: p=Vector(p); h=[t.ray_cast(p+d*.5,-d,1.)[3] for t in T]; h=[.5-y for y in h if y is not None]; x.append(max(h) if h else -.5)
            R.append(f'{k}: most {max(x):.3f} middle {np.median(x):.3f} direction {tuple(round(v,2) for v in d)}')
        s=PB['DEF-thigh.L'].matrix.to_quaternion().rotation_difference(PB['STILL-thigh.L'].matrix.to_quaternion()).angle; print(f'LEAF side {side} up {a} ({s:.2f} rad)',' | '.join(R))
