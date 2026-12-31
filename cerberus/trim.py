# Builders for the outfit, run inside build.py's globals (outfit.py loads this first). Ornament is traced in px of references/{front,side,back}-view.png and laid on a surface.
# A surface S(x,row,off) takes arrays of px and gives points; off lifts them outwards (units; 100 px = 1). Always trace the image-LEFT half of the front and back views; parts are built for her left and mirrored.
from mathutils.geometry import delaunay_2d_cdt
_mix=lambda a,b,t:a+(b-a)*np.asarray(t)[...,None]
def shader(name,tones,gloss,rough,line,backface=False):
    "Flat tones by the light, times the vertex colour, plus a hard-edged reflection. tones: (position, colour)...; gloss: (position, added colour)..."
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; N=t.nodes; L=t.links; N.clear()
    def ramp(sh,stops):
        s=N.new('ShaderNodeShaderToRGB'); r=N.new('ShaderNodeValToRGB'); L.new(sh.outputs[0],s.inputs[0]); L.new(s.outputs[0],r.inputs[0]); e=r.color_ramp.elements
        while len(e)<len(stops): e.new(.5)
        for q,(p,c) in zip(e,stops): q.position=p; q.color=(*lin(c),1)
        return r
    d=N.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=(1,1,1,1); g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=rough; a=N.new('ShaderNodeVertexColor'); a.layer_name='Col'
    def mix(kind,p,q):
        x=N.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type=kind; x.inputs[0].default_value=1; L.new(p,x.inputs[6]); L.new(q,x.inputs[7]); return x.outputs[2]
    out=mix('ADD',mix('MULTIPLY',a.outputs[0],ramp(d,tones).outputs[0]),ramp(g,gloss).outputs[0]); e=N.new('ShaderNodeEmission'); o=N.new('ShaderNodeOutputMaterial'); L.new(out,e.inputs[0]); L.new(e.outputs[0],o.inputs[0]); m['line_mat']=line; return m
INK=flat('Line outfit','1e1216',True)
def banded(name,light,tones,line,shine=(),rim=None,brush=0,scale=(9,9,1.3)):
    "Tones by the angle between the surface and a light that stays with the camera (0 facing away, 1 facing it), times the vertex colour. shine: added colours by the same angle. rim: (width, colour) of the reflected light at the outline. brush: how far noise along the form pushes the tones, for a painted look (needs the attribute rest: see painted())."
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; N=t.nodes; L=t.links; N.clear(); new=N.new
    def ramp(v,stops,hard=False):
        r=new('ShaderNodeValToRGB'); L.new(v,r.inputs[0]); e=r.color_ramp.elements
        while len(e)<len(stops): e.new(.5)
        for q,(p,c) in zip(e,stops): q.position=p; q.color=(*lin(c),1)
        return r.outputs[0]
    def mth(op,a,b):
        x=new('ShaderNodeMath'); x.operation=op
        for k,v in enumerate((a,b)):
            if isinstance(v,(int,float)): x.inputs[k].default_value=v
            else: L.new(v,x.inputs[k])
        return x.outputs[0]
    def mix(kind,p,q):
        x=new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type=kind; x.inputs[0].default_value=1; L.new(p,x.inputs[6]); L.new(q,x.inputs[7]); return x.outputs[2]
    g=new('ShaderNodeNewGeometry'); v=new('ShaderNodeVectorTransform'); v.vector_type='NORMAL'; v.convert_from='WORLD'; v.convert_to='CAMERA'; L.new(g.outputs['Normal'],v.inputs[0]); x=new('ShaderNodeSeparateXYZ'); L.new(v.outputs[0],x.inputs[0]); z=mth('ABSOLUTE',x.outputs[2],0); l=np.array(light,float); l/=np.linalg.norm(l)
    d=mth('ADD',mth('ADD',mth('MULTIPLY',x.outputs[0],float(l[0])),mth('MULTIPLY',x.outputs[1],float(l[1]))),mth('MULTIPLY',z,float(l[2]))); d=mth('ADD',mth('MULTIPLY',d,.5),.5); hot=d
    if brush:
        a=new('ShaderNodeAttribute'); a.attribute_name='rest'; p=new('ShaderNodeMapping'); p.inputs['Scale'].default_value=scale; L.new(a.outputs['Vector'],p.inputs['Vector']); n=new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1; n.inputs['Detail'].default_value=3; L.new(p.outputs[0],n.inputs['Vector']); f=next(o for o in n.outputs if o.type=='VALUE'); hot=mth('ADD',d,mth('MULTIPLY',mth('SUBTRACT',f,.5),brush*.25)); d=mth('ADD',d,mth('MULTIPLY',mth('SUBTRACT',f,.5),brush))
    c=new('ShaderNodeVertexColor'); c.layer_name='Col'; out=mix('MULTIPLY',c.outputs[0],ramp(d,tones))
    if shine: out=mix('ADD',out,ramp(hot,shine))
    if rim: out=mix('ADD',out,ramp(z,[(0,rim[1]),(rim[0]*.8,rim[1]),(rim[0],'000000')]))
    e=new('ShaderNodeEmission'); o=new('ShaderNodeOutputMaterial'); L.new(out,e.inputs[0]); L.new(e.outputs[0],o.inputs[0]); m['line_mat']=line; return m
_SRC=open(HERE+'/trim.py',encoding='utf8').read()
LIGHT=(-.42,.66,.62)
LEATHER=banded('Leather',(-.42,.40,.80),[(.28,'4c363a'),(.52,'664a4d'),(.72,'94797a'),(.85,'d2bcb9'),(.94,'ffffff')],INK,[(.93,'000000'),(.965,'2a0f0b'),(.988,'44190f'),(1,'6a2d20')],(.22,'34150f'),.14)
MATT=banded('Leather matt',(-.42,.40,.80),[(.30,'5a4246'),(.52,'7d5f62'),(.70,'a88e8e'),(.86,'e4d2d0'),(.95,'ffffff')],INK,[(.95,'000000'),(1,'341711')],(.16,'241010'),.12)
SILVER=banded('Silver',LIGHT,[(.10,'9a786a'),(.26,'74594f'),(.42,'5c463f'),(.55,'8f7b71'),(.68,'c9bab1'),(.80,'dcd1c9'),(.88,'f4ece7'),(.94,'ffffff')],INK,[(.90,'000000'),(.95,'5a544e'),(1,'8a847c')],None)
def painted(objs):
    "The rest position of every vertex, for the brush noise."
    for o in objs: a=o.data.attributes.new('rest','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',np.array([v.co for v in o.data.vertices]).ravel())
