"""Local example library imports. Stream individual members, never run archive scripts."""
from pathlib import Path
import contextlib, json, os, re, shutil, subprocess, tempfile, zipfile

FORMATS = {'.blend', '.fbx', '.glb', '.gltf', '.obj', '.vrm', '.usdz', '.ply', '.stl'}
MEDIA = {'.tga', '.png', '.jpg', '.jpeg', '.dds', '.tif', '.tiff', '.webp', '.bmp', '.exr', '.mtl', '.bin'}
PACK = {'.zip', '.rar'}
FLAGS = getattr(subprocess, 'CREATE_NO_WINDOW', 0)

def safe(name):
    parts = name.replace('\\','/').rstrip('/').split('/')
    if any(not s or s in ('.','..') or s.endswith((' ','.')) or re.search(r'[\x00-\x1f:<>|?*"]',s)
           or re.match(r'^(con|nul|prn|aux|com\d|lpt\d)(\.|$)',s,re.I) for s in parts):
        raise ValueError('Unsupported archive path')
    return Path(*parts)

def unpack(archive, home, title):
    home = Path(home)
    budget, count, models = 24 << 30, 0, []
    title = safe(title).name
    with tempfile.TemporaryDirectory(dir=home,prefix='.unpack-') as tmp:
        root = Path(tmp)/'library'
        root.mkdir()
        def copy(stream, dst):
            nonlocal budget
            dst.parent.mkdir(parents=True,exist_ok=True)
            with dst.open('xb') as out:
                while block := stream.read(1<<20):
                    budget -= len(block)
                    if budget < 0 or shutil.disk_usage(tmp).free < 2_000_000_000:
                        raise ValueError('Archive exceeds the size or free space limit.')
                    out.write(block)
        def visit(src, folder, level):
            nonlocal count
            if level>3: raise ValueError('Too many nested archives')
            with contextlib.ExitStack() as stack:
                z = stack.enter_context(zipfile.ZipFile(src)) if zipfile.is_zipfile(src) else None
                names = z.namelist() if z else subprocess.check_output(
                    ['tar','-tf',str(src)],creationflags=FLAGS,timeout=600).decode('utf8',errors='replace').splitlines()
                count += len(names)
                if count>10000: raise ValueError('Too many members')
                for name in names:
                    ext = Path(name).suffix.lower()
                    if name.endswith('/') or ext not in FORMATS|MEDIA|PACK: continue
                    if ext in PACK and re.search(r'add-ons|mustardui|rig_tools|preview|addons',name,re.I): continue
                    rel = safe(name)
                    dst = folder/rel
                    if z:
                        with z.open(name) as stream: copy(stream,dst)
                    else:
                        if name.startswith('-') or '[' in name: raise ValueError('Unsupported RAR member')
                        with subprocess.Popen(['tar','-xOf',str(src),'--',name],stdout=subprocess.PIPE,
                                              stderr=subprocess.DEVNULL,creationflags=FLAGS) as p:
                            try: copy(p.stdout,dst)
                            except BaseException: p.kill(); raise
                            if p.wait(): raise ValueError('Cannot unpack '+name)
                    if ext in PACK:
                        visit(dst, dst.with_name(dst.name+'.files'),level+1)
                        dst.unlink()
                    elif ext in FORMATS: models.append(dst)
        visit(archive,root,0)
        if not models:
            from PIL import Image
            pictures=[p for p in root.rglob('*') if p.suffix.lower()=='.dds' and re.search('diff|face|basecolor',p.name,re.I)]
            if not pictures: raise ValueError('No supported mesh or diffuse DDS textures in archive.')
            canvas=Image.new('RGB',(1024,1024),'#353540')
            for i,f in enumerate(sorted(pictures)[:4]):
                with Image.open(f) as image:
                    image.thumbnail((512,512))
                    canvas.paste(image.convert('RGB'),(512*(i%2),512*(i//2)))
            dest=root/'palette.style.jpg'
            canvas.save(dest,quality=94)
            models.append(dest)
        def rank(p):
            n=p.stem.lower()
            return (bool(re.search('nude|undressed|weapon|pose_|_prop',n)), 'modular' in str(p).lower(),
                    not ('fullclothes_stockings' in n or '3dview' in n or n.endswith(('_full','_fullfbx'))),
                    p.suffix.lower()!='.blend', 'rigged' not in n,-p.stat().st_size)
        choices=[p.relative_to(root).as_posix() for p in sorted(models,key=rank)]
        (root/'sources.json').write_text(json.dumps(choices,ensure_ascii=False,indent=2),encoding='utf8')
        dest=home/title
        i=1
        while dest.exists():
            i+=1
            dest=home/(title+' '+str(i))
        root.rename(dest)
        return dest
