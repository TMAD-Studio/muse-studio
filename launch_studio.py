"""Apply a staged release only at a fresh start, never over a running worker."""
from pathlib import Path
import hashlib
import json
import os
import runpy
import socket
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
LIVE = ROOT/'muse'
STAGE = ROOT/'pending-pro'

def fingerprint(p):
    return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() if p.is_file() else None

def install():
    # Newer distributions already contain the integrated production code.
    if (LIVE/'avatar.py').is_file() and (LIVE/'professional.py').is_file(): return
    if not (STAGE/'manifest.json').exists() or (STAGE/'.installed').exists(): return
    with socket.socket() as s:
        s.settimeout(1)
        if s.connect_ex(('127.0.0.1',int(os.environ.get('MUSE_PORT',8787))))==0:
            return
    with (LIVE/'.working').open('a+b') as lock:
        lock.seek(1000)
        if os.name=='nt':
            import msvcrt
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        files=json.loads((STAGE/'manifest.json').read_text(encoding='utf8'))
        previous={}
        for name, hashes in files.items():
            src,dst=STAGE/name,LIVE/name
            if src.parent!=STAGE or fingerprint(src)!=hashes['new'] or fingerprint(dst) not in (hashes['old'],hashes['new']):
                raise ValueError(f'{name} changed after staging. Please review before installing.')
            if name.endswith('.py'): compile(src.read_bytes(),name,'exec')
            previous[name]=dst.read_bytes() if dst.exists() else None
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            applied=[]
            try:
                for name in files:
                    p=Path(tmp)/name
                    p.write_bytes((STAGE/name).read_bytes())
                    p.replace(LIVE/name)
                    applied.append(name)
                (STAGE/'.installed').touch()
            except BaseException:
                for name in reversed(applied):
                    if previous[name] is None: (LIVE/name).unlink()
                    else: (LIVE/name).write_bytes(previous[name])
                raise

if __name__=='__main__':
    try: install()
    except Exception as exc:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None,str(exc)+'\nNo running job was stopped. Retry after closing Muse.', 'Muse Studio update paused', 0x30)
        sys.exit(1)
    os.chdir(LIVE)
    sys.path.insert(0,str(LIVE))
    runpy.run_path(str(LIVE/'app.py'),run_name='__main__')