def contact(objs,metal,near=1.0,far=4.5,dark=.42):
    "Leather is darker beside whatever lies on it (px)."
    from mathutils.kdtree import KDTree
    P=np.vstack([np.array([v.co for v in o.data.vertices]) for o in metal]); k=KDTree(len(P)); [k.insert(p,i) for i,p in enumerate(P)]; k.balance()
    for o in objs:
        c=o.data.color_attributes['Col']; q=np.zeros(len(c.data)*4); c.data.foreach_get('color',q); q=q.reshape(-1,4); d=np.array([k.find(v.co)[2] for v in o.data.vertices])*100; q[:,:3]*=(dark+(1-dark)*ss((d-near)/(far-near)))[:,None]; c.data.foreach_set('color',q.ravel())
GOLD=shader('Gold',[(.18,'8a5f3c'),(.36,'c0955f'),(.60,'ffffff')],[(.50,'000000'),(.70,'6a5530')],.30,INK)
CORD=shader('Cord',[(.18,'7a6058'),(.42,'ffffff')],[(.45,'000000'),(.65,'7a5a30')],.35,INK)
GEM=shader('Gem',[(.18,'8a5a66'),(.45,'ffffff')],[(.35,'000000'),(.45,'6a3a34'),(.8,'e8c0b4')],.22,INK)
CO=dict(leather=lin('6b2b27'),deep=lin('4a1c1c'),silver=lin('c3b4ac'),sdark=lin('7b665b'),slight=lin('efe6e0'),gold=lin('d2a656'),gem=lin('c8322a'),gemlit=lin('f58a72'),inlay=lin('7a2320'))
def nrm(v): return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
def arr(*q): return np.broadcast_arrays(*[np.asarray(v,float) for v in q])
def knife(c,N,B,W,h,col):
    "Section of a trim: a ridge between two flat sides, on a dark foot. Doubled points keep the ridge bright."
    G=np.stack([c-B*W-N*.02,c-B*W+N*h*.10,c-B*W*.14+N*h,c+B*W*.14+N*h,c+B*W+N*h*.10,c+B*W-N*.02],1); return G,np.stack([col*.25,col*.55,np.minimum(col*1.3,1),np.minimum(col*1.3,1),col*.55,col*.25])
def strip(m,S,pts,w,h=.03,col=None,lift=.0,n=None,closed=False,s=1,curve=True,cross=5):
    "Raised, bevelled trim along px points. w: half widths in px (one or one per point). It bites .02 into what it lies on."
    pts=np.array(pts,float); w=np.broadcast_to(np.asarray(w,float),(len(pts),)) if np.ndim(w)==0 else np.asarray(w,float); col=CO['silver'] if col is None else col
    if closed: pts=np.vstack([pts,pts[:1]]); w=np.r_[w,w[:1]]
    ln=np.linalg.norm(np.diff(pts,axis=0),axis=1).sum(); n=n or max(6,int(ln/1.2))
    if closed: q=np.vstack([pts[-3:-1],pts,pts[1:3]]); u0=len(q); P=crom(q,(len(q)-1)*40+1)[80:-80]; W=crom(np.r_[w[-3:-1],w,w[1:3]],(u0-1)*40+1)[80:-80,0]; d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; t=np.linspace(0,d[-1],n+1); P=np.stack([np.interp(t,d,P[:,i]) for i in(0,1)],1); W=np.interp(t,d,W); P[-1]=P[0]; W[-1]=W[0]
    elif curve: P=crom(pts,n); W=crom(w,n)[:,0]
    else: u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]; t=np.linspace(0,u[-1],n); P=np.stack([np.interp(t,u,pts[:,i]) for i in(0,1)],1); W=np.interp(t,u,w)
    W=np.maximum(W*1.15,.10)/100; l=np.full(len(P),lift) if np.ndim(lift)==0 else np.interp(np.linspace(0,1,len(P)),np.linspace(0,1,len(lift)),lift)
    c=S(P[:,0],P[:,1],l); N=nrm(S(P[:,0],P[:,1],l+.03)-c); T=np.gradient(c,axis=0) if not closed else (lambda t:np.vstack([t,t[:1]]))(np.roll(c[:-1],-1,0)-np.roll(c[:-1],1,0)); T=nrm(T); B=nrm(np.cross(T,N)); hh=np.minimum(h,W*1.1)[:,None]
    G,K=knife(c,N,B,W[:,None],hh,col); m.grid(side(G,s),np.tile(K,(len(G),1,1)),caps=not closed); return P
def _inside(P,poly):
    x,y=P[:,0],P[:,1]; r=np.zeros(len(P),bool); a=np.asarray(poly); b=np.roll(a,-1,0)
    for (x0,y0),(x1,y1) in zip(a,b):
        if y0!=y1: r^=((y0>y)!=(y1>y))&(x<(x1-x0)*(y-y0)/(y1-y0)+x0)
    return r
def _dist(P,poly):
    a=np.asarray(poly,float); b=np.roll(a,-1,0); d=np.full(len(P),1e9)
    for p,q in zip(a,b): e=q-p; t=np.clip(((P-p)@e)/max(e@e,1e-9),0,1); d=np.minimum(d,np.linalg.norm(P-(p+t[:,None]*e),axis=1))
    return d
def _dense(poly,step):
    a=np.asarray(poly,float); o=[]
    for p,q in zip(a,np.roll(a,-1,0)): k=max(1,int(round(np.linalg.norm(q-p)/step))); o+=[p+(q-p)*i/k for i in range(k)]
    return np.array(o)
