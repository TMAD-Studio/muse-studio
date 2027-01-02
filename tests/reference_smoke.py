"""Reduced local SDXL sampler check. Run with the Comfy interpreter."""
from pathlib import Path
import tempfile,sys,os
from PIL import Image
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'muse'))
import generation
choices=generation.catalog()
with tempfile.TemporaryDirectory() as t:
    out=Path(t)/'test.png'
    req=dict(checkpoint=next(k for k in choices['checkpoint'] if 'NoobAI' in k),
             adapter=next(k for k in choices['adapter'] if 'Chin_' in k),
             strength=.3,seed=42,prompt='cartoon astronaut, opaque helmet, orange spacesuit',
             device='cpu',output=str(out),root=str(generation.library()))
    generation.validate(req)
    generation.run(req,test_size=128,test_steps=1)
    with Image.open(out) as im:
        assert im.size==(128,192)
        assert any(low!=high for low,high in im.getextrema())
    print('Local SDXL and LoRA sampling passed')
