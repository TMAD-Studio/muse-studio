"""Settings shared by CLI, UI, model reader and Blender workers."""
import json, os, re
from pathlib import Path

OPTIONS = dict(device=('cpu','auto','gpu'),retopo=('off','auto','dense'),anatomy=('standard','adaptive'),dynamics=('standard','stable','lively'),
               quality=('standard','professional'), hardware=('compact','balanced','studio'),
               topology=('base','original'), reuse=('reference','adapt','preserve'),
               target=('all','blender','game','vrchat','vtuber'), wardrobe=('clothed','layers'))
def options():
    s=json.loads((Path(__file__).parent/'settings.json').read_text(encoding='utf-8-sig'))
    return {k:s.get(k) if s.get(k) in v else v[0] for k,v in OPTIONS.items()}

def settings(folder=None):
    q=options()
    if folder:
        state=Path(folder)/'state.json'
        if state.is_file():
            profile=json.loads(state.read_text(encoding='utf8')).get('production') or {}
            for k in ('quality','topology','reuse','wardrobe'):
                if profile.get(k) in OPTIONS[k]: q[k]=profile[k]
    pro=q['quality']=='professional'
    i=OPTIONS['hardware'].index(q['hardware']) if pro else 0
    q.update(pro=pro, texture=(2048,4096,8192)[i], scale=(1.15,1.55,2.)[i] if pro else 1,
             threads=(2,4,0)[i], bake=(2048,2048,4096)[i])
    return q

def direction(style, idea, q):
    if not q['pro']: return ''
    anime=style=='anime' or re.search(r'\b(anime|manga|gacha|hysilens)\b',idea,re.I)
    look=('Anime game finish. Hysilens quality benchmark: layered tapered hair with root-to-tip '
          'painted gradients, shaped highlight bands, graphic lashes and irises, patterned fabric, '
          'asymmetric hanging ornaments, gold edge accents and controlled outline widths.'
          if anime else 'Regular means stylized realism. Bunny Irelia, Bunny Akali and Artoria Lancer quality benchmarks: skin microtexture, '
          'soft subsurface lighting, separate corneal gloss, broken-up hair cards, tailored cloth, '
          'tight seams and contrasting satin, brushed metal and rough surfaces.')
    return f"""
Professional mode. {look} Design an original identity. Follow explicit user choices first.
Target: {q['target']}. For motion include hand, elbow, shoulder and hip stress poses, blink,
speech and secondary motion as appropriate. Inspect silhouette, seams, skin penetration,
facial likeness and material response at front, profile, three-quarter and rear angles.
Use build and look, fix faults before finish. Check warnings in the report.
Topology: {q['topology']}. With original use figure() for procedural topology, not realistic() or anime().
Reuse: {q['reuse']}. Only adapt may call piece(). Preserve keeps original source files intact
in the library for separate editing. Do not copy a reference design.
Professional part functions (call only after the named object exists):
sculpt(name, center, radius, delta) applies smooth local deformation, coordinates in model units.
gradient(name, bottom_hex, top_hex, highlight=.0) paints vertex colours with an optional light band.
textile(name, base_hex, accent_hex, repeats=8, pattern='diamond') makes UV artwork; pattern may be stripe or scallop.
raised_seam(name, points, color, radius=.008, bone='auto') for raised stitching on cloth and armour.
hair_lock(name, points, widths, root, tip) adds a graduated lock with a highlight.
expression(name, center, radius, delta, mesh='Head') adds a custom facial shape.
facial_track(name, [(seconds, amount), ...]) animates a named shape. Values 0 to 1.
Use Blink, Smile, Mouth open and available vrc.v_aa/oh/ou targets for timed facial motion.
Use inside() for requested internal anatomy. Motion adds conservative secondary springs by default.
Wardrobe: {q['wardrobe']}. With layers design an adult fictional character and keep outfit parts in
40_outfit.py and details in 50_details.py. Call outer_layer() before outer garments and accessories
in each file so the inner clothing remains complete and wearable. Keep real skin shaders only on clothed versions. Keep the same rest skeleton for every version. Use separate glove, boot, collar, hair and armour objects.
"""
