# Head, face, ears, hair and twin tails of Cerberus. Run through build.py in a namespace of its own, on the body from body.py.
# Local units: 108 px of references/head-*.png (.39 of the body's units). Chin z=0; front centre px 542, side view px 638. FY turns a side-view row into the front view's row (the side face is drawn a little smaller).
# The drawing's "45 degrees" is about 38 (fitted from ears, eyes, nose, chin): px 620 is the axis there.
SC=.39; OFF=np.array((0,-.17,8.26)); PX=108.; YAW=38
X=lambda px:(px-542)/PX
Z=lambda py:(518-py)/PX
Y=lambda px:-(px-638)/PX*(1. if px>638 else .88)
FY=lambda py:float(np.interp(py,[50,155,347,392,416,461,513],[56,148,360,402,429,465,518]))
sm=lambda x:float(ss(x))
class HM(M):
    def obj(s,name,mat,where,outline=.010,fix=True,rule='head'):
        s.v=[tuple(np.array(p)*SC+OFF) for p in s.v]; return add(M.obj(s,name,mat,where,outline,fix),rule)
LSK2=flat('Line face','5a2a26',True); LHR=flat('Line red hair','2e0f13',True); LGO=flat('Line gold','3a2418',True); LFU=flat('Line fur','6d4a48',True)
FSK=toon('Face skin','ecbda6',LSK2,lo=.05,hi=.11); HAIR=toon('Red hair','b08a92',LHR,lo=.20,hi=.28); FUR=toon('Ear fur','c9b0b0',LFU,lo=.2,hi=.3); GOLD=toon('Hair cord','9a7a70',LGO); PAINT=flat('Face paint')
sk=lin('f7d6bd')

# ---------- head: outline from the front view, middle line from the side view: z, half width, front, back
S=np.array([(-.012,.02,-.79,-.70),(.01,.08,-.83,-.55),(.07,.20,-.87,-.35),(.17,.365,-.89,-.05),(.26,.485,-.90,.10),(.35,.59,-.91,.25),(.54,.745,-.92,.45),(.72,.85,-.93,.60),(1.0,.935,-.94,.85),(1.3,.975,-.95,1.05),
 (1.8,1.04,-1.0,1.25),(2.3,1.04,-1.0,1.3),(2.8,.90,-.80,1.2),(3.10,.60,-.45,.9),(3.24,.3,-.05,.6),(3.30,.05,.15,.35)])
prof=[(513,722),(511,726),(508,729),(504,731),(498,733),(492,734.5),(486,737),(482,740),(478,743.5),(474,746),(468,747.5),(464,748),(461,750),(458,753.5),(455,756),(450,756.8),(446,757.2),(440,759.3),(434,762.2),(428,765.4),(423,768.2),(420,769.6),(417.5,769.9),(415,768.9),(410,764.4),(405,759.8),(400,755.7),(395,752.2),(389,748.8),(380,745.4),(370,744.5),(350,746)]
pz=np.array([Z(FY(r)) for r,_ in prof]); py=np.array([Y(p) for _,p in prof])
def mid(z): return float(np.interp(z,pz,py))
# how far forward the face still is (1 middle, 0 side) at these half widths, measured per view: rows are heights
TK=np.degrees(np.arcsin([0,.32,.56,.77,.87,.96,1.])); ZK=[0,.50,1.05,1.30,1.9,2.6]
FLAT=[(1,.97,.91,.80,.70,.52,0),(1,.97,.92,.84,.74,.54,0),(1,.95,.88,.77,.66,.47,0),(1,.93,.85,.745,.64,.46,0),(1,.95,.86,.72,.60,.42,0),(1,.95,.84,.66,.52,.33,0)]
NEAR=[(1,.97,.91,.80,.70,.52,0),(1,.97,.92,.85,.77,.60,0),(1,.95,.89,.82,.75,.62,0),(1,.94,.88,.79,.73,.62,0),(1,.95,.88,.77,.68,.52,0),(1,.95,.84,.66,.52,.33,0)]
SIDE_=[(1,.95,.86,.70,.58,.40,0),(1,.93,.83,.68,.57,.42,0),(1,.90,.78,.60,.50,.38,0),(1,.885,.757,.575,.48,.36,0),(1,.90,.77,.60,.49,.33,0),(1,.95,.84,.66,.52,.33,0)]
def curve(tab_,z,deg):
    k=np.array([np.interp(z,ZK,c) for c in np.array(tab_).T]); q=np.concatenate([-TK[:0:-1],TK]); v=np.concatenate([k[:0:-1],k]); h=np.diff(q); d=np.diff(v)/h; m=np.r_[d[0],[0 if a*b<=0 else 2*a*b/(a+b) for a,b in zip(d[:-1],d[1:])],d[-1]]
    i=np.clip(np.searchsorted(q,deg,'right')-1,0,len(h)-1); t=(deg-q[i])/h[i]; return (2*t**3-3*t**2+1)*v[i]+(t**3-2*t**2+t)*h[i]*m[i]+(3*t**2-2*t**3)*v[i+1]+(t**3-t**2)*h[i]*m[i+1]