def smooth_poly(pts,n=60): q=np.array(pts,float); q=np.vstack([q[-2:],q,q[:3]]); k=(len(q)-1)*12+1; return crom(q,k)[24:-24][np.linspace(0,k-49,n,endpoint=False).round().astype(int)]
def plate(m,S,poly,h=.02,bevel=2.2,col=None,edge=None,holes=(),lift=.02,thick=.03,step=1.1,s=1,under=None,out=.1,shade=.6):
    "Solid plate over a px outline. It rises from the edge to h: over bevel px, or, with bevel None, all the way to a ridge along its middle."
    col=CO['sdark'] if col is None else col; edge=col*.6 if edge is None else edge; L=[_dense(poly,step)]+[_dense(q,step) for q in holes]; V=np.vstack(L); E=[]; k=0
    for q in L: E+=[(k+i,k+(i+1)%len(q)) for i in range(len(q))]; k+=len(q)
    lo,hi=V.min(0),V.max(0); gx,gy=np.meshgrid(np.arange(lo[0],hi[0],step),np.arange(lo[1],hi[1],step*.87)); gx[1::2]+=step/2; g=np.stack([gx.ravel(),gy.ravel()],1); bd=lambda P:np.min([_dist(P,q) for q in (poly,*holes)],0); g=g[_inside(g,poly)]
    for q in holes: g=g[~_inside(g,q)]
    g=g[bd(g)>step*.45]; r=delaunay_2d_cdt([Vector(p) for p in np.vstack([V,g])],E,[],0,1e-5); P=np.array([tuple(p) for p in r[0]]); F=[f for f in r[2]]; c=np.array([P[list(f)].mean(0) for f in F]); ok=_inside(c,poly)
    for q in holes: ok&=~_inside(c,q)
    F=[f for f,o in zip(F,ok) if o]; d=bd(P); d[d<1e-3]=0; t=np.clip(d/(bevel or max(d.max(),1e-6)),0,1); top=S(P[:,0],P[:,1],lift+h*t); low=S(P[:,0],P[:,1],np.full(len(P),lift-thick)); n=len(P)
    cnt={}
    for f in F:
        for a,b in zip(f,f[1:]+f[:1]): cnt[(a,b)]=1
    rim=[(a,b) for a,b in cnt if (b,a) not in cnt]; f=[tuple(q) for q in F]+[tuple(i+n for i in q[::-1]) for q in F]+[(a+n,b+n,b,a) for a,b in rim]
    K=np.minimum(_mix(edge,col,np.clip(d/1.6,0,1))*(1+shade*ss((d-1.5)/5))[:,None],1); m.add(side(np.vstack([top,low]),s),f,np.vstack([K,np.tile(edge*.7 if under is None else under,(n,1))]),[out]*(2*n))     # hardly any outline: the ribs along its edges have theirs
def cv(*pts,k=7):
    "Smooth line through points; a point with a third value is a corner."
    o=[]; run=[]
    for p in pts:
        run.append(p[:2])
        if len(p)>2 and len(run)>1: o+=[tuple(q) for q in crom(np.array(run,float),(len(run)-1)*k+1)][:-1] if len(run)>2 else run[:-1]; run=[p[:2]]
    return o+([tuple(q) for q in crom(np.array(run,float),(len(run)-1)*k+1)] if len(run)>2 else run)
def _contour(X,Y,F,lv):
    "Segments of the line F=lv on a grid (marching triangles), as pairs of points."
    f=F-lv; f=np.where(np.abs(f)<1e-6,1e-6,f); P=np.stack([X,Y],-1); out=[]
    a,b,c,d=(slice(None,-1),slice(None,-1)),(slice(None,-1),slice(1,None)),(slice(1,None),slice(1,None)),(slice(1,None),slice(None,-1))
    for T in((a,b,c),(a,c,d)):
        p=[P[q].reshape(-1,2) for q in T]; v=[f[q].ravel() for q in T]
        for i in range(3):                                                          # corner i alone on its side
            j,k=(i+1)%3,(i+2)%3; o=(np.sign(v[i])!=np.sign(v[j]))&(np.sign(v[i])!=np.sign(v[k])); o&=np.isfinite(v[i]+v[j]+v[k])
            if o.any(): e=lambda n:p[i][o]+(p[n][o]-p[i][o])*np.clip(v[i][o]/(v[i][o]-v[n][o]),.06,.94)[:,None]; out.append(np.stack([e(j),e(k)],1))
    return np.vstack(out) if out else np.zeros((0,2,2))
def wr_(*pts,col=None,base=0,h=1.0): return ('w',np.array(pts,float),col,base,h)                      # a ridge: (x, row, half width)...; base lifts it (px) where it crosses a plate
def pl_(poly,col=None,holes=(),lip=1.,h=.9,ridge=(),rise=1.2,reach=9): return ('p',poly,col,holes,lip,h,ridge,rise,reach)   # a plate with a raised lip, and ridge lines it rises to
def rc_(poly,depth=.7,col=None): return ('r',poly,col,depth)                                      # a sunk panel in a plate
def mirr(parts,c):
    "The same parts and their mirror image about px c."
    f=lambda q:[(2*c-p[0],*p[1:]) for p in q]; o=list(parts)
    for p in parts: o.append(('w',np.array(f(p[1])),*p[2:]) if p[0]=='w' else ('p',f(p[1]),p[2],[f(h) for h in p[3]],p[4],p[5],[f(r) for r in p[6]],*p[7:]) if p[0]=='p' else ('r',f(p[1]),*p[2:]))
    return o
_KEEP={}
def _into(t,f):
    "Put a finished file in its place; another build may have it open, and then has the same one."
    import os
    try: os.replace(t,f)
    except PermissionError: os.path.exists(t) and os.remove(t)
