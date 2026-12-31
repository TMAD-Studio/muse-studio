# The swing of hair, cape and cords: a simulation in Geometry Nodes, built by rig.py. swing_nodes(object, chains, up points, capsules, rest) -> node group
# Each chain is solved from its root to its tip. A piece wants to point the way it is posed, turned along with the piece above it (this makes the wave run down to the tip) and partly the way it hangs when she stands upright (gravity).
# It keeps its speed (inertia), loses some to the air, keeps its length, turns only so far from where it wants to point and is pushed out of head, body, arms and legs. What the lower piece pulls is given back to the one above it, or the chain cracks like a whip (Mueller, Kim, Chentanez: Fast Simulation of Inextensible Hair and Fur).
import bpy,numpy as np
FEED=.9; STEPS=4; DEPTH=5
def closest(p,a,b): ab=b-a; return a+ab*np.clip((p-a).dot(ab)/ab.dot(ab),0,1)
def reach(P,chains,caps,thick):
    "how near a chain may come to each capsule: its thickness, but never more than as drawn, so nothing moves at rest. Per point: end of the piece, then its middle"
    R=np.zeros((len(P),2*len(caps)))
    for ch,t in zip(chains,thick):
        for i,j in zip(ch,ch[1:]):
            for k,p in enumerate((P[j],(P[i]+P[j])/2)):
                for m,(a,b,r) in enumerate(caps): R[j,k*len(caps)+m]=min(r+t,.97*np.linalg.norm(p-closest(p,a,b)))
    return R