def face(view,flat=False):
    "Same outline from the front and the same middle line, other depths. 0 front, 1 side, 2 and 3: about 45 degrees from her right and her left (near half and far half differ)."
    fs={2:1,3:-1}.get(view,0); th=np.linspace(0,TAU,200,endpoint=False); G=[]
    for z,w,yf,yb in crom(S,240):
        yc=yf+.55*(yb-yf); c=np.cos(th); x=w*np.sin(th); fr=c>0; deg=np.degrees(np.arcsin(np.clip(np.sin(th),-1,1))); a=curve(SIDE_ if view==1 else FLAT,z,deg)
        if fs: a=np.where(x*fs>0,a*(1-.11*np.exp(-((np.abs(deg)-54)/20)**2)*sm((z-.35)/.3)),curve(NEAR,z,deg))
        y=np.where(fr,yc-(yc-yf)*a,yc+(yb-yc)*np.abs(c)**.9)
        if 0<=z<=1.55: d=(yf-(max(mid(z),Y(748)) if fs else mid(z)+(max(mid(z),Y(736))-mid(z))*sm((z-.51)/.09) if flat else mid(z)))*sm((1.55-z)/.2)*sm(z/.08); wd=float(np.interp(z,[0,.2,.40,.55,.68,.86,1.05,1.3],[.34,.32,.28,.22,.13,.115,.11,.15])); y=y-fr*d*np.exp(-(np.abs(x)/wd)**1.7)
        G.append(np.stack([x,y,np.full_like(x,z)],1))
    h=HM(); g_=np.array(G); rim=ss((np.abs(g_[...,0])/np.maximum(np.interp(g_[...,2],S[:,0],S[:,1]),.05)-.72)/.28)*ss((g_[...,2]-.35)/.4); rim=np.maximum(rim*.55,.45*ss((g_[...,2]-1.62)/.35))*(g_[...,1]<.2); h.grid(G,sk+(lin('e9b99c')-sk)*rim[...,None])       # soft shade under the hair
    h.w=[float(x) for x in (1-.6*np.exp(-(g_[...,0]/.26)**4-((g_[...,2]-.86)/.26)**4)).ravel()]                                                              # the nose is only hinted at
    HV=[Vector(p) for p in h.v]; HB_=BVHTree.FromPolygons(HV,h.f)
    def ray(x,z): q=HB_.ray_cast(Vector((x,-6,z)),Vector((0,1,0)))[0]; return q.y if q else -.2
    def onface(x,z,off):
        "On the face, seen from the front. Past the edge it goes on backwards; the far eye's lash leaves the face there, as drawn."
        e=.93*float(np.interp(z,S[:,0],S[:,1])); a=abs(x); y=ray(math.copysign(min(a,e),x),z)+max(a-e,0)*1.1
        if fs and x*fs>.58 and 1.0<z<1.6 and off>.03: y=min(y,ray(math.copysign(.58,x),z)+(a-.58)*.42)
        return (x,y-off,z)
    return h,HV,onface
def soft(p,fs,back=.11,out=.21):
    "Between 45 degrees and the side: the nose as a ridge that is wide from side to side (a narrow one would draw a line inside the face) but comes to a point in the outline and, on the far half, the cheek below it set back, so the outline runs in from the nose to the chin as in the video."
    p=np.array(p,float); x,z=p[:,0],p[:,2]; p[:,1]+=((p[:,1]<0)*(back*ss((x*fs+.25)/.35)*ss((.74-z)/.30)*ss((z-.0)/.50)*(fs!=0)-out*np.clip(1-(np.sqrt((z-.82)**2+.02**2)-.02)/np.where(z>.82,.28,.48),0,1)**1.15*np.exp(-(x/(.62-.26*ss((z-.86)/.24)))**2))); return p
