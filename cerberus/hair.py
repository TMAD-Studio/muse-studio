# Hair, wolf ears, cords and twin tails. Run by head.py in its namespace, same local units and pixel rules. Everything is made for one side and mirrored (s=1 her left, -1 her right).
rg=np.random.default_rng(7)
hb,hl,hd_,hk=lin('953b34'),lin('e08a78'),lin('521f25'),lin('2e0f13'); pb_,pd_,pl_=lin('8e4d66'),lin('5a2c49'),lin('b06f86')
CC=np.array((0,.30,1.95))
def rad_(d): d=np.asarray(d,float); return 1/np.linalg.norm(d/np.array((1.47,1.60 if d[1]<0 else 1.56,1.53 if d[2]>0 else 1.76)))
def onhair(d,k=1.): d=np.asarray(d,float); d=d/np.linalg.norm(d); return CC+d*rad_(d)*k
def slerp(a,b,t):
    a=a/np.linalg.norm(a); b=b/np.linalg.norm(b); w=math.acos(np.clip(a@b,-1,1)); return a if w<1e-5 else (math.sin((1-t)*w)*a+math.sin(t*w)*b)/math.sin(w)
SL=HM(); mr=lambda P,s:[tuple(np.array(p,float)*np.array((s,1,1))) for p in P]
def line(p,w=.009,col=lin('3f151a'),c=CC,m=None): lock(m or SL,[tuple(q) for q in p],[0,w,w,w*.8,0],1.,col,center=tuple(c),n=60,k=6)
def tone(j=0,z0=2.40,dk=.5,amt=.8,root=0.):
    "Colour along a lock: fine streaks, a jagged highlight at height z0, darker tip."
    a1,a2,a3=rg.uniform(0,6.28,3)
    def f(p,t,u):
        n=np.abs(np.sin(u*6.3+a1))**.7; q=ss((p[2]-(z0-.03-.13*n))/.04)*ss((z0+.05*np.abs(np.sin(u*5+a2))-p[2])/.04)*(1-ss((np.abs(u)-.72)/.2))*(.25+.75*ss((np.sin(u*8+a1)+.35)/.5))*amt; c=np.tile(hb*(1+j),(len(u),1))*(1-.10*np.abs(u)**4-.09*ss((np.sin(u*9+a3)-.35)/.4))[:,None]
        c=c+(hl-c)*q[:,None]; return np.clip(c+(hd_-c)*max(sm((t-.62)/.38)*dk,root*sm((.18-t)/.18)),0,1)
    return f
# ---------- swept hair: from the parting down the back to each cord
TIE=np.array((1.45,1.50,2.62)); TAX=np.array((.79,.58,.18)); TAX/=np.linalg.norm(TAX)
HL=[(0,-.95,2.98),(.55,-.95,2.78),(1.10,-.45,2.50),(1.32,.02,2.15),(1.40,.16,1.70),(1.31,.24,1.24),(1.16,.36,.92),(.98,.72,.68),(.70,1.0,.58),(.34,1.18,.52),(.0,1.25,.46),(0,1.62,.95),(0,1.85,1.6),(0,1.8,2.3),(0,1.45,2.95),(0,.8,3.36),(0,.1,3.48),(0,-.50,3.34)]
NH=460; hl_=crom(HL+HL[:1],NH+1)[:NH]; NC=22; ed=np.cumsum(rg.uniform(.6,1.4,NC)); ed=np.r_[0,ed]/ed[-1]; cj=rg.uniform(-.06,.05,NC); td=TIE-CC
def full_(d): q=np.abs(d/np.array((1.47,1.56,1.53 if d[2]>0 else 1.76))); return 1+((q@q)**.5/(q**3).sum()**(1/3)-1)*(lambda m,c,e:c+(e-c)*m)(sm((abs(d[0])-.15)/.45),.5*sm((d[1]-.0)/.6),sm((d[1]-.34)/.28))*sm((d[2]+1.0)/.9)                    # the back of the hair is rounder than an egg: full behind the ears, where the ties sit on it
tu=td/np.linalg.norm(td); TB=np.linalg.norm(td)*.97/(rad_(tu)*full_(tu))-1
def swept(f,u,k=1.):
    q=hl_[int(f*NH)%NH]; d=slerp(q-CC,td,u*.955); d=d/np.linalg.norm(d); fi=math.acos(np.clip(d@tu,-1,1)); p=CC+d*rad_(d)*k*full_(d)*(1+TB*math.exp(-(fi/.60)**2)); e=sm((u-.80)/.20)**1.3; w=p-TIE; w-=TAX*(w@TAX); w=w/(np.linalg.norm(w)+1e-9)*.32; return p*(1-e)+(TIE-TAX*.03+w)*e
