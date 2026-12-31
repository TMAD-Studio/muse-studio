"""Tags on the example models and videos: the person writes #boots, and Muse knows which files are meant. Kept in tags.json in the folder of the examples."""
import os, json, re, threading
LOCK = threading.Lock()
def clean(t): return re.sub(r'-{2,}', '-', re.sub(r'[^\w-]+', '-', t.strip().lstrip('#').lower())).strip('-_')[:30]
def load(home):
    "{name of the model, or path of the video in the folder: [tags]}"
    try: d = json.load(open(os.path.join(home, 'tags.json'), encoding='utf8')); return {str(k): [str(t) for t in v] for k, v in d.items() if isinstance(v, list)}
    except (OSError, ValueError, AttributeError): return {}
def put(home, key, T):
    with LOCK:
        d = load(home); T = list(dict.fromkeys(filter(None, map(clean, T))))[:12]; d.pop(key, None)
        if T: d[key] = T
        os.makedirs(home, exist_ok=True); f = os.path.join(home, 'tags.json'); open(f + '.n', 'w', encoding='utf8').write(json.dumps(d, ensure_ascii=False, indent=1)); os.replace(f + '.n', f); return T
def named(text, T):
    "Those of the tags T that the text calls for as #tag."
    return [t for t in T if t in {clean(x) for x in re.findall(r'(?<![\w&])#([\w-]+)', text or '')}]
