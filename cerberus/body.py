# Rough body for Cerberus: clothed masses in flat colours plus a skeleton. No face, hair strands, filigree or cords.
# Run: blender -b --factory-startup -P body.py -- [views]     Writes cerberus-block.blend and renders/block/*.png     (./run.sh does it all)
# 1 unit = 100 px of references/{front,side,back}-view.png (measure.py cuts them). She faces -Y, so her left is +X. Front centre px 247, side 255, back 254, soles row 1005.
# Everything is built for her left (+X) and mirrored. The arms are modelled OPEN degrees further out than drawn; the "sheet" pose brings them back.
import sys,os,math; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from lib import *
from mathutils import Matrix
VIEWS=args if '--' in sys.argv else ['front','side','back','three','three_back','rest','raise','sit']
z_=lambda py:(1005-np.asarray(py,float))/100
TAU=2*math.pi; OPEN=math.radians(26); ss=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
hexs=dict(skin='f6d3b8',hair='9a3230',plum='85486b',red='7d2023',dark='5c161b',silver='b5aca8',gold='dda848',pink='bd6c86',ear='a23a35')
K={k:lin(v) for k,v in hexs.items()}
SK=toon('Skin','e0a48e',LSKIN); MT=toon('Cloth','a68a94',LINE); HR=toon('Hair','a8788a',LINE); MET=toon('Metal','8f8790',LINE)

# ---------- measured shapes: row, then half width / front / back in units
TORSO=np.array([(203,.235,-.17,.24),(212,.47,-.21,.34),(222,.585,-.27,.39),(240,.585,-.38,.385),(262,.575,-.47,.31),(285,.54,-.56,.205),(300,.515,-.605,.135),(312,.482,-.625,.075),(324,.447,-.63,.02),(336,.428,-.625,-.015),(346,.438,-.62,-.03),(356,.475,-.612,.02),(366,.532,-.60,.05),(377,.60,-.592,.085),(390,.65,-.595,.17),(405,.705,-.59,.26),(425,.785,-.565,.36),(450,.83,-.535,.42),(470,.842,-.505,.43),(485,.835,-.47,.41)])
LEG=np.array([(455,.435,.395,-.53,.42),(480,.436,.402,-.51,.41),(505,.466,.394,-.47,.385),(530,.484,.388,-.445,.36),(560,.478,.355,-.41,.315),(590,.460,.317,-.365,.285),(620,.4525,.279,-.325,.265),(650,.443,.263,-.285,.245),(675,.444,.258,-.245,.265),(695,.455,.262,-.20,.315),(720,.492,.279,-.15,.40),(742,.505,.286,-.12,.435),(770,.493,.262,-.095,.42),(800,.4875,.189,-.075,.35),(830,.4725,.154,-.06,.27),(860,.46,.137,-.055,.225),(890,.46,.15,-.10,.21)])  # row, centre x, half width, front, back
ARM=np.array([(222,.62,.21,.145),(250,.672,.22,.143),(275,.725,.23,.142),(300,.785,.24,.141),(350,.925,.26,.146),(378,1.00,.27,.143),(410,1.13,.27,.142),(440,1.245,.26,.117),(470,1.36,.25,.098),(494,1.43,.24,.088)])   # row, x, y, radius
def tab(T,py):                                   # smooth reading between the measured rows
    py=np.atleast_1d(np.asarray(py,float)); r=T[:,0]; i=np.clip(np.searchsorted(r,py,'right')-1,0,len(r)-2); h=(r[i+1]-r[i])[:,None]; t=((np.clip(py,r[0],r[-1])-r[i])[:,None])/h
    d=np.gradient(T[:,1:],r,axis=0); a,b,da,db=T[i,1:],T[i+1,1:],d[i]*h,d[i+1]*h; return (2*t**3-3*t**2+1)*a+(t**3-2*t**2+t)*da+(3*t**2-2*t**3)*b+(t**3-t**2)*db
pw=lambda v,p:np.sign(v)*np.abs(v)**p
S0=np.array((.64,.22,float(z_(228))))            # shoulder joint, her left
def opened(p):                                   # sheet pose -> rest pose, her left arm
    q=np.asarray(p,float)-S0; c,n=math.cos(OPEN),math.sin(OPEN); return S0+np.stack([q[...,0]*c-q[...,2]*n,q[...,1],q[...,0]*n+q[...,2]*c],-1)
