"""Takes the model Muse works with to another computer.
    python model_copy.py copy  E:\\            this computer -> drive (makes the folder "Muse model" there)
    python model_copy.py setup "E:\\Muse model"  drive -> this computer
    python model_copy.py upload                this computer -> your private place on huggingface.co
    python model_copy.py download              huggingface.co -> this computer
    python model_copy.py                       asks
Only the one model from settings.json is copied (or --model NAME). copy and setup work without internet and add-ons;
upload and download need the add-on huggingface_hub and an account there, and always use a private repository."""
import argparse, ctypes, hashlib, json, os, re, shutil, subprocess, sys, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__)); FOLDER = 'Muse model'; GB = 1e9; BIG = 2 ** 32 - 1

class Stop(Exception): pass

def settings():
    try: return json.load(open(os.path.join(HERE, 'settings.json'), encoding='utf8'))
    except (OSError, ValueError): return {}
def ask(host, path, body=None):
    q = urllib.request.Request(host + path, None if body is None else json.dumps(body).encode(), {'Content-Type': 'application/json'})
    try: return json.load(urllib.request.urlopen(q, timeout=60))
    except urllib.error.HTTPError as e: raise Stop(f'Ollama says: {e.read().decode(errors="replace")[:300]}')
    except OSError: raise Stop(f'Ollama does not answer at {host}. Start the Ollama app and try again.')
def full(name): return name if ':' in name.split('/')[-1] else name + ':latest'
def listed(host): return {m['name']: m for m in ask(host, '/api/tags')['models']}

def bar(text, done, size): print(f'\r  {text}: {done / GB:6.1f} of {size / GB:.1f} GB ({100 * done / max(size, 1):3.0f} %)', end='', flush=True)
def fingerprint(f, text='checking', to=None):
    "The SHA-256 of a file; with to= it is copied at the same time."
    h = hashlib.sha256(); size = os.path.getsize(f); done = 0; step = 0
    with open(f, 'rb') as r:
        while True:
            b = r.read(1 << 23)
            if not b: break
            h.update(b); done += len(b)
            if to: to.write(b)
            if done - step > 2e8: bar(text, done, size); step = done
    bar(text, done, size); print(); return h.hexdigest()

def filesystem(path):
    if os.name != 'nt': return ''
    b = ctypes.create_unicode_buffer(64); root = os.path.splitdrive(os.path.abspath(path))[0] + '\\'
    return b.value if ctypes.windll.kernel32.GetVolumeInformationW(root, None, 0, None, None, None, b, 64) else ''
def drives():
    "Drives beside the one with Windows."
    out = []; own = os.environ.get('SystemDrive', 'C:').upper(); mask = ctypes.windll.kernel32.GetLogicalDrives()
    for i in range(26):
        d = f'{chr(65 + i)}:'
        if mask >> i & 1 and d != own and ctypes.windll.kernel32.GetDriveTypeW(d + '\\') in (2, 3, 4):
            try: out.append((d + '\\', shutil.disk_usage(d + '\\').free, filesystem(d)))
            except OSError: pass
    return out

def recipe(name, host):
    "The model's files and its Modelfile, with short file names."
    name = full(name); have = listed(host)
    if name not in have: raise Stop(f'Ollama has no model {name}. It has: {", ".join(have) or "none"}')
    text = ask(host, '/api/show', {'model': name})['modelfile']; files = []; n = {'FROM': 0, 'DRAFT': 0}; lines = []; inside = False
    for line in text.splitlines():
        m = None if inside else re.match(r'(FROM|DRAFT|ADAPTER) +"?(.+?[\\/]sha256-([0-9a-f]{64}))"?\s*$', line)
        if line.count('"""') % 2: inside = not inside                                   # long texts, such as the licence, stay as they are
        if m:
            k = {'FROM': 'model', 'DRAFT': 'draft', 'ADAPTER': 'adapter'}[m[1]]; i = sum(f['file'].startswith(k) for f in files); f = f'{k}{i + 1 if i else ""}.gguf'
            if not os.path.isfile(m[2]): raise Stop(f'{m[2]} is missing. Is Ollama running on another computer?')
            files.append(dict(file=f, source=m[2], sha256=m[3], size=os.path.getsize(m[2]))); line = f'{m[1]} ./{f}'
        elif not files and line.startswith('#'): continue                                  # Ollama's own remarks at the top
        lines.append(line)
    if not files: raise Stop(f'{name} has no model files on this computer (is it a cloud model?).')
    return name, files, '\n'.join(lines) + '\n', dict(name=name, capabilities=have[name].get('capabilities', []), ollama=ask(host, '/api/version')['version'], files=[{k: f[k] for k in ('file', 'sha256', 'size')} for f in files])

