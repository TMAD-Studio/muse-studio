#!/bin/bash
# Has anything the user approved changed? Compares the saved model with the approved copies, using the character-3d skill's compare. Exit 1 if so.
# The rigged cerberus.blend goes through still.py instead: bones and drivers count as changes in the skill's compare, though the shape is the same. still.py holds it against approved/05-outfit.blend, which holds everything the older copies protect.
# approved/list.txt: one line per approved copy, "file.blend | part | part ..." (* allowed). Add a line and a copy at every approval.   ./protect.sh [other.blend]
cd "$(dirname "$0")"; . ../paths.sh; H="$(here)"; S="$SKILL"; P="$PY"; N="${1:-$H/cerberus.blend}"
B="$BLENDER"
if [ -z "$1" ]; then mkdir -p renders/rig; q=(); for f in approved/05-outfit.blend:05 cerberus.blend:new; do rm -f renders/rig/still_${f#*:}.npz; "$B" -b --factory-startup ${f%:*} --python-exit-code 1 -P still.py -- dump renders/rig/still_${f#*:}.npz >/dev/null 2>&1 & q+=($!); done; for i in ${q[@]}; do wait $i || { echo "COULD NOT READ A FILE"; exit 1; }; done; exec "$P" still.py renders/rig/still_05.npz renders/rig/still_new.npz; fi
grep -qv "^#" approved/list.txt || { echo "Nothing is locked yet: approved/list.txt has no lines, so nothing was compared."; exit 0; }
mkdir -p "$S/artifacts/.temp" "$S/artifacts/cerberus"
"$P" -X utf8 - "$H" "$N" "$S" <<'P'
import sys,subprocess,json; from concurrent.futures import ThreadPoolExecutor
H,N,S=sys.argv[1:]; bad=0
def one(l):
    f,*q=[x.strip() for x in l.split('|')]; r=subprocess.run([sys.executable,'-X','utf8','-B',S+'/scripts/run.py','compare','cerberus','--blend',f'{H}/approved/{f}','--against',N,'--protect',*q],capture_output=True,text=True,encoding='utf8')
    if r.returncode: return f,1,'COULD NOT COMPARE '+(r.stderr or r.stdout)[-400:]
    v=json.loads(r.stdout)['diff']['violations']; return f,bool(v),('unchanged: '+', '.join(q)) if not v else 'CHANGED: '+json.dumps(v,ensure_ascii=False)
L=[l for l in open(H+'/approved/list.txt',encoding='utf8') if l.strip() and l[0]!='#']; n=len(L)
for f,b,t in ThreadPoolExecutor(3).map(one,L): print(f,t); bad|=b
assert n,'approved/list.txt is empty'; sys.exit(bad)
P