# surfaces: angle a (0 front, 90 degrees her left / outward), row -> point; off pushes it outwards
def torso(a,py,off=0): hw,f,b=tab(TORSO,py).T; return np.stack([(hw+off)*pw(np.sin(a),.92),(f+b)/2-((b-f)/2+off)*pw(np.cos(a),.92),z_(py)],-1)
def leg(a,py,off=0): cx,hw,f,b=tab(LEG,py).T; return np.stack([cx+(hw+off)*np.sin(a),(f+b)/2-((b-f)/2+off)*np.cos(a),z_(py)],-1)
def arm(a,py,off=0):
    x,y,r=tab(ARM,py).T; e=1.; d=tab(ARM,np.asarray(py)+e)-tab(ARM,np.asarray(py)-e); T=np.stack([d[:,0],d[:,1]*0,np.full(len(d),-2*e/100)],1); T/=np.linalg.norm(T,axis=1)[:,None]
    out=np.stack([-T[:,2],T[:,1]*0,T[:,0]],1); rr=(r+off)[:,None]; return opened(np.stack([x,y,z_(py)],1)+rr*np.sin(a)[:,None]*out-rr*np.cos(a)[:,None]*np.array((0,1,0)))
MIR=np.array((-1,1,1)); side=lambda G,s:np.asarray(G)*(MIR if s<0 else 1)
def band(m,surf,top,bot,off,col,s=1,a0=0,a1=TAU,thick=.03,n=48,k=14,lining=None,bulge=0):
    "Thin shell on a surface from row top(a) to row bot(a); a full turn, or the part a0..a1."
    full=a1-a0>=TAU-1e-6; A=np.linspace(a0,a1,n+1 if full else n); f=lambda v,a:float(v(a)) if callable(v) else float(v); G=[]
    for a in A:
        t=np.linspace(0,1,k); r=f(top,a)+(f(bot,a)-f(top,a))*t; o=off+bulge*np.sin(t*math.pi); q=np.full(k,a); G.append(np.concatenate([surf(q,r,o),surf(q,r,o-thick)[::-1]]))
    c=np.concatenate([np.tile(col,(k,1)),np.tile(col if lining is None else lining,(k,1))]); m.grid(side(G,s),np.tile(c,(len(A),1,1)),caps=not full)
def solid(m,surf,rows,col,s=1,off=0,n=40,k=40): a=np.linspace(0,TAU,k,endpoint=False); m.grid(side([surf(a,np.full(k,r),off) for r in np.linspace(*rows,n)],s),col)
def tube(m,pts,rx,ry=None,col=None,s=1,k=20,n=30,ref=(1,0,0),cols=None):
    P=crom(pts,n); X=np.maximum(crom(rx,n)[:,0],.004); Y=X if ry is None else np.maximum(crom(ry,n)[:,0],.004); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; a=np.linspace(0,TAU,k,endpoint=False); G=[]
    for q,x,y,t in zip(P,X,Y,T): u=np.array(ref,float)-t*np.dot(ref,t); u/=np.linalg.norm(u); v=np.cross(t,u); G.append(q+np.outer(x*np.cos(a),u)+np.outer(y*np.sin(a),v))
    m.grid(side(G,s),col if cols is None else np.repeat(np.array(cols)[:,None],k,1))
def ball(m,c,r,col,s=1,n=16,k=24): a=np.linspace(0,TAU,k,endpoint=False); m.grid(side([np.stack([c[0]+r[0]*math.sin(t)*np.sin(a),c[1]-r[1]*math.sin(t)*np.cos(a),np.full(k,c[2]+r[2]*math.cos(t))],1) for t in np.linspace(.02,math.pi-.02,n)],s),col)
def union(m,name,mat,where,vox,it=6,out=.018):
    o=m.obj(name+'_',mat,where,0); bpy.context.view_layer.objects.active=o; col=m.c[0]
    r=o.modifiers.new('r','REMESH'); r.mode='VOXEL'; r.voxel_size=vox; q=o.modifiers.new('s','SMOOTH'); q.factor=.5; q.iterations=it
    me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    k=M(); k.v=[tuple(v.co) for v in me.vertices]; k.f=[tuple(p.vertices) for p in me.polygons]; k.c=[tuple(col)]*len(k.v); k.w=[1.]*len(k.v); return k.obj(name,mat,where,out)

