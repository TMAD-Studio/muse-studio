# The pictures for the realistic base: python make_tex.py <Assets/Textures of the model> <this folder>
import sys, os, numpy as np
from PIL import Image, ImageFilter, ImageDraw
from concurrent.futures import ThreadPoolExecutor
SRC, OUT = sys.argv[1:3]; T = os.path.join(OUT, 'tex'); os.makedirs(T, exist_ok=True); D = np.load(os.path.join(OUT, 'base.npz'))
op = lambda n, s=None: (lambda i: i.resize((s, s), Image.LANCZOS) if s and i.size[0] != s else i)(Image.open(f'{SRC}/BunnyIrelia_{n}.tga'))
arr = lambda i: np.asarray(i, 'f4') / 255
img = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1'))
def blur(a, r): return np.stack([arr(img(a[..., k]).filter(ImageFilter.GaussianBlur(r))) for k in range(a.shape[2])], 2) if a.ndim == 3 else arr(img(a).filter(ImageFilter.GaussianBlur(r)))
def fill(a, m, r=(6, 20, 60, 160)):
    "Colours from round about take the place of what the mask covers."
    o = a.copy(); left = m > .02
    for q in r:
        w = blur(1 - (m > .02).astype('f4'), q); b = blur(a * (1 - (m > .02)[..., None]), q) / np.maximum(w, 1e-3)[..., None]; k = left & (w > .06); o[k] = b[k]; left &= ~k
    s = blur(m, 3)[..., None]; return a * (1 - np.maximum(s, m[..., None])) + o * np.maximum(s, m[..., None])
def normal(n, name, s, clean=None):
    a = arr(op(n, s).convert('RGB')).copy(); a[..., 1] = 1 - a[..., 1]
    if clean is not None: a = a * (1 - clean[..., None]) + np.array((.5, .5, 1)) * clean[..., None]
    img(a).save(f'{T}/{name}.jpg', quality=93)
def body():
    N = 4096; m = Image.new('L', (N, N)); d = ImageDraw.Draw(m)
    for q in D['clean/UV']: d.polygon([(float(u) * N, (1 - float(v)) * N) for u, v in q], fill=255, outline=255)
    m = arr(m.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(4))); a = arr(op('Body_BaseColor').convert('RGB')); a = fill(a, m, (20, 60, 160, 400)); img(a).save(f'{T}/body_color.jpg', quality=92); normal('Body_Normal', 'body_normal', N, m); r = arr(op('Body_Roughness').convert('L')); img(r * (1 - m) + np.median(r) * m).resize((2048, 2048)).save(f'{T}/body_rough.jpg', quality=90); print('body', 'median skin', np.median(a[::8, ::8].reshape(-1, 3), 0).round(3), 'cleaned share', round(float((m > .5).mean()), 4))
def head():
    N = 2048; a = arr(op('Head_BaseColor').convert('RGB')); y, x = np.mgrid[0:N, 0:N] / N; box = lambda x0, x1, y0, y1: ((x > x0) & (x < x1) & (y > y0) & (y < y1)).astype('f4'); lum = a.mean(2); wide = blur(a, 40).mean(2); red = a[..., 0] - a[..., 1]
    scalp = blur(((lum < .42) & (y < .60) & ~((y > .28) & (y < .42) & (np.abs(x - .5) < .16))).astype('f4'), 3); brow = box(.375, .625, .285, .325) * np.clip((blur(a, 26).mean(2) + .02 - lum) / .16, 0, 1); lips = box(.44, .56, .505, .575) * np.clip((red - .245) / .10, 0, 1); eye = box(.36, .64, .325, .41) * np.clip((np.median(lum[int(.45 * N):int(.5 * N), int(.42 * N):int(.58 * N)]) - .03 - lum) / .25, 0, 1)
    M = np.stack([blur(lips, 2), blur(brow, 1), blur(eye, 2), scalp], 2); img(M).save(f'{T}/head_masks.png'); base = fill(a, np.maximum(box(.37, .63, .28, .33), 0) * (brow > .02), (10, 24, 60)); img(base).save(f'{T}/head_color.jpg', quality=94); normal('Head_Normal', 'head_normal', N); op('Head_Roughness').convert('L').save(f'{T}/head_rough.jpg', quality=90); print('head skin', a[int(.62 * N), int(.5 * N)].round(3))
    S = Image.new('RGB', (1500, 500)); [S.paste(img(q).convert('RGB').crop((600, 480, 1450, 1330)).resize((500, 500)), (i * 500, 0)) for i, q in enumerate((base, M[..., :3], np.repeat(scalp[..., None], 3, 2)))]; S.save(os.path.join(OUT, 'masks_check.png'))
def hair():
    N = 2048; q = lambda n: np.asarray(op(n, N).convert('L')); Image.merge('RGBA', [Image.fromarray(q(n)) for n in ('Hair_id', 'Hair_depth', 'Hair_root', 'Hair_opacity')]).save(f'{T}/hair.png'); normal('Hair_normal', 'hair_normal', N)
def eyes(): op('Eyes_BaseColor', 1024).convert('RGB').save(f'{T}/eye_color.jpg', quality=94); normal('Eyes_Normal', 'eye_normal', 1024); Image.open(f'{SRC}/eyeshadow.tga').save(f'{T}/eye_shade.png')
def wear(n):
    N = 2048 if n in ('Suit', 'Stocking') else 1024; a = op(n + '_BaseColor', N); al = a.getchannel('A') if a.mode == 'RGBA' else None; c = arr(a.convert('RGB')) * (.35 + .65 * arr(op(n + '_AO', N).convert('L')))[..., None]; c = img(c)
    if al is not None and np.asarray(al).min() < 250: c.putalpha(al)
    c.save(f'{T}/{n.lower()}_color.png'); normal(n + '_Normal', n.lower() + '_normal', N); Image.merge('RGB', [op(n + k, N).convert('L') for k in ('_Metallic', '_Roughness', '_AO')]).save(f'{T}/{n.lower()}_mra.jpg', quality=90)
jobs = [body, head, hair, eyes] + [lambda n=n: wear(n) for n in ('Suit', 'Cirlet', 'Stocking', 'Tail', 'Veil', 'Weapon')]
with ThreadPoolExecutor(4) as ex: [f.result() for f in [ex.submit(j) for j in jobs]]
for f in sorted(os.listdir(T)): print(f, os.path.getsize(f'{T}/{f}') // 1024, 'KB')
