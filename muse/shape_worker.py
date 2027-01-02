"""Offline Hunyuan3D 2.1 reference geometry and orthographic silhouette sheet."""
from pathlib import Path
import os,sys,json
import numpy as np
from PIL import Image,ImageDraw

def views(mesh,path):
    xyz=np.asarray(mesh.vertices)
    xyz=(xyz-xyz.mean(axis=0))*(450/np.ptp(xyz,axis=0).max())
    sheet=Image.new('RGB',(1536,512),'white')
    faces=mesh.faces[::max(1,len(mesh.faces)//200000)]
    for i,(x,y,z) in enumerate(((0,1,2),(2,1,0),(0,2,1))):
        p=xyz[:,[x,y]]*[1,-1]+[256+i*512,256]
        d=ImageDraw.Draw(sheet)
        depth=xyz[faces,z].mean(1)
        color=np.interp(depth,[depth.min(),depth.max()],[60,205]).astype(int)
        for f in depth.argsort():
            d.polygon(p[faces[f]].ravel().tolist(),fill=(int(color[f]),)*3)
    sheet.save(path)

def run(req,steps=40,res=None):
    import yaml
    from generation import device_runtime
    torch=device_runtime(req,'SHAPE')
    root=Path(req['root'])
    sys.path.insert(0,str(root/'Runtimes/Hunyuan3D-2.1/hy3dshape'))
    from hy3dshape.pipelines import Hunyuan3DDiTFlowMatchingPipeline,instantiate_from_config
    gpu=req['device']!='cpu' and torch.cuda.is_available()
    if not gpu and req['device']=='gpu': raise RuntimeError('Select CPU or configure a CUDA shape runtime.')
    torch.set_num_threads(min(6,os.cpu_count() or 2))
    device='cuda' if gpu else 'cpu'
    folder=root/'Hunyuan3D-2.1/hunyuan3d-dit-v2-1'
    config=yaml.safe_load((folder/'config.yaml').read_text())
    weights=torch.load(folder/'model.fp16.ckpt',map_location='cpu',weights_only=True,mmap=True)
    with torch.inference_mode():
        modules={}
        for name in ('conditioner','vae','model','scheduler','image_processor'):
            print('Loading',name,flush=True)
            if name=='model':
                from accelerate import init_empty_weights
                with init_empty_weights(): component=instantiate_from_config(config[name])
            else: component=instantiate_from_config(config[name])
            if name in ('model','conditioner','vae'):
                component.load_state_dict(weights.pop(name),strict=name!='vae',assign=True)
                component.eval()
            modules[name]=component
        # On older x86 CPUs half-precision GEMM can take minutes per layer.
        # Keep mapped storage small and promote only the current linear operation.
        if not gpu:
            import types
            def cpu_linear(layer,x):
                return torch.nn.functional.linear(x.float(),layer.weight.float(),
                    layer.bias.float() if layer.bias is not None else None).to(x.dtype)
            for layer in torch.nn.ModuleList([modules[k] for k in ('model','conditioner','vae')]).modules():
                if type(layer) is torch.nn.Linear:
                    layer.forward=types.MethodType(cpu_linear,layer)
        pipe=Hunyuan3DDiTFlowMatchingPipeline(**modules,device=device,dtype=torch.float16)
        if not gpu:
            # Keep activations in float32 for CPU attention and avoid fp16 overflow.
            pipe.dtype=torch.float32
            for layer in torch.nn.ModuleList([modules[k] for k in ('model','conditioner','vae')]).modules():
                if type(layer) is torch.nn.Linear: continue
                for p in layer.parameters(recurse=False):
                    if p.is_floating_point(): p.data=p.data.float()
                for key,buf in layer.named_buffers(recurse=False):
                    if buf.is_floating_point(): setattr(layer,key,buf.float())



        img=Image.open(req['image']).convert('RGBA')
        resolution=res or dict(compact=192,balanced=256,studio=384)[req['hardware']]
        mesh=pipe(image=img,num_inference_steps=steps,octree_resolution=resolution,num_chunks=4096,
                  generator=torch.Generator(device=device).manual_seed(int(req['seed'])))[0]
        if mesh is None or not len(mesh.faces): raise ValueError('Empty reconstruction')
        dest=Path(req['output'])
        mesh.export(str(dest))
        views(mesh,dest.with_suffix('.png'))
        print('Triangles',len(mesh.faces),flush=True)

if __name__=='__main__': run(json.load(sys.stdin))