class G:
    "short names for nodes: every call adds one and returns its result"
    def __init__(s,t): s.t=t; s.n=0
    def new(s,typ,**k):
        q=s.t.nodes.new(typ); s.n+=1; q.location=(s.n%40*180,-(s.n//40)*260); q.hide=True
        for a,v in k.items(): setattr(q,a,v)
        return q
    def put(s,sock,v):
        if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,sock)
        elif v is not None: sock.default_value=v
    def m(s,op,*a): q=s.new('ShaderNodeMath',operation=op); [s.put(q.inputs[i],v) for i,v in enumerate(a)]; return q.outputs[0]
    def v(s,op,*a): q=s.new('ShaderNodeVectorMath',operation=op); [s.put(q.inputs[i],v) for i,v in enumerate(a)]; return q.outputs['Value' if op in('DOT_PRODUCT','LENGTH','DISTANCE') else 'Vector']
    def mul(s,a,f): q=s.new('ShaderNodeVectorMath',operation='SCALE'); s.put(q.inputs[0],a); s.put(q.inputs['Scale'],f); return q.outputs[0]
    def add(s,a,b): return s.v('ADD',a,b)
    def sub(s,a,b): return s.v('SUBTRACT',a,b)
    def nz(s,a): return s.v('NORMALIZE',a)
    def at(s,val,i,typ='FLOAT_VECTOR'): q=s.new('GeometryNodeFieldAtIndex',data_type=typ,domain='POINT'); s.put(q.inputs['Index'],i); s.put(q.inputs['Value'],val); return q.outputs[0]
    def attr(s,n,typ='FLOAT_VECTOR'): q=s.new('GeometryNodeInputNamedAttribute',data_type=typ); q.inputs['Name'].default_value=n; return q.outputs['Attribute']
    def store(s,g,n,v,sel=None): q=s.new('GeometryNodeStoreNamedAttribute',data_type='FLOAT_VECTOR',domain='POINT'); s.put(q.inputs['Geometry'],g); q.inputs['Name'].default_value=n; s.put(q.inputs['Value'],v); s.put(q.inputs['Selection'],sel); return q.outputs[0]
    def switch(s,c,a,b,typ='VECTOR'): q=s.new('GeometryNodeSwitch',input_type=typ); s.put(q.inputs[0],c); s.put(q.inputs[1],a); s.put(q.inputs[2],b); return q.outputs[0]
    def fromto(s,a,b,v,lim=None):
        "v turned the way that takes direction a to direction b, by no more than lim"
        x=s.v('CROSS_PRODUCT',a,b); t=s.m('ARCTAN2',s.v('LENGTH',x),s.v('DOT_PRODUCT',a,b)); t=t if lim is None else s.m('MINIMUM',t,lim); q=s.new('ShaderNodeVectorRotate',rotation_type='AXIS_ANGLE'); s.put(q.inputs['Vector'],v); s.put(q.inputs['Axis'],x); s.put(q.inputs['Angle'],t); return q.outputs[0]
    def push(s,yi,p,L,a,b,r,t):
        "the piece from yi to p, pushed out of the capsule a-b at its part t (1: its end)"
        pp=p if t==1 else s.add(yi,s.mul(s.sub(p,yi),t)); ab=s.sub(b,a); u=s.new('ShaderNodeClamp'); s.put(u.inputs[0],s.m('DIVIDE',s.v('DOT_PRODUCT',s.sub(pp,a),ab),s.v('DOT_PRODUCT',ab,ab))); v=s.sub(pp,s.add(a,s.mul(ab,u.outputs[0]))); d=s.v('LENGTH',v)
        q=s.add(yi,s.mul(s.nz(s.sub(s.add(p,s.mul(s.nz(v),s.m('DIVIDE',s.m('SUBTRACT',r,d),t))),yi)),L)); return s.switch(s.m('LESS_THAN',d,r),p,q)
def pusher():
    t=bpy.data.node_groups.new('Swing push','GeometryNodeTree')
    for n,y in(('Root','NodeSocketVector'),('End','NodeSocketVector'),('Length','NodeSocketFloat'),('A','NodeSocketVector'),('B','NodeSocketVector'),('Near end','NodeSocketFloat'),('Near middle','NodeSocketFloat')): t.interface.new_socket(n,in_out='INPUT',socket_type=y)
    t.interface.new_socket('End',in_out='OUTPUT',socket_type='NodeSocketVector'); g=G(t); i=g.new('NodeGroupInput').outputs; o=g.new('NodeGroupOutput')
    p=g.push(i[0],i[1],i[2],i[3],i[4],i[5],1); g.put(o.inputs[0],g.push(i[0],p,i[2],i[3],i[4],i[6],.5)); return t
def swing_nodes(o,chains,ups,cap0,prm,R,soft={}):
    "o: its points are the chains one after the other, then the up points (foot, head), then the two ends of every capsule. ups: per chain the first of its up points. prm: per chain (speed, damping, how much it hangs, bend in radians). soft: {point: (speed, damping, furthest, point whose shift it takes)}: flesh, one damped spring per point. Nigg 2004: soft tissue moves like a damped linear oscillation, small and short"
    n=len(o.data.vertices); C=R.shape[1]//2; A={k:np.zeros(n) for k in('w','z','hang','lim')}; K=np.zeros(n,int); U=np.zeros(n,int)
    for ch,u,p in zip(chains,ups,prm):
        for k,i in enumerate(ch): K[i]=k; U[i]=u; [A[a].__setitem__(i,x) for a,x in zip(('w','z','hang','lim'),p)]; A['lim'][i]*=(1,.5,.75,1,1.15,1.3)[k] if len(ch)==6 else 1      # stiff where it is tied, loose at the ends
    o.data.attributes.new('rest','FLOAT_VECTOR','POINT').data.foreach_set('vector',np.float32([v.co[:] for v in o.data.vertices]).ravel())
    A['soft']=np.zeros(n); A['src']=np.arange(n)*1.
    for i,(w_,z_,l_,s_) in soft.items(): A['w'][i]=w_; A['z'][i]=z_; A['soft'][i]=l_; A['src'][i]=s_
    for a,x in list(A.items())+[(f'r{m}',R[:,m]) for m in range(2*C)]: o.data.attributes.new(a,'FLOAT','POINT').data.foreach_set('value',np.float32(x))
    for a,x in(('depth',K),('up',U)): o.data.attributes.new(a,'INT','POINT').data.foreach_set('value',np.int32(x))
    t=bpy.data.node_groups.new('Swing','GeometryNodeTree'); t.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); t.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry'); t.is_modifier=True
    g=G(t); PU=pusher(); F=lambda a:g.attr(a,'FLOAT'); pos=lambda:g.new('GeometryNodeInputPosition').outputs[0]; idx=g.new('GeometryNodeInputIndex').outputs[0]; gin=g.new('NodeGroupInput').outputs[0]
    s0=gin
    for a in('x','xp','G','y','ps','pd','bk','P'): s0=g.store(s0,a,pos())
    for a in('so','sq','sd','skip'): s0=g.store(s0,a,(0,0,0))
    si=g.new('GeometryNodeSimulationInput'); so=g.new('GeometryNodeSimulationOutput'); si.pair_with_output(so); g.put(si.inputs['Geometry'],s0); dt0=si.outputs['Delta Time']; now_=g.new('GeometryNodeInputSceneTime').outputs['Frame']; fr=g.new('GeometryNodeSampleIndex',data_type='FLOAT_VECTOR',domain='POINT'); g.put(fr.inputs['Geometry'],si.outputs['Geometry']); g.put(fr.inputs['Value'],g.attr('frame')); g.put(fr.inputs['Index'],0)
    gap=g.m('ABSOLUTE',g.m('SUBTRACT',g.m('SUBTRACT',now_,g.m('SUBTRACT',g.v('LENGTH',fr.outputs[0]),1e4)),1.)); first=g.m('MAXIMUM',g.m('LESS_THAN',dt0,1e-6),g.m('GREATER_THAN',gap,.6))      # after an edit while playing, or a jump, Blender hands over the state of some other picture: then start hanging still in the pose of now
    q=g.new('GeometryNodeSampleIndex',data_type='FLOAT_VECTOR',domain='POINT'); g.put(q.inputs['Geometry'],gin); g.put(q.inputs['Value'],pos()); g.put(q.inputs['Index'],idx); geo=g.store(si.outputs['Geometry'],'G1',q.outputs[0]); dt=g.m('DIVIDE',dt0,float(STEPS))
    ri=g.new('GeometryNodeRepeatInput'); ro=g.new('GeometryNodeRepeatOutput'); ri.pair_with_output(ro); g.put(ri.inputs['Iterations'],g.switch(first,STEPS,1,'INT')); g.put(ri.inputs['Geometry'],geo); T=g.m('DIVIDE',g.m('ADD',ri.outputs['Iteration'],1.),float(STEPS)); T=g.switch(first,T,1.,'FLOAT')
    G0,G1=g.attr('G'),g.attr('G1'); geo=g.store(ri.outputs['Geometry'],'P',g.add(G0,g.mul(g.sub(G1,G0),T))); geo=g.store(geo,'y',g.attr('P')); geo=g.store(geo,'bk',(0,0,0))
    di=g.new('GeometryNodeRepeatInput'); do=g.new('GeometryNodeRepeatOutput'); di.pair_with_output(do); di.inputs['Iterations'].default_value=DEPTH; g.put(di.inputs['Geometry'],geo); now=g.m('ADD',di.outputs['Iteration'],1.); geo=di.outputs['Geometry']
    depth=g.attr('depth','INT');
    def same(a,b): q=g.new('ShaderNodeMath',operation='COMPARE'); g.put(q.inputs[0],a); g.put(q.inputs[1],b); q.inputs[2].default_value=.1; return q.outputs[0]
    here=same(depth,now); up=g.m('SUBTRACT',idx,1.); P=g.attr('P'); yi=g.at(g.attr('y'),up); D=g.sub(P,g.at(P,up)); L=g.v('LENGTH',D); e=g.nz(D); ui=g.attr('up','INT'); u=g.nz(g.sub(g.at(P,g.m('ADD',ui,1.)),g.at(P,ui)))
    h=g.fromto(u,(0,0,1),e); turned=g.fromto(g.at(g.attr('pd'),up),g.at(g.attr('ps'),up),e); aim_=g.switch(same(now,1.),turned,e); hang=F('hang'); want=g.nz(g.add(g.mul(aim_,g.m('SUBTRACT',1.,hang)),g.mul(h,hang))); a=g.add(yi,g.mul(want,L))
    w=F('w'); x=g.attr('x'); wt=g.m('MULTIPLY',w,dt); n_=g.add(g.add(x,g.mul(g.sub(x,g.attr('xp')),g.m('EXPONENT',g.m('MULTIPLY',g.m('MULTIPLY',F('z'),wt),-2.)))),g.mul(g.sub(a,x),g.m('MULTIPLY',wt,wt))); n_=g.switch(first,n_,a)      # on the first picture it already hangs still
    p=g.add(yi,g.mul(g.fromto(want,g.nz(g.sub(n_,yi)),want,F('lim')),L))
    for m in range(C):
        q=g.new('GeometryNodeGroup',node_tree=PU)
        for k,v in enumerate((yi,p,L,g.at(P,cap0+2*m),g.at(P,cap0+2*m+1),F(f'r{m}'),F(f'r{C+m}'))): g.put(q.inputs[k],v)
        p=q.outputs[0]
    geo=g.store(geo,'y',p,here); y=g.attr('y'); geo=g.store(geo,'bk',g.sub(y,n_),here); geo=g.store(geo,'pd',e,here); geo=g.store(geo,'ps',g.nz(g.sub(y,yi)),here); g.put(do.inputs['Geometry'],geo); geo=do.outputs['Geometry']
    down=g.m('ADD',idx,1.); geo=g.store(geo,'xp',g.switch(first,g.add(g.attr('x'),g.mul(g.at(g.attr('bk'),down),g.m('MULTIPLY',FEED,same(g.at(depth,down,'INT'),g.m('ADD',depth,1.))))),g.attr('y'))); geo=g.store(geo,'x',g.attr('y'));       # flesh: how far it is from where it belongs (so), a step earlier (sq), and the step its place made last time (sd)
    ds=g.mul(g.sub(G1,G0),1./STEPS); so_=g.attr('so'); wd=g.m('MULTIPLY',F('w'),dt); nx=g.sub(g.sub(g.add(so_,g.mul(g.sub(so_,g.attr('sq')),g.m('EXPONENT',g.m('MULTIPLY',g.m('MULTIPLY',F('z'),wd),-2.)))),g.mul(so_,g.m('MULTIPLY',wd,wd))),g.sub(ds,g.switch(g.m('GREATER_THAN',g.v('LENGTH',g.attr('sd')),1e5),g.attr('sd'),ds)))      # no jolt after a start in the middle of a movement
    geo=g.store(geo,'y',g.switch(first,nx,(0,0,0))); geo=g.store(geo,'sq',so_); geo=g.store(geo,'so',g.attr('y')); geo=g.store(geo,'sd',g.switch(first,ds,(1e6,0,0))); g.put(ro.inputs['Geometry'],geo)
    stamp=g.new('ShaderNodeCombineXYZ'); g.put(stamp.inputs[0],g.m('ADD',now_,1e4)); geo=g.store(g.store(g.store(ro.outputs['Geometry'],'G',g.attr('G1')),'frame',stamp.outputs[0]),'skip',(0,0,0))
    # posed by hand while playing, Blender works this picture out once more with everything in the REST pose: a leap there and back. Leave that one out (once: she may really be put there)
    def top(ge,v): q=g.new('GeometryNodeAttributeStatistic',data_type='FLOAT',domain='POINT'); g.put(q.inputs['Geometry'],ge); g.put(next(i for i in q.inputs if i.name=='Attribute' and i.enabled),v); return next(x for x in q.outputs if x.name=='Max' and x.enabled)
    old=si.outputs['Geometry']; false_=g.m('MULTIPLY',g.m('MULTIPLY',g.m('LESS_THAN',top(ro.outputs['Geometry'],g.v('DISTANCE',g.attr('G1'),g.attr('rest'))),1e-5),g.m('GREATER_THAN',top(old,g.v('DISTANCE',g.attr('G'),g.attr('rest'))),.05)),g.m('MULTIPLY',g.m('LESS_THAN',first,.5),g.m('LESS_THAN',top(old,g.v('LENGTH',g.attr('skip'))),.5)))
    geo=g.switch(false_,geo,g.store(g.store(old,'frame',stamp.outputs[0]),'skip',(1,0,0)),'GEOMETRY'); g.put(so.inputs['Geometry'],geo); q=g.new('GeometryNodeSetPosition'); g.put(q.inputs['Geometry'],so.outputs['Geometry']); lim=F('soft'); of=g.at(g.attr('so'),F('src')); far=g.v('LENGTH',of); q2=g.new('GeometryNodeSampleIndex',data_type='FLOAT_VECTOR',domain='POINT'); g.put(q2.inputs['Geometry'],gin); g.put(q2.inputs['Value'],pos()); g.put(q2.inputs['Index'],idx)
    flesh=g.add(q2.outputs[0],g.mul(g.nz(of),g.m('MULTIPLY',lim,g.m('TANH',g.m('DIVIDE',far,g.m('MAXIMUM',lim,1e-6))))))      # added to where the bone is NOW: posed after playing it can't be left behind
    g.put(q.inputs['Position'],g.switch(g.m('GREATER_THAN',lim,0.),g.attr('x'),flesh)); g.put(g.new('NodeGroupOutput').inputs[0],q.outputs[0]); return t