BK=HM()
for s in(1,-1):
    G=[];K_=[]
    for u in np.linspace(0,1,16 if os.environ.get('FACE')=='1' else 80):
        g=[];k_=[]
        for i,q in enumerate(hl_):
            f=i/NH; j=min(np.searchsorted(ed,f,'right')-1,NC-1); v=2*(f-ed[j])/(ed[j+1]-ed[j])-1; seam=abs(q[0])<.02 and q[1]>.5
            p=swept(f,u,1-.026*(1-math.sqrt(max(0,1-v*v)))*sm(u*8)-(.022 if seam else .05*sm((.4-q[1])/.6))*sm((.10-u)/.10)); g.append(p)
            c=hb*(1+cj[j])*(1-.08*abs(v)**3)*(1-.09*sm((math.sin(v*9+j)-.35)/.4)); c=c+(hd_-c)*max(.62*sm((1.55-p[2])/.9),.6*sm((u-.72)/.25),.30*sm((.05-u)/.05))
            hi=float(ss((.055-abs(u-.40-.04*math.sin(j*2.1)-.035*abs(math.sin(v*7+j))))/.022))*float(ss((.9-abs(v))/.2))*sm((p[2]-1.75)/.4); k_.append(np.clip(c+(hl-c)*.55*hi,0,1))
        G.append(g if s>0 else g[::-1]);K_.append(k_ if s>0 else k_[::-1])
    BK.grid(np.array(G)*np.array((s,1,1)),np.array(K_),caps=False)
    for e in ed[:-1]:
        a,b=rg.uniform(.0,.08),rg.uniform(.70,.92); line(mr([swept(e+1e-4,t,1.002) for t in np.linspace(a,b,9)],s),.009)
        for _ in range(2):
            f=(e+rg.uniform(.008,.035))%1; a=rg.uniform(.05,.5); line(mr([swept(f,t,1.0) for t in np.linspace(a,a+rg.uniform(.2,.42),7)],s),.006,lin('541e20'))
line([(0,1.25+q[1]-q[1],0) if False else tuple(np.array(q)+(0,.012,0)) for q in HL[11:16]],.011)
BK.obj('Swept hair',HAIR,'Hair',.010)
# ---------- front hair: one surface from the parting, thin locks on it
fz=np.array([Z(FY(r)) for _,r in((730,176),(748,200),(762,220),(774,240),(785,260),(793,280),(798,300),(800,322),(799,342),(793,360),(787,376),(780,392))])[::-1]; fy_=np.array([Y(a) for a in(728,746,760,772,782,790,795,797,796,791,785,779)])[::-1]
def fr3(px_,row,lift=0):
    "On the front hair: the side view gives its depth at the middle, and it curves back towards the temples."
    x,z=X(px_),Z(row); y0=float(np.interp(z,fz,fy_)); y0+=(0 if z<fz[-1] else (z-fz[-1])*2.2)+.14*math.exp(-max(row-166,0)/13); return (x,.30-(.30-y0+lift)*math.sqrt(max(.02,1-min(abs(x)/(1.56*math.sqrt(1-min(max((z-2.0)/1.36,0),.93)**2)),.985)**2.3)),z)
FR=HM(); PS=HM(); R0=(542,170)
def fl(pts,w,lift=0,j=0,thk=.12,**k): lock(FR,[fr3(a,b,lift) for a,b in pts],[v/PX for v in w],thk,None,tone=tone(j,dk=.25,amt=.62,**k),n=70,k=36,ink=.8)
g=[];c_=[]
for u in np.linspace(0,1,50):
    row=[fr3(542+f*108*(math.sin(u*math.pi/2)**.8),170+u*(100+34*abs(f)**2),-.05*(1-u)-.02) for f in np.linspace(-1,1,80)]; g.append(row); c_.append([np.clip(hb*(1-.10*sm((math.sin(f*31)-.2)/.5))+(hl-hb)*.5*ss((q[2]-2.37+.12*abs(math.sin(f*23)))/.04)*ss((2.40+.05*abs(math.sin(f*17))-q[2])/.04)*ss((math.sin(f*37)+.3)/.5),0,1) for f,q in zip(np.linspace(-1,1,80),row)])
FR.grid(g+[[(q[0]*.97,q[1]+.10,q[2]) for q in r_] for r_ in g[::-1]],np.array(c_+c_[::-1]),closed=False,wt=[.02]*100)
FL=[([R0,(474,205),(448,256),(438,300),(440,336),(451,368)],[2,18,20,15,8,0],-.03,-.04),([R0,(610,205),(638,256),(648,300),(646,336),(633,370)],[2,18,20,15,8,0],-.03,-.03),
 ([R0,(490,205),(466,255),(460,296),(464,322),(471,341)],[2,12,13,8,4,0],-.02,.02),([R0,(594,205),(620,255),(625,296),(621,322),(614,345)],[2,12,13,8,4,0],-.02,-.03),
 ([R0,(502,205),(482,255),(475,298),(477,332),(485,364)],[2,14,17,12,7,0],.0,.0),([R0,(582,205),(601,255),(608,298),(607,332),(603,364)],[2,14,17,11,6,0],.0,.02),
 ([R0,(520,208),(501,255),(496,294),(499,318),(506,338)],[2,11,12,7,3.5,0],.01,.03),([R0,(534,210),(514,255),(506,298),(508,334),(517,368)],[2,12,16,12,7,0],.025,-.02),
 ([R0,(558,210),(580,255),(588,296),(580,336),(552,376)],[2,13,17,13,8,0],.02,.0),([R0,(568,208),(592,255),(596,294),(590,322),(576,350)],[2,10,12,7,4,0],.0,-.04),
 ([R0,(552,212),(560,258),(566,300),(558,334),(541,362)],[2,10,13,11,6,0],.035,-.03),([R0,(543,212),(545,262),(545,310),(537,354),(513,396)],[2,18,24,20,12,0],.05,.03)]