# ---------- eyes, brows, nose, mouth: drawn apart for each view, all with the same points in the same order. x: px on the drawing from the head's axis, then the row (as the front view counts them).
# Every list runs from the inner corner to the outer one, only CO and LD run from the outer corner in. UT, LL: lash, its upper and lower edge. UP, LO: the white. IR: iris (row, inner x, outer x). PU, HI: pupil and glint (x, row, half width, half height). CO: outer lower lid. LD: line under the iris. CR: crease. BR: brow.
# Measured with eye_grid.py on the sheet and checked on the turntable. From an angle the far eye is drawn lower and the iris is another shape, so a squeezed front eye never looks like her.
FRONT_=dict(UT=[(34,380.5),(37,374),(42,368.5),(48,364.5),(55,362),(63,361.2),(71,362),(80,364.8),(89,369.3),(97,374.8),(104,380)],
 LL=[(34,380.5),(38,377),(42,374),(48,371.8),(56,370.8),(64,371.2),(72,373),(80,376.5),(86,381.5),(90,385),(96,383.6),(104,380.4)],
 UP=[(38.5,378),(44,371.5),(50,369.5),(60,369),(70,370.5),(80,375),(86,379.5),(89.6,385)],LO=[(38.5,378),(40.5,389),(44,396.5),(50,401.3),(60,403),(68,402.8),(73,401.4),(80,396.8),(86,391.6),(89.6,385)],
 IR=[(371,41.6,75.2),(378,40,76),(386,40.6,75.6),(392,42.4,73.4),(397,45.4,70.4),(400.6,48.6,67.2),(402.4,51.6,64.2),(403,54.5,61.5)],PU=(58,383.2,5.3,8.2),HI=(56,375.8,1.9,2.2),
 CO=[(99,381.6),(92,386.6),(86,392),(80,397),(72,401.8)],cw=[1.2,2.3,1.7,1.0,.3],LD=[(72,402),(64,403),(55,403.1),(46,402)],iw=2.3,
 CR=[(33,367),(40,360.6),(50,356.5),(63,355.2),(76,356.4),(86,360)],BR=[(20,339.5),(31,337),(46,335.8),(60,336),(72,338),(83,342.4),(92,347.5)])
NEAR_=dict(UT=[(32,387.5),(30,381),(27,375),(22,369.2),(15,365),(8,363.4),(0,364),(-10,366),(-20,369.3),(-30,373),(-42,377.6)],
 LL=[(32,387.5),(28,382.5),(22,377.8),(15,373.6),(8,372.2),(0,372.4),(-8,374),(-16,377),(-22,380.8),(-26,384.6),(-33,382.4),(-42,378.4)],
 UP=[(25.5,384),(21,376),(13,371.6),(4,370.5),(-8,372.5),(-18,376.5),(-22,380),(-26.5,385)],LO=[(25.5,384),(24.6,393),(21.5,401),(13,402.8),(4,402.6),(-3,401.8),(-9,400.2),(-17,396.2),(-23,390.8),(-26.5,385)],
 IR=[(369,21,-8.2),(380,22,-9),(386,21.6,-8.6),(392,19.8,-6.4),(397,17.4,-3),(400.4,15.6,0),(402.2,13.6,2.6),(402.9,11,5.4)],PU=(8,385.6,4.6,8),HI=(7,379.3,2.2,2.2),
 CO=[(-38,380),(-31,384.6),(-24,390.6),(-17,396.4),(-9,400.4)],cw=[1.2,2.5,1.7,1.0,.3],LD=[(-9,400.9),(1,402.6),(9,403),(18,402.4)],iw=1.9,
 CR=[(34,369),(30,363.5),(23,360),(12,358.5),(-2,359.3),(-16,363)],BR=[(52,349.8),(44,346),(34,342.6),(22,340),(8,338.7),(-10,340.4),(-28,344.6)])