def _plan(parts,step,res):
    "The flat plan of a carved piece: points, triangles, heights and slopes. It depends on nothing but its parts, so it is kept on disk (old/plans) and only drawn again when they change."
    import hashlib,pickle,inspect,os
    code=_SRC[_SRC.index("\ndef _planned("):_SRC.index("\ndef carve(")]; key=hashlib.md5(pickle.dumps((repr([[np.asarray(x,float).round(4).tolist() if isinstance(x,np.ndarray) else x if isinstance(x,(str,int,float,type(None))) else [np.asarray(y,float).round(4).tolist() for y in x] for x in p[:2]+(None,)+p[3:]] for p in parts]),step,res,code))).hexdigest(); d=HERE+'/old/plans'; os.makedirs(d,exist_ok=True); f=f'{d}/{key}.pkl'
    if os.path.exists(f): return pickle.load(open(f,'rb'))
    import time; t0=time.time(); r=_planned(parts,step,res); print('TIME plan',round(time.time()-t0,1),len(parts),len(r[0]),flush=True); t=f'{f}.{os.getpid()}'; h_=open(t,'wb'); pickle.dump(r,h_); h_.close(); _into(t,f); return r
def _planned(parts,step,res):
    Q=[]
    for p in parts:
        if p[0]=='w': q=p[1]; n=max(2,int(np.linalg.norm(np.diff(q[:,:2],axis=0),axis=1).sum()/.8)); Q.append(crom(q,n))
        else: Q.append(np.array(p[1],float)[:,:2])
    A=np.vstack([q[:,:2] for q in Q]); lo,hi=A.min(0)-4,A.max(0)+4; X,Y=np.meshgrid(np.arange(lo[0],hi[0],res),np.arange(lo[1],hi[1],res))
    def fields(P):
        "For each part: how deep inside it a point lies (px), and the height there."
        o=[]
        for p,q in zip(parts,Q):
            if p[0]=='w':
                f=np.full(len(P),-1e9); wd=np.ones(len(P))
                for j_ in range(0,len(q)-1,8):                                          # eight steps at a time, and only the points near them
                    z=q[j_:j_+9]; m_=z[:,2].max()+3; I_=np.nonzero(((P>z[:,:2].min(0)-m_)&(P<z[:,:2].max(0)+m_)).all(1))[0]
                    if not len(I_): continue
                    a,e=z[:-1,:2],z[1:,:2]-z[:-1,:2]; d_=P[I_][:,None]-a; t=np.clip((d_*e).sum(2)/np.maximum((e*e).sum(1),1e-9),0,1); u=z[:-1,2]+(z[1:,2]-z[:-1,2])*t; v=u-np.sqrt(((d_-t[:,:,None]*e)**2).sum(2)); b_=v.argmax(1); r_=np.arange(len(I_)); v=v[r_,b_]; u=u[r_,b_]; g_=v>f[I_]; f[I_[g_]]=v[g_]; wd[I_[g_]]=u[g_]
                o.append((f,p[3]+f*p[4],f/np.maximum(wd,.3)))
            else:
                hs=p[3] if p[0]=='p' else (); d=np.min([_dist(P,k) for k in (q,*hs)],0); i=_inside(P,q)
                for k in hs: i&=~_inside(P,k)
                f=np.where(i,d,-d)
                if p[0]=='r': o.append((f,p[3]*ss(f/1.3))); continue
                l=p[4]; H=np.interp(f,[-9,0,.55,1.05,1.7],[-9,.1,p[5]+.9*l,p[5]+.9*l,p[5]])
                for r in p[6]: r=np.array(r,float)[:,:2]; D=np.min([np.linalg.norm(P-(a+np.clip(((P-a)@(b-a))/max((b-a)@(b-a),1e-9),0,1)[:,None]*(b-a)),axis=1) for a,b in zip(r,r[1:])],0); H=np.where(f>0,np.maximum(H,p[5]+p[7]*np.clip(1-D/p[8],0,1)*np.clip(f/1.7,0,1)),H)
                o.append((f,H))
        return o
    def total(P):
        o=fields(P); so=[k for k,p in enumerate(parts) if p[0]!='r']; f=np.max([o[k][0] for k in so],0); H=np.stack([o[k][1] for k in so]); w=np.array(so)[(H+np.array([.06 if parts[k][0]=='w' else 0 for k in so])[:,None]).argmax(0)]; h=H.max(0)      # on a shared line the ridge gives the colour
        for k,p in enumerate(parts):
            if p[0]=='r': on=np.array([parts[i][0]=='p' for i in w]); h=h-np.where(on,o[k][1],0)*(o[k][0]>0)
        return f,h,w,o
    G=np.stack([X.ravel(),Y.ravel()],1); f,h,w,o=total(G); g=lambda v:v.reshape(X.shape); C=[_contour(X,Y,g(f),0.)]; so=[k for k,p in enumerate(parts) if p[0]!='r']
    for k,p in enumerate(parts):
        if p[0]=='p' and p[4]: C+=[_contour(X,Y,g(o[k][0]),v) for v in(.55,1.05,1.7,2.7)]
        if p[0]=='w': C+=[_contour(X,Y,g(np.where(o[k][0]>-.5,o[k][2],-1)),v) for v in(.55,.88)]                   # the edges of its bright crest
        if p[0]=='r': C+=[_contour(X,Y,g(o[k][0]),v) for v in(-.3,0.,.7,1.3)]
        elif len(so)>1: q_=g(o[k][1]-np.max([o[j][1] for j in so if j!=k],0)); C+=[_contour(X,Y,q_,v) for v in((0.,) if p[0]=='p' else (0.,-.4))]     # where two parts meet; a second line close by keeps their colours apart
    L=[(q[i,:2],q[i+1,:2]) for p,q in zip(parts,Q) if p[0]=='w' for i in range(len(q)-1)]+[(np.array(a),np.array(b)) for p in parts if p[0]=='p' for r in p[6] for a,b in zip(_line(r),_line(r)[1:])]
    C.append(np.array(L).reshape(-1,2,2)); C=np.vstack(C); fm=total(C.reshape(-1,2))[0].reshape(-1,2); first=len(_contour(X,Y,g(f),0.)); ok=(fm>-.02).all(1); ok[:first]=True; ok[first:]&=(fm[first:]>.12).all(1); C=C[ok]
    V=np.round(C.reshape(-1,2)/.03).astype(int); u,inv=np.unique(V,axis=0,return_inverse=True); inv=inv.ravel(); V=u*.03; E=[(int(a),int(b)) for a,b in inv.reshape(-1,2) if a!=b]
    gx,gy=np.meshgrid(np.arange(lo[0],hi[0],step),np.arange(lo[1],hi[1],step*.87)); gx[1::2]+=step/2; I=np.stack([gx.ravel(),gy.ravel()],1); I=I[total(I)[0]>.3]
    from mathutils.kdtree import KDTree
    kd=KDTree(len(V)); [kd.insert((*v,0),i) for i,v in enumerate(V)]; kd.balance(); I=np.array([p for p in I if kd.find((*p,0))[2]>step*.5]).reshape(-1,2)
    r=delaunay_2d_cdt([Vector(p) for p in np.vstack([V,I])],E,[],0,1e-4); P=np.array([tuple(p) for p in r[0]]); F=r[2]; c=np.array([P[list(q)].mean(0) for q in F]); F=[q for q,k in zip(F,total(c)[0]) if k>0]
    use=sorted({i for q in F for i in q}); ix={i:n for n,i in enumerate(use)}; P=P[use]; F=[tuple(ix[i] for i in q) for q in F]; f,h,w,o=total(P); f[np.abs(f)<.06]=0; n=len(P)
    T=np.array(F); c=P[T].mean(1)[:,None]; q=(c+(P[T]-c)*.72).reshape(-1,2); h_=lambda dx,dy:np.maximum(total(q+(dx,dy))[1],0); d_=.06; hx=(h_(d_,0)-h_(-d_,0))/(2*d_)*.01; hy=(h_(0,d_)-h_(0,-d_))/(2*d_)*.01
    _,_,w2,o2=total(q); cf=np.ones(len(q))
    for k,p in enumerate(parts):
        if p[0]=='w': cf=np.where(w2==k,1-.85*ss((o2[k][2]-.62)/.26),cf)                          # the crest is rounded, so it faces outward and shines
    fx,fy=[(total(P+e)[0]-total(P-e)[0])/.3 for e in((.15,0),(0,.15))]; return P,F,f,h,w,o,hx*cf,hy*cf,fx,fy