NCAP=len(FR.v); CAPB=BVHTree.FromPolygons([Vector(p) for p in FR.v],FR.f)
# From the side the fringe sweeps back over the brow and the bridge of the nose, and the two locks before the ear end elsewhere: these are drawn again for the side view. (x from the axis, row on the sheet's side view), half widths.
def qside(p): ax,y,z=abs(p[0]),p[1],p[2]; return .42*sm((ax-.30)/.70)*sm((-.50-y)/.35)*sm((2.95-z)/1.2)*sm((z-.75)/.3)*(1-.6*sm((-1.15-y)/.3))
def sidelock(m,top,low,w,thk,n,k,s,ext,nr=None):
    "The same lock as seen from the side: its upper points as they are, then those of the side drawing, outside the face and turned to that camera."
    P=[(p[0],p[1]+qside(p),p[2]) for p in top]; L=[]
    for x,row in low:
        z=Z(FY(row-16)); y=-x/PX*(1 if x>0 else .88); h=BV_[1].ray_cast(Vector((6*s,y,z)),Vector((-s,0,0)))[0]; L.append([(abs(h.x) if h is not None else .05)+ext,y,z])
    if nr is None:                                                               # from the front hair at the first point straight down to the tip, never into the face
        h=CAPB.ray_cast(Vector((6*s,L[0][1],L[0][2])),Vector((-s,0,0)))[0]; a=max(L[0][0],abs(h.x)+.02+ext*.3) if h is not None else L[0][0]; b=L[-1][0]
        for q,(x,row) in zip(L,low): t=(row-low[0][1])/(low[-1][1]-low[0][1]); q[0]=max(q[0],a+(b-a)*t)
    P+=[(s*a,b,c) for a,b,c in L]
    pp=crom(P,n); u=np.linspace(0,len(P)-1,n); g=ss((u-len(top)+1.6)/1.4)[:,None]; N0=(pp-np.array((0,.05,1.9))) if nr is None else np.asarray(nr); N0=N0/np.linalg.norm(N0,axis=1)[:,None]; q=HM(); lock(q,P,[v/PX for v in w],thk,(1,1,1),nrm=N0*(1-g)+np.array((s,-.15,0))*g,n=n,k=k); return np.array(q.v)
FLS=[([(16,255),(38,300),(46,330),(41,350),(29,370)],[2,14,24,25,25,14,0]),([(48,255),(76,300),(80,330),(73,348),(61,364)],[2,13,20,17,8.5,5,0]),([(74,255),(100,300),(105,330),(101,352),(85,374)],[2,12,19,14,6,4,0]),([(94,255),(114,300),(114,330),(107,360),(88,392)],[2,11,15,13,11,7,0]),([(102,255),(124,300),(124,330),(115,366),(88,401)],[2,12,16,14,12,8,0]),
 ([(118,255),(135,300),(136,330),(131,366),(111,406)],[2,11,14,12,10,6,0]),([(131,255),(146,300),(148,330),(145,364),(127,402)],[2,12,13,9,8,5,0])]; FLR=[]
for (p,w,li,j),e in zip(FL,(0,0,1,1,2,2,3,4,4,3,5,6)): a_=len(FR.v); fl(p,w,li,j); s_=-1 if p[-1][0]<542 else 1; FLR.append((a_,len(FR.v),sidelock(FR,[fr3(a,b,li) for a,b in p[:2]],*FLS[e],.12,70,36,s_,.07+(.05,.03,.05,.02,.05,.02,.04)[e])))
for p,w in(([(462,198),(486,179),(516,170),(542,174),(554,194)],[0,8,9,6,0]),([(626,198),(602,179),(572,170),(546,176),(538,200)],[0,8,9,6,0])): fl(p,w,.03,.03,thk=.3)       # the parting: short locks that cross over it
l1_=len(SL.v)
for _ in range(14):                                                              # fine strand lines from the parting
    e=rg.uniform(-1,1); a0,a1=sorted(rg.uniform(.10,.95,2)); k_=lambda t:fr3(542+e*(20+92*t**.75),182+t*(104+18*abs(e)),.092); line([k_(t) for t in np.linspace(a0,max(a1,a0+.25),10)],.0042,lin('5a211f'))
for q in([(536,186),(522,225),(518,270),(524,318)],[(546,186),(556,230),(562,275),(556,322)],[(541,195),(539,235),(540,280),(537,335)],[(528,180),(496,212),(478,250),(468,300)],[(556,180),(590,212),(610,250),(622,300)],[(516,180),(470,215),(448,262)],[(568,180),(616,215),(640,262)],[(530,184),(508,218),(492,262),(490,300)],[(554,184),(576,218),(594,262),(598,300)]): line([fr3(a,b,.085) for a,b in crom(q,20)],.006)
l2_=len(SL.v)
def sidelow(m,top,wt,nr,low,w,thk,s,ext):
    "A side lock whose lower part hangs elsewhere in the side view: above the temple it stays point for point as it is, so nothing twists there."
    P0=crom(top,90); W0=crom(wt,90)[:,0]; i0=int(np.argmax((518-P0[:,2]*PX)>268)); A=[(p[0],p[1]+qside(p),p[2]) for p in P0[:i0+1]]; L=[]; a=abs(A[-1][0]); t1=low[-1][1]
    for x,row in low:
        z=Z(FY(row-16)); y=-x/PX*(1 if x>0 else .88); h=BV_[1].ray_cast(Vector((6*s,y,z)),Vector((-s,0,0)))[0]; L.append([(abs(h.x) if h is not None else .05)+ext,y,z])
    for q,(x,row) in zip(L,low): t=(row-280)/(t1-280); q[0]=max(q[0],a+(L[-1][0]-a)*t)
    k=90-i0; B=crom([A[-1]]+[(s*q[0],q[1],q[2]) for q in L],k); V=crom([W0[i0]]+[v/PX for v in w],k)[:,0]; g=np.r_[np.zeros(i0),ss(np.linspace(0,1,k)/.55)][:,None]; N0=np.asarray(nr,float); N0=N0/np.linalg.norm(N0,axis=1)[:,None]
    C=np.r_[np.array(A[:-1]),B]; U=np.r_[W0[:i0],V]; N1=N0*(1-g)+np.array((s,-.15,0))*g; e_=np.exp(-((np.arange(90)-i0)/16)**2)[:,None]
    for _ in range(60):                                                          # the join of the two halves is rounded off, or the lock has a fold there
        for F in(C,N1): F[1:-1]+=e_[1:-1]*.5*((F[:-2]+F[2:])/2-F[1:-1])
        U[1:-1]+=e_[1:-1,0]*.5*((U[:-2]+U[2:])/2-U[1:-1])
    q=HM(); lock(q,[tuple(b) for b in C],U,thk,(1,1,1),nrm=N1,n=90,k=36); return np.array(q.v)
