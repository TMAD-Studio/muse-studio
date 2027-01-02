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

def game_lod(path,after,data):
    # Reduce the *reimported* game copy. Never collapse a shape-key mesh.
    if after['triangles']<=70000: return
    editable=[]
    keep=0
    for o in bpy.context.scene.objects:
        if o.type!='MESH': continue
        n=sum(len(p.vertices)-2 for p in o.data.polygons)
        if o.data.shape_keys or n<250: keep+=n
        else: editable.append(o)
    if keep>=69000 or not editable:
        data['warnings'].append('Protected geometry exceeds the LOD budget. Retopology needed.')
        return
    ratio=(69000-keep)/(after['triangles']-keep)
    for o in editable:
        mod=o.modifiers.new('Game reduction','DECIMATE')
        mod.ratio=ratio
        mod.use_collapse_triangulate=True
        o.modifiers.move(len(o.modifiers)-1,0)
    dest=Path(path).with_suffix('.lod.fbx')
    bpy.ops.export_scene.fbx(filepath=str(dest),object_types={'ARMATURE','MESH'},
        use_mesh_modifiers=True,add_leaf_bones=False,embed_textures=True,path_mode='COPY')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(dest))
    reduced=data['lod']=inventory()
    if reduced['triangles']>70000 or reduced['bones']!=after['bones'] or reduced['shapes']!=after['shapes']:
        data['warnings'].append('Inspect LOD budget and rig before use.')
    else: data['warnings'].append('Reduced LOD candidate exported. Inspect deformation before use.')

def verify(path, report, quality):
    before=inventory()
    folder=Path(path).parent
    target=quality['target']
    data=dict(before=before,target=target,warnings=[])
    if target in ('game','all'):
        try:
            bpy.ops.export_scene.gltf(filepath=str(Path(path).with_suffix('.glb')),export_format='GLB',
                export_cameras=False,export_lights=False,export_morph=True,export_skins=True)
        except Exception as e: data['warnings'].append('GLB export: '+str(e))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.use_scripts_auto_execute=False
    try:
        bpy.ops.import_scene.fbx(filepath=str(path),use_anim=True)
        after=data['after']=inventory()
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