def carve(m,S,parts,lift=.004,step=1.1,s=1,thick=.03,res=.45,out=1.,free=False):
    "One solid piece of metal from ridges, plates and sunk panels that run into each other. Heights and widths in px. Every crease is a row of vertices."
    P,F,f,h,w,o,hx,hy,fx,fy=_plan(parts,step,res); n=len(P)
    K=np.zeros((n,3))
    for k,p in enumerate(parts):
        i=w==k; fk=o[k][0]
        if p[0]=='w': cw=CO['silver'] if p[2] is None else p[2]; r_=o[k][2]; K[i]=_mix(cw*(.62+.35*np.clip(r_,0,1))[:,None],np.ones(3)*1.15 if p[2] is None else cw*1.45,.97*ss((r_-.55)/.33))[i]
        elif p[0]=='p': cp_=CO['sdark']*1.25 if p[2] is None else p[2]; li=np.interp(fk,[0,.55,1.05,1.7],[.3,1,1,0])*p[4]; gr=np.interp(fk,[1.05,1.7,2.7],[0,1,0])*p[4]; K[i]=((cp_*(1-.55*gr)[:,None])*(1-li)[:,None]+CO['slight']*li[:,None])[i]
    for k,p in enumerate(parts):
        if p[0]=='r': i=(o[k][0]>-.3)&np.array([parts[q][0]=='p' for q in w]); t=np.interp(o[k][0],[-.3,0,.7,1.3],[1,.6,.38,.74 if p[2] is None else 1]); K[i]=((K if p[2] is None else np.where((o[k][0]>.7)[:,None],np.array(p[2]),K))*t[:,None])[i]
    top=S(P[:,0],P[:,1],lift+np.maximum(h,0)/100); low=S(P[:,0],P[:,1],lift-thick*(np.clip(f/3,.08 if free is True else free,1) if free else 1.)*np.ones(n)); cnt={(a,b) for q in F for a,b in zip(q,q[1:]+q[:1])}; rim=[(a,b) for a,b in cnt if (b,a) not in cnt]
    # shading straight from the carved form, corner by corner, so that the triangles never show
    l0=np.full(n,lift); B0=S(P[:,0],P[:,1],l0); N=nrm(S(P[:,0],P[:,1],l0+.03)-B0); e_=1.2; Tx=(S(P[:,0]+e_,P[:,1],l0)-S(P[:,0]-e_,P[:,1],l0))/(2*e_); Ty=(S(P[:,0],P[:,1]+e_,l0)-S(P[:,0],P[:,1]-e_,l0))/(2*e_); Tx-=N*(Tx*N).sum(1)[:,None]; Ty-=N*(Ty*N).sum(1)[:,None]
    gxx,gyy,gxy=(Tx*Tx).sum(1)+1e-8,(Ty*Ty).sum(1)+1e-8,(Tx*Ty).sum(1); D=np.maximum(gxx*gyy-gxy**2,1e-10)[:,None]; Ux=(Tx*gyy[:,None]-Ty*gxy[:,None])/D; Uy=(Ty*gxx[:,None]-Tx*gxy[:,None])/D
    T=np.array(F); ii=T.ravel(); nn=nrm(N[ii]-Ux[ii]*hx[:,None]-Uy[ii]*hy[:,None]); nn=side(nn,s).reshape(-1,3,3); f0,v0=len(m.f),len(m.v); m.ln=getattr(m,'ln',[])
    t0=P[T]; dn=(np.cross(top[T[:,1]]-top[T[:,0]],top[T[:,2]]-top[T[:,0]])*N[T].mean(1)).sum()<0; F=[q[::-1] for q in F] if dn else F; nn=nn[:,::-1] if dn else nn; rim=[(b,a) for a,b in rim] if dn else rim
    m.ln.append((f0,np.array(F)+v0,nn))
    m.add(side(np.vstack([top,low]),s),F+[tuple(i+n for i in q[::-1]) for q in F]+[(b,a,a+n,b+n) for a,b in rim],np.vstack([K,np.tile(CO['sdark']*.3,(n,1))]),np.zeros(2*n)); m.own=getattr(m,'own',[])+list(range(f0,len(m.f)))
    # the drawn outline: an own dark shell, a little wider than the piece, that shows its inside only
    o_=.0075*out; r2=np.zeros((n,2)); ra=np.array(rim); e=P[ra[:,1]]-P[ra[:,0]]; e/=np.maximum(np.linalg.norm(e,axis=1),1e-9)[:,None]; e=np.stack([e[:,1],-e[:,0]],1); m_=(P[ra[:,0]]+P[ra[:,1]])/2; g_=np.stack([fx,fy],1); e*=-np.sign((e*g_[ra].mean(1)).sum())
    np.add.at(r2,ra[:,0],e); np.add.at(r2,ra[:,1],e); nx,pv=np.arange(n),np.arange(n); nx[ra[:,0]]=ra[:,1]; pv[ra[:,1]]=ra[:,0]; un=lambda q:q/np.maximum(np.linalg.norm(q,axis=1),1e-9)[:,None]
    for _ in range(4): r2=un(r2); r2=2*r2+r2[nx]+r2[pv]                                                    # even along the rim: a zigzag here lets the outline cut through the rim and leaves dark ticks
    r2=un(r2)*(np.abs(r2).sum(1)>1e-6)[:,None]; R=(Ux*r2[:,:1]+Uy*r2[:,1:]); R=R/np.maximum(np.linalg.norm(R,axis=1),1e-9)[:,None]*(np.abs(r2).sum(1)>1e-6)[:,None]; q=m.shell=getattr(m,'shell',M()); up=top+N*(o_*np.where(f<.05,.1,np.where(f<.5,.5,.2)))[:,None]+R*o_; dn_=(low if free else S(P[:,0],P[:,1],np.full(n,max(lift-thick,.003))))+R*o_*(.9 if free else 1.2)
    wn=np.stack([nrm(R[ra[:,1]]+.3*N[ra[:,1]]),nrm(R[ra[:,0]]+.3*N[ra[:,0]]),R[ra[:,0]],R[ra[:,1]]],1); m.ln.append((f0+2*len(F),np.stack([ra[:,1],ra[:,0],ra[:,0]+n,ra[:,1]+n],1)+v0,side(wn.reshape(-1,3),s).reshape(wn.shape)))   # the rim wall is shaded smooth too
    q.add(side(np.vstack([up,dn_]),s),[t[::-1] for t in F]+[tuple(i+n for i in t) for t in F]+[(a+n,b+n,b,a)[::1] if False else (b+n,a+n,a,b) for a,b in rim],CO['sdark'])