def sl_(pts,w,j=0,thk=.24,s=1,dark=0,turn=.85,root=0,ink=None,amt=.8,lift=0.,side=None):
    "Side lock: over the head it lies on the front hair, below the temple it hangs where the side view shows it, turned 45 degrees so that it is wide from the front and from the side. pts: |px| from the centre, row, side px or None."
    q=[]
    for a,b,*c in pts: q.append((a/PX,fr3(542+a,b)[1] if not c else Y(c[0]),Z(b)))
    q=[(x,min(y,FC[0][2](x,0+z,.05)[1]) if x<.86 and z<1.7 and turn and dark==0 else y,z) for x,y,z in q]
    pp=crom(q,90)
    for i,p in enumerate(pp):                                                    # over the swept hair, never under it
        d=p-CC; k=1/rad_(d); g_=sm((p[2]-1.15)/1.55)*(turn>0)*(dark<.3)*sm(i/6); pp[i]=CC+d*(1+(max(k,1.045+lift)/k-1)*g_)
    ha=np.array([(lambda e,r:e*np.array((.80,-.60,.08))+(1-e)*r/np.linalg.norm(r))(turn*sm((2.7-z_[2])/.8),z_-CC) for z_ in pp]); t=tone(j,dk=.55,root=root,amt=amt); tt=(lambda p,a,u:t(p,a,u)*(1-dark)+lin('4a1c26')*dark) if dark else t
    m_=np.array((s,1,1)); lock(PS,[tuple(np.array(p)*m_) for p in pp[::3]]+[tuple(pp[-1]*m_)],crom([v/PX for v in w],90)[::3,0].tolist()+[0],thk,None,tone=tt,nrm=ha*m_,n=90,k=36,ink=ink)
    if side: PSR.append((len(PS.v)-90*36,len(PS.v),sidelow(PS,[tuple(np.array(p)*m_) for p in pp[::3]]+[tuple(pp[-1]*m_)],crom([v/PX for v in w],90)[::3,0].tolist()+[0],ha*m_,side[0],side[1],thk,s,side[2]))); l0_=len(SL.v)
    B=np.cross(np.gradient(pp,axis=0),ha); B/=np.linalg.norm(B,axis=1)[:,None]; wd=crom([v/PX for v in w],90)[:,0]
    if max(w)>14 and not dark:
        for f,a,b,lw_ in((rg.uniform(-.5,-.2),rg.integers(14,34),rg.integers(58,74),.0055),(rg.uniform(.1,.45),rg.integers(30,48),rg.integers(66,82),.005),(rg.uniform(.45,.7),30,66,.004)): line([(pp[i]+B[i]*f*wd[i]+ha[i]/np.linalg.norm(ha[i])*(wd[i]*thk*math.sqrt(1-f*f)+.006))*m_ for i in np.linspace(a,b,14).astype(int)],lw_,lin('4a1a1e') if lw_>.0045 else lin('5f2422'))
    if side: SLR.append((l0_,len(SL.v),s))