FAR_=dict(UT=[(81.5,392.5),(83,385),(86.5,379),(92,375.5),(98,373.8),(104,374),(109,376),(112,379.5),(114.5,384),(117,388),(119,390.5)],
 LL=[(81.5,392.5),(84.5,386.5),(88,383),(93,381),(98,380.6),(102,382),(105,385.4),(107,390),(109,393.4),(112,392.5),(115,391.4),(119,390.9)],
 UP=[(81.5,392.5),(84,385),(90,380.5),(97,379.4),(102,381.4),(105,385),(106.8,389),(108.2,393)],LO=[(81.5,392.5),(82.4,400),(85.2,409),(90,411.4),(95,411.8),(100,410.2),(103.6,405),(106.4,399),(108.2,393)],
 IR=[(379.6,87.6,101.6),(383,85.8,102.8),(389,85,103),(397,85.4,102),(403,86.4,99.8),(407,87.4,98),(410,88.8,96.8),(411.6,90.4,95.6),(412.1,92,94.4)],PU=(93,394.4,3,8),HI=(94,387.2,1.8,2.5),
 CO=[(112,389),(109,394),(106.6,400),(104,405.4),(100.5,410)],cw=[1,1.5,1,.7,.3],LD=[(100,411),(96,412.1),(91,412),(85.4,410.2)],iw=1.5,
 CR=[(86,374.6),(90,370.6),(96,368.9),(101,368.6),(105,369.9),(108,372.4)],BR=[(89,356),(95,351.8),(100,350.2),(106,350),(112,350.8),(119,352.6),(126,356)])
_g=lambda q:[(a,FY(b-16)+3) for a,b in q]; _t=lambda a,b,c,d:(a,FY(b-16)+3,c,d*.93)          # the side face is drawn on rows of its own
SIDE_E=dict(UT=_g([(87.5,378),(85.5,370),(82,365.6),(75,363.6),(66,363),(56,363.3),(48,365),(41,368),(35,370),(30,371),(26,371.6)]),
 LL=_g([(87.5,378),(83,374.6),(78,372),(70,370.6),(62,370.6),(54,372),(48,374.2),(44.5,377),(42.5,380.4),(37,376.6),(32,374),(26,372.2)]),
 UP=_g([(79,374),(74,369.5),(66,369),(58,370),(52,371.5),(47,373.6),(44.6,375.6),(43,379)]),LO=_g([(79,374),(77.8,388),(75,402),(72.6,408),(66,404.4),(58,399.8),(51,392.4),(46.5,385.4),(43,379)]),
 IR=[(FY(a-16)+3,b,c) for a,b,c in((368,80,67),(378,79.6,66),(388,78.2,67),(396,76.6,68.4),(402,75.2,70),(406,74.2,71.4),(408,73.7,72.2),(409,73.3,72.7))],PU=_t(73.2,384.6,2.4,8),HI=_t(71,378.4,1.2,2.1),
 CO=_g([(33,373),(38,377),(43,382),(48,388.6),(52,393.6)]),cw=[1,2.1,1.8,1.1,.3],LD=_g([(56,398.8),(62,402.4),(67,405.2),(72.5,408.6)]),iw=1.5,
 CR=_g([(86,361.6),(80,359),(72,357.8),(64,358.3),(56,360),(48,362.6)]),BR=_g([(107,351),(99,348.6),(90,345.6),(80,342.2),(70,340.6),(58,340),(42,341.6)]))