def copy(target, name, host):
    name, files, modelfile, card = recipe(name, host)
    target = os.path.abspath(target)
    if os.path.splitdrive(target)[0] and not os.path.exists(os.path.splitdrive(target)[0] + os.sep): raise Stop(f'There is no drive {os.path.splitdrive(target)[0]}')
    out = target if os.path.basename(target) == FOLDER else os.path.join(target, FOLDER); os.makedirs(out, exist_ok=True); old = os.path.join(out, 'model.json')
    if os.path.exists(old) and json.load(open(old, encoding='utf8')).get('name') != name: raise Stop(f'{out} already holds another model ({json.load(open(old, encoding="utf8")).get("name")}). Choose another folder.')
    fs = filesystem(out)
    if fs.upper() in ('FAT32', 'FAT') and any(f['size'] > BIG for f in files): raise Stop(f'This drive is formatted as {fs}, which cannot hold files over 4 GB. It needs exFAT or NTFS. Formatting deletes what is on the drive, so save that first, or take another drive.')
    todo = []
    for f in files:
        p = os.path.join(out, f['file'])
        if os.path.exists(p) and os.path.getsize(p) == f['size'] and fingerprint(p, f'{f["file"]} is there, checking') == f['sha256']: continue
        todo.append(f)
    need = sum(f['size'] for f in todo); part = sum(os.path.getsize(p) for f in todo if os.path.exists(p := os.path.join(out, f['file'] + '.part'))); free = shutil.disk_usage(out).free + part
    if need + 1e8 > free: raise Stop(f'Not enough room in {out}: {need / GB:.1f} GB needed, {free / GB:.1f} GB free.')
    print(f'{name}: {sum(f["size"] for f in files) / GB:.1f} GB to {out}')
    for f in todo:
        p = os.path.join(out, f['file'])
        with open(p + '.part', 'wb') as w: got = fingerprint(f['source'], 'copying ' + f['file'], w); w.flush(); os.fsync(w.fileno())
        if got != f['sha256']: raise Stop(f'{f["source"]} is damaged on this computer: its content does not fit its name.')
        if fingerprint(p + '.part', 'checking ' + f['file']) != f['sha256']: raise Stop(f'{f["file"]} arrived damaged. Run the copy again; if it happens again, take another drive.')
        os.replace(p + '.part', p)
    open(os.path.join(out, 'Modelfile'), 'w', encoding='utf8', newline='\n').write(modelfile)
    json.dump(card, open(old, 'w', encoding='utf8'), indent=1)
    shutil.copyfile(os.path.abspath(__file__), os.path.join(out, 'model_copy.py')) if os.path.abspath(__file__) != os.path.join(out, 'model_copy.py') else None
    open(os.path.join(out, 'Set up on this computer.cmd'), 'w', encoding='ascii', newline='\r\n').write(CMD)
    print(f'\nDone. On the new computer: install Python and Ollama, then double-click "Set up on this computer.cmd" in {out}')

def setup(source, host):
    source = os.path.abspath(source); source = source if os.path.exists(os.path.join(source, 'model.json')) else os.path.join(source, FOLDER); j = os.path.join(source, 'model.json')
    if not os.path.exists(j): raise Stop(f'No copied model in {source}. The copy must have run to its end.')
    d = json.load(open(j, encoding='utf8')); name = d['name']; have = listed(host)
    if name in have: raise Stop(f'{name} is already in Ollama on this computer. Nothing was changed.')
    for f in d['files']:
        p = os.path.join(source, f['file'])
        if not os.path.exists(p) or os.path.getsize(p) != f['size'] or fingerprint(p, 'checking ' + f['file']) != f['sha256']: raise Stop(f'{f["file"]} is missing or damaged. Run the copy again on the old computer.')
    store = os.environ.get('OLLAMA_MODELS') or os.path.expanduser('~'); store = store if os.path.exists(store) else os.path.expanduser('~'); need = sum(f['size'] for f in d['files']) + 1e9; free = shutil.disk_usage(store).free
    if need > free: raise Stop(f'Not enough room on this computer: {need / GB:.1f} GB needed, {free / GB:.1f} GB free.')
    exe = os.path.expandvars(r'%LOCALAPPDATA%\Programs\Ollama\ollama.exe'); exe = exe if os.path.exists(exe) else shutil.which('ollama')
    if not exe: raise Stop('Ollama is not installed. Get it from ollama.com, start it, and run this again.')
    print(f'Ollama takes in {name}. This takes some minutes.', flush=True)
    r = subprocess.run([exe, 'create', name, '-f', os.path.join(source, 'Modelfile')], cwd=source, env=dict(os.environ, OLLAMA_HOST=host))
    now = listed(host)
    if r.returncode or name not in now: raise Stop(f'Ollama could not take it in. This computer has Ollama {ask(host, "/api/version")["version"]}, the copy was made with {d["ollama"]}: if yours is older, update Ollama and run this again.')
    lost = set(d['capabilities']) - set(now[name].get('capabilities', []))
    if lost: raise Stop(f'{name} is set up, but Ollama does not see that it can do: {", ".join(sorted(lost))}. Update Ollama.')
    print(f'\nDone. {name} is ready.'); s = settings().get('model')
    if s and full(s) != name: print(f'Muse Studio is set to {s}. Choose {name} in the app under "Settings and rules".')