LK=[]; PSR=[]; SLR=[]
for s in(1,-1):
    J=rg.uniform(-3,3,20)*(s<0)
    sl_([(95,330,640),(100,400,622),(92,455,628),(72,500,640),(50,532,650)],[10,20,22,15,0],-.05,.3,s,.75)                                                       # in the shade behind the jaw
    # sheet: each lock sweeps from the parting out and back, then curves forward to a tip of its own, at another height than its neighbours'
    sl_([(100,300,610),(110,380,604),(108,440,606),(100,490,616),(88,526,628)],[10,20,20,11,0],-.05,.3,s,.5)
    sl_([(118,280,596),(140,340,574),(143,400,562),(132,450,566),(118,482,576)],[4,13,14,9,0],-.07,.26,s,.25,turn=.6); sl_([(120,250,612),(143,310,584),(150,370,562),(146,420,556),(133,462,562),(118+J[7],494,572)],[4,13,14,11,6,0],-.05,.26,s,.1)
    sl_([(0,172),(58,186),(94,208,712),(120,240,690),(141,285,644),(157,345,602),(164,410,590),(160,460,600),(149,500,616),(130+J[0],523,630)],[2,12,18,18,16,14,12,9,5,0],-.05,.22,s,lift=-.01)
    sl_([(0,172),(56,189),(90,212,718),(116,245,698),(136,290,660),(154,350,616),(159,410,604),(148,465,618),(123,515,642),(97+J[1],549,656)],[2,12,19,22,22,21,18,14,8,0],.0,.22,s)
    sl_([(0,172),(54,192),(88,218,722),(112,252,702),(131,295,668),(143,350,634),(144,405,628),(127,455,644),(94,497,668),(55+J[2],525,686)],[2,12,19,23,24,24,21,15,9,0],-.02,.22,s,lift=.01)
    sl_([(0,171),(60,195),(92,226,726),(112,262,704),(126,305,676),(133,355,654),(126,398,658),(111,426,668),(75+J[3],455 if s<0 else 464,692)],[2,13,20,23,24,21,14,7,0],.02,.20,s,lift=.02,side=([(-6,330),(-2,370),(6,405),(19,430),(41,451)],[18,16,14,9,0],.10))
    LK.append(len(PS.v)); sl_([(0,171),(56,194),(86,222,726),(98,258,710),(103,300,690),(104,345,674),(110,388,674),(92+J[6],428,686)],[2,10,14,17,18,13,7,0],.03,.24,s,lift=.03,side=([(5,318),(12,350),(16,375),(25,400),(38,421),(59,437)],[16,15,14,13,8,0],.17))
    LK.append(len(PS.v)); sl_([(150,360,600),(160,420,602),(146,474,622),(118,508,650),(88+J[8],520,672)],[2,8,9,6,0],.05,.4,s,lift=.03,root=.4,ink=.5)
    sl_([(118,240,616),(142,285,590),(165,320,562),(186,343,534),(199+J[4],352,510)],[2,12,12,8,0],.01,.3,s,turn=.7,root=.5,ink=.5)                         # flick that sweeps back under the ear
    sl_([(138,268,606),(165,330,578),(182,385,562),(190,430,560),(203+J[5],470,560)],[2,8,8,5,0],0,.45,s,ink=.5); sl_([(138,250,610),(162,302,586),(182,352,560),(190+J[6],390,545)],[2,6,6,4,0],.03,.5,s,ink=.5)
    for q,w in(([(56,438,505),(66,458,497),(64,478,488),(50,488,478)],4),([(84,436,532),(90,464,524),(86,490,514),(76,504,512)],5),([(26,446,484),(30,468,476),(22,484,468)],3.5),([(102,430,560),(104,470,552),(90,506,546)],6)): sl_(q,[3]+[w]*(len(q)-2)+[0],-.1,.5,s,.45,turn=0)       # nape wisps
    a_=len(FR.v); lock(FR,[tuple(np.array(fr3(542+s*a,b,li))) for a,b,li in((0,172,0),(66,203,.08),(116,255,.17),(140,318,.20),(138,372,.12))],[v/PX for v in(2,5,6,5,0)],.5,None,tone=tone(.03),n=60,k=12,ink=.6); FLR.append((a_,len(FR.v),()))      # loose strand outside the fringe
def hairkeys(o,locks=(),side=(),mid=None):
    "Side view: the fringe rounds the temple more. 45 degrees: the near side locks come forward to the corner of the eye and leave the back of the head free. Far locks (keys 4 and 5, only round 45 degrees): the far side locks show beside the far cheek. All as drawn."
    p=(np.array([tuple(v.co) for v in o.data.vertices])-OFF)/SC; ax=np.abs(p[:,0]); O=0*ax; y=p[:,1]; z=p[:,2]
    w=np.exp(-((z-1.35)/np.where(z<1.35,1.9,1.05))**4)*ss((1.1-y)/.5)*ss((ax-.55)/.3)*ss((y+1.1)/.4)*(.35+.27*ss((y+.3)/.6)); q=.42*ss((ax-.30)/.70)*ss((-.50-y)/.35)*ss((2.95-z)/1.2)*ss((z-.75)/.3)*(1-.6*ss((-1.15-y)/.3))
    wf=.36*ss((z+.9)/.9)*ss((2.35-z)/1.0)*ss((ax-.55)/.3)*ss((.9-y)/.9); fr_=.40*ss((2.35-z)/1.0)*ss((-.80-y)/.35)*(1-ss((ax-.75)/.35)); dx=O.copy()
    for a,b in locks: dx[a:b]=np.sign(p[a:b,0])*np.interp((518-z[a:b]*PX),[215,260,300,345,385,428],[0,4,8.5,10.5,9.5,9])/PX
    near=lambda f:p[:,0]*f>0; P1=p+np.stack([dx,q,O],1)
    for a,b,q_ in side: P1[a:b]=CC+(P1[a:b]-CC)*.955 if type(q_)==str else q_ if len(q_)==b-a else (0,.2,1.6)                 # locks drawn apart for the side view; the fine lines of the two side locks go inside the head there
    return viewkeys(o,[(1,'Side view',P1)]+[(v,n,p+np.stack([dx*near(f),fr_-w*near(f),O],1)) for v,n,f in((2,'45 from her right',-1),(3,'45 from her left',1))]+[(v,n,p+np.stack([O,-wf*near(-f),O],1)) for v,n,f in((4,'Far locks from her right',-1),(5,'Far locks from her left',1))]+([] if mid is None else [(v,n,p+np.where((np.arange(len(p))>=mid[0])&(np.arange(len(p))<mid[1]),.27,0)[:,None]*np.array((0,1,0))) for v,n,_ in MN]))
