import os,tempfile,subprocess,sys,shutil,json,zipfile
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])
with tempfile.TemporaryDirectory(prefix="muse-verify-") as t:
 r=Path(t)
 m=r/'muse'
 m.mkdir()
 for folder in [Path('muse')]:
  for p in folder.iterdir():
   if p.suffix in ('.py','.html','.md') or p.name=='settings.json':shutil.copy(p,m)
 shutil.copytree('cerberus',r/'cerberus')
 shutil.copy('paths.sh',r)
 os.environ['MUSE_VRM_DIR']=str(Path('.runtime/vrm').resolve())
 if Path('Unity').exists(): shutil.copytree('Unity',r/'Unity')
 settings=json.loads((m/'settings.json').read_text())
 settings.update(retopo='auto',anatomy='adaptive',dynamics='stable',quality='professional',hardware='compact',wardrobe='layers',target='all')
 (m/'settings.json').write_text(json.dumps(settings))
 sys.path.insert(0,str(m))
 import muse,app,archives,models
 assert app.settings({})['settings']['quality']=='professional'
 lib=r/'model-examples'
 lib.mkdir()
 sample=r/'example.zip'
 import io
 nested=io.BytesIO()
 with zipfile.ZipFile(nested,'w') as z:z.writestr('sample.fbx',b'test')
 with zipfile.ZipFile(sample,'w') as z:z.writestr('nested.zip',nested.getvalue())
 dest=archives.unpack(sample,lib,'Sample')
 print('Nested sources', (dest/'sources.json').read_text(),models.files(str(lib)),flush=True)
 c=r/'test'
 parts=c/'parts'
 parts.mkdir(parents=True)
 (parts/'10_body.py').write_text("""joint_rig(crown=(0,0,10),chin=(0,0,8.8),neck=(0,0,8),chest=(0,0,7),hips=(0,0,5),shoulder=(1,0,8),elbow=(2,0,7),wrist=(3,0,6),fingertips=(3.3,0,6),hip=(.4,0,5),knee=(.5,0,2.5),ankle=(.5,0,.5),toe=(.5,-.5,.1))
ball('Core',(0,0,7),(1,1,1),'6399ab',mat='cloth',bone='chest')
gradient('Core','ff0000','0000ff')
sculpt('Core',(0,0,7),2,(0,0,.01))
expression('Test',(0,0,7),2,(0,.03,0),mesh='Core')
for label in ('Mouth open','Mouth O','Mouth U','Smile','Blink','Blink left','Blink right'):
    expression(label,(0,0,7),2,(0,.02,0),mesh='Core')
ball('Elbow',(2,0,7),(.25,.24,.35),'ffaaff',mat='cloth')
""")
 (parts/'40_outfit.py').write_text("""ball('Inner',(0,0,5),(.5,.5,.5),'ffaaff',mat='cloth',bone='hips')
textile('Inner','aaaaaa','223344')
outer_layer()
ball('Outer',(0,0,4),(.3,.3,.3),'88fafa',mat='cloth',bone='hips')
""")
 full='--figure' in sys.argv
 if full:
  (parts/'10_body.py').write_text("figure()\neyes('47668a')\nhair_cap('5a3a24', back='chin')\nidle(1)")
  (parts/'40_outfit.py').write_text("shirt('Jersey','315672')\ntrousers('Leggings','23334a')")
  settings['retopo']='off'
  if '--game' in sys.argv: settings['target']='game'
  (m/'settings.json').write_text(json.dumps(settings))
 for v in (('clothed',) if full else ('clothed','inner','base')):
  proc=subprocess.run([muse.paths(),'-b','--factory-startup','--disable-autoexec','-t','1','--python-exit-code','1','-P',str(m/'build.py'),'--',str(c),str(c/v),'',str(c/(v+'.blend')),str(c/(v+'.fbx'))],cwd=t,env={**os.environ,'MUSE_VARIANT':v},creationflags=subprocess.IDLE_PRIORITY_CLASS|subprocess.CREATE_NO_WINDOW,capture_output=True,timeout=600)
  if proc.returncode:print((proc.stdout+proc.stderr).decode(errors='replace')[-1250:]);sys.exit(1)
  data=json.loads((c/v/'report.json').read_text())
  print(v,data['errors'],data['warnings'][:3],data['wardrobe'],data['quality'],flush=True)
  audit=json.loads((c/(v+'.audit.json')).read_text())
  print('Readback:',audit.get('vrm'),audit.get('retopology'),data.get('joint_correctives'),audit['warnings'],flush=True)
  if '--game' in sys.argv:
   print(audit['after']['triangles'],audit.get('lod',{}).get('triangles'))
   assert audit['lod']['triangles']<=70000 and audit['lod']['shapes']==audit['after']['shapes']
   continue
  if not audit.get('vrm'): print((proc.stdout+proc.stderr).decode(errors='replace')[-2200:]);sys.exit(1)
  assert audit['vrm']['bones']>=17 and {'blink_l','blink_r','a','i','u','e','o'}<=set(audit['vrm']['expressions'])
  if full: assert data['joint_correctives'] and audit['vrm']['springs']>0 and audit['vrm']['bones']>=47 and audit['vrm']['colliders']==5
  if full and audit['after']['triangles']>70000: assert audit['lod']['triangles']<=70000 and audit['lod']['shapes']==audit['after']['shapes']
  if not full: assert 'Elbow forearm.L' in data['joint_correctives']
  assert len([k for k in audit['after']['shapes'] if k.startswith('vrc.v_')])==15
  assert (c/'Editor/MuseAvatar.cs').is_file()
  if not full and v=='clothed': assert (c/'clothed.retopo.blend').is_file()
  assert (full or 'Test' in audit['after']['shapes']) and audit['after']['skinned']==audit['before']['skinned']
  assert not data['errors'] and (c/(v+'.glb')).exists()