def yes(q): return input(q + ' (y/n): ').strip().lower() in ('y', 'yes', 'j', 'ja')
def hub():
    "The add-on for huggingface.co, and who is signed in."
    os.environ.setdefault('HF_HUB_DISABLE_TELEMETRY', '1')
    try: import huggingface_hub as h
    except ImportError:
        if not yes('This needs the free Python add-on huggingface_hub. Install it now?'): raise Stop('Nothing was done.')
        if subprocess.run([sys.executable, '-m', 'pip', 'install', 'huggingface_hub']).returncode: raise Stop('The add-on could not be installed. Is there internet?')
        import importlib; importlib.invalidate_caches(); import huggingface_hub as h
    api = h.HfApi()
    try: who = api.whoami()['name']
    except Exception as e:
        if getattr(getattr(e, 'response', None), 'status_code', 401) != 401 or re.search('onnect|imeout', type(e).__name__): raise Stop(f'huggingface.co does not answer. Is there internet? ({type(e).__name__})')
        print('Sign in to huggingface.co. You do this yourself in the browser; this script never sees your password.'); h.login(); who = api.whoami()['name']
    return h, api, who
def online(api, repo):
    "What lies in the repository: {file: (size, sha256)}, or None if there is none. It must be private."
    if not api.repo_exists(repo): return None
    d = api.model_info(repo, files_metadata=True)
    if not d.private: raise Stop(f'https://huggingface.co/{repo} is PUBLIC: everybody can see it. Nothing was sent or fetched. Make it private in its settings, or use another name with --repo NAME.')
    return {s.rfilename: (s.size, s.lfs.sha256 if s.lfs else None) for s in d.siblings}
def cloud_card(h, repo): return json.load(open(h.hf_hub_download(repo, 'model.json'), encoding='utf8'))

def upload(name, host, repo):
    name, files, modelfile, card = recipe(name, host); h, api, who = hub(); repo = repo if '/' in repo else f'{who}/{repo}'; there = online(api, repo)
    if there and 'model.json' in there and cloud_card(h, repo)['name'] != name: raise Stop(f'{repo} already holds another model. Use another name with --repo NAME.')
    todo = [f for f in files if (there or {}).get(f['file']) != (f['size'], f['sha256'])]
    print(f'\n{name}: {sum(f["size"] for f in todo) / GB:.1f} GB to upload to https://huggingface.co/{repo} (private: only you can see it)')
    if not yes('Start?'): raise Stop('Nothing was uploaded.')
    if there is None: api.create_repo(repo, private=True)
    if online(api, repo) is None: raise Stop(f'{repo} could not be made.')
    for f in todo:                                                                    # straight from Ollama's own files, no second copy on this computer
        print(f'{f["file"]}, {f["size"] / GB:.1f} GB'); api.upload_file(path_or_fileobj=f['source'], path_in_repo=f['file'], repo_id=repo, commit_message=f['file'])
    api.upload_file(path_or_fileobj=modelfile.encode(), path_in_repo='Modelfile', repo_id=repo, commit_message='Modelfile')
    now = online(api, repo); bad = [f['file'] for f in files if now.get(f['file']) != (f['size'], f['sha256'])]
    if bad: raise Stop(f'{", ".join(bad)} did not arrive whole. Run the upload again.')
    api.upload_file(path_or_fileobj=json.dumps(card, indent=1).encode(), path_in_repo='model.json', repo_id=repo, commit_message='complete')      # last: it says that everything is there
    print(f'\nDone. All files arrived whole at https://huggingface.co/{repo}\nOn the other computer: double-click "Copy Muse model.cmd", choose 4 and sign in with the same account.')