# In the side shape both middle locks go to her right. Their partners for her left lie under them until then, or the forehead shows between the halves from 54 degrees on.
for (p,w,li,j),e in zip(FL[-2:],(5,6)): a_=len(FR.v); fl(p[:-1]+[tuple(.35*u+.65*v for u,v in zip(p[-2],p[-1]))],[v*.8 for v in w],li-.035,j); FLR.append((a_,len(FR.v),sidelock(FR,[fr3(a,b,li) for a,b in p[:2]],*FLS[e],.12,70,36,1,.07+(.02,.04)[e-5])))
a_=len(FR.v); fl([R0,(543,212),(544,262),(543,305),(538,350)],[2,20,25,15,0],.0,.0); MID=(a_,len(FR.v)); FLR.append((*MID,np.array(FR.v[a_:])+(0,.27,0)))   # and one under the middle: behind the fringe up to 47 degrees, close to the skin from 50 on (further out it slides past the slit it has to fill; close to the skin earlier its end shows)
FRM=toon('Fringe hair','d9b6b8',LHR,lo=.10,hi=.18); fr_o=hairkeys(FR.obj('Fringe',FRM,'Hair',.009),(),[(0,NCAP,'cap')]+FLR,MID); LK=[(LK[0],LK[1]),(LK[2],LK[3])]; ps_o=hairkeys(PS.obj('Side locks',HAIR,'Hair',.009),LK,PSR)
def over_hair():
    "The brows are drawn over the fringe: in each of the four views their points move towards that camera until they lie on the hair. Kept smooth along the brow."
    y_=math.radians(YAW); names=['Basis']+[n for _,n in VN]
    def key(o,n): a=np.empty(len(o.data.vertices)*3); o.data.shape_keys.key_blocks[n].data.foreach_get('co',a); return (a.reshape(-1,3)-OFF)/SC
    for v,n in enumerate(names):
        T=[BVHTree.FromPolygons([Vector(p) for p in key(o,n)],[tuple(f.vertices) for f in o.data.polygons]) for o in(fr_o,ps_o)]; co=key(fp,n)
        for b,s in BROW:
            d=np.array([(0,-1,0),(s,0,0),(-math.sin(y_),-math.cos(y_),0),(math.sin(y_),-math.cos(y_),0)][v],float); g=co[b:b+176].reshape(44,4,3); need=np.zeros(44)
            for i in range(44):
                for q in g[i]:
                    for t in T:
                        h=t.ray_cast(Vector(q+d*1.1),Vector(-d),1.1)[3]
                        if h is not None: need[i]=max(need[i],1.1-h+.022)
            w=np.pad(need,3,'edge'); w=np.array([w[i:i+7].max() for i in range(44)]); w=np.convolve(np.pad(w,3,'edge'),np.ones(7)/7,'valid'); co[b:b+176]=(g+np.maximum(w,need)[:,None,None]*d).reshape(-1,3)
        a=(co*SC+OFF).ravel(); fp.data.shape_keys.key_blocks[n].data.foreach_set('co',a)
        if v==0: fp.data.vertices.foreach_set('co',a); base=co.copy()
    for n in [n for _,n,_ in MN]+['Nose waits']:                                                             # these only add to the other shapes: the brows have nothing to add, and left as they were they pull them back into the fringe
        co=key(fp,n)
        for b,s in BROW: co[b:b+176]=base[b:b+176]
        fp.data.shape_keys.key_blocks[n].data.foreach_set('co',(co*SC+OFF).ravel())
over_hair()
import json; rg.bit_generator.state=json.load(open(HERE+'/ear_state.json'))            # the ears are approved: always the same fur
# ---------- wolf ears: an outer shell open to the front and outside, a dark inside and a tuft of pale fur
EA=np.array((.70,-.16,3.14)); EB=np.array((1.50,.34,2.76)); EC=np.array((.74,1.24,2.72)); ET=np.array((1.545,-.20,4.27)); ear_in=lin('582226'); ear_c=lin('7f302b')
for s,L in((1,'L'),(-1,'R')):
    m_=np.array((s,1,1)); E=HM(); G=[];K_=[]
    lip=np.cross(EB-EA,ET-(EA+EB)/2); lip/=np.linalg.norm(lip); lip*=-1 if lip[1]>0 else 1                     # out of the opening
    for t in np.linspace(0,1,34):
        k=(1-t)**.92; sag=.10*math.sin(math.pi*t); A,B,C=[p*k+ET*(1-k)+np.array(o)*sag for p,o in((EA,(-.05,0,-.6)),(EB,(.35,.1,0)),(EC,(-.1,.9,.2)))]; u=np.linspace(0,1,22)[:,None]
        P1=(1-u)**2*A+2*u*(1-u)*(C*1.75-(A+B)*.375)+u**2*B; v=np.linspace(0,1,16)[1:-1,None]; M_=(A+B)/2*.62+C*.38; P2=(1-v)**2*B+2*v*(1-v)*M_+v**2*A
        G.append(np.concatenate([P1,P2])); q=np.clip(np.abs(v*2-1),0,1); K_.append(np.concatenate([np.tile(ear_c*(1-.12*math.sin(t*9)**2),(22,1)),ear_in+(ear_c*.8-ear_in)*ss((q-.72)/.2)]))
    E.grid(np.array(G)*m_,np.array(K_))
    for i in range(6):                                                                                          # ragged outer edge
        t=.10+.13*i; p=EB*(1-t)+ET*t+np.array((.35,.1,0))*.10*math.sin(math.pi*t); d=(ET-EB)/np.linalg.norm(ET-EB); lock(E,mr([p-d*.12+(-.05,.03,0),p+(.0,0,0),p+d*(.09+.05*(i%2))+(.045+.025*(i%3==1),-.01,0)],s),[.05,.04,0],.5,ear_c*.92,n=14,k=10)
    E.obj('Ear.'+L,HAIR,'Hair',.010,rule='ear.'+L); F_=HM(); fc,fd=lin('c7a69a'),lin('8f6a66')
    base=lambda u,t:(EA*(1-u)+EB*u)*(1-t)+ET*t-lip*(.20*math.sin(math.pi*np.clip(u,0,1))*(1-t))
    for i in range(13):
        u0=.10+.62*(i/12); h_=.18+.30*math.sin(math.pi*(i+2)/15)+rg.uniform(-.03,.03); p=[base(u0,.02)+lip*.03,base(u0*.98+.02,.02+h_*.55)+lip*(.09),base(u0+.10+.05*rg.random(),.02+h_)+lip*.05]; j=rg.uniform(-.05,.05)
        lock(F_,mr(p,s),[.085,.075,0],.35,None,nrm=lip*m_,tone=lambda q,t,u,j=j:np.tile((fd+(fc-fd)*sm(t/.35))*(1+j),(len(u),1)),n=24,k=12)
    F_.obj('Ear fur.'+L,FUR,'Hair',.005,rule='ear.'+L)
    H_=np.array(G)                                                                                              # fur strokes on the back of the ear
    for a,b0,b1 in((6,2,20),(9,8,28),(12,3,22),(15,10,29),(17,4,16)): line(mr([H_[i][a]+(H_[i][a]-H_[i].mean(0))*.02 for i in np.linspace(b0,b1,9).astype(int)],s),.007,lin('4a1a1e'),c=(1.0*s,.4,3.2))
