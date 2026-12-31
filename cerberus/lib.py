# Toolkit for build_v4.py: lib.py plus outlines that thin out with the strand, and colour that varies across a strand.
import bpy, sys, os, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT=os.path.dirname(os.path.abspath(__file__))
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['front','side','back','three']
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
rng=np.random.default_rng(4)

# ---------- helpers
def lin(h):
    c=np.array([int(h[i:i+2],16)/255 for i in (0,2,4)])
    return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def crom(P,n):
    P=np.array(P,float); 
    if P.ndim==1:P=P[:,None]
    Q=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]); o=[]
    for u in np.linspace(0,len(P)-1,n):
        i=min(int(u),len(P)-2);t=u-i;a,b,c,d=Q[i:i+4]
        o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(o)
def coll(n):
    c=bpy.data.collections.new(n); sc.collection.children.link(c); return c
C={n:coll(n) for n in('Head','Face','Hair','Accessories','Clothes','Stage')}
class M:
    "Collects several shells into one object."
    def __init__(s): s.v=[];s.f=[];s.c=[];s.w=[]
    def add(s,v,f,c,w=None):
        s.w+= [1.]*len(v) if w is None else [float(x) for x in w]
        k=len(s.v); s.v+=[tuple(map(float,p)) for p in v]; s.f+=[tuple(i+k for i in q) for q in f]
        c=np.array(c,float); s.c+= [tuple(c)]*len(v) if c.ndim==1 else [tuple(x) for x in c]
    def grid(s,G,col,closed=True,caps=True,wt=None):
        G=np.array(G);n,m=G.shape[:2];f=[]
        for i in range(n-1):
            for j in range(m if closed else m-1):
                a,b=i*m+j,i*m+(j+1)%m; f.append((a,b,b+m,a+m))
        if caps and closed: f+= [tuple(range(m))[::-1],tuple(range((n-1)*m,n*m))]
        col=np.array(col); s.add(G.reshape(-1,3),f,col if col.ndim==1 else col.reshape(-1,3),None if wt is None else np.repeat(np.array(wt,float),m))
    def obj(s,name,mat,where,outline=.018,fix=True):
        me=bpy.data.meshes.new(name); me.from_pydata(s.v,[],s.f); me.update()
        if fix:
            import bmesh
            b=bmesh.new();b.from_mesh(me);bmesh.ops.recalc_face_normals(b,faces=b.faces);b.to_mesh(me);b.free()
        a=me.color_attributes.new('Col','FLOAT_COLOR','POINT')
        a.data.foreach_set('color',np.hstack([np.array(s.c),np.ones((len(s.c),1))]).ravel())
        me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
        o=bpy.data.objects.new(name,me); C[where].objects.link(o); me.materials.append(mat)
        if outline:
            me.materials.append(mat['line_mat'] if 'line_mat' in mat else LINE)
            q=o.modifiers.new('Outline','SOLIDIFY'); q.thickness=outline;q.offset=1;q.use_flip_normals=True;q.use_rim=False
            q.material_offset=1
            if min(s.w)<1:                       # outline weight
                g=o.vertex_groups.new(name='Line'); W=np.round(np.array(s.w),2)
                for x in np.unique(W): g.add([int(i) for i in np.nonzero(W==x)[0]],float(x),'REPLACE')
                q.vertex_group='Line'
        return o
def flat(name,col=None,cull=False):
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; t.nodes.clear()
    e=t.nodes.new('ShaderNodeEmission'); o=t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(e.outputs[0],o.inputs[0])
    if col is None:
        a=t.nodes.new('ShaderNodeVertexColor'); a.layer_name='Col'; t.links.new(a.outputs[0],e.inputs[0])
    else: e.inputs[0].default_value=(*lin(col),1)
    m.use_backface_culling=cull; m.use_backface_culling_shadow=cull
    return m
LINE=flat('Line dark','2a1a22',True); LSKIN=flat('Line skin','8a4a4e',True); LHAIR=flat('Line hair','8e4a5f',True); LBLK=flat('Line black','0c0a0e',True)
def toon(name,shade,line,lo=.30,hi=.36,rim=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; N=t.nodes; L=t.links; N.clear()
    d=N.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=(1,1,1,1)
    s=N.new('ShaderNodeShaderToRGB'); r=N.new('ShaderNodeValToRGB'); L.new(d.outputs[0],s.inputs[0]); L.new(s.outputs[0],r.inputs[0])
    r.color_ramp.elements[0].position=lo; r.color_ramp.elements[0].color=(*lin(shade),1)
    r.color_ramp.elements[1].position=hi; r.color_ramp.elements[1].color=(1,1,1,1)
    a=N.new('ShaderNodeVertexColor'); a.layer_name='Col'
    x=N.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1
    L.new(a.outputs[0],x.inputs[6]); L.new(r.outputs[0],x.inputs[7]); out=x.outputs[2]
    if rim:
        g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.32
        s2=N.new('ShaderNodeShaderToRGB'); r2=N.new('ShaderNodeValToRGB'); L.new(g.outputs[0],s2.inputs[0]); L.new(s2.outputs[0],r2.inputs[0])
        r2.color_ramp.elements[0].position=.35; r2.color_ramp.elements[1].position=.6; r2.color_ramp.elements[1].color=(rim,rim,rim*1.1,1)
        y=N.new('ShaderNodeMix'); y.data_type='RGBA'; y.blend_type='ADD'; y.inputs[0].default_value=1
        L.new(out,y.inputs[6]); L.new(r2.outputs[0],y.inputs[7]); out=y.outputs[2]
    e=N.new('ShaderNodeEmission'); o=N.new('ShaderNodeOutputMaterial'); L.new(out,e.inputs[0]); L.new(e.outputs[0],o.inputs[0])
    m['line_mat']=line; return m

lw=lambda w:np.clip(np.asarray(w)/.075,.03,1)          # outline weight for a strand half width
def lock(m,pts,wid,thk,col,side=None,center=(0,.05,1.9),n=36,k=14,ridge=0,tone=None,nrm=None,ink=None):
    "Closed, flattened, tapered strand. side: fixed width direction; nrm: fixed facing; else it lies flat against the head. ink: share of the length over which the outline fades in."
    p=crom(pts,n); w=np.maximum(crom(wid,n)[:,0],.003); t=np.maximum(crom(thk,n)[:,0] if np.ndim(thk) else w*thk,.002)
    T=np.gradient(p,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; G=[];K=[]; a=np.linspace(0,2*np.pi,k,endpoint=False); r=1+ridge*np.cos(a*4)
    for i in range(n):
        N=np.array(nrm if np.ndim(nrm)==1 else nrm[i],float) if nrm is not None else np.cross(T[i],side) if side is not None else p[i]-np.array(center)
        N=N-T[i]*np.dot(N,T[i]); N/=np.linalg.norm(N)+1e-9; B=np.cross(T[i],N)
        G.append(p[i]+np.outer(w[i]*np.cos(a)*r,B)+np.outer(t[i]*np.sin(a)*r,N))
        K.append(np.tile(col,(k,1)) if tone is None else tone(p[i],i/(n-1),np.cos(a)))
    m.grid(G,K,wt=lw(w)*(1 if ink is None else np.interp(np.linspace(0,1,n),[0,ink*.6,ink],[.03,.12,1])))
