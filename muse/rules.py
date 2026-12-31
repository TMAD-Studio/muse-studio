# ============================================================
#  YOUR RULES. Empty on purpose: fill this in before you use it.
#  Until then nothing is forbidden: the "run" tool and the part files can do anything your Windows account can.
# ============================================================

# 1. Told to the model at the start of every stage. It usually follows this, but nothing forces it to.
TEXT = """
"""

# 2. Enforced by the harness before every action. Give a reason (text) to forbid it, None to allow it.
#    tool: write_file, edit_file, read_file, build, run or finish.   args: its inputs, for example args["file"] or args["command"].
#    character: .dir (its folder), .path(file) (where a file really ends up), .stage["name"]
#    Note: a part file is Python and runs inside Blender at "build". To limit what it does, look at the text in write_file and edit_file.
def check(tool, args, character):
    # Examples; take away the # to use them:
    # if tool == 'run': return 'commands are switched off'
    # if tool in ('write_file', 'edit_file') and not character.path(args.get('file', '')).startswith(character.dir): return 'write only in the character folder'
    return None