hairkeys(SL.obj('Strand lines',PAINT,'Hair',0),(),[(a,b,()) for a,b,_ in SLR+[(l1_,l2_,0)]])
# ---------- cords
for s,L in((1,'L'),(-1,'R')):
    m=HM(); m_=np.array((s,1,1)); u=np.cross(TAX,(0,0,1)); u/=np.linalg.norm(u); v=np.cross(TAX,u); a=np.linspace(0,TAU,41)
    for o,R,r,tw,col in((.0,.365,.043,.30,'6f5143'),(.07,.390,.050,-.25,'86654c'),(.14,.385,.042,.45,'5f4336')): m.grid([[(TIE+TAX*(o+.03*math.sin(t*2+tw*3))+(u*math.cos(t)+v*math.sin(t))*(R+r*math.cos(e))+TAX*r*1.1*math.sin(e))*m_ for e in np.linspace(0,TAU,12,endpoint=False)] for t in a],lin(col),caps=False)
    m.obj('Hair cord.'+L,GOLD,'Accessories',.007)
# ---------- twin tails: long strands that all follow one flowing line (TAIL in build.py, which the bones use too). No ripples of their own: only the line curves.
NT=320; d_=crom(TP,900); L_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(d_,axis=0),axis=1))]; L_/=L_[-1]; w_=crom(TAIL[:,3:5],900); g_=np.linspace(0,1,NT); TC=np.stack([np.interp(g_,L_,d_[:,i]) for i in range(3)],1); TR=np.stack([np.interp(g_,L_,w_[:,i]) for i in range(2)],1)/SC
kw=np.hanning(17)[1:-1]; kw/=kw.sum(); TC=np.stack([np.convolve(np.pad(TC[:,i],7,'reflect',reflect_type='odd'),kw,'valid') for i in range(3)],1); TC=(TC-OFF)/SC; TT=np.gradient(TC,axis=0); TT/=np.linalg.norm(TT,axis=1)[:,None]
def tf(t):
    x=np.clip(t,0,1)*(NT-1); i=min(int(x),NT-2); q=x-i; at=lambda A:A[i]*(1-q)+A[i+1]*q; T=at(TT); T/=np.linalg.norm(T); n=np.array((0,1.,0))-T*T[1]; n/=np.linalg.norm(n); a=np.cross(n,T); a*=1 if a[0]*-T[2]+a[2]*T[0]>0 else -1; return at(TC),a,n,at(TR),T      # a: outwards as seen from the front, n: backwards