# ---------- joints (rest pose)
J={}
def bone(n,a,b,par=None): J[n]=(np.array(a,float),np.array(b,float),par)
Z=lambda py:float(z_(py))
bone('hips',(0,-.03,Z(465)),(0,-.12,Z(398))); bone('spine',(0,-.12,Z(398)),(0,-.16,Z(322)),'hips'); bone('chest',(0,-.16,Z(322)),(0,.05,Z(208)),'spine'); bone('neck',(0,.05,Z(208)),(0,.0,Z(168)),'chest'); bone('head',(0,.0,Z(168)),(0,-.08,Z(45)),'neck')
# relaxed hand of an earlier model, scaled to this one: base, two joints, tip; radius
W0=np.array((-1.66,.24,5.25)); W1=np.array((1.43,.24,Z(494))); HK=.66; hd=lambda p:W1+(np.array(p,float)-W0)*HK*MIR
FT={n:([hd(q) for q in p],r*HK*1.05) for n,p,r in (('index',((-1.80,-.02,4.86),(-1.86,-.05,4.68),(-1.78,-.06,4.56),(-1.62,-.06,4.52)),.062),('middle',((-1.84,.12,4.85),(-1.92,.11,4.62),(-1.85,.10,4.47),(-1.72,.09,4.39)),.063),
  ('ring',((-1.83,.25,4.88),(-1.92,.25,4.64),(-1.95,.24,4.47),(-1.94,.23,4.33)),.060),('little',((-1.78,.37,4.94),(-1.86,.39,4.74),(-1.89,.38,4.59),(-1.88,.36,4.46)),.052),('thumb',((-1.58,.04,5.08),(-1.50,-.10,4.95),(-1.52,-.16,4.80),(-1.585,-.18,4.67)),.068))}
# twin tail: row, front px offset, side px, half width seen from the front, seen from the side
TAIL=np.array([(88,.50,226,.09,.09),(79,.66,212,.12,.13),(78,.80,199,.14,.16),(88,.88,192,.15,.17),(110,.92,189,.14,.19),(140,.95,186,.14,.20),(170,1.00,184,.17,.25),(200,1.11,180,.19,.25),(230,1.29,171,.24,.26),(260,1.50,155,.27,.30),(290,1.61,140,.25,.26),(320,1.62,132,.27,.26),(350,1.56,134,.25,.25),(380,1.60,140,.23,.25),(410,1.80,132,.25,.24),(440,1.92,121,.26,.24),(470,1.91,130,.23,.25),(500,1.97,128,.22,.22),(530,2.11,112,.21,.24),(560,2.14,111,.22,.20),(590,1.95,128,.18,.15),(620,1.72,134,.13,.11),(650,1.85,115,.11,.10),(690,2.08,120,.01,.01)])
TP=np.stack([TAIL[:,1],-(TAIL[:,2]-255)/100,z_(TAIL[:,0])],1)
# cape, one half: rows of (inner edge, outermost fold, turned-in front edge) as (x, y)
CAPE=[(418,(.10,.47),(.80,.36),(.86,.10)),(460,(.17,.55),(.95,.48),(.96,.16)),(520,(.28,.70),(1.09,.60),(1.02,.26)),(600,(.50,.90),(1.32,.75),(1.16,.38)),(700,(.78,1.06),(1.66,.84),(1.32,.44)),(800,(.98,1.18),(2.02,.96),(1.50,.54)),(900,(1.06,1.20),(2.18,1.04),(1.52,.62))]
for s,L in((1,'L'),(-1,'R')):
    m_=lambda p:side(p,s); A=lambda p:m_(opened(np.array(p,float))); el=(1.00,.29,Z(378)); kn=hd((-1.80,.18,4.86))
    bone('shoulder.'+L,m_((.08,.05,Z(214))),A(S0),'chest'); bone('upperarm.'+L,A(S0),A(el),'shoulder.'+L); bone('forearm.'+L,A(el),A(W1),'upperarm.'+L); bone('hand.'+L,A(W1),A(kn),'forearm.'+L); bone('elbow.'+L,A(el),A(W1),'upperarm.'+L)
    for f,(q,r) in FT.items():
        for i in range(3): bone(f'{f}{i+1}.{L}',A(q[i]),A(q[i+1]),f'{f}{i}.{L}' if i else 'hand.'+L)
    h,k_,an=(.44,-.03,Z(468)),(.485,.06,Z(690)),(.462,.07,Z(888)); bone('thigh.'+L,m_(h),m_(k_),'hips'); bone('shin.'+L,m_(k_),m_(an),'thigh.'+L); bone('knee.'+L,m_(k_),m_(an),'thigh.'+L)
    bone('foot.'+L,m_(an),m_((.485,-.17,Z(983))),'shin.'+L); bone('toe.'+L,m_((.485,-.17,Z(983))),m_((.51,-.55,Z(996))),'foot.'+L)
    bone('ear.'+L,m_((.44,.02,Z(62))),m_((.59,-.14,Z(13))),'head')
    c=crom(TP,60)[[3,14,24,34,44,59]]
    for i in range(5): bone(f'tail{i+1}.{L}',m_(c[i]),m_(c[i+1]),f'tail{i}.{L}' if i else 'head')
    q=[((np.array(i)+np.array(o))/2,r) for r,i,o,_ in CAPE]; q=[(p[0],p[1],Z(r)) for p,r in q]
    for i,(a,b) in enumerate(((0,2),(2,4),(4,6))): bone(f'cape{i+1}.{L}',m_(q[a]),m_(q[b]),f'cape{i}.{L}' if i else 'hips')