def _line(r,d=.8):
    r=np.array(r,float)[:,:2]; o=[]
    for a,b in zip(r,r[1:]): k=max(1,int(np.linalg.norm(b-a)/d)); o+=[a+(b-a)*i/k for i in range(k)]
    return o+[r[-1]]
def ink(m,S,pts,w=.55,lift=.0,col=None,s=1,h=.004):
    "A drawn line on the surface: engraving in metal (dark), creases and shine on leather. It has no outline of its own."
    pts=np.array(pts,float); n=max(8,int(np.linalg.norm(np.diff(pts,axis=0),axis=1).sum()/1.2)); P=crom(pts,n); u=np.linspace(0,1,n); W=np.maximum(w*np.sin(np.pi*np.clip(u,.02,.98))**.6,.1)/100; c=S(P[:,0],P[:,1],np.full(n,lift+h)); N=nrm(S(P[:,0],P[:,1],np.full(n,lift+h+.03))-c); B=nrm(np.cross(nrm(np.gradient(c,axis=0)),N))*W[:,None]
    m.grid(side(np.stack([c-B,c+N*.002,c+B,c-N*.01],1),s),CO['sdark']*.35 if col is None else col)
LINES=flat('Painted lines')
def glow(m,S,pts,w=1.5,lift=.0,s=1,col=None,hot=None):
    "Shine painted on leather: a broad soft streak with a bright heart."
    col=CO['leather'] if col is None else col; hot=lin('e39a80') if hot is None else hot; q=np.array(pts,float); a=q[0]+(q[-1]-q[0])*0; n=len(q)
    for k,(t,c) in enumerate(((1.9,col*1.22),(1.35,col*1.5),(.8,col*2.0),(.34,hot))): e=.09*k; p=crom(q,41)[int(41*e/2):41-int(41*e*.8)]; ink(m,S,p[::4] if len(p)>8 else p,w*t,lift+.0012*k,c,s)
def gem(m,S,c,w,h,lift=.03,up=.05,s=1,tilt=0,ms=None):
    "Pointed stone, w and h half sizes in px; ms: silver object that gets its setting."
    a=np.linspace(0,TAU,16,endpoint=False); q=np.stack([w*np.sign(np.sin(a))*np.abs(np.sin(a))**1.7,-h*np.cos(a)],1); R=np.array(((math.cos(tilt),-math.sin(tilt)),(math.sin(tilt),math.cos(tilt)))); f=lambda k,o:S(c[0]+(q*k@R.T)[:,0],c[1]+(q*k@R.T)[:,1],np.full(16,o))
    K=np.stack([np.tile(CO['gem']*.35,(16,1)),np.tile(CO['gem']*.6,(16,1)),_mix(CO['gem']*.8,CO['gemlit'],np.clip(-q[:,1]/h,0,1)),np.tile(CO['gem'],(16,1))]); m.grid(side(np.stack([f(1,lift-.03),f(1,lift),f(.55,lift+up),f(.05,lift+up*1.05)]),s),K)
    if ms is not None: strip(ms,S,(np.array(c)+q*(1+.9/w)@R.T)[::2],.8,.03,lift=lift-.005,closed=True,s=s)