def tcol(z): g=sm((-5.7-z)/2.7); return g,hb*(1-g)+pb_*g
for s,L in((1,'L'),(-1,'R')):
    m_=np.array((s,1,1)); T_=HM(); TL=HM()
    core=lambda t:(.80-.24*sm(t/.12))*(1-.75*sm((t-.78)/.20)); G=[];K_=[]
    for t in .955*np.linspace(0,1,170)**1.4:                                       # closer together at the top, where the tail bends most
        c,a,n,(rx,ry),_=tf(t); f=np.linspace(0,TAU,96,endpoint=False); k=core(t)*(1+.035*np.cos(f*9+3*t)); G.append(c+np.outer(np.cos(f)*rx*k,a)+np.outer(np.sin(f)*ry*k,n)); w_,q=tcol(c[2]); dk=hd_*(1-w_)+pd_*w_; K_.append(np.tile(q+(dk-q)*(.25+.55*sm((t-.04)/.10)),(96,1)))
    T_.grid(np.array(G)*m_,np.array(K_))
    def strand(e0,t0,t1,w,j=0,o=.80,tw=.6,bow=0.,e1=0.,thk=.20,cu=0.,lines=2,fade=.55,root=.35):
        """One strand from t0 to t1. e0: where round the tail (0 outwards, 90 degrees back); tw: how far it winds round; bow: how far a loose one swings clear before it comes back; cu: curl of the tip away from the tail."""
        n_=130; P=[];N=[];W_=[]
        for u in np.linspace(0,1,n_)**1.4:
            t=t0+(t1-t0)*u; c,a,b,(rx,ry),Tn=tf(t); rx,ry=max(rx,.10),max(ry,.10); e=e0+tw*(t-t0)*3+e1*math.sin(math.pi*u); d=a*math.cos(e)+b*math.sin(e); R=1/math.hypot(math.cos(e)/rx,math.sin(e)/ry); q=cu*sm((u-.72)/.28)
            P.append(c+d*(R*(o+.12*sm(u*4)+(0 if bow else .09*math.sin(t*15+e0*2)))+bow*math.sin(math.pi*u)**2+q)+Tn*max(t-1,0)*14); dn=a*math.cos(e)/rx+b*math.sin(e)/ry; N.append(dn/np.linalg.norm(dn)); W_.append(w*float(np.clip((rx+ry)/1.2,.45,1.1))*(root+(1-root)*sm(u/(.16 if root>.1 else .4)))*(1-.985*float(np.clip((u-fade)/(1-fade),0,1))**1.9))
        P=np.array(P); N=np.array(N); p1,p2=rg.uniform(0,6.28,2)
        def col(p,x,u):
            x=x**1.4
            g,c=tcol(p[2]); dk=hd_*(1-g)+pd_*g; lt=hl*(1-g)+pl_*g; t=t0+(t1-t0)*x; c=np.tile(c*(1+j),(len(u),1))*(1-.10*np.abs(u)**4-.10*ss((np.sin(u*8+p1)-.35)/.4)-.07*ss((np.sin(u*15+p2)-.4)/.4))[:,None]
            jg=.016*np.abs(np.sin(u*6+p2)); q=(ss((.026-np.abs(t-.095-jg))/.009)+.40*ss((.018-np.abs(t-.33-.03*math.sin(p1)-jg))/.008))*(1-ss((np.abs(u)-.6)/.2))*(.3+.7*ss((np.sin(u*9+p1)+.2)/.5)); c=c+(lt-c)*.60*np.clip(q,0,1)[:,None]; return np.clip(c+(dk-c)*max(.40*sm((x-.6)/.4),.6*sm((.045-t)/.03)),0,1)
        lock(T_,[tuple(p*m_) for p in P],W_,thk,None,tone=col,nrm=N*m_,n=n_,k=24,ink=.35)
        if lines:
            B=np.cross(np.gradient(P,axis=0),N); B/=np.linalg.norm(B,axis=1)[:,None]
            for _ in range(lines):
                f=rg.uniform(-.65,.65); a=rg.uniform(.02,.35); b=min(a+rg.uniform(.3,.55),.93); f2=f*rg.uniform(.3,1); ix=np.linspace(a*(n_-1),b*(n_-1),18).astype(int); g_=tcol(P[ix[8]][2])[0]
                line([(P[i]+B[i]*(f+(f2-f)*k/17)*W_[i]+N[i]*(W_[i]*thk*math.sqrt(1-f*f)+.007))*m_ for k,i in enumerate(ix)],rg.uniform(.0045,.008),lin('4a1a1e')*(1-g_)+lin('3f1c36')*g_,m=TL,c=P[60]*m_)
    # a few broad locks carry the shape; they wind round it and end one after another, narrower ones cross over them the other way
    for i in range(8): strand(i*TAU/8+.25*math.sin(i*2.1),.0,(.82,1.0,.90,.97,.76,1.01,.86,.94)[i],(.46,.38,.43,.36,.45,.37,.42,.39)[i],(.02,-.06,.0,.05,-.04)[i%5],.80+.05*(i%2),tw=(.75,.50,.62)[i%3],cu=(.05,.09,.02,.07)[i%4],lines=5,fade=(.58,.80)[i%2],root=.95)
    for e,t0,t1,w,tw,cu,j in((.6,.08,.60,.24,-.75,.12,.05),(3.4,.14,.74,.26,-.6,.18,-.05),(5.0,.22,.86,.22,-.7,.22,.04),(2.0,.34,.92,.24,-.6,.24,.0),(4.2,.44,1.0,.24,-.5,.26,.05),(.2,.52,1.02,.22,-.6,.24,-.04)): strand(e,t0,t1,w,j,.95,tw=tw,cu=cu,lines=3,root=.05)
    # loose ones that leave the outline and come back to it
    for e,t0,t1,w,bw in((.1,.13,.40,.10,.62),(3.2,.18,.47,.11,.55),(.0,.36,.60,.095,.66),(3.0,.44,.68,.10,.58),(.2,.58,.82,.09,.60),(3.2,.64,.88,.085,.52),(1.5,.20,.50,.10,.58),(4.7,.34,.62,.10,.60),(1.7,.52,.80,.09,.55)): strand(e,t0,t1,w,.04,.50,tw=.1,bow=bw+.12,thk=.45,lines=0,fade=.55,root=.05)
    # wisps that curl away at the end
    for e,t0,t1,w,cu in((3.3,.72,.92,.17,.42),(.1,.78,.96,.16,.40),(3.0,.84,.99,.15,.36),(4.6,.80,.97,.15,.36)): strand(e,t0,t1,w,.03,.45,tw=.2,cu=cu+.1,thk=.5,lines=0,root=.05)
    for q,w in(([(1.62,1.42,2.72),(1.72,1.42,2.98),(1.95,1.52,3.10),(2.22,1.66,2.98)],.055),([(1.58,1.52,2.74),(1.56,1.70,2.98),(1.70,1.95,3.06)],.045)): lock(T_,mr([tuple(np.array(a_)+(-.10,.0,.14)) for a_ in q],s),[.03,w,w*.8,0],.4,None,center=(1.4*s,1.5,2.3),tone=tone(0,9),n=40,k=12)      # tuft above the cord
    T_.obj('Twin tail.'+L,HAIR,'Hair',.008,rule='tail.'+L); TL.obj('Tail lines.'+L,PAINT,'Hair',0,rule='tail.'+L)