OBJ=[]
def add(o,rule): OBJ.append((o,rule)); o.visible_shadow=False; return o
# ---------- skin: head on its own, everything else one body
m=M(); H=np.array([(48,.12,-.26,.10),(56,.34,-.44,.26),(75,.49,-.53,.37),(100,.535,-.555,.39),(125,.51,-.555,.35),(145,.45,-.56,.26),(160,.36,-.55,.13),(171,.23,-.53,-.05),(179,.07,-.49,-.28)])
def skull(a,py,off=0): hw,f,b=tab(H,py).T; return np.stack([(hw+off)*np.sin(a),(f+b)/2-((b-f)/2+off)*np.cos(a),z_(py)],-1)
solid(m,skull,(48,179),K['skin'],n=36,k=48); add(m.obj('Head',SK,'Head'),'head')
m=M(); solid(m,torso,(203,452),K['skin'],n=60); tube(m,[(0,.06,Z(222)),(0,.03,Z(200)),(0,-.02,Z(172)),(0,-.04,Z(155))],[.23,.185,.165,.165],[.21,.185,.17,.17],K['skin'])
for s in(1,-1):
    solid(m,leg,(455,640),K['skin'],s); solid(m,arm,(224,385),K['skin'],s); ball(m,opened((.652,.21,Z(233))),(.158,.19,.195),K['skin'],s)
    tube(m,[(.15,.08,Z(216)),(.40,.13,Z(223)),(.62,.19,Z(227.5))],[.10,.115,.14],[.12,.14,.17],K['skin'],s,ref=(0,1,0)); ball(m,(.30,-.38,Z(275)),(.27,.28,.27),K['skin'],s)
add(union(m,'Body',SK,'Head',.028,6),'body')
# ---------- hair: bob with a fringe line, ears, twin tails
m=M(); A=np.linspace(0,TAU,72,endpoint=False); G=[]; dd=np.minimum(A,TAU-A); face=np.exp(-(dd/.80)**10); bk=ss((dd-2.2)/.7)
HB=np.array([(43,.03,-.20,-.10),(47,.24,-.40,.12),(58,.44,-.50,.30),(78,.58,-.62,.42),(100,.635,-.695,.46),(125,.675,-.695,.46),(148,.68,-.67,.44),(170,.60,-.61,.38),(192,.49,-.54,.28)])
for u in np.linspace(0,1,36):
    low=117*face+(190-14*bk)*(1-face); r=43+(low-43)*(1-math.cos(u*math.pi/2))**.9; hw,f,b=tab(HB,r).T; q_=np.where(np.cos(A)<0,.72,1.); G.append(np.stack([hw*pw(np.sin(A),q_),(f+b)/2-(b-f)/2*pw(np.cos(A),q_),z_(r)],1))
m.grid(G,K['hair'],caps=False); add(m.obj('Hair',HR,'Hair'),'head')
def by(p,c0,c1,r0,r1): t=ss((1005-100*p[:,2]-r0)/(r1-r0))[:,None]; return lin(c0)*(1-t)+lin(c1)*t
for s,L in((1,'L'),(-1,'R')):
    m=M(); G=[]
    for t in np.linspace(0,1,14):                                    # ear: triangle section shrinking to the tip
        c=np.array((.43,.03,Z(68)))*(1-t)+np.array((.595,-.16,Z(12)))*t; w=.235*(1-t)**.85+.004; b=np.linspace(0,TAU,18,endpoint=False); u=np.array((.80,.58,.30)); u/=np.linalg.norm(u); v=np.array((.58,-.80,0)); v/=np.linalg.norm(v)
        G.append(c+np.outer(w*np.cos(b),u)+np.outer(w*.42*np.maximum(np.sin(b),-.25),v))
    m.grid(side(G,s),K['ear']); add(m.obj('Ear.'+L,HR,'Hair'),'ear.'+L)
    m=M(); p=crom(TP,110); tube(m,TP,TAIL[:,3],TAIL[:,4],s=s,k=22,n=110,cols=by(p,hexs['hair'],hexs['plum'],330,560)); add(m.obj('Twin tail.'+L,HR,'Hair'),'tail.'+L)
    m=M(); tube(m,[(.53,.33,Z(87)),(.60,.39,Z(83)),(.66,.44,Z(80))],[.11,.135,.115],None,K['gold'],s,n=8); add(m.obj('Hair tie.'+L,MET,'Hair'),'head')
