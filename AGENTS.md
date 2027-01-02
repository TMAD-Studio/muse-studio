# Using Muse Studio from Codex

This folder is the standalone app. Work from this directory and use its own
`muse/`, `cerberus/` and `characters/`. Keep the sibling pipeline and backups separate.

Read `muse/README.md` and check `python -B -X utf8 muse/muse.py status` first.
Use `python -B -X utf8 muse/muse.py -h` for commands. Status shows the stage,
not whether a job is running. Check the app before editing and respect its
single-job lock. Never remove the lock to force a build.

When Codex is doing the modelling, read the character's brief, TODO and
the relevant sections of `muse/COMMANDS.md`. Save a restore point with
`python muse/muse.py save NAME "Before edits"` before changing existing work.
Edit the active part scripts in `characters/NAME/parts/` and use
`python muse/muse.py build NAME` to rebuild. Inspect the renders and ask
for the user's verdict before advancing. Preserve approved stages and saves.
Use the app's own commands for state changes.

The app's chat and generation loop use the selected provider. Ollama is the
offline default. Codex and Claude Code may send project data to online services.
Leave provider and model settings alone unless asked.
Run automatic approvals only on explicit request.
