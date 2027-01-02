"""Isolated optional SDXL reference generation. Never modifies the model library."""
import os, json, subprocess, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RUNTIME=ROOT/'.runtime'
def library():
    override=os.getenv('MUSE_MODEL_LIBRARY')
    if override: return Path(override)
    options=[ROOT/'AI',Path('C:/AI'),*sorted((Path.home()/'Documents/Codex').glob('*/please-download-the-latest-qwen-model'),reverse=True)]
    return next((p for p in options if (p/'Runtimes/ComfyUI/nodes.py').is_file()),options[0])

def catalog():
    root=library()
    result={'checkpoint':{},'adapter':{},'shape':{}}
    if all((root/p).is_file() for p in ('Hunyuan3D-2.1/hunyuan3d-dit-v2-1/model.fp16.ckpt',
        'Hunyuan3D-2.1/hunyuan3d-dit-v2-1/config.yaml','Runtimes/Hunyuan3D-2.1/hy3dshape/hy3dshape/pipelines.py')):
        result['shape']['hy21']='Hunyuan3D 2.1 · image to reference mesh'
    for sub in ('Civitai','noobai-XL-1.0','hassakuXLIllustrious_v22','Illustrious-Sliders',
                'Runtimes/ComfyUI/models/checkpoints','Runtimes/ComfyUI/models/loras'):
        for f in sorted((root/sub).glob('*.safetensors')):
            try:
                with f.open('rb') as h:
                    n=int.from_bytes(h.read(8),'little')
                    if not 0<n<32000000: continue
                    header=json.loads(h.read(n))
                if any('lora_down' in k or 'lora_A.' in k for k in header): kind='adapter'
                elif any('conditioner.embedders.1.' in k for k in header): kind='checkpoint'
                else: continue
                result[kind][str(f.relative_to(root).as_posix())]=f.stem
            except (OSError,ValueError): continue
    return result

def validate(s):
    choices=catalog()
    for k in ('checkpoint','adapter','shape'):
        if s.get(k) and s[k] not in choices[k]: raise ValueError('Unavailable '+k+' in local library.')
    if s.get('adapter') and (not s.get('checkpoint') or 'DreamShaper' in s['checkpoint']):
        raise ValueError('Select an Illustrious-compatible checkpoint for the LoRA.')
    if not -2<=float(s.get('strength',.5))<=2: raise ValueError('LoRA strength must be between -2 and 2.')
    if not 0<=int(s.get('seed',1234))<=2147483647: raise ValueError('Use a seed between 0 and 2147483647.')

def device_runtime(req,kind):
    overlay=RUNTIME/'cuda'
    if req['device']!='cpu' and not os.getenv('MUSE_'+kind+'_PYTHON') and (overlay/'torch').is_dir():
        sys.path.insert(0,str(overlay))
    import torch
    if req['device']=='gpu' and not torch.cuda.is_available():
        raise RuntimeError('A CUDA runtime and compatible NVIDIA GPU are required for GPU inference.')
    if req['device']=='auto' and torch.cuda.is_available():
        if torch.cuda.mem_get_info()[0] < (10 if kind=='SHAPE' else 4)*1024**3:
            req['device']='cpu'
    if kind=='SHAPE' and req['device']=='gpu' and torch.cuda.get_device_properties(0).total_memory<8*1024**3:
        raise RuntimeError('This graphics card cannot fit Hunyuan3D. Choose automatic or CPU.')
    return torch

def worker(exe,script,req,log,on_progress=None):
    import re
    with subprocess.Popen([exe,'-B','-u','-X','utf8',str(script)],stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace',
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),
            env={**os.environ,'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1'}) as p:
        try:
            p.stdin.write(json.dumps(req))
            p.stdin.close()
            for line in p.stdout:
                log.write(line)
                log.flush()
                m=re.search(r'(Diffusion Sampling|Volume Decoding)?[: ]*([0-9]+)%\|.*?\|\s*(\d+/\d+)',line)
                if on_progress and m:
                    on_progress('busy',text=f"{m[1] or 'Reference generation'} · {m[2]}% ({m[3]})")
        except BaseException:
            p.terminate()
            raise
    return p