# ---------- collar, bodice, shorts, belt
m=M(); a=np.linspace(0,TAU,40,endpoint=False); C0=[(181,.245,.225),(190,.225,.21),(199,.235,.225),(207,.32,.30)]; ring=lambda r,x,y:np.stack([x*np.sin(a),.01-(y+(.05*np.clip(np.cos(a),0,1)**6 if r>200 else 0))*np.cos(a),np.full(40,Z(r))-(.10*np.clip(np.cos(a),0,1)**8 if r>200 else 0)-(.05*np.clip(np.cos(a),0,1)**4 if r<185 else 0)],1)
q=crom(C0,14); m.grid([ring(*r) for r in q]+[ring(r[0],r[1]-.03,r[2]-.03) for r in q[::-1]]+[ring(*q[0])],K['dark'],caps=False); add(m.obj('Collar',MT,'Clothes'),'neck')
da=lambda a:abs((a+math.pi)%TAU-math.pi)                            # angle from the front
m=M(); topb=lambda a:float(np.interp(da(a),[0,.25,.6,1.2,1.7,2.4,math.pi],[262,251,248,266,285,299,303])); gap=lambda r:0
band(m,torso,topb,lambda a:float(np.interp(da(a),[0,.35,.9,math.pi],[292,300,312,312])),.03,K['red'],n=72,thick=.06)
band(m,torso,300,lambda a:float(np.interp(da(a),[.45,.8,1.6,2.6,math.pi],[352,364,366,368,356])),.03,K['red'],a0=.50,a1=TAU-.50,n=64,thick=.06)
for s in(1,-1): ball(m,(.305,-.41,Z(275)),(.295,.335,.295),K['red'],s)
add(union(m,'Bodice',MT,'Clothes',.024,4),'torso')
m=M(); solid(m,torso,(404,495),K['red'],off=.045,n=24,k=60)
for s in(1,-1):
    a=np.linspace(0,TAU,44,endpoint=False); hem=np.interp(np.abs(a-math.pi)/math.pi,[0,.35,.5,.65,1],[520,512,496,482,494])+np.where(a>math.pi,8,0)
    m.grid(side([leg(a,458+(hem-458)*t,.045) for t in np.linspace(0,1,16)],s),K['red'])
add(union(m,'Shorts',MT,'Clothes',.024,3),'body')
m=M(); band(m,torso,lambda a:399+5*math.cos(a)**2,lambda a:414+22*math.exp(-(da(a)/.22)**2)+14*math.exp(-((math.pi-da(a))/.25)**2),.055,K['silver'],n=90,thick=.05); add(m.obj('Belt',MET,'Clothes'),'hips')
for s,L in((1,'L'),(-1,'R')):
    m=M(); band(m,torso,lambda a:402-26*math.exp(-((a-1.75)/.30)**2),lambda a:440+22*math.exp(-((a-1.6)/.4)**2),.10,K['silver'],s,1.05,2.25,.05,24); add(m.obj('Hip plate.'+L,MET,'Clothes'),'hips')
# ---------- boots, knee guards, shoes
    m=M(); band(m,leg,lambda a:np.interp(math.cos(a),[-1,0,1],[556,532,534])-20*max(0,math.sin(a))**2,892,.028,K['red'],s,n=56,k=60,thick=.05); add(m.obj('Boot.'+L,MT,'Clothes'),'body')
    m=M(); band(m,leg,lambda a:628+30*min(1,abs(a)/.5)-16*ss((abs(a)-.9)/.4),lambda a:756-52*min(1,abs(a)/1.0),.085,K['silver'],s,-1.35,1.35,.05,40,20,bulge=.03); add(m.obj('Knee guard.'+L,MET,'Clothes'),'knee.'+L)
    fy=lambda px:-(px-255)/100; m=M()
    tube(m,[(.462,fy(250),Z(872)),(.462,fy(246),Z(905)),(.468,fy(256),Z(938)),(.482,fy(272),Z(965)),(.50,fy(291),Z(983)),(.515,fy(311),Z(996))],[.185,.20,.205,.215,.145,.012],[.21,.225,.20,.15,.095,.015],K['silver'],s,28,40)
    ball(m,(.462,fy(226),Z(926)),(.165,.14,.20),K['silver'],s); tube(m,[(.462,fy(224),Z(925)),(.462,fy(229),Z(960)),(.462,fy(233),Z(1003))],[.13,.075,.055],[.11,.07,.055],K['silver'],s,16,14)
    add(union(m,'Shoe.'+L,MET,'Clothes',.02,3),'foot.'+L)
    m=M(); band(m,leg,lambda a:850+14*math.cos(2*a),lambda a:906,.06,K['silver'],s,n=40,thick=.05); add(m.obj('Ankle guard.'+L,MET,'Clothes'),'shin.'+L)