def download(host, repo, folder):
    have = listed(host); h, api, who = hub(); repo = repo if '/' in repo else f'{who}/{repo}'; there = online(api, repo)
    if not there or 'model.json' not in there: raise Stop(f'There is no complete model at {repo} for the account {who}. The upload must have run to its end.')
    d = cloud_card(h, repo); size = sum(f['size'] for f in d['files'])
    if d['name'] in have: raise Stop(f'{d["name"]} is already in Ollama on this computer. Nothing was changed.')
    folder = os.path.abspath(folder); up = folder
    while not os.path.exists(up): up = os.path.dirname(up)
    done = sum(f['size'] for f in d['files'] if os.path.exists(p := os.path.join(folder, f['file'])) and os.path.getsize(p) == f['size']); need = 2 * size - done + 1e9; free = shutil.disk_usage(up).free
    if need > free: raise Stop(f'Not enough room: {need / GB:.0f} GB needed while it is set up (half of it is free again afterwards), {free / GB:.0f} GB free. --folder puts the download on another drive.')
    print(f'\n{d["name"]}: {(size - done) / GB:.1f} GB to download from https://huggingface.co/{repo} to {folder}')
    if not yes('Start?'): raise Stop('Nothing was downloaded.')
    names = [f['file'] for f in d['files']] + ['Modelfile', 'model.json']; h.snapshot_download(repo, local_dir=folder, allow_patterns=names); setup(folder, host)
    if yes(f'The model is in Ollama now. Delete the download in {folder} ({size / GB:.1f} GB)?'):
        for n in names: os.remove(os.path.join(folder, n))
        shutil.rmtree(os.path.join(folder, '.cache', 'huggingface'), ignore_errors=True)
        for p in (os.path.join(folder, '.cache'), folder):
            try: os.rmdir(p)
            except OSError: pass
        print('Deleted.')

CMD = r'''@echo off
rem Finds Python 3 and starts model_copy.py, which lies beside this file.
set "P="
for /d %%d in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%d\python.exe" set "P=%%d\python.exe"
if not defined P for %%x in (python.exe) do set "P=%%~$PATH:x"
if not defined P (
  echo Python 3 was not found. Get it from python.org, then run this again.
  pause
  exit /b 1
)
"%P%" "%~dp0model_copy.py" setup "%~dp0."
pause
'''

def talk(name):
    print('Muse model\n\n  1  Copy the model from this computer to a drive\n  2  Set the model up on this computer from a drive\n\n  3  Upload the model to your private place on huggingface.co\n  4  Download it from there and set it up on this computer\n')
    w = input('1, 2, 3 or 4: ').strip()
    if w in ('3', '4'): return ('upload' if w == '3' else 'download'), None
    if w not in ('1', '2'): raise Stop('Nothing was done.')
    L = drives(); print()
    for i, (d, free, fs) in enumerate(L, 1): print(f'  {i}  {d}  {free / GB:.0f} GB free, {fs}')
    t = input(('Number of the drive, or a folder: ' if L else 'No other drive found. Folder: ')).strip().strip('"')
    if not t: raise Stop('Nothing was done.')
    if t.isdigit() and not 1 <= int(t) <= len(L): raise Stop('There is no such number.')
    return ('copy' if w == '1' else 'setup'), (L[int(t) - 1][0] if t.isdigit() else t)

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('what', nargs='?', choices=('copy', 'setup', 'upload', 'download')); p.add_argument('where', nargs='?'); p.add_argument('--model', default=settings().get('model')); p.add_argument('--repo', default='muse-model', help='name on huggingface.co'); p.add_argument('--folder', default=os.path.join(os.path.expanduser('~'), FOLDER), help='where the download goes'); p.add_argument('--host', default=settings().get('ollama', 'http://127.0.0.1:11434')); a = p.parse_args(); a.host = a.host.rstrip('/')
    try:
        if a.what in ('copy', 'setup') and not a.where: p.error('say where: a drive or a folder')
        if not a.what: a.what, a.where = talk(a.model)
        if a.what in ('copy', 'upload') and not a.model: raise Stop('Which model? Add --model NAME.')
        if a.what == 'copy': copy(a.where, a.model, a.host)
        elif a.what == 'setup': setup(a.where, a.host)
        elif a.what == 'upload': upload(a.model, a.host, a.repo)
        else: download(a.host, a.repo, a.folder)
    except (KeyboardInterrupt, EOFError): print('\nStopped. Run it again to go on; finished files are kept.'); sys.exit(1)
    except (Stop, OSError) as e: print(f'\nSTOPPED: {e}'); sys.exit(1)
    except Exception as e:
        if 'huggingface' not in type(e).__module__ and 'http' not in type(e).__module__: raise
        print(f'\nSTOPPED by huggingface.co: {str(e)[:400]}\nRun it again to go on; what has arrived is kept.'); sys.exit(1)
