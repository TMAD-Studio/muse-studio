"""Optional reduced-resolution Hunyuan3D test. Takes several minutes on CPU."""
import os,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'muse'))
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
import generation,shape_worker as w

with tempfile.TemporaryDirectory() as t:
    p=Path(t)
    img=w.Image.new('RGBA',(256,256))
    draw=w.ImageDraw.Draw(img)
    for r in range(100,0,-1):
        shade=int(60+(100-r)**.5*18)
        offset=int((100-r)*.39)
        draw.ellipse((128-r-offset,128-r-offset,128+r-offset,128+r-offset),fill=(shade,shade,shade))
    img.save(p/'test.png')
    w.run(dict(root=generation.library(),image=p/'test.png',device='cpu',seed=42,output=p/'shape.glb'),steps=6,res=48)
    import trimesh
    scene=trimesh.load_scene(p/'shape.glb')
    assert any(len(part.faces)>0 for part in scene.geometry.values())
    with w.Image.open(p/'shape.png') as sheet:
        assert sheet.size==(1536,512)
        for offset in (0,512,1024):
            assert sheet.crop((offset,0,offset+512,512)).getextrema()[0][0]<255
    print('Reference GLB and three views passed')