# ---------- gauntlets, arm plates, hands
    m=M(); band(m,arm,lambda a:292+4*math.cos(a),500,.022,K['red'],s,n=36,k=60,thick=.04); add(m.obj('Gauntlet.'+L,MT,'Clothes'),'arm.'+L)
    m=M(); band(m,arm,lambda a:290-34*math.exp(-((a-1.6)/.45)**2),lambda a:322+20*math.exp(-((a-1.6)/.6)**2),.055,K['silver'],s,.1,3.1,.045,30); add(m.obj('Upper arm plate.'+L,MET,'Clothes'),'upperarm.'+L)
    m=M(); band(m,arm,lambda a:388-42*math.exp(-((a-1.6)/.40)**2),lambda a:400+18*math.exp(-((a-1.6)/.6)**2),.065,K['silver'],s,.1,3.1,.045,30); add(m.obj('Elbow plate.'+L,MET,'Clothes'),'elbow.'+L)
    m=M(); band(m,arm,lambda a:466-6*math.sin(a),lambda a:490+7*math.sin(a),.05,K['silver'],s,n=30,thick=.04); add(m.obj('Wrist guard.'+L,MET,'Clothes'),'forearm.'+L)
    m=M(); O=lambda p:opened(np.array(p,float)); rf=tuple(opened(S0+np.array((0,1,0)))-S0)
    tube(m,[O((1.41,.245,Z(480))),O(W1),O(hd((-1.735,.20,5.06))),O(hd((-1.79,.175,4.90))),O(hd((-1.82,.17,4.80)))],[.115,.11,.145,.17,.13],[.105,.095,.085,.085,.06],K['dark'],s,20,24,rf)
    tube(m,[O(hd((-1.68,.17,5.16))),*[O(p) for p in FT['thumb'][0][:2]]],[.055,.08,.06],None,K['dark'],s,14,12,rf)
    for f,(q,r) in FT.items(): tube(m,[O(q[0]+(W1-q[0])*.25),*[O(p) for p in q]],[r,r*1.06,r*.98,r*.88,r*.45],None,K['dark'],s,14,24,rf)
    add(union(m,'Hand.'+L,MT,'Clothes',.014,3,.012),'hand.'+L)
# ---------- cape: gold outside, pink lining, front edge folded over so that gold shows from the front too
    R=np.array([c[0] for c in CAPE],float); E=[np.array([c[i] for c in CAPE],float) for i in(1,2,3)]; nu=34; U=np.linspace(0,1,nu); V=np.linspace(0,1,44); O_=[];I_=[]
    tip=np.interp(U,[0,.12,.24,.34,.46,.56,.70,.80,.90,1],[868,905,850,935,860,900,842,868,905,850])
    for v in V:
        o=[];
        for u,tp in zip(U,tip):
            r=418+(tp-418)*v; e=[np.array([np.interp(r,R,q[:,0]),np.interp(r,R,q[:,1])]) for q in E]; k_=.70
            if u<k_: t=u/k_; p=e[0]*(1-t)+e[1]*t+np.array((.0,.16*math.sin(t*math.pi)*min(1,.4+v)))
            else: t=(u-k_)/(1-k_); p=e[1]*(1-t)+e[2]*t+np.array((.06*math.sin(t*math.pi),0))
            o.append((p[0],p[1]+.02*math.sin(u*22)*v,Z(r)))
        O_.append(o)
    O_=np.array(O_); du=np.gradient(O_,axis=1); dv=np.gradient(O_,axis=0); N=np.cross(du,dv); N/=np.linalg.norm(N,axis=2)[:,:,None]; N*=np.sign((N[:,:12]*np.array((0,1,0))).sum()); I_=O_-N*.022
    G=np.concatenate([O_,I_[:,::-1]],1); c=np.concatenate([np.tile(K['gold'],(len(V),nu,1)),np.tile(K['pink'],(len(V),nu,1))],1); m=M(); m.grid(side(G,s),c); add(m.obj('Cape.'+L,MT,'Clothes',.014),'cape.'+L)

