# Flesh of thighs and belly: blender -b FILE -P soft.py -- drop|film|far. Changes nothing in FILE.
# drop: she drops and stops dead: overshoots, pictures until still. film: how far it moves in the test film, and whether a layer comes through the one above it (soft against firm, same picture). far: the same at the furthest shift, every direction, three poses.
import os,sys,time; HERE=os.path.dirname(os.path.abspath(__file__)); m=sys.argv[-1]
for f in('posing','film'): exec(open(f'{HERE}/{f}.py',encoding='utf8').read())
from mathutils.bvhtree import BVHTree
D=bpy.data.objects; H=PB['head']; H['Outlines while posing']=0.; S={'thigh.L':.08,'thigh.R':.08,'belly':.03,'hip.L':.08,'hip.R':.08}
UPON=[('Shorts','Body'),('Boot.L','Body'),('Shorts hem.L','Shorts'),('Shorts hem.L','Body'),('Boot trim.L','Boot.L'),('Boot trim.L','Body'),('Thigh strap.L','Boot.L'),('Thigh strap.L','Shorts'),('Thigh cord.L','Shorts'),('Thigh cord.L','Body'),('Shorts lines.L','Shorts'),('Boot lines.L','Boot.L'),('Bodice','Body'),('Bodice trim','Body'),('Belt','Body'),('Navel','Body'),('Hip plate.L','Shorts'),('Thigh strap.L','Body')]
F={n:[tuple(p.vertices) for p in D[n].data.polygons] for n in{b for _,b in UPON}}; NEED={n for q in UPON for n in q}; IX={}
def shift(n): q=PB['DEF-soft.'+n]; p=q.parent; return p.matrix.to_3x3().inverted()@(q.matrix.translation-(p.matrix@p.bone.matrix_local.inverted()@q.bone.head_local))
def shape():
    dg=bpy.context.evaluated_depsgraph_get(); P={}
    for n in NEED: e=D[n].evaluated_get(dg).data; a=np.empty(len(e.vertices)*3,'f'); e.vertices.foreach_get('co',a); P[n]=a.reshape(-1,3)[:len(D[n].data.vertices)].astype(float)
    return P
P0={n:np.array([v.co for v in D[n].data.vertices]) for n in NEED}; W={k:[0,0.,'',0.] for k in UPON}
for a,b in UPON: z=P0[a]; I=np.nonzero((z[:,2]>3.9)&(z[:,2]<7.))[0]; IX[a,b]=I[::max(1,len(I)//1500)]
def both(t,on,off):
    "each point of a layer against the spot under it when firm: how much of the gap does the shift take away?"
    on(); A=shape(); off(); B=shape(); dg=bpy.context.evaluated_depsgraph_get(); N_={}
    for n in{a for a,_ in UPON}: e=D[n].evaluated_get(dg).data; x=np.empty(len(e.vertices)*3,'f'); e.vertices.foreach_get('normal',x); N_[n]=x.reshape(-1,3)
    T={n:BVHTree.FromPolygons(B[n].tolist(),f) for n,f in F.items()}
    for a,b in UPON:
        c=0; w=W[a,b]; m_=0.
        for i in IX[a,b]:
            q,nn,k,d=T[b].find_nearest(B[a][i].tolist(),.12)
            if q is None or N_[a][i]@np.array(nn)<.2: continue      # only the side one can see
            f=list(F[b][k]); g=float((B[a][i]-np.array(q))@np.array(nn)); r=float(((A[a][i]-B[a][i])-(A[b][f]-B[b][f]).mean(0))@np.array(nn))
            if g>=-.002 and g+r<-.004: c+=1; m_=min(m_,g+r)
            w[3]=max(w[3],-r)
        if c>w[0]: w[:3]=[c,round(-m_,3),t]
def report():
    for k,(c,d,t,r) in W.items(): print('SOFT ',k[0],'over',k[1],'| points that sink in only when soft:',c,'of',len(IX[k]),'| how deep',d,t,'| gap shrinks by at most',round(r,3))
def keep(names):
    for o in D:
        if o.type=='MESH' and o.name not in names and o.name!='Swing': o.hide_viewport=True
if m=='drop':
    keep(()); pose('sheet'); H['Swing']=1.; q=PB['torso']; q.location=(0,0,0); w=q.matrix.copy(); O={n:[] for n in S}
    for f in range(1,60): q.matrix=Matrix.Translation((0,0,-.12*min(max(f-5,0),8)))@w; q.keyframe_insert('location',frame=f)
    for f in range(1,60):
        sc.frame_set(f)
        for n in S: O[n].append((PB['DEF-soft.'+n].matrix.translation-(PB['DEF-soft.'+n].parent.matrix@PB['DEF-soft.'+n].parent.bone.matrix_local.inverted()@PB['DEF-soft.'+n].bone.head_local)).z)
    for n,o in O.items(): o=np.array(o); print('SOFT drop',n,'before',round(float(abs(o[:5]).max()),5),'| down/up by picture after the stop',o[12:28].round(3).tolist(),'| at the end',round(float(o[-1]),5))
elif m=='film':
    keep(NEED); film(); [setattr(D[n],'hide_viewport',False) for n in NEED]; store_swing(); upd(); X={n:[] for n in S}; t=time.time()      # stored: switching Softness below would start the swing anew
    look={*range(48,62,4),*range(94,134,2)}
    for f in range(1,END+1):
        sc.frame_set(f); [X[n].append(shift(n).length) for n in S]
        if f in look:
            def st(v): H['Softness']=v; rig.update_tag(); upd()
            both(f'picture {f}',lambda:st(1.),lambda:st(0.)); st(1.)
    for n,x in X.items(): x=np.array(x); print('SOFT film',n,'most',round(float(x.max()),3),'at',int(x.argmax())+1,'| in the turns',round(float(x[:88].max()),3),'| at the end',round(float(x[-1]),4))
    report(); print('SOFT',round(time.time()-t),'s')
else:
    keep(NEED); H['Swing']=1.; C_={n:PB['DEF-soft.'+n].constraints['Soft'] for n in S}
    for c in C_.values(): c.mute=True
    for p in('sheet','sit','walk'):
        reset(); pose(p); upd()
        for ax in range(3):
            for s in(1,-1):
                def mv(k):
                    for n,l in S.items(): v=Vector((0,0,0)); v[ax]=s*l*k*C_[n].influence; b_=PB['DEF-soft.'+n]; b_.location=(b_.parent.matrix@b_.parent.bone.matrix_local.inverted()@b_.bone.matrix_local).to_3x3().inverted()@v
                    upd()
                both(f'{p}, axis {ax} {s:+d}',lambda:mv(1),lambda:mv(0))
    report()