def generate(folder,idea,s,on_progress=None):
    validate(s)
    device=s.get('device','cpu')
    exe=os.getenv('MUSE_COMFY_PYTHON') or str(RUNTIME/'comfy'/('Scripts/python.exe' if os.name=='nt' else 'bin/python'))
    if not Path(exe).is_file(): raise RuntimeError('Install the isolated Comfy environment or specify MUSE_COMFY_PYTHON.')
    dest=Path(folder)/'references'/'generated.png'
    dest.parent.mkdir(exist_ok=True)
    req={k:s.get(k) for k in ('checkpoint','adapter','strength','seed','hardware')}
    req.update(prompt=idea,device=device,root=str(library()),output=str(dest))
    with (Path(folder)/'reference-generation.log').open('w',encoding='utf8') as log:
        p=worker(exe,__file__,req,log,on_progress)
    if p.returncode or not dest.exists(): raise RuntimeError('Reference generation stopped. See reference-generation.log. Check the selected device and checkpoint.')
    return 'references/generated.png'

def reconstruct(folder,image,s,on_progress=None):
    validate(s)
    if not image: raise ValueError('Hunyuan3D needs a drawing or a reference checkpoint.')
    exe=os.getenv('MUSE_SHAPE_PYTHON') or str(RUNTIME/'shape'/('Scripts/python.exe' if os.name=='nt' else 'bin/python'))
    dest=Path(folder)/'references'/'shape.glb'
    req=dict(image=str(image),root=str(library()),output=str(dest),hardware=s.get('hardware','compact'),
             device=s.get('device','cpu'),seed=s.get('seed',1234))
    with (Path(folder)/'shape-generation.log').open('w',encoding='utf8') as log:
        p=worker(exe,Path(__file__).with_name('shape_worker.py'),req,log,on_progress)
    if p.returncode or not dest.is_file() or not dest.with_suffix('.png').is_file():
        raise RuntimeError('Reconstruction stopped. See shape-generation.log.')
    return 'references/shape.png'

def run(req,test_size=None,test_steps=None):
    torch=device_runtime(req,'COMFY')
    from PIL import Image
    root=Path(req['root'])
    cuda=torch.cuda.is_available()
    if req['device']=='gpu' and not cuda: raise RuntimeError('CUDA PyTorch is unavailable. Select CPU or install a GPU runtime.')
    gpu=cuda and req['device']!='cpu'
    sys.argv=['muse-reference','--lowvram' if gpu else '--cpu']
    sys.path.insert(0,str(root/'Runtimes/ComfyUI'))
    import comfy.options
    comfy.options.enable_args_parsing()
    import folder_paths, nodes
    for k in ('checkpoints','loras'): folder_paths.add_model_folder_path(k,str(root),is_default=True)
    ckpt=req['checkpoint']
    turbo='DreamShaper' in ckpt
    size=test_size or {'compact':512,'balanced':768,'studio':1024}.get(req.get('hardware'),512)
    torch.set_num_threads(min(6,os.cpu_count() or 2))
    with torch.inference_mode():
        model,clip,vae=nodes.CheckpointLoaderSimple().load_checkpoint(ckpt)
        if req['adapter']:
            w=float(req.get('strength') or 0)
            model,clip=nodes.LoraLoader().load_lora(model,clip,req['adapter'],w,w)
        encode=lambda t:nodes.CLIPTextEncode().encode(clip,t)[0]
        pos=encode('original fictional adult, fully clothed, full body character design sheet, front view, plain background, '+req['prompt'])
        neg=encode('cropped, watermark, lettering, duplicate person, nudity, extra limbs')
        latent=nodes.EmptyLatentImage().generate(size,size*3//2,1)[0]
        samples=nodes.KSampler().sample(model,int(req.get('seed') or 0),test_steps or (6 if turbo else 24),
            2.0 if turbo else 5.5,'dpmpp_2m','karras',pos,neg,latent)[0]
        pixels=nodes.VAEDecodeTiled().decode(vae,samples,256)[0][0]
        Image.fromarray((pixels.clamp(0,1)*255).byte().cpu().numpy()).save(req['output'])

if __name__=='__main__': run(json.load(sys.stdin))