# ---------- armature and weights
ad=bpy.data.armatures.new('Rig'); rig=bpy.data.objects.new('Rig',ad); sc.collection.objects.link(rig); bpy.context.view_layer.objects.active=rig; bpy.ops.object.mode_set(mode='EDIT')
for n,(a_,b_,p) in J.items():
    e=ad.edit_bones.new(n); e.head=a_; e.tail=b_
    if p: e.parent=ad.edit_bones[p]; e.use_connect=bool(np.allclose(J[p][1],a_))
bpy.ops.object.mode_set(mode='OBJECT'); rig.show_in_front=True; ad.display_type='STICK'
for L in 'LR':                                                       # plates at a joint turn half as far as the limb below it
    for n,t in(('knee.','shin.'),('elbow.','forearm.')): q=rig.pose.bones[n+L].constraints.new('COPY_ROTATION'); q.target=rig; q.subtarget=t+L; q.owner_space=q.target_space='LOCAL'; q.influence=.5
def dist(P,n): a_,b_,_=J[n]; d=b_-a_; t=np.clip((P-a_)@d/(d@d),0,1); return np.linalg.norm(P-(a_+t[:,None]*d),axis=1)
def chain(P,names,sharp=5): D=np.stack([dist(P,n) for n in names],1)+.01; w=(D.min(1)[:,None]/D)**sharp; w/=w.sum(1)[:,None]; return {n:w[:,i] for i,n in enumerate(names)}
def spine(P): z=P[:,2]; h=ss((Z(372)-z)/.45+.5); c=ss((z-Z(330))/.55+.5); nk=ss((z-Z(205))/.30+.5)*(np.abs(P[:,0])<.34); return {'hips':h,'spine':(1-h)*(1-c),'chest':(1-h)*c*(1-nk),'neck':(1-h)*c*nk}
def arms(P,L,gate=True):
    u0,u1,_=J['upperarm.'+L]; f0,f1,_=J['forearm.'+L]; du=(u1-u0)/np.linalg.norm(u1-u0); df=(f1-f0)/np.linalg.norm(f1-f0); mm=(du+df)/np.linalg.norm(du+df); up=ss(((P-u0)@du+.16)/.42)
    if gate: up=up*(1-ss((np.minimum(dist(P,'upperarm.'+L),dist(P,'forearm.'+L))-.235)/.12))
    el=ss(((P-u1)@mm+.17)/.34); return up,el
def weights(P,rule):
    k,L=rule.split('.') if '.' in rule else (rule,'')
    if k=='arm': up,el=arms(P,L,False); return {'upperarm.'+L:1-el,'forearm.'+L:el}
    if k=='hand': return chain(P,['forearm.'+L,'hand.'+L]+[f'{f}{i}.{L}' for f in FT for i in(1,2,3)])
    if k=='foot': return chain(P,['foot.'+L,'toe.'+L],8)
    if k=='tail': return chain(P,[f'tail{i}.{L}' for i in range(1,6)],4)
    if k=='cape': z=P[:,2]; a=ss((Z(520)-z)/.9+.5); b=ss((Z(700)-z)/.9+.5); return {'cape1.'+L:1-a,'cape2.'+L:a*(1-b),'cape3.'+L:a*b}
    if k not in('body','torso'): return {rule:np.ones(len(P))}
    W=spine(P)
    if k=='torso': return W
    rest=np.ones(len(P)); out={}
    for L in 'LR':                                                   # arms, then legs, take their share of the trunk's weight
        up,el=arms(P,L); on=(P[:,0]*(1 if L=='L' else -1)>.35)&(P[:,2]>Z(420)); up=up*on; out['upperarm.'+L]=up*(1-el); out['forearm.'+L]=up*el; rest-=up
        sh=on*(1-up)*ss((np.abs(P[:,0])-.35)/.35)*ss((P[:,2]-Z(262))/.3)*.6; out['shoulder.'+L]=sh; rest-=sh
    sd=ss((P[:,0]+.08)/.16)
    for L,q in(('L',sd),('R',1-sd)):
        hp,kn_,_=J['thigh.'+L]; t=ss((hp[2]+.16-P[:,2])/.62); s_=ss((kn_[2]+.20-P[:,2])/.40); w=q*t; out['thigh.'+L]=w*(1-s_); out['shin.'+L]=w*s_; rest-=w
    for n,w in W.items(): out[n]=w*np.clip(rest,0,1)
    return out
