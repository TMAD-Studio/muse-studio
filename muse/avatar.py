"""Optional avatar outputs. Work on disposable export scenes only."""
import json, os, sys, struct, re, shutil
from pathlib import Path
import bpy
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[1]
HUMAN={n:n for n in ('hips','spine','chest','neck','head')}
for side,suffix in [('left','.L'),('right','.R')]:
    for key,bone in zip(('UpperArm','LowerArm','Hand','UpperLeg','LowerLeg','Foot'),
                        ('upperarm','forearm','hand','thigh','shin','foot')):
        HUMAN[side+key]=bone+suffix
PRESETS=dict(a='vrc.v_aa',i='vrc.v_ih',u='vrc.v_ou',e='vrc.v_E',o='vrc.v_oh',
             blink='Blink',blink_l='Blink left',blink_r='Blink right',joy='Smile',
             angry='Angry',sorrow='Sad')

def export_vrm(path,quality,data):
    import addon_utils
    folder=Path(os.environ.get('MUSE_VRM_DIR',ROOT/'.runtime/vrm'))
    if not folder.is_dir(): raise FileNotFoundError('Install the VRM runtime in '+str(folder))
    addon=next(folder.glob('*/editor/vrm0/property_group.py')).parents[2]
    sys.path.insert(0,str(folder))
    if not addon_utils.enable(addon.name,default_set=True):
        raise RuntimeError('Cannot enable VRM add-on')
    scene=bpy.context.scene
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    missing=set(HUMAN.values())-set(rig.data.bones.keys())
    if missing: raise ValueError('Missing bones '+str(sorted(missing)))
    rig.data.pose_position='REST'
    height=rig.data.bones['head'].tail_local.z
    for obj in scene.objects:
        if not obj.parent and obj.type in ('ARMATURE','MESH'):
            obj.matrix_world=Matrix.Scale(1.7/height,4) @ obj.matrix_world
    bpy.context.view_layer.update()
    ext=rig.data.vrm_addon_extension
    ext.spec_version=ext.SPEC_VERSION_VRM0
    v=ext.vrm0
    v.meta.title=Path(path).stem
    v.meta.author='Muse Studio user'
    v.meta.version='1'
    v.humanoid.fixup_human_bones(rig)
    mapping=HUMAN.copy()
    for side,suffix in [('left','.L'),('right','.R')]:
        for digit in ('thumb','index','middle','ring','little'):
            for i,segment in enumerate(('Proximal','Intermediate','Distal'),1):
                name=f'{digit}{suffix}.{i}{suffix}'
                if name in rig.data.bones: mapping[side+digit.title()+segment]=name
    for slot in v.humanoid.human_bones:
        if slot.bone in mapping: slot.node.bone_name=mapping[slot.bone]
    v.first_person.first_person_bone.bone_name='head'
    groups=v.blend_shape_master.blend_shape_groups
    groups.clear()
    for preset,key in PRESETS.items():
        matches=[o for o in scene.objects if o.type=='MESH' and o.data.shape_keys and key in o.data.shape_keys.key_blocks]
        if not matches: continue
        group=groups.add()
        group.name=preset.title()
        group.preset_name=preset
        for o in matches:
            bind=group.binds.add()
            bind.mesh.mesh_object_name=o.name
            bind.index=key
            bind.weight=1.
    import uuid
    roots=[bone for bone in rig.data.bones if re.match(r'^(hair|cape|skirt|tail)\d+\.\d+\.1$',bone.name)]
    colliders={}
    for name,radius in [('head',.39),('chest',.42),('hips',.41),('thigh.L',.23),('thigh.R',.23)]:
        if not roots: break
        bone=rig.data.bones[name]
        group=v.secondary_animation.collider_groups.add()
        group.uuid=uuid.uuid4().hex
        group.node.bone_name=name
        colliders[name]=group.uuid
        sphere=bpy.data.objects.new('Contact '+name,None)
        scene.collection.objects.link(sphere)
        sphere.empty_display_type='SPHERE'
        sphere.empty_display_size=radius
        sphere.parent=rig
        sphere.parent_type='BONE'
        sphere.parent_bone=name
        sphere.location=(0,-bone.length*.5,0)
        group.colliders.add().bpy_object=sphere
    bpy.context.view_layer.update()
    for bone in roots:

        g=v.secondary_animation.bone_groups.add()
        g.bones.add().bone_name=bone.name
        g.stiffiness=1.
        g.drag_force={'stable':.65,'lively':.25}.get(quality['dynamics'],.45)
        g.hit_radius=.008
        contacts=('hips','thigh.L','thigh.R') if bone.name.startswith('skirt') else ('head','chest')
        for name in contacts: g.collider_groups.add().collider_group_uuid=colliders[name]
    dest=Path(path).with_suffix('.vrm')
    tmp=dest.with_suffix('.partial.vrm')
    if 'FINISHED' not in bpy.ops.export_scene.vrm(filepath=str(tmp),armature_object_name=rig.name):
        raise RuntimeError('VRM exporter declined the scene')
    with tmp.open('rb') as f:
        header=f.read(20)
        assert header[:4]==b'glTF'
        doc=json.loads(f.read(struct.unpack_from('<I',header,12)[0]))
    vrm=doc['extensions']['VRM']
    bones={x['bone'] for x in vrm['humanoid']['humanBones'] if x.get('node',-1)>=0}
    if not bones.issuperset(HUMAN): raise ValueError('Incomplete VRM humanoid')
    data['vrm']=dict(bones=len(bones),expressions=[g['presetName'] for g in vrm['blendShapeMaster']['blendShapeGroups'] if g['binds']],
                     colliders=sum(len(g['colliders']) for g in vrm['secondaryAnimation']['colliderGroups']),springs=len(vrm['secondaryAnimation']['boneGroups']))
    tmp.replace(dest)