# About 54 degrees, off frame 28 of the turntable, from the pupil: the near iris narrows long before the profile. Only the near eye; the rest stays as at 45.
_m=lambda q:[(a+37,b+383.5) for a,b in q]
MID_=dict(UT=_m([(15,-1),(15.6,-8),(14,-13.5),(10,-17),(3,-18.7),(-5,-18.9),(-14,-18),(-22,-16.5),(-30,-14.2),(-38,-10.6),(-47,-7)]),LL=_m([(15,-1),(12,-6),(8,-10),(2,-12.3),(-6,-12),(-14,-10.8),(-22,-9),(-29,-6.2),(-33,-2.6),(-38,-3),(-42,-4.6),(-47,-6.4)]),
 UP=_m([(10,-3),(7,-10),(0,-13),(-9,-13),(-18,-11.5),(-26,-9),(-33,-2)]),LO=_m([(10,-3),(8.8,8),(6,18),(0,22.4),(-6,21.6),(-12,19.4),(-20,15.4),(-27,9.6),(-33,-2)]),
 IR=[(a+383.5,b+37,c+37) for a,b,c in((-13,8,-8.6),(-5,8.7,-10),(3,8.3,-10),(9,6.8,-9.2),(14,5.2,-7.8),(18,3.6,-5.8),(20.8,1.8,-3.6),(22,.3,-2))],PU=(36.6,383,3.5,8),HI=(36.2,377.5,1.6,2.3),
 CO=_m([(-43,-4),(-37,.4),(-31.6,5.4),(-26,10.8),(-19,15.8)]),cw=[1,2.1,1.6,.9,.3],LD=_m([(-17,17),(-8,20.8),(-2,22.2),(4,20.6)]),iw=1.7,CR=_m([(18,-18),(14,-22),(8,-24.3),(0,-25),(-10,-24.4),(-20,-22)]),BR=NEAR_['BR'])
def onview(v,s,sx,row,off,yaw=None):
    "The point of the face of view v that the drawing shows at (sx,row), lifted off it towards that camera. v 2: camera to her right, 3: to her left, 1: square from side s. From close to the far edge of the face on it falls away evenly, or the far eye gets a ragged corner between the views."
    if v==0: return FC[0][2](sx/PX,Z(row),off)
    a=math.radians((90 if v==1 else yaw or YAW)*(s if v==1 else (-1 if v==2 else 1))); d=Vector((math.sin(a),-math.cos(a),0)); r=Vector((math.cos(a),math.sin(a),0)); m=-1 if a>0 else 1; T=BV_[v]
    at_=lambda x:T.ray_cast(r*(m*x/PX)+Vector((0,0,Z(row)))+d*6,-d)[0]
    lim=98 if v>1 else 104; x=min(sx,lim); h=at_(x)
    while h is None: x-=1; h=at_(x)
    return tuple(r*(m*sx/PX)+Vector((0,0,Z(row)))+d*(h.dot(d)-max(sx-lim,0)/PX*1.1+off))