for o,rule in OBJ:
    P=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',P); P=P.reshape(-1,3); W=weights(P,rule); tot=sum(W.values()); assert tot.min()>.98 and tot.max()<1.02,(o.name,tot.min(),tot.max())
    for n,w in W.items():
        w=np.round(w,2); g=o.vertex_groups.new(name=n)
        for x in np.unique(w[w>0]): g.add([int(i) for i in np.nonzero(w==x)[0]],float(x),'REPLACE')
    o.parent=rig; q=o.modifiers.new('Armature','ARMATURE'); q.object=rig; o.modifiers.move(len(o.modifiers)-1,0)

# ---------- poses: turns about world axes, parents first
def turn(n,axis,deg):
    bpy.context.view_layer.update(); pb=rig.pose.bones[n]; h=pb.matrix.translation.copy(); pb.matrix=Matrix.Translation(h)@Matrix.Rotation(math.radians(deg),4,axis)@Matrix.Translation(-h)@pb.matrix; bpy.context.view_layer.update()
def reset():
    for pb in rig.pose.bones: pb.matrix_basis=Matrix()
    bpy.context.view_layer.update()
DEG=math.degrees(OPEN)
def pose(n):
    reset()
    if n=='rest': return
    if n=='raise':
        turn('upperarm.L','Y',DEG); turn('chest','Y',4); turn('head','Y',-6); turn('shoulder.R','Y',18); turn('upperarm.R','Y',66); turn('forearm.R','Y',58); turn('forearm.R','X',-15)
    elif n=='sit':
        for L,s in(('L',1),('R',-1)): turn('thigh.'+L,'X',-84); turn('shin.'+L,'X',84); turn('upperarm.'+L,'Y',s*(DEG-4)); turn('upperarm.'+L,'X',-22); turn('forearm.'+L,'X',-40); turn('hand.'+L,'X',14)
        turn('spine','X',-4); turn('head','X',6)
    elif n=='step':
        turn('thigh.L','X',-38); turn('shin.L','X',30); turn('foot.L','X',8); turn('thigh.R','X',22); turn('shin.R','X',38); turn('foot.R','X',-6); turn('chest','Z',10)
        for L,s,f in(('L',1,24),('R',-1,-22)): turn('upperarm.'+L,'Y',s*DEG*.8); turn('upperarm.'+L,'X',f); turn('forearm.'+L,'X',-26); turn(f'cape1.{L}','X',12)
    else:
        for L,s in(('L',1),('R',-1)): turn('upperarm.'+L,'Y',s*DEG)

# ---------- light, camera, render
w=bpy.data.worlds.new('World'); sc.world=w; w.use_nodes=True; next(n for n in w.node_tree.nodes if n.type=='BACKGROUND').inputs[0].default_value=(.16,.16,.16,1)
sun=bpy.data.lights.new('Sun','SUN'); sun.energy=3.2; sun.angle=.05; so=bpy.data.objects.new('Sun',sun); C['Stage'].objects.link(so)
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera')); C['Stage'].objects.link(cam); sc.camera=cam; cam.data.type='ORTHO'
sc.view_settings.view_transform='Standard'; sc.render.film_transparent=True; sc.render.image_settings.file_format='PNG'
def shot(name,ang,p,el=0,c=(0,0,4.93),wide=5.12,rx=1024,ry=2048):
    pose(p); a=math.radians(ang); e=math.radians(el); d=Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e))); cam.location=Vector(c)+d*30; cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); cam.data.ortho_scale=wide*ry/rx if ry>rx else wide
    so.rotation_euler=(-(Matrix.Rotation(a+math.radians(-32),3,'Z')@Vector((0,-1,.95)))).to_track_quat('-Z','Y').to_euler(); sc.render.resolution_x=rx; sc.render.resolution_y=ry; sc.render.filepath=f'{HERE}/renders/block/{name}.png'; bpy.ops.render.render(write_still=True)
c0=(0,0,4.93); S={'front':(0,'sheet'),'side':(-90,'sheet'),'back':(180,'sheet'),'three':(-45,'sheet'),'three_back':(135,'sheet'),'rest':(0,'rest',0,c0,7,1400,2048),'raise':(-25,'raise',4,(0,0,5.5),7,1400,2400),'raise_back':(150,'raise',4,(0,0,5.5),7,1400,2400),'sit':(-50,'sit',8,(0,-.3,5.8),7.2,1440,1900),'sit_front':(-8,'sit',4,(0,-.3,5.8),7.2,1440,1900),'step':(-60,'step',3,(0,0,4.9),6.4,1300,2200)}
if VIEWS[0]!='none':
    for v in VIEWS: shot(v,*S[v])
pose('sheet'); bpy.ops.wm.save_as_mainfile(filepath=f'{HERE}/cerberus-block.blend') if 'save' in os.environ.get('BLOCK','save') else None; print('OBJECTS',len(OBJ),'BONES',len(J))
