"""Exercise provider settings in scratch files, with network and camera disabled."""
import sys, tempfile, shutil
from pathlib import Path
here=Path(__file__).resolve().parents[1]/'muse'
sys.path.insert(0,str(here))
import app,generation,muse
with tempfile.TemporaryDirectory() as d:
    app.HERE=d
    app.outside=lambda: None
    app.wake_ollama=lambda: None
    for file in ('settings.json','rules.py'): shutil.copy(here/file,d)
    assets=app.settings({})['catalog']
    print({key:len(val) for key,val in assets.items()})
    choices=dict(device='auto',quality='professional',retopo='auto',anatomy='adaptive',
                 dynamics='stable',target='all',port='9000',output='vrchat',camera='0',
                 checkpoint=next((x for x in assets['checkpoint'] if 'DreamShaper' not in x),''),
                 adapter='',shape=next(iter(assets['shape']),''))
    for provider in ('ollama','codex','claude'):
        choices['provider']=provider
        app.settings({'set':choices,'credits_off':True})
        saved=app.settings({})['settings']
        assert all(str(saved[k])==v for k,v in choices.items())
    assert not app.tracking({})['running']
    for bad in ({'checkpoint':'fake'},{'device':'fake'},{'shape':'fake'},{'strength':100}):
        try: app.settings({'set':bad,'credits_off':True})
        except app.Oops: pass
        else: raise AssertionError(bad)
    try: app.settings({'set':{'provider':'claude'}})
    except app.Oops: pass
    else: raise AssertionError('Missing subscription confirmation')
    class Done(Exception): pass
    def probe(url,body,stream):
        assert body['options'].get('num_gpu')==expected
        raise Done
    muse.ollama=probe
    for device,expected in (('cpu',0),('auto',None),('gpu',999)):
        muse.QUALITY['device']=device
        try: muse.ask_once([],[])
        except Done: pass
    probe=Path(d)/'progress.py'
    probe.write_text("import json,sys\nassert json.load(sys.stdin)['seed']==123\nprint('Volume Decoding:  50%|#####     | 3/6')\n")
    events=[]
    with (Path(d)/'log').open('w') as log:
        p=generation.worker(sys.executable,probe,dict(seed=123),log,lambda kind,text: events.append((kind,text)))
    assert p.returncode==0 and events==[('busy','Volume Decoding · 50% (3/6)')]
    print('All three settings profiles passed')