def done(m,name,mat,rule,out=.007,sharp=32):
    o=m.obj(name,mat,'Clothes',out if any(np.ravel(m.w)) else 0); o.data.set_sharp_from_angle(angle=math.radians(sharp)); ln=getattr(m,'ln',None)
    if ln:
        me=o.data; vi=np.zeros(len(me.loops),int); me.loops.foreach_get('vertex_index',vi); ls=np.zeros(len(me.polygons),int); me.polygons.foreach_get('loop_start',ls); rev=getattr(m,'flip',False)
        for i in m.own:                                                          # the way round of a carved face is known; Blender's guess is not always right
            a,b=vi[ls[i]],vi[ls[i]+1]; q=m.f[i]; n_=len(q); k=q.index(a)
            if q[(k-1)%n_ if rev else (k+1)%n_]!=b: me.polygons[i].flip()
        me.update(); me.loops.foreach_get('vertex_index',vi); q=np.zeros(len(me.loops)*3); me.corner_normals.foreach_get('vector',q); q=q.reshape(-1,3)
        for f0,T_,nn in ln:
            L_=ls[f0:f0+len(T_),None]+np.arange(T_.shape[1]); w=(vi[L_][:,:,None]==T_[:,None,:]).argmax(2); q[L_]=np.take_along_axis(nn,w[:,:,None],1)
        me.normals_split_custom_set([tuple(v) for v in q])
    if hasattr(m,'shell'):
        k=m.shell; k.v=[tuple(p) for p in k.v]; add(k.obj('Edge '+name,LINE,'Clothes',0,False),rule)
    return add(o,rule)
# surfaces by px
def turn_(u): return (.5*np.arcsin(np.clip(u*.97,-1,1))+.5*1.36*u)*np.where(u>0,1.24,1)                                   # share of the half width -> angle; past the outline it wraps on round
def arm_side(x,row,off=0,lean=0):                                                                       # her arm seen from outside
    x,row,off,lean=arr(x,row,off,lean); sh=x.shape; x,row,off,lean=x.ravel(),row.ravel(),off.ravel(),lean.ravel(); _,y,r=tab(ARM,row).T; return arm(math.pi/2-turn_(((y+(x-255)/100))/(r+lean)),row,off+lean).reshape(*sh,3)
def arm_a(x,row,off=0): x,row,off=arr(x,row,off); return arm(np.radians(x).ravel(),row.ravel(),off.ravel()).reshape(*x.shape,3)      # x is the angle in degrees: 0 front, 90 outside, -90 inside, 180 back
def hoop(m,S,f,a0,a1,w,h=.03,n=40,s=1,lift=0.,col=None):
    "Trim round a limb: row f(angle) from a0 to a1 degrees. Widths in px whatever the angle."
    a=np.linspace(a0,a1,n); full=abs(a1-a0)>=360; a=a[:-1] if full else a; r=np.array([f(q) for q in a],float); w_=np.interp(np.linspace(0,1,len(a)),np.linspace(0,1,np.size(w)),np.ravel(w)); c=S(a,r,np.full(len(a),lift)); N=nrm(S(a,r,np.full(len(a),lift+.03))-c)
    T=nrm(np.roll(c,-1,0)-np.roll(c,1,0) if full else np.gradient(c,axis=0)); B=nrm(np.cross(T,N)); W=np.maximum(w_*1.15,.10)[:,None]/100; hh=np.minimum(h,W*1.1); col=CO['silver'] if col is None else col
    G,K=knife(c,N,B,W,hh,col); G=np.concatenate([G,G[:1]]) if full else G; m.grid(side(G,s),np.tile(K,(len(G),1,1)),caps=not full)
# surfaces found by looking: from the camera of a drawing onto the garment itself
from mathutils.bvhtree import BVHTree
CENTRE=dict(front=247,back=254,side=255,inner=255)
def _kept(tag,x,row,look):
    "Points and normals looked up on an object. Large sets are kept, in memory and in old/plans, under the shape, the view and the px, so only what changed is looked up again."
    import hashlib,os
    if len(x)<150: return look()
    k=hashlib.md5(tag+x.tobytes()+row.tobytes()).hexdigest(); f=f'{HERE}/old/plans/{k}.npy'
    if k not in _KEEP:
        if os.path.exists(f): _KEEP[k]=np.load(f)
        else: os.makedirs(HERE+'/old/plans',exist_ok=True); _KEEP[k]=np.array(look()); t=f'{f}.{os.getpid()}.npy'; np.save(t,_KEEP[k]); _into(t,f)
    return _KEEP[k]
def _tag(V,F,*q): import hashlib; return hashlib.md5(np.round(np.array(V,float),5).tobytes()+np.array([i for f in F for i in f]).tobytes()+repr(q).encode()).digest()
def onto(ob,view,soft=2,turn=0):
    "S(x,row,off) for px of the front, back or side drawing (image-left half; the side view shows her outer side) on the surface of ob, for her left half. turn swings the camera (degrees) for parts that wrap round. Past the outline it holds the last point it met."
    me=ob.data; V=np.array([v.co for v in me.vertices]); F=[tuple(p.vertices) for p in me.polygons]; T=BVHTree.FromPolygons([Vector(v) for v in V],F); VN=np.array([v.normal for v in me.vertices]); FN=np.array([VN[list(f)].mean(0) for f in F]); FN=nrm(FN)
    tag=_tag(V,F,view,soft,turn); cx=CENTRE[view]; D=dict(front=(0,1,0),back=(0,-1,0),side=(-1,0,0),inner=(1,0,0))[view]; D=Vector(D)
    def base(x,row):
        z=(1005-row)/100
        if view in('side','inner'): return Vector((6 if view=='side' else -6,-(x-cx)/100,z))
        return Vector(((cx-x)/100,-6 if view=='front' else 6,z))
    def one(x,row):
        o=base(x,row); h=T.ray_cast(o,D)
        if h[0] is None:
            q=T.find_nearest(o+D*6 if view in('front','back') else Vector((.5,o.y,o.z))); p=np.array(q[0]); p[2]=o.z; k=0 if view in('front','back') else 1; p[k]=o[k]; return p,FN[q[2]]      # past the outline: a free-standing point, level with the outline
        ns=[]
        for dx,dz in((0,0),(soft,0),(-soft,0),(0,soft),(0,-soft)):
            g=T.ray_cast(base(x+dx,row+dz),D)
            if g[0] is not None and (g[0]-h[0]).length<.12: ns.append(FN[g[2]])
        return np.array(h[0]),np.mean(ns,0)
    def S(x,row,off=0):
        x,row,off=arr(x,row,off); sh=x.shape; x,row=x.ravel(),row.ravel()
        def look(): R=[one(a,b) for a,b in zip(x,row)]; return np.array([r[0] for r in R]),nrm(np.array([r[1] for r in R]))
        p,n=_kept(tag,x,row,look); return (p+n*off.ravel()[:,None]).reshape(*sh,3)
    return S