IRIS=[]; MO=[]; BROW=[]
def paint(v,mid=False):
    "The face paint of one view: flat shapes on the drawing, laid on the face of that view."
    P=HM(); [q.clear() for q in(IRIS,MO,BROW)]; cu=lambda q,n:crom(q,n); at=lambda q,x:float(np.interp(x,q[:,0],q[:,1]))
    WHT,SHW,dark,PUP=lin('fbf4ec'),lin('cbb5ae'),lin('21110e'),lin('150807'); ic=[lin(c) for c in('3d211b','6a3c33','965544','c47355','e39069','f6b188')]; iv=[.05,.19,.34,.50,.66,.94]
    hs=[1]                                                                       # -1 where the drawing is mirrored: every line must run the same way round in all views, or it folds to nothing between two of them
    def stroke(put,pts,w,off,col,n=30):
        p=cu(pts,n); wd=cu([(a,) for a in w],n)[:,0]; t=np.gradient(p,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]+1e-9; nr=np.stack([-t[:,1],t[:,0]],1)*hs[0]; P.grid([[put(*(p[i]+nr[i]*max(wd[i],.02)*q),off) for q in(-1,-.33,.33,1)] for i in range(n)],np.array([[col(i/(n-1))]*4 for i in range(n)]) if callable(col) else col,closed=False)
    def band(put,top,low,off,col,n=90,k=10):
        g=1 if top[-1][0]>top[0][0] else -1; f=lambda c:cu([(a*g,b) for a,b in c],200); a,b=f(top),f(low); x=np.linspace(a[0,0],a[-1,0],n); y0=np.array([at(a,q) for q in x]); y1=np.maximum(y0,[at(b,q) for q in x])
        P.grid([[put(g*x[i],y0[i]+(y1[i]-y0[i])*j/(k-1),off) for j in range(k)] for i in range(n)],np.array([[col(i/(n-1),j/(k-1)) for j in range(k)] for i in range(n)]),closed=False)
    def iris(u,w):
        "Nearly black under the lash, warm below; dark round the pupil."
        w_=w+.05*u*u; c=np.array([np.interp(w_,iv,[q[k] for q in ic]) for k in range(3)]); e=math.exp(-((u/.40)**2+((w-.40)/.24)**2)**2); return c+(lin('4a261d')-c)*.6*e
    for s in(-1,1):
        E=FRONT_ if v==0 else SIDE_E if v==1 else (NEAR_ if s==(-1 if v==2 else 1) else FAR_)
        near=mid and E is NEAR_; E=MID_ if near else E
        put=(lambda a,b,o:onview(0,s,s*a,b,o)) if v==0 else (lambda a,b,o:onview(v,s,a,b,o,54 if near else None)); g_=1 if E['UT'][-1][0]>E['UT'][0][0] else -1; hs[0]=s if v==0 else 1 if v==2 or (v==1 and s<0) else -1
        band(put,E['UP'],E['LO'],.016,lambda u,w:WHT+(SHW-WHT)*float(np.clip((.26+.10*u-w)/.05,0,1))*.9)
        q=cu(E['IR'],34); P.grid([[put(a+(b-a)*k/17,r,.028) for k in range(18)] for r,a,b in q],np.array([[iris(k/17*2-1,i/33) for k in range(18)] for i in range(34)]),closed=False)
        a=np.linspace(0,TAU,37)[:-1]; disc=lambda c,off,col:P.grid([[put(c[0]+g_*k*c[2]*math.cos(t),c[1]+k*c[3]*math.sin(t),off) for t in a] for k in np.linspace(.02,1,5)],col,caps=False); n0_=len(P.v); disc(E['PU'],.044,PUP); IRIS.append((n0_,len(P.v),s)); disc(E['HI'],.060,lin('f3e6dc'))
        r=np.array(E['IR']); w=E['iw']/2; rim=[(b_-g_*w*.6,r_) for r_,a_,b_ in r[:-1]]+[((r[-1,1]+r[-1,2])/2,r[-1,0]-w*.4)]+[(a_+g_*w*.6,r_) for r_,a_,b_ in r[-2::-1]]; stroke(put,rim,[w*1.1]*3+[w*.9]*7+[w*1.1]*3,.052,lin('2b1510'),70)
        stroke(put,E['LD'],[.1,.6,.65,.1],.056,lin('3a1c17'),20); stroke(put,E['CO'],E['cw'],.060,lambda t:lin('2a130f')+(lin('8a4636')-lin('2a130f'))*sm((t-.45)/.5),24)
        band(put,E['UT'],E['LL'],.070,lambda u,w:dark+(lin('43241a')-dark)*.45*math.exp(-((w-.45)/.22)**2)*sm((u-.1)/.3),150,7)
        stroke(put,E['CR'],[0,.75,.8,.7,.55,0],.030,lin('a8705a'),40)
    MO.append(len(P.v))
    for s in(-1,1):
        E=FRONT_ if v==0 else SIDE_E if v==1 else (NEAR_ if s==(-1 if v==2 else 1) else FAR_); put=(lambda a,b,o:onview(0,s,s*a,b,o)) if v==0 else (lambda a,b,o:onview(v,s,a,b,o)); BROW.append((len(P.v),s)); hs[0]=s if v==0 else 1 if v==2 or (v==1 and s<0) else -1; stroke(put,E['BR'],[.25,1.1,1.3,1.25,1.1,.8,.1],.032,lin('4a231c'),44)
    MO.append(len(P.v))
    # mouth from her right to her left: two short dark strokes that hardly meet; from an angle the far one is only a dot
    hs[0]=-1 if v==3 else 1; mp=[(-22,464.6),(-14,465),(-7,464.6),(0,464.2),(7,464.6),(14,465),(22,464.6)]; mw=[.3,1.0,.6,.05,.6,1.0,.3]; mq=[(50,467.6),(56,467.2),(62,466.7),(67,466.4),(69,466.4),(71,466.4),(73.4,466.2)]; mv=[.4,1.0,.65,.10,.8,1.0,.4]; ms=[(95,466),(100,465.8),(105,465.4),(110,465)]
    if v==0: stroke(lambda a,b,o:onview(0,1,a,b,o),mp,mw,.028,lin('6a342c'),42)
    elif v==1: stroke(lambda a,b,o:onview(1,-1 if a<0 else 1,115-abs(a),465.4,o)[:2]+(Z(b),),[(-20,465.6),(-14,465.4),(-9,465),(0,465),(9,465),(14,465.4),(20,465.6)],[.3,.9,.7,.1,.7,.9,.3],.028,lin('6a342c'),42)
    else: stroke(lambda a,b,o:onview(v,1,a,b,o),mq if v==2 else mq[::-1],mv if v==2 else mv[::-1],.028,lin('6a342c'),42)
    MO.append(len(P.v))
    # nose: a small dark mark that turns into the line under the tip, and the light on the bridge, which only shows from an angle
    nd={0:[(-1.9,424.5),(-1.8,430.8),(1.8,431.8)],1:[(118,428),(118,431),(118,434)]}.get(v,[(90.4,430.4),(87.6,436),(84.4,442.4)]); nl={0:[(-1,414),(-1,420),(0,425),(0,429)],1:[(108,412),(110,418),(112,423),(114,428)]}.get(v,[(80.2,414.4),(83.8,420.6),(87.2,425.6),(90.8,430.2)]); hid=-.05
    stroke(lambda a,b,o:onview(v,1,a,b,o if v!=1 else hid),nd,[.25,1.0,.35] if v==0 else [.3,.75,.25],.028,lin('6e3a2f'),14); stroke(lambda a,b,o:onview(v,1,a,b,o if v>1 else hid),nl,[.15,1.05,.9,.1],.026,lin('fff8f0'),16)
    return P
