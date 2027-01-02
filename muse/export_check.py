"""Independent FBX readback after saving the master .blend. Do not run source scripts."""
import bpy, json
from pathlib import Path

def inventory():
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    rigs=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
    return dict(meshes=len(meshes),triangles=sum(len(p.vertices)-2 for o in meshes for p in o.data.polygons),
        bones=sorted({b.name for r in rigs for b in r.data.bones}),
        shapes=sorted({k.name for o in meshes if o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:]}),
        materials=len({m.name for o in meshes for m in o.data.materials if m}),
        skinned=sum(bool(o.find_armature()) for o in meshes),
        uv=sum(bool(o.data.uv_layers) for o in meshes))

def morph_peaks():
    import numpy as np
    peaks={}
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH' or not obj.data.shape_keys: continue
        keys=obj.data.shape_keys.key_blocks
        base=np.empty(len(obj.data.vertices)*3,dtype='f4')
        keys[0].data.foreach_get('co',base)
        points=base.copy()
        for key in keys[1:]:
            key.data.foreach_get('co',points)
            if not np.isfinite(points).all():
                raise ValueError('Invalid morph coordinates on '+obj.name+' / '+key.name)
            peaks[key.name]=max(peaks.get(key.name,0.),float(np.abs(points-base).max(initial=0.)))
    return peaks

def game_lod(path,after,data):
    import avatar
    if after['triangles']<=70000: return
    original=morph_peaks()
    editable=[]
    keep=0
    for o in bpy.context.scene.objects:
        if o.type!='MESH': continue
        n=sum(len(p.vertices)-2 for p in o.data.polygons)
        if avatar.protected(o.data) or n<250: keep+=n
        else: editable.append(o)
    if keep>23000:
        # Leave enough of the game budget for hair, clothing and hands.

        for o in sorted((q for q in bpy.context.scene.objects if q.type=='MESH'),
                        key=lambda q:len(q.data.polygons),reverse=True):
            if keep<=18000: break
            if o.type!='MESH' or o in editable: continue
            n=sum(len(p.vertices)-2 for p in o.data.polygons)
            if n>=250 and o.data.users==1:
                editable.append(o)
                keep-=n
        data['warnings'].append('LOD resamples expression geometry. Inspect eyelids and lip closure.')
    if keep>=69000 or not editable:
        data['warnings'].append('Protected geometry exceeds the LOD budget. Retopology needed.')
        return
    counts={o:sum(len(p.vertices)-2 for p in o.data.polygons) for o in editable}
    facial=[o for o in editable if avatar.protected(o.data)]
    extra=min(15500,(69000-keep)*.32) if facial else 0
    total=sum(counts[o] for o in facial)
    weight={o:(.22 if o.name.startswith('Edge ') else 1.) for o in editable}
    ratio=(69000-keep-extra)/sum(weight[o]*counts[o] for o in editable)
    for o in editable:
        source=o.data
        if source.shape_keys:
            o.data=source.copy()
            o.shape_key_clear()
        mod=o.modifiers.new('Game reduction','DECIMATE')
        mod.ratio=min(1,ratio*weight[o]+(extra/total if o in facial else 0))
        mod.use_collapse_triangulate=True
        o.modifiers.move(len(o.modifiers)-1,0)
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        bpy.context.view_layer.objects.active=o
        bpy.ops.object.modifier_apply(modifier=mod.name)
        if o.name.startswith('Head'):
            if o.data.has_custom_normals:
                bpy.ops.mesh.customdata_custom_splitnormals_clear()
            for f in o.data.polygons: f.use_smooth=True
        avatar.transfer_bends(source,o)
        if o.find_armature():
            bpy.ops.object.vertex_group_limit_total(group_select_mode='BONE_DEFORM',limit=4)
            bpy.ops.object.vertex_group_normalize_all(group_select_mode='BONE_DEFORM',lock_active=False)
    morph_peaks()
    dest=Path(path).with_suffix('.candidate.fbx')
    bpy.ops.export_scene.fbx(filepath=str(dest),object_types={'ARMATURE','MESH'},
        use_mesh_modifiers=False,add_leaf_bones=False,embed_textures=True,path_mode='COPY')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(dest))
    peaks=morph_peaks()
    lost=[k for k,v in original.items() if v>1e-5 and peaks.get(k,0.)<1e-6]
    if lost: raise ValueError('Lost moving shapes: '+', '.join(lost))
    data['lod_morph_peaks']=peaks
    dest.replace(Path(path).with_suffix('.lod.fbx'))
    reduced=data['lod']=inventory()
    if reduced['triangles']>70000 or reduced['bones']!=after['bones'] or reduced['shapes']!=after['shapes']:
        data['warnings'].append('Inspect LOD budget and rig before use.')
    else: data['warnings'].append('Reduced LOD candidate exported. Inspect deformation before use.')

def verify(path, report, quality):
    before=inventory()
    folder=Path(path).parent
    target=quality['target']
    data=dict(before=before,target=target,warnings=[])
    if target in ('game','vtuber','all'):
        try:
            bpy.ops.export_scene.gltf(filepath=str(Path(path).with_suffix('.glb')),export_format='GLB',
                export_cameras=False,export_lights=False,export_morph=True,export_skins=True)
            data['glb']=True
        except Exception as e: data['warnings'].append('GLB export: '+str(e))
    import avatar
    avatar.extras(path,quality,data)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.use_scripts_auto_execute=False
    try:
        bpy.ops.import_scene.fbx(filepath=str(path),use_anim=True)
        after=data['after']=inventory()
        try: avatar.retopology(path,quality,data)
        except Exception as exc: data['warnings'].append('Quad remesh: '+repr(exc))
        for key in ('bones','shapes'):
            missing=sorted(set(before[key])-set(after[key]))
            if missing: data['warnings'].append('Missing '+key+': '+', '.join(missing))
        for key in ('meshes','skinned','uv','materials','triangles'):
            if before[key]!=after[key]: data['warnings'].append(f'{key}: {before[key]} to {after[key]}')
        if target in ('vrchat','all'):
            if after['triangles']>70000: data['warnings'].append('Full mesh exceeds the 70k working target')
            if not after['bones']: data['warnings'].append('Missing humanoid skeleton')
        if target in ('vtuber','all') and not any('blink' in k.lower() for k in after['shapes']):
            data['warnings'].append('Missing tracking blink shapes')
        if target in ('all','game','vrchat'):
            try: game_lod(path,after,data)
            except Exception as e: data['warnings'].append('LOD failed: '+str(e))
    except Exception as e:
        report['errors'].append('FBX readback failed: '+str(e))
        data['warnings'].append(str(e))
    report['warnings']+=data['warnings']
    Path(path).with_suffix('.audit.json').write_text(json.dumps(data,indent=2),encoding='utf8')