def radial(ob,cy=-.1):
    "S(angle in degrees,row,off) on an object: looked for from outside towards the axis x=0, y=cy. For rims and hems all the way round."
    me=ob.data; T=BVHTree.FromPolygons([v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons]); VN=np.array([v.normal for v in me.vertices]); FN=nrm(np.array([VN[list(p.vertices)].mean(0) for p in me.polygons]))
    tag=_tag([v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons],'radial',cy)
    def S(a,row,off=0):
        a,row,off=arr(a,row,off); sh=a.shape; a,row=a.ravel(),row.ravel()
        def look():
            o=[]
            for q,r in zip(np.radians(a),row):
                z=(1005-r)/100; d=Vector((math.sin(q),-math.cos(q),0)); h=T.ray_cast(Vector((0,cy,z))+d*4,-d); p,i=(h[0],h[2]) if h[0] is not None else T.find_nearest(Vector((0,cy,z))+d*.6)[:3:2]; o.append((np.array(p),FN[i]))
            return np.array([q[0] for q in o]),np.array([q[1] for q in o])
        p,n=_kept(tag,a,row,look); return (p+n*off.ravel()[:,None]).reshape(*sh,3)
    return S
def cut_leather(form,name,keep,col,rule,mat=None,out=.008):
    "The part of a form where keep(points) is true, as leather. Its rough edge belongs under a trim."
    me=form.data; V=np.array([v.co for v in me.vertices]); k=keep(V); F=[tuple(p.vertices) for p in me.polygons]; F=[f for f in F if all(k[i] for i in f)]; u=sorted({i for f in F for i in f}); q={i:n for n,i in enumerate(u)}
    m=M(); m.add(V[u],[tuple(q[i] for i in f) for f in F],np.tile(col,(len(u),1))); return add(m.obj(name,mat or LEATHER,'Clothes',out),rule)
def polar(V,cy=-.1): return np.degrees(np.arctan2(np.abs(V[:,0]),-(V[:,1]-cy))),1005-100*V[:,2]            # angle 0 front .. 180 back, row
def away(o): bpy.data.objects.remove(o)
def turn2(u): return .5*np.arcsin(np.clip(u*.97,-1,1))+.5*1.36*np.asarray(u)
def leg_px(view,mid=None):
    "S(x,row,off) on the leg by the px of a view. mid: px that counts as the middle of the leg (for pieces that are symmetrical in the drawing)."
    def S(x,row,off=0):
        x,row,off=arr(x,row,off); sh=x.shape; x,row,off=x.ravel(),row.ravel(),off.ravel(); cx,hw,f,b=tab(LEG,row).T; c={'front':247,'back':254,'side':255}[view]
        if view=='side': a=math.pi/2-turn2(((x-255)/100+(f+b)/2)/((b-f)/2))
        else: a=turn2(((c-x)/100-cx if mid is None else (mid-x)/100)/hw); a=a if view=='front' else math.pi-a
        return leg(a,row,off).reshape(*sh,3)
    return S
def leg_a(x,row,off=0): x,row,off=arr(x,row,off); return leg(np.radians(x).ravel(),row.ravel(),off.ravel()).reshape(*x.shape,3)
def swell(form,name,keep,d,col,mat,rule,out=.007):
    "The part of a form where keep(points) is true, lifted d: a fitted shell."
    me=form.data; V=np.array([v.co for v in me.vertices]); N=np.array([v.normal for v in me.vertices]); k=keep(V); F=[f for f in (tuple(p.vertices) for p in me.polygons) if all(k[i] for i in f)]; u=sorted({i for f in F for i in f}); q={i:n for n,i in enumerate(u)}
    m=M(); m.add((V+N*d)[u],[tuple(q[i] for i in f) for f in F],np.tile(col,(len(u),1))); return m
def soft(f,w=5): return lambda a:np.mean([f(np.asarray(a,float)+d) for d in np.linspace(-w,w,7)],0)     # rounds the corners of a piecewise straight edge
def arm_f(x,row,off=0):
    "Her arm by the px of the front view (image-left half)."
    x,row,off=arr(x,row,off); sh=x.shape; r_=row.ravel(); c,_,r=tab(ARM,r_).T; return arm(turn2(.9*((247-x.ravel())/100-c)/r),r_,off.ravel()).reshape(*sh,3)
def round_(FR,RA,rows,d0,c=247,sg=1):
    "A front (or back, sg=-1) surface that goes on round the side: past d0 px from the middle a px is a px along the leather, not across the picture, so nothing is smeared."
    R=np.arange(rows[0],rows[1]+3,3.); A=np.arange(0,150,1.); T=np.zeros((len(R),141)); g=np.arange(141.)
    for i,r in enumerate(R):
        a=A if sg>0 else 180-A; p=RA(a,np.full(len(A),r)); x=p[:,0]*100; k=int(np.argmax(x>=d0)); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p[k:],axis=0),axis=1))]*100; T[i]=np.interp(g,l,a[k:])
    def S(x,row,off=0):
        x,row,off=arr(x,row,off); sh=x.shape; x,row,off=x.ravel(),row.ravel(),off.ravel(); d=c-x; out=np.zeros((len(x),3)); k=d<=d0
        if k.any(): out[k]=FR(x[k],row[k],off[k])
        if (~k).any():
            u=np.clip((row[~k]-R[0])/3,0,len(R)-1.001); v=np.clip(d[~k]-d0,0,139.9); i,j=u.astype(int),v.astype(int); u-=i; v-=j; a=(T[i,j]*(1-v)+T[i,j+1]*v)*(1-u)+(T[i+1,j]*(1-v)+T[i+1,j+1]*v)*u; out[~k]=RA(a,row[~k],off[~k])
        return out.reshape(*sh,3)
    return S