VN=((1,'Side view'),(2,'45 from her right'),(3,'45 from her left')); FC=[face(v) for v in range(4)]; SIDE=[]; BV_=[BVHTree.FromPolygons(FC[v][1],FC[v][0].f) for v in range(4)]; F8=face(1,True)
PV=[]
for v in(1,2,3,0): P=paint(v); PV.append(np.array(P.v,float)); P0=P
PV=[PV[3]]+PV[:3]; KEEP=(list(IRIS),list(MO),list(BROW)); PM={v:np.array(paint(v,True).v,float) for v in(2,3)}; assert len({len(q) for q in PV+list(PM.values())})==1
for v in PM: PM[v][MO[0]:MO[2]]=PV[v][MO[0]:MO[2]]; PM[v][MO[2]:]=PV[v][MO[2]:]; PM[v]=soft(PM[v],{2:1,3:-1}[v])                  # brows, mouth and nose as at 45: only the near eye narrows
N8=PV[0]+soft(PV[1],0)-PV[1]; N8[MO[2]:,1]+=.5                                               # key 8 holds the nose down, and its strokes go inside, until it is high enough to reach the outline; raised earlier it draws a line inside the face
MN=((6,'Turning from her right',2),(7,'Turning from her left',3))
def viewkeys(o,vs):
    o.shape_key_add(name='Basis')
    for v,n,co in vs: assert len(co)==len(o.data.vertices); q=o.shape_key_add(name=n); q.data.foreach_set('co',(np.asarray(co,float)*SC+OFF).ravel()); q.value=0; SIDE.append((q,v))
    return o
h,HV,_=FC[0]; head=viewkeys(h.obj('Head',FSK,'Head',.0075),[(v,n,FC[v][0].v) for v,n in VN]+[(k,n,np.array(HV)+soft(FC[v][0].v,{2:1,3:-1}[v])-np.array(FC[v][0].v)) for k,n,v in MN]+[(8,'Nose waits',np.array(HV)+soft(F8[0].v,0)-np.array(FC[1][0].v))])
head.data.normals_split_custom_set_from_vertices([Vector((p.x/1.25**2,(p.y-.05)/1.5**2,(p.z-1.35)/2.3**2)).normalized() for p in HV])
fp=viewkeys(P.obj('Face paint',PAINT,'Face',0,fix=False),[(v,n,PV[v]) for v,n in VN]+[(k,n,PV[0]+PM[v]-PV[v]) for k,n,v in MN]+[(8,'Nose waits',N8)])
exec(open(HERE+'/facing.py',encoding='utf8').read())
def facing(deg):
    W=weights(deg)
    for k,v in SIDE: k.value=W[v]
if os.environ.get('BALD')!='1': exec(compile(open(HERE+'/hair.py',encoding='utf8').read().split('# ---------- twin tails' if os.environ.get('FACE')=='1' else '\0')[0],'hair.py','exec'),globals() if False else NS)
