# Does the rigged file still show the approved picture? The parts themselves (points, faces, colours, normals, materials, outline, the approved view shapes) and every point of every part as Blender finally draws it, in the sheet pose, from the front and in between (the face shapes too).
#   blender -b FILE -P still.py -- dump out.npz        (a file without drivers gets its face shapes from facing.py, one with drivers only a moved camera)
#   python still.py old.npz new.npz                    largest distance per part and angle; exit 1 above LIMIT
import sys,os
import numpy as np
A=(0,-20,-38,-49,-54,-58.5,-63,-90,-140,180,20,38,49,54,58.5,63,90); LIMIT=1e-4                     # units: 1 = 100 px of the sheet
if 'bpy' in sys.modules or '--' in sys.argv:
    import bpy,math; from mathutils import Vector
    HERE=os.path.dirname(os.path.abspath(__file__)); exec(open(HERE+'/facing.py',encoding='utf8').read()); out=sys.argv[sys.argv.index('--')+2]; cam=bpy.data.objects['Camera']; D={}; vl=bpy.context.view_layer
    for a in A:
        r=math.radians(a); d=Vector((math.sin(r),-math.cos(r),0)); cam.data.type='ORTHO'; cam.location=Vector((0,0,4.93))+d*30; cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); K=[o for o in bpy.data.objects if o.type=='MESH' and o.data.shape_keys]
        if not K[0].data.shape_keys.animation_data:
            for o in K:
                for i,n in KEYS.items():
                    if n in o.data.shape_keys.key_blocks: o.data.shape_keys.key_blocks[n].value=weights(a)[i]
        bpy.data.objects['Rig'].update_tag(); vl.update(); dg=bpy.context.evaluated_depsgraph_get()
        for o in bpy.data.objects:
            if o.type!='MESH' or not o.data.polygons or o.name[:4]=='WGT-' or (a and o not in K): continue
            e=o.evaluated_get(dg); m=e.to_mesh(); P=np.empty(len(m.vertices)*3,np.float32); m.vertices.foreach_get('co',P); M=np.array(e.matrix_world); D[f'{o.name}|{a}']=(P.reshape(-1,3)@M[:3,:3].T+M[:3,3]).astype(np.float32); e.to_mesh_clear()
    def mat(m):                                                                                       # every node, its settings and links, as text
        R=[]
        for n in sorted(m.node_tree.nodes,key=lambda n:n.name):
            R.append((n.name,n.bl_idname,[(i.name,str(list(i.default_value)) if hasattr(i.default_value,'__len__') and not isinstance(i.default_value,str) else str(i.default_value)) for i in n.inputs if hasattr(i,'default_value')],[(round(e.position,6),[round(c,6) for c in e.color]) for e in n.color_ramp.elements] if hasattr(n,'color_ramp') else '',getattr(n,'operation',''),getattr(n,'blend_type',''),getattr(n,'attribute_name',''),getattr(n,'layer_name','')))
        return repr((m.name,m.use_backface_culling,R,sorted((l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.identifier) for l in m.node_tree.links)))
    def get(c,a,n,t=np.float32): x=np.empty(len(c)*n,t); c.foreach_get(a,x); return x
    for o in bpy.data.objects:
        if o.type!='MESH' or not o.data.polygons or o.name[:4]=='WGT-': continue                                  # no faces: the points the swing hangs on
        m=o.data; k=f'={o.name}|'; D[k+'points']=get(m.vertices,'co',3); D[k+'faces']=get(m.loops,'vertex_index',1,np.int32); D[k+'face sizes']=get(m.polygons,'loop_total',1,np.int32); D[k+'smooth']=get(m.polygons,'use_smooth',1,bool); D[k+'slot']=get(m.polygons,'material_index',1,np.int32); D[k+'colours']=get(m.color_attributes['Col'].data,'color',4); D[k+'normals']=get(m.corner_normals,'vector',3)
        D[k+'look']=np.array(repr(([mat(x) for x in m.materials],[(q.thickness,q.offset,q.use_flip_normals,q.use_rim,q.material_offset,'' if o.name=='Body' and q.vertex_group=='Line' else q.vertex_group,q.show_render) for q in o.modifiers if q.type=='SOLIDIFY'],o.hide_render,o.visible_shadow)))
        if 'Line' in o.vertex_groups:
            g=o.vertex_groups['Line'].index; D[k+'outline width']=np.array([next((x.weight for x in v.groups if x.group==g),0) for v in m.vertices],np.float32)
        if m.shape_keys:
            for n in KEYS.values():
                if n in m.shape_keys.key_blocks: D[k+'shape '+n]=get(m.shape_keys.key_blocks[n].data,'co',3)
    np.savez(out,**D)
else:
    a,b=np.load(sys.argv[1]),np.load(sys.argv[2]); bad=[]; top=0
    miss=set(a.files)-set(b.files); print('missing parts:',sorted(miss)) if miss else 0
    for k in a.files:
        if k in miss: continue
        p,q=a[k],b[k]
        if k[0]=='=':
            if not np.array_equal(p,q): bad.append((8,k,'not the same'))
            continue
        if p.shape!=q.shape: bad.append((9,k,'other number of points')); continue
        d=float(np.linalg.norm(p-q,axis=1).max()); top=max(top,d)
        if d>LIMIT: bad.append((d,k,''))
    print(f'{len(a.files)} comparisons, largest distance {top:.6f}, {len(bad)} over {LIMIT}'); [print(f'  {d:.4f} {k} {t}') for d,k,t in sorted(bad,reverse=True)[:25]]; new=sorted({k.split("|")[0] for k in set(b.files)-set(a.files) if k[0]!='='}); print('new parts:',new) if new else 0
    sys.exit(bool(bad or miss))