def protected(mesh):
    return mesh.shape_keys and any(not k.name.startswith('Bend ') for k in mesh.shape_keys.key_blocks[1:])

def transfer_bends(source,obj):
    if not source.shape_keys: return
    from mathutils.bvhtree import BVHTree
    from mathutils.geometry import barycentric_transform
    from mathutils import Vector
    source.calc_loop_triangles()
    vertices=[v.co.copy() for v in source.vertices]
    tris=[t.vertices[:] for t in source.loop_triangles]
    tree=BVHTree.FromPolygons(vertices,tris,all_triangles=True)
    obj.shape_key_add(name='Basis',from_mix=False)
    targets=[]
    for key in source.shape_keys.key_blocks[1:]:
        targets.append((key,obj.shape_key_add(name=key.name,from_mix=False)))
        targets[-1][1].value=0.0
    for vertex in obj.data.vertices:
        pt,_,index,_=tree.find_nearest(vertex.co)
        if index is None: raise ValueError('No corresponding surface')
        tri=tris[index]
        a,b,c=(vertices[i] for i in tri)
        weights=barycentric_transform(pt,a,b,c,Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1)))
        # Thin lash and mouth polygons can have zero area at float precision.
        if not all(-.001<=w<=1.001 for w in weights) or abs(sum(weights)-1)>.002:
            closest=min(range(3),key=lambda i:(vertices[tri[i]]-vertex.co).length_squared)
            weights=[float(i==closest) for i in range(3)]
        for original,target in targets:
            delta=sum(((original.data[i].co-vertices[i])*w for i,w in zip(tri,weights)),Vector())
            target.data[vertex.index].co=vertex.co+delta

def retopology(path,quality,data):
    if quality['retopo']=='off': return
    results=data['retopology']={}
    changed=[]
    ctx=bpy.context
    try:
        for obj in list(ctx.scene.objects):
            if obj.type!='MESH': continue
            mesh=obj.data
            n=len(mesh.polygons)
            if protected(mesh) or n<150 or mesh.users!=1 or not mesh.vertices:
                results[obj.name]='protected or small'
                continue
            if len(mesh.materials)>1:
                results[obj.name]='protected material boundaries'
                continue
            if n>500000 and quality['hardware']=='compact':
                results[obj.name]='exceeds compact limit'
                continue
            temp=obj.copy()
            temp.data=mesh.copy()
            if temp.data.shape_keys: temp.shape_key_clear()
            temp.modifiers.clear()
            ctx.scene.collection.objects.link(temp)
            try:
                bpy.ops.object.select_all(action='DESELECT')
                temp.select_set(True)
                ctx.view_layer.objects.active=temp
                budget=min(50000,max(100,int(n*(.65 if quality['retopo']=='dense' else .32))))
                ok=bpy.ops.object.quadriflow_remesh(mode='FACES',target_faces=budget,use_mesh_symmetry=False,
                    use_preserve_sharp=True,use_preserve_boundary=True,preserve_attributes=True)
                out=temp.data
                if 'FINISHED' not in ok or not out.polygons or any(len(f.vertices)!=4 for f in out.polygons):
                    raise ValueError('Quad remesh failed')
                if obj.vertex_groups or mesh.uv_layers:
                    transfer=temp.modifiers.new('Surface transfer','DATA_TRANSFER')
                    transfer.object=obj
                    if obj.vertex_groups:
                        transfer.use_vert_data=True
                        transfer.data_types_verts={'VGROUP_WEIGHTS'}
                        transfer.vert_mapping='POLYINTERP_NEAREST'
                    if mesh.uv_layers:
                        for uv in mesh.uv_layers:
                            if uv.name not in out.uv_layers: out.uv_layers.new(name=uv.name)
                        transfer.use_loop_data=True
                        transfer.data_types_loops={'UV'}
                        transfer.loop_mapping='POLYINTERP_NEAREST'
                    bpy.ops.object.modifier_apply(modifier=transfer.name)
                    out=temp.data
                if obj.find_armature() and any(not any(g.weight>0 for g in v.groups) for v in out.vertices):
                    raise ValueError('Unweighted output')

                transfer_bends(mesh,temp)
                changed.append((obj,mesh))
                obj.data=out
                results[obj.name]=[n,len(out.polygons)]
            except Exception as exc:
                results[obj.name]=repr(exc)
            finally:
                bpy.data.objects.remove(temp,do_unlink=True)
        if changed:
            bpy.ops.wm.save_as_mainfile(filepath=str(Path(path).with_suffix('.retopo.blend')),copy=True)
            data['quad_file']=True
        else: data['warnings'].append('No suitable quad candidates. See retopology audit.')
    finally:
        for obj,mesh in changed: obj.data=mesh

def extras(path,quality,data):
    if quality['target'] in ('vrchat','all'):
        try:
            dest=Path(path).parent/'Editor'
            dest.mkdir(exist_ok=True)
            shutil.copyfile(ROOT/'Unity/Editor/MuseAvatar.cs',dest/'MuseAvatar.cs')
        except Exception as e: data['warnings'].append('Unity setup: '+repr(e))
    if quality['target'] in ('vtuber','all'):
        try: export_vrm(path,quality,data)
        except Exception as e:
            import traceback
            traceback.print_exc()
            data['warnings'].append('VRM export: '+repr(e))
