# Muse Studio

A desktop app that builds characters in Blender using local Muse, Codex or Claude Code. Local Muse works offline after setup. Choose a provider under **Settings and rules → AI provider**. Codex and Claude Code use online accounts and can receive character data and images. Blender runs locally for all three.

How to use it: [muse/README.md](muse/README.md).

[Local models, CPU and GPU options, Professional mode, VRChat and VTuber setup](PROFESSIONAL.md)

## Set it up (Windows)

| What | Where | Note |
| --- | --- | --- |
| Blender 5.1 | blender.org | another place than the usual one: write it into `paths.sh` |
| Python 3.13 | python.org | then `python -m pip install -r requirements.txt` in this folder |
| Git for Windows | git-scm.com | brings the Bash that some commands need |
| Ollama | ollama.com | runs the model |
| Google Chrome | google.com/chrome | shows the window of the app |
| A model for Ollama | your own | see below |

Memory: about 32 GB is comfortable, since the model and Blender take turns. A graphics card makes both faster.

**The model** is not part of this folder: it is about 20 GB, too big for GitHub. It must be able to look at pictures and to call tools. `Copy Muse model.cmd` takes yours to another computer in one of two ways. Ollama must be installed and running on both.

*With a drive* (no internet needed; about 21 GB free, format exFAT or NTFS)

1. Old computer: double-click `Copy Muse model.cmd`, choose 1 and then the drive.
2. New computer: double-click `Set up on this computer.cmd` in the folder `Muse model` on the drive.

*Over the internet* (free account on huggingface.co, 100 GB private storage)

1. Old computer: double-click `Copy Muse model.cmd` and choose 3. Sign in yourself in the browser when it asks.
2. New computer: double-click `Copy Muse model.cmd`, choose 4 and sign in with the same account. It needs about 42 GB free while it is set up, half of it afterwards.

The online copy is always private: the script stops if the repository is public. The first time it offers to install the add-on `huggingface_hub`; the app itself does not need it. On a computer that is not yours, sign out afterwards with `hf auth logout`.

Only the model chosen in Muse Studio is taken, and every file is checked. If something breaks off, run it again: finished files are kept. Another model: `python muse/model_copy.py upload --model NAME --repo OTHER-NAME`. Which model the app uses is set under "Settings and rules" (or as `"model"` in `muse/settings.json`).

**Start:** double-click `Start Muse Studio.cmd`.

## What is where

| Folder | What it is |
| --- | --- |
| `muse/` | the app and the tools the model builds with |
| `cerberus/` | the scripts of the example character the first tools came from |
| `model-examples/` | put 3D models here that Muse should learn from and take pieces of |
| `video-examples/` | put videos here, for the look or for movement |
| `head-references/` | pictures for the head scripts in `cerberus/` |
| `characters/` | what you make |

Git ignores character and example files. When using an online provider, relevant examples, scripts and pictures may still be included in requests.

## Before you make this public

- `muse/base/` holds the body and the pictures (skin, hair, eyes, cloth) of the realistic style. They come from a bought model, "BunnyIrelia" by RyanReos, used with the maker's permission. Keep the repository private unless that permission also covers giving these files to others.
- `cerberus/` came with a character kit that names no licence. Ask its maker before you publish it.
- `muse/rules.py` is empty: the model can run any command your account can. Write your own rules there first.
