# The test film's movement: she looks over one shoulder, whips round to the other, comes back and hops. exec after posing.py, then film(). 24 pictures a second; 1 unit = .165 m, so gravity is .102 units per picture squared.
# Order of a turn: eyes, head, chest, hips, then the arms trail and swing past. Hop: crouch with arms back, legs push, true throw curve in the air, toes first, sink, settle; arms late.
import numpy as np
END=168; G_=59.4/24**2; UP,DOWN,HIGH=104,112,.25                                                 # leaves the ground, lands, height of the body at both
def curve(keys):
    "smooth through (picture, value), no overshoot"
    x,y=map(np.array,zip(*keys)); x=x.astype(float); h=np.diff(x); d=np.diff(y)/h; m=np.zeros(len(x)); 
    for i in range(1,len(x)-1): m[i]=0 if d[i-1]*d[i]<=0 else 2*d[i-1]*d[i]/(d[i-1]+d[i])
    def f(t):
        t=min(max(t,x[0]),x[-1]); i=min(int(np.searchsorted(x,t,'right'))-1,len(h)-1); u=(t-x[i])/h[i]; return float((1+2*u)*(1-u)**2*y[i]+u*(1-u)**2*h[i]*m[i]+u*u*(3-2*u)*y[i+1]+u*u*(u-1)*h[i]*m[i+1])
    return f
def turns(lag,a,b,c=0.): return[(1,0),(12+lag,0),(22+lag*1.4,a),(46+lag,a),(56+lag*1.4,b),(76+lag,b),(88+lag,c)]
K=dict(eyes=curve([(1,0),(9,0),(12,.9),(20,.5),(42,.5),(45,-.9),(54,-.4),(72,-.4),(76,0)]),
 head=curve(turns(0,24,-24)),chest=curve(turns(2,16,-16)),hips=curve(turns(4,12,-12)),
 z=curve([(1,0),(6,.012),(22,0),(34,.012),(47,-.05),(58,0),(88,0),(99,-.85),(UP,HIGH)]),z2=curve([(DOWN,HIGH),(DOWN+4,-.72),(DOWN+7,-.68),(DOWN+15,.03),(DOWN+24,0)]),
 y=curve([(1,0),(88,0),(99,.42),(UP,-.02),(DOWN,.05),(DOWN+5,.36),(DOWN+15,-.01),(DOWN+24,0)]),
 lean=curve([(1,0),(88,0),(99,17),(UP,2),(108,-3),(DOWN,4),(DOWN+6,15),(DOWN+16,-1),(DOWN+26,0)]),
 bow=curve([(1,0),(90,0),(101,15),(UP+2,-4),(108,-2),(DOWN+1,5),(DOWN+7,14),(DOWN+18,-1),(DOWN+28,0)]),
 nod=curve([(1,0),(88,0),(98,-22),(UP,-4),(109,6),(DOWN+2,-8),(DOWN+7,-20),(DOWN+19,2),(DOWN+30,0)]),
 arm=curve([(1,0),(90,0),(101,38),(UP+3,-34),(110,-40),(DOWN+3,-28),(DOWN+9,16),(DOWN+18,-5),(DOWN+28,0)]),
 elbow=curve([(1,0),(90,0),(101,-22),(UP+4,-78),(DOWN+2,-70),(DOWN+10,-18),(DOWN+20,-6),(DOWN+30,0)]),
 wide=curve([(1,0),(90,0),(101,6),(UP+3,18),(110,24),(DOWN+4,16),(DOWN+12,4),(DOWN+26,0)]),
 trail=curve([(1,0),(13,0),(20,-9),(29,5),(37,0),(47,0),(54,13),(64,-7),(74,0),(79,-5),(90,2),(97,0)]),
 toe=curve([(1,0),(100,0),(UP,20),(108,34),(DOWN-1,24),(DOWN+2,0)]),tuck=curve([(1,0),(UP,0),(108,.2),(DOWN,0)]),
 blink=curve([(1,0),(11,0),(14,1),(18,0),(45,0),(48,1),(52,0),(DOWN+2,0),(DOWN+4,.8),(DOWN+8,0)]))
def height(f): return K['z'](f) if f<=UP else K['z2'](f) if f>=DOWN else HIGH+.5*G_*(f-UP)*(DOWN-f)
def film():
    global upd; H=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_viewport]; PB['head']['Outlines while posing']=0.
    for o in H: o.hide_viewport=True                                                              # only the skeleton is needed while keying
    pose('sheet'); used=['torso','hips','chest_fk','head','eyes']+[n+'.'+L for n in('upperarm_fk','forearm_fk','hand_fk','foot_ik') for L in'LR']; rest={n:PB[n].matrix_basis.copy() for n in used}
    for n in used: PB[n].rotation_mode='QUATERNION'
    last={}
    for f in range(1,END+1):
        k={n:c(f) for n,c in K.items()}
        for n in used: PB[n].matrix_basis=rest[n]
        upd(); z=height(f); move('torso',y=k['y'],z=z); turn('torso','X',k['lean']); turn('hips','Z',k['hips']); turn('chest','Z',k['chest']); turn('chest','X',k['bow']); turn('head','Z',k['head']); turn('head','X',k['nod'])
        for L,s in(('L',1),('R',-1)):
            turn('upperarm.'+L,'X',k['arm']-(k['lean']+k['bow'])*.6*(k['arm']>=0)); turn('upperarm.'+L,'Y',-s*k['wide']); turn('upperarm.'+L,'Z',k['trail']); turn('forearm.'+L,'X',k['elbow']+.0*s); turn('hand.'+L,'Z',k['trail']*.6); turn('hand.'+L,'X',-.12*k['arm'])
            q=PB['foot_ik.'+L]; T=Vector((s*.49,-.62,.12)); q.matrix=Matrix.Translation(T+Vector((0,0,max(0,z-HIGH)+k['tuck'])))@Matrix.Rotation(math.radians(k['toe']),4,'X')@Matrix.Translation(-T)@q.matrix; upd()      # about the ball of the foot
        face(look=(k['eyes'],0),Blink=k['blink'])
        for n in used:
            p=PB[n]; r=p.rotation_quaternion
            if n in last and r.dot(last[n])<0: p.rotation_quaternion=-r
            last[n]=p.rotation_quaternion.copy(); p.keyframe_insert('rotation_quaternion',frame=f); p.keyframe_insert('location',frame=f)
        PB['head'].keyframe_insert('["Blink"]',frame=f)
    for o in H: o.hide_viewport=False
    sc.frame_start=1; sc.frame_end=END; sc.frame_set(1); upd()
