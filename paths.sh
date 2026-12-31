# Where the programs are. Every .sh script in cerberus/ and cerberus-vrchat/ reads this file. Change it here, nowhere else.
# If a program is somewhere else, write its path between the quotes, in Git Bash style: "/c/Program Files/..."
BLENDER="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.1/blender.exe}"
PY="${PY:-python}"                                              # a Python 3 with pillow, numpy and av (pip install -r requirements.txt)
SKILL="${SKILL:-$HOME/.claude/skills/character-3d}"             # only for inside.sh and protect.sh
[ -e "$BLENDER" ] || BLENDER="$(command -v blender || echo "$BLENDER")"
here(){ pwd -W 2>/dev/null || pwd; }                            # this folder, written the way Windows programs want it
export BLENDER PY SKILL
